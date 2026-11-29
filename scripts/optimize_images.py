#!/usr/bin/env python3
"""emuqi 图片管线：WebP 化 + 响应式 srcset + 懒加载 (2026-11-29)

设计原则
--------
1. 只改写生产页面里的 <img>；绝不触碰 og:image / JSON-LD / CSS 背景 / <source>。
2. 原始栅格文件一律保留在磁盘上（老链接、外链、书签不会 404）。
3. sizes 一律"宁大勿小"——宁可多取一档，绝不让图片发虚。
4. 幂等：重复运行只在内容确有变化时写盘。

用法
----
    python3 scripts/optimize_images.py --dry-run   # 只出报告
    python3 scripts/optimize_images.py             # 生成变体 + 改写 HTML
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys
from pathlib import Path

from PIL import Image

SKIP_DIRS = (
    'templates/', 'node_modules/', '.github/', 'scratch/', 'research/',
    'scripts/', 'distribution_packages/', 'emuqi/', '.git/',
)

# 低于这个体积不做转换（logo / 图标 / 小配图，webp 收益不足以抵消文件数量）
MIN_CONVERT_BYTES = 60 * 1024
# webp 至少要比原图小这个比例才切换 src
MIN_SAVING_RATIO = 0.90
# 小于这个内在宽度的图不做 srcset（480 变体没意义）
MIN_SRCSET_WIDTH = 700
# 已是 webp 但体积超过这个值的，仍需降采样
MIN_SHRINK_WEBP = 150 * 1024
# 原生宽超过这个值的，最高档降到此宽度
MAX_WIDTH = 1600

WIDTHS = (480, 800)
QUALITY = 82

CARD_SIZES = {
    'blog': '(max-width: 640px) 100vw, (max-width: 1100px) 50vw, 390px',
    'hub': '(max-width: 640px) 100vw, (max-width: 1100px) 50vw, 600px',
}
CONTENT_SIZES = '(max-width: 900px) 92vw, 860px'

ATTR_RE = re.compile(r'([a-zA-Z_:][-a-zA-Z0-9_:.]*)(?:\s*=\s*"([^"]*)")?')
IMG_RE = re.compile(r'<img\b[^>]*?/?>')


def parse_attrs(tag: str) -> dict[str, str]:
    body = tag[4:-1].rstrip('/')
    return {m.group(1): (m.group(2) or '') for m in ATTR_RE.finditer(body)}


def build_tag(name: str, attrs: dict[str, str], order: list[str], selfclose: bool) -> str:
    parts = [name]
    for k in order:
        parts.append(f'{k}="{attrs[k]}"')
    return '<' + ' '.join(parts) + (' />' if selfclose else '>')


_VALUED = {'src', 'srcset', 'sizes', 'alt', 'width', 'height', 'loading', 'decoding',
           'fetchpriority', 'class', 'style', 'title', 'id'}


def sorted_attrs(attrs: dict[str, str]) -> list[str]:
    """保持语义顺序：src/srcset/sizes 在前，宽高、懒加载在后。"""
    pref = ['src', 'srcset', 'sizes', 'alt', 'width', 'height', 'loading', 'decoding', 'fetchpriority']
    order = [k for k in pref if k in attrs]
    order += [k for k in attrs if k not in order]
    return order


def resolve(page: str, url: str) -> str | None:
    u = url.split('?')[0].split('#')[0]
    if not u or u.startswith(('http://', 'https://', 'data:')):
        return None
    if u.startswith('/'):
        return u.lstrip('/')
    return os.path.normpath(os.path.join(os.path.dirname(page), u))


def webp_twin(path: str) -> str:
    return re.sub(r'\.(png|jpe?g)$', '.webp', path, flags=re.I)


def make_webp(src: str, dst: str, max_width: int | None = None) -> tuple[int, int, int]:
    im = Image.open(src)
    if im.mode in ('P', 'LA', 'L'):
        im = im.convert('RGBA' if 'transparency' in im.info or im.mode in ('P', 'LA') else 'RGB')
    elif im.mode not in ('RGB', 'RGBA'):
        im = im.convert('RGB')
    if max_width and im.width > max_width:
        h = round(im.height * max_width / im.width)
        im = im.resize((max_width, h), Image.LANCZOS)
    os.makedirs(os.path.dirname(dst) or '.', exist_ok=True)
    im.save(dst, 'WEBP', quality=QUALITY, method=6)
    return im.width, im.height, os.path.getsize(dst)


def stale(src: str, dst: str) -> bool:
    return not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src)


def aspect_ok(src: str, twin: str, tol: float = 0.02) -> bool:
    """孪生文件与原图纵横比必须一致，否则大概率不是同一张图，拒绝替换。"""
    try:
        a = Image.open(src).size
        b = Image.open(twin).size
    except Exception:  # noqa: BLE001
        return False
    if not a[0] or not a[1] or not b[0] or not b[1]:
        return False
    ra, rb = a[0] / a[1], b[0] / b[1]
    return abs(ra - rb) / ra <= tol


def lazy_pass(html: str) -> tuple[str, int]:
    """给所有孤儿 <img> 补 loading/decoding。

    - 页头区（</header> 之前）的 logo/nav 图标保持 eager，避免首屏闪现空框。
    - 已带 fetchpriority="high" 的 LCP 图保持 eager。
    """
    end = html.lower().find('</header>')
    parts, cursor, changed = [], 0, 0
    for m in IMG_RE.finditer(html):
        tag = m.group(0)
        attrs = parse_attrs(tag)
        if 'fetchpriority' in attrs:
            continue
        if end != -1 and m.start() < end:
            continue
        if 'loading' in attrs and 'decoding' in attrs:
            continue
        new_attrs = dict(attrs)
        new_attrs.setdefault('loading', 'lazy')
        new_attrs.setdefault('decoding', 'async')
        new_tag = build_tag('img', new_attrs, sorted_attrs(new_attrs), tag.rstrip().endswith('/>'))
        if new_tag != tag:
            parts.append(html[cursor:m.start()])
            parts.append(new_tag)
            cursor = m.end()
            changed += 1
    if not changed:
        return html, 0
    parts.append(html[cursor:])
    return ''.join(parts), changed


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('root', nargs='?', default='.')
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args()

    root = Path(args.root).resolve()
    os.chdir(root)

    pages = [p for p in glob.glob('**/*.html', recursive=True)
             if not any(s in p for s in SKIP_DIRS)]
    pages.sort()

    generated: list[tuple[str, int, int]] = []
    rewritten: list[dict] = []
    html_changed = 0
    lazy_added = 0
    eager_pages: dict[str, str] = {}

    for page in pages:
        text = Path(page).read_text(encoding='utf-8', errors='ignore')
        if '<img' not in text:
            continue

        # --- 页面级尺寸策略 -------------------------------------------------
        if 'blogArticleGrid' in text or 'blog-grid' in text:
            card_sizes = CARD_SIZES['blog']
        elif 'hub-case-thumb' in text or 'hub-cases-grid' in text:
            card_sizes = CARD_SIZES['hub']
        else:
            card_sizes = CARD_SIZES['hub']
        has_article = 'article-wrap' in text or (
            page.startswith(('blog/', 'zh/blog/')) and os.path.basename(page) != 'index.html')

        # LCP 候选：第一个非 logo 的大图保持 eager
        lcp_tag = None
        for m in IMG_RE.finditer(text):
            a = parse_attrs(m.group(0))
            src = a.get('src', '')
            if 'logo' in src.lower():
                continue
            try:
                w = int(re.sub(r'\D', '', a.get('width', '') or '0') or 0)
            except ValueError:
                w = 0
            if w >= 800 or 'hero' in src.lower():
                lcp_tag = m.group(0)
                break

        out = []
        cursor = 0
        page_changed = False

        for m in IMG_RE.finditer(text):
            tag = m.group(0)
            attrs = parse_attrs(tag)
            if 'src' not in attrs:
                continue
            raw_src = attrs['src']
            path = resolve(page, raw_src)
            if not path or not os.path.exists(path):
                continue
            ext = os.path.splitext(path)[1].lower()
            if ext not in ('.png', '.jpg', '.jpeg', '.webp'):
                continue
            size = os.path.getsize(path)
            if size < MIN_CONVERT_BYTES:
                continue

            new_attrs = dict(attrs)
            url_stem = os.path.splitext(raw_src.split('?')[0])[0]

            if ext == '.webp':
                # 已是 webp：只处理明显超重的，做降采样/重压缩
                if size < MIN_SHRINK_WEBP:
                    continue
                src_local, new_attrs['src'] = path, raw_src
            else:
                twin = webp_twin(path)
                if stale(path, twin) and not args.dry_run:
                    try:
                        make_webp(path, twin)
                        generated.append((twin, size, os.path.getsize(twin)))
                    except Exception as exc:  # noqa: BLE001
                        print(f'  ! convert failed {path}: {exc}', file=sys.stderr)
                        continue
                if not os.path.exists(twin) or os.path.getsize(twin) > size * MIN_SAVING_RATIO:
                    continue
                if not aspect_ok(path, twin):
                    # 既有孪生文件不是同一张图 —— 以原图为基准重造，而非放弃优化
                    if args.dry_run:
                        print(f'  ~ would rebuild mismatched twin: {twin}', file=sys.stderr)
                        continue
                    try:
                        make_webp(path, twin)
                        generated.append((twin, size, os.path.getsize(twin)))
                    except Exception as exc:  # noqa: BLE001
                        print(f'  ! rebuild failed {twin}: {exc}', file=sys.stderr)
                        continue
                    if not aspect_ok(path, twin):
                        continue
                src_local = twin
                new_attrs['src'] = url_stem + '.webp'

            try:
                native = Image.open(src_local).width
            except Exception:  # noqa: BLE001
                continue

            # --- srcset -----------------------------------------------------
            is_card = ('object-fit:cover' in attrs.get('style', '')
                       and 'aspect-ratio' in text[max(0, m.start() - 420):m.start()]) \
                or 'hub-case-thumb' in text[max(0, m.start() - 200):m.start()]
            in_article = has_article and not is_card

            local_stem = os.path.splitext(src_local)[0]
            if native >= MIN_SRCSET_WIDTH and (is_card or in_article):
                cands: list[tuple[str, int]] = []  # (url, width)
                for w in (*WIDTHS, MAX_WIDTH):
                    if w >= native:
                        continue
                    lp = f'{local_stem}-w{w}.webp'
                    if stale(path, lp) and not args.dry_run:
                        try:
                            make_webp(path if ext != '.webp' else src_local, lp, max_width=w)
                            generated.append((lp, size, os.path.getsize(lp)))
                        except Exception as exc:  # noqa: BLE001
                            print(f'  ! variant failed {lp}: {exc}', file=sys.stderr)
                            continue
                    if os.path.exists(lp):
                        cands.append((f'{url_stem}-w{w}.webp', w))
                if cands:
                    if native > MAX_WIDTH:
                        # 原生超宽：最高档即 src 本身（已降采样到 MAX_WIDTH）
                        new_attrs['src'] = cands[-1][0]
                    else:
                        cands.append((new_attrs['src'], native))
                    if len(cands) >= 2:
                        new_attrs['srcset'] = ', '.join(f'{u} {w}w' for u, w in cands)
                        new_attrs['sizes'] = card_sizes if is_card else CONTENT_SIZES
            elif native > MAX_WIDTH:
                # 非卡片/非正文语境（视频块、通栏图）：只把超宽图降到 MAX_WIDTH
                lp = f'{local_stem}-w{MAX_WIDTH}.webp'
                if stale(path, lp) and not args.dry_run:
                    try:
                        make_webp(path if ext != '.webp' else src_local, lp, max_width=MAX_WIDTH)
                        generated.append((lp, size, os.path.getsize(lp)))
                    except Exception as exc:  # noqa: BLE001
                        print(f'  ! downscale failed {lp}: {exc}', file=sys.stderr)
                if os.path.exists(lp):
                    new_attrs['src'] = f'{url_stem}-w{MAX_WIDTH}.webp'

            # --- 加载优先级 --------------------------------------------------
            if tag == lcp_tag:
                new_attrs.pop('loading', None)
                new_attrs['decoding'] = 'async'
                new_attrs['fetchpriority'] = 'high'
                eager_pages[page] = new_attrs['src']
            else:
                new_attrs['loading'] = 'lazy'
                new_attrs['decoding'] = 'async'

            selfclose = tag.rstrip().endswith('/>')
            new_tag = build_tag('img', new_attrs, sorted_attrs(new_attrs), selfclose)
            if new_tag != tag:
                out.append(text[cursor:m.start()])
                out.append(new_tag)
                cursor = m.end()
                page_changed = True
                rewritten.append({
                    'page': page, 'old': raw_src, 'new': new_attrs['src'],
                    'srcset': new_attrs.get('srcset', ''), 'sizes': new_attrs.get('sizes', ''),
                })

        if page_changed:
            out.append(text[cursor:])
            final, lazy_n = lazy_pass(''.join(out))
        else:
            final, lazy_n = lazy_pass(text)

        if lazy_n:
            lazy_added += lazy_n

        if (page_changed or lazy_n) and not args.dry_run:
            Path(page).write_text(final, encoding='utf-8')
            html_changed += 1
        elif page_changed or lazy_n:
            html_changed += 1

    before = sum(g[1] for g in generated)
    after = sum(g[2] for g in generated)
    print(f'页面: {len(pages)}  改写 HTML: {html_changed}  <img> 改写: {len(rewritten)}')
    print(f'补齐懒加载属性: {lazy_added}')
    print(f'生成图片: {len(generated)}  {before / 1048576:.1f} MB -> {after / 1048576:.1f} MB')
    for g in sorted(generated, key=lambda x: x[1] - x[2], reverse=True)[:8]:
        print(f'  {g[1] // 1024:>6} KB -> {g[2] // 1024:>5} KB  {g[0]}')
    if args.dry_run:
        print('\n[dry-run] 前 6 条改写预览:')
        for r in rewritten[:6]:
            print(f"  {r['page']}: {r['old']} -> {r['new']}"
                  + (f"\n      srcset={r['srcset']} sizes={r['sizes']}" if r['srcset'] else ''))
        return 0

    Path('research').mkdir(exist_ok=True)
    Path('research/image-pipeline-2026-11-29.json').write_text(
        json.dumps({'generated': len(generated), 'rewrites': rewritten,
                    'eager': eager_pages}, ensure_ascii=False, indent=1), encoding='utf-8')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

#!/usr/bin/env python3
"""emuqi 内联 CSS 背景图管线 (2026-11-29)

问题
----
文章页的 `.hero` 背景是写在内联 <style> 里的 `url('...png')`，原始图动辄 2 MB；
`<img>` 管线完全够不到它。更糟的是这些页面还 preload 了一张并不会被渲染的
`hero-bg.png`，首屏白白多下载 170 KB。

做法
----
1. 扫描生产 HTML 内联样式里的 url(...) 栅格背景图；
2. 体积 ≥ THRESHOLD 的生成 `<stem>-w1600.webp`（宽超 1600 才降采样）；
3. url() 改指 webp；
4. 修正 `<link rel=preload as=image>`：
   - 页面有内联覆盖 → 预加载真正会画的 webp，删掉 hero-bg 的孤儿 preload；
   - 页面无覆盖且确实用了 .hero/.page-hero → 预加载 hero-bg.webp（带 type）；
   - 页面根本没用 hero → 删掉 preload。

用法
----
    python3 scripts/optimize_css_backgrounds.py --dry-run
    python3 scripts/optimize_css_backgrounds.py
"""
from __future__ import annotations

import argparse
import glob
import os
import re
import sys

from PIL import Image

SKIP_DIRS = ('templates/', 'node_modules/', '.github/', 'scratch/', 'research/',
             'scripts/', 'distribution_packages/', 'emuqi/', '.git/')

THRESHOLD = 80 * 1024        # 低于此体积的内联背景不值得再转
MAX_WIDTH = 1600
QUALITY = 82

URL_RE = re.compile(r'url\((?P<q>["\']?)(?P<u>[^"\')]+\.(?:png|jpe?g))(?P=q)\)')
PRELOAD_RE = re.compile(r'[ \t]*<link[^>]+rel=["\']preload["\'][^>]*as=["\']image["\'][^>]*>\s*\n?')
HERO_CLASS_RE = re.compile(r'class=["\'][^"\']*\b(?:hero|page-hero)\b')


def resolve(page: str, url: str) -> str:
    u = url.split('?')[0]
    if u.startswith('/'):
        return u.lstrip('/')
    return os.path.normpath(os.path.join(os.path.dirname(page), u))


def make_webp(src: str, dst: str) -> tuple[int, int]:
    im = Image.open(src)
    if im.mode not in ('RGB', 'RGBA'):
        im = im.convert('RGB')
    if im.width > MAX_WIDTH:
        im = im.resize((MAX_WIDTH, round(im.height * MAX_WIDTH / im.width)), Image.LANCZOS)
    os.makedirs(os.path.dirname(dst) or '.', exist_ok=True)
    im.save(dst, 'WEBP', quality=QUALITY, method=6)
    return im.width, os.path.getsize(dst)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args()

    pages = sorted(p for p in glob.glob('**/*.html', recursive=True)
                   if not any(s in p for s in SKIP_DIRS))

    made: dict[str, tuple[int, int, int]] = {}   # webp -> (orig bytes, new bytes, width)
    stats = {'url_rewrites': 0, 'pages': 0, 'preload_fixed': 0,
             'preload_removed': 0, 'preload_kept': 0}

    for page in pages:
        text = open(page, encoding='utf-8', errors='ignore').read()
        orig = text

        # ---------- 1. 内联背景图 ----------
        hero_webps: list[str] = []       # 本页真正会画的 hero webp（用于 preload）
        for m in URL_RE.finditer(text):
            u = m.group('u')
            if u.startswith(('http', 'data:')):
                continue
            src = resolve(page, u)
            if not os.path.isfile(src) or os.path.getsize(src) < THRESHOLD:
                continue
            stem = os.path.splitext(src)[0]
            webp = f'{stem}-w{MAX_WIDTH}.webp'
            if not os.path.exists(webp) or os.path.getmtime(webp) < os.path.getmtime(src):
                if args.dry_run:
                    continue
                try:
                    w, sz = make_webp(src, webp)
                    made[webp] = (os.path.getsize(src), sz, w)
                except Exception as exc:  # noqa: BLE001
                    print(f'  ! {webp}: {exc}', file=sys.stderr)
                    continue
            # 保持原来的相对/绝对前缀写法
            new_u = u[:len(u) - len(os.path.basename(u))] + os.path.basename(webp)
            text = text.replace(f'url({m.group("q")}{u}{m.group("q")})',
                                f'url({m.group("q")}{new_u}{m.group("q")})')
            hero_webps.append(new_u)
            stats['url_rewrites'] += 1

        # ---------- 2. preload 口径 ----------
        has_hero = bool(HERO_CLASS_RE.search(text))
        for pm in list(PRELOAD_RE.finditer(text)):
            tag = pm.group(0)
            if 'as="image"' not in tag and "as='image'" not in tag:
                continue
            href = re.search(r'href=["\']([^"\']+)["\']', tag)
            if not href:
                continue
            h = href.group(1)
            if 'hero-bg' not in h:
                continue
            if hero_webps:
                # 本页有内联覆盖：换成真正的首屏图，顺带带上 type 提示
                target = hero_webps[0]
                new_tag = (f'<link rel="preload" as="image" href="{target}" '
                           f'type="image/webp" fetchpriority="high">\n')
                text = text.replace(tag, new_tag)
                stats['preload_fixed'] += 1
            elif has_hero:
                new_tag = ('<link rel="preload" as="image" href="/assets/images/hero-bg.webp" '
                           'type="image/webp" fetchpriority="high">\n')
                text = text.replace(tag, new_tag)
                stats['preload_kept'] += 1
            else:
                text = text.replace(tag, '')
                stats['preload_removed'] += 1

        if text != orig:
            stats['pages'] += 1
            if not args.dry_run:
                open(page, 'w', encoding='utf-8').write(text)

    before = sum(v[0] for v in made.values())
    after = sum(v[1] for v in made.values())
    print(f'页面改写: {stats["pages"]}  url() 改写: {stats["url_rewrites"]}  '
          f'preload 修正: {stats["preload_fixed"]} 保留: {stats["preload_kept"]} '
          f'删除: {stats["preload_removed"]}')
    print(f'生成背景图: {len(made)}  {before / 1048576:.1f} MB -> {after / 1048576:.1f} MB')
    for k, v in sorted(made.items(), key=lambda kv: kv[1][1] - kv[1][0])[:10]:
        print(f'  {v[0] // 1024:>6} KB -> {v[1] // 1024:>5} KB  ({v[2]}px)  {k}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

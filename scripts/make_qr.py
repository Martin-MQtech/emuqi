#!/usr/bin/env python3
"""emuqi 站内二维码自托管管线 (2026-11-29)

问题
----
文章页的微信分享二维码原先全部走 `api.qrserver.com`：
一次扫码 = 一次第三方请求（泄露访客 IP 与页面 URL），断网/被墙即空白，
而且线上 63 张本地 PNG 里已经有 1 张物理无法识别（扫码枪/相机都读不出来）。

做法
----
1. 文件名公式（与既有 63 张完全一致，**不要改**）：
       emuqi-com-<路径把 / 换成 -、去掉 .html 后缀>.png，整体截断到 74 字符
   例：https://www.emuqi.com/zh/blog/hydrogen-soap.html
       -> assets/images/qr/emuqi-com-zh-blog-hydrogen-soap.png
2. `--site`（默认）：扫描全部生产 HTML 的 `/assets/images/qr/*.png` 引用，
   按页面 canonical 反推应编码的 URL；文件缺失、或解码结果与 canonical 不符，
   一律重画。**用真实解码校验，而不是只看文件在不在。**
3. `--check`：只体检不改盘，有问题退出码 1（可挂进 CI / 部署前置检查）。

用法
----
    python3 scripts/make_qr.py --check
    python3 scripts/make_qr.py                # 补齐缺失 / 修复错码
    python3 scripts/make_qr.py --force        # 全部重画
    python3 scripts/make_qr.py --url https://www.emuqi.com/blog/hydrogen-soap.html
"""
from __future__ import annotations

import argparse
import glob
import os
import re
import sys

QR_DIR = 'assets/images/qr'
PREFIX = 'emuqi-com-'
NAME_MAX = 74                  # 含 .png —— 与既有文件对齐
TARGET_PX = 420                # 目标边长（<img> 显示 180px，2x+ 足够锐利）
BORDER = 2
SKIP_DIRS = ('templates/', 'node_modules/', '.github/', 'scratch/', 'research/',
             'scripts/', 'distribution_packages/', 'emuqi/', '.git/')

CANON_RES = (
    re.compile(r'<link[^>]+rel=["\']canonical["\'][^>]+href=["\']([^"\']+)', re.I),
    re.compile(r'<link[^>]+href=["\']([^"\']+)["\'][^>]+rel=["\']canonical["\']', re.I),
)
QR_REF_RE = re.compile(r'/assets/images/qr/([^"\')\s]+\.png)')


def url_to_name(url: str) -> str:
    """canonical URL -> assets/images/qr/ 下的文件名。"""
    path = re.sub(r'^[a-z]+://[^/]+', '', url.strip())
    path = path.split('?')[0].split('#')[0]
    path = re.sub(r'\.html?$', '', path, flags=re.I)
    slug = path.strip('/').replace('/', '-')
    name = PREFIX + slug
    return name[:NAME_MAX - len('.png')] + '.png'


def page_url(page: str) -> str:
    """页面自身 canonical；缺失时按仓库路径反推。"""
    text = open(page, encoding='utf-8', errors='ignore').read()
    for rx in CANON_RES:
        m = rx.search(text)
        if m:
            return m.group(1)
    return 'https://www.emuqi.com/' + page


def make_png(url: str, dst: str) -> tuple[int, int]:
    # 延迟导入：本模块被注入脚本 import 时只需 url_to_name，不该拉第三方依赖
    import qrcode

    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, border=BORDER)
    qr.add_data(url)
    qr.make(fit=True)
    modules = qr.modules_count + 2 * BORDER
    box = max(2, round(TARGET_PX / modules))
    qr.box_size = box
    img = qr.make_image(fill_color='black', back_color='white').convert('P')
    os.makedirs(os.path.dirname(dst) or '.', exist_ok=True)
    img.save(dst, 'PNG', optimize=True)
    return img.size[0], os.path.getsize(dst)


def has_decoder() -> bool:
    """cv2 是否可用。CI 里通常装不上 opencv，此时降级为“只校验存在性”。"""
    try:
        import cv2  # noqa: F401
    except Exception:  # noqa: BLE001
        return False
    return True


def decode(path: str) -> str:
    """真实解码校验；cv2 缺失时返回空串表示“无法校验”。"""
    try:
        import cv2
    except Exception:  # noqa: BLE001
        return ''
    try:
        data, _, _ = cv2.QRCodeDetector().detectAndDecode(cv2.imread(path))
        return data or ''
    except Exception:  # noqa: BLE001
        return ''


def collect() -> list[tuple[str, str, str]]:
    """-> [(page, qr_name, expected_url)]"""
    rows, seen = [], set()
    for page in sorted(glob.glob('**/*.html', recursive=True)):
        if any(s in page for s in SKIP_DIRS):
            continue
        text = open(page, encoding='utf-8', errors='ignore').read()
        refs = set(QR_REF_RE.findall(text))
        if not refs:
            continue
        url = page_url(page)
        for name in sorted(refs):
            rows.append((page, name, url))
            seen.add(name)
    return rows


TPL_LEAK_RE = re.compile(r'\{QR_IMAGE\}|\{PAGE_URL\}|\{PAGE_TITLE\}|\{EN_URL\}|\{ZH_URL\}')


def unresolved_placeholders() -> list[tuple[str, str]]:
    """模板占位符漏进生产页 = 页面上直接显示 `{QR_IMAGE}` 这种字面量。"""
    hits = []
    for page in sorted(glob.glob('**/*.html', recursive=True)):
        if any(s in page for s in SKIP_DIRS):
            continue
        text = open(page, encoding='utf-8', errors='ignore').read()
        m = TPL_LEAK_RE.search(text)
        if m:
            hits.append((page, m.group(0)))
    return hits


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true', help='只体检，不改盘')
    ap.add_argument('--force', action='store_true', help='全部重画')
    ap.add_argument('--url', help='单张生成：给定页面 URL')
    args = ap.parse_args()

    if args.url:
        name = url_to_name(args.url)
        dst = os.path.join(QR_DIR, name)
        if args.check:
            exists = os.path.exists(dst)
            if exists and not has_decoder():
                print(f'OK  {name}  （未装 opencv，仅验存在性）')
                return 0
            cur = decode(dst) if exists else ''
            ok = cur == args.url
            print(f'{"OK " if ok else "BAD"} {name}  解码={cur or "(无法解码/不存在)"}')
            return 0 if ok else 1
        w, sz = make_png(args.url, dst)
        print(f'{dst}  {w}px  {sz / 1024:.1f} KB  <- {args.url}')
        return 0

    rows = collect()
    leaks = unresolved_placeholders()
    # 一处引用多页（理论上不该有）只处理一次
    uniq: dict[str, str] = {}
    for page, name, url in rows:
        uniq.setdefault(name, url)

    missing, mismatched, fixed = [], [], []
    can_decode = has_decoder()
    for name, url in sorted(uniq.items()):
        dst = os.path.join(QR_DIR, name)
        exists = os.path.exists(dst)
        need_fix = False
        if not exists:
            missing.append(name)
            need_fix = True
        elif args.force:
            need_fix = True
        elif can_decode:
            cur = decode(dst)
            if cur != url:
                mismatched.append((name, cur))
                need_fix = True
        # 无解码器（CI 常见）且文件存在 -> 存在性即唯一可校验项，不算错
        if not need_fix or args.check:
            continue
        w, sz = make_png(url, dst)
        fixed.append((name, w, sz))

    orphan = sorted(set(os.path.basename(p) for p in glob.glob(f'{QR_DIR}/*.png')) - set(uniq))

    print(f'生产页引用二维码: {len(rows)} 页 / {len(uniq)} 张')
    if not can_decode:
        print('解码校验: 跳过（未安装 opencv，仅按存在性把关）')
    if leaks:
        print(f'模板占位符残留: {len(leaks)} 页（页面上会显示字面量）')
        for page, tok in leaks[:10]:
            print(f'  {tok}  {page}')
    else:
        print('模板占位符残留: 0')
    if args.check:
        print(f'缺失: {len(missing)}  内容不符: {len(mismatched)}  孤儿文件: {len(orphan)}')
        for n in missing[:10]:
            print(f'  缺  {n}')
        for n, cur in mismatched[:10]:
            print(f'  错  {n}  实际编码={(cur or "(无法解码)")[:70]}')
        if orphan:
            print(f'  孤儿（无页面引用，未删除）: {orphan[:6]}')
        return 1 if (missing or mismatched or leaks) else 0

    for name, w, sz in fixed:
        print(f'  重画 {name}  {w}px  {sz / 1024:.1f} KB')
    print(f'补齐/修复: {len(fixed)}  缺失 {len(missing)}  内容不符 {len(mismatched)}  孤儿 {len(orphan)}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

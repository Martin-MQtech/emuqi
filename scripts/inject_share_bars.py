#!/usr/bin/env python3
"""zh/blog/ 目录分享条注入：整段对齐 templates/canonical_social_share_zh.html。

用法
----
    python3 scripts/inject_share_bars.py           # 把每页分享组件整段换成当前模板
    python3 scripts/inject_share_bars.py --check   # 干跑：有任何页会被改写则退出码 1（CI 门禁）

页面已有可识别的分享组件（各代遗留版本皆可，包括早年误装的英文组件）时走
share_region.refresh_page 整段替换；没有时才按历史版式插入。
"""
import argparse
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from share_region import (  # noqa: E402
    refresh_page, render_share_block, strip_stray_share_css)

BASE_URL = 'https://www.emuqi.com/zh/blog/'


def insert_legacy(fname, c, share_block):
    """页面完全没有分享组件时的历史插入逻辑（保持原有行为）。"""
    slug = fname[:-5]

    old_share_regex = re.compile(r'(?:<!--.*?-->\s*)?<div[^>]*class=[\"\'][^\"\']*social-share[^\"\']*[\"\'].*?</div>(?:\s*</div>)?', re.DOTALL)
    if old_share_regex.search(c):
        return old_share_regex.sub(share_block, c, count=1), 'replaced old share bar'

    m_old_generic = re.search(r'(<!--\s*分享到社交媒体\s*-->.*?</div>\s*</div>)', c, re.DOTALL)
    if m_old_generic:
        return c.replace(m_old_generic.group(1), share_block), 'replaced generic share block'

    m_tags = re.search(r'(<div[^>]*class=[\"\'][^\"\']*tag[^\"\']*[\"\'])', c, re.IGNORECASE)
    if m_tags:
        pos = m_tags.start()
        return c[:pos] + share_block + '\n\n    ' + c[pos:], 'inserted before tags'

    m_main = re.search(r'(</main>)', c, re.IGNORECASE)
    if m_main:
        pos = m_main.start()
        return c[:pos] + share_block + '\n\n  ' + c[pos:], 'inserted before </main>'

    m_foot = re.search(r'(<footer)', c, re.IGNORECASE)
    pos = m_foot.start()
    return c[:pos] + share_block + '\n\n' + c[pos:], 'inserted before <footer>'


def run(check=False):
    base_dir = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    zh_dir = os.path.join(base_dir, 'zh', 'blog')

    stale = []
    for f in sorted(glob.glob(os.path.join(zh_dir, '*.html'))):
        if f.endswith('index.html'):
            continue
        fname = os.path.basename(f)
        with open(f, 'r', encoding='utf-8') as fp:
            c = fp.read()

        share_block = render_share_block(fname, c, 'zh', BASE_URL)
        hit = refresh_page(c, share_block)
        if hit is not None:
            new_c, action = hit
        else:
            new_c, action = insert_legacy(fname, c, share_block)
            new_c = strip_stray_share_css(new_c)
            if new_c == c:
                action = 'no change'

        if new_c != c:
            stale.append((fname, action))
            if not check:
                with open(f, 'w', encoding='utf-8') as fp:
                    fp.write(new_c)

    for fname, action in stale:
        print(f'{"STALE " if check else ""}{fname}: {action}')

    if check:
        print(f'\nCheck mode: {len(stale)} page(s) would change.')
        return 1 if stale else 0

    print('\nAll Chinese blog articles now equipped with WeChat, Xiaohongshu, Bilibili, Weibo, Copy Link & Global channels!')
    return 0


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--check', action='store_true', help='只体检不改盘，有任何页会被改写则退出码 1')
    args = ap.parse_args()
    raise SystemExit(run(check=args.check))

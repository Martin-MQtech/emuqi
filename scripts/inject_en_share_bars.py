#!/usr/bin/env python3
"""blog/ 目录分享条注入：整段对齐 templates/canonical_social_share_{en,zh}.html。

用法
----
    python3 scripts/inject_en_share_bars.py           # 把每页分享组件整段换成当前模板
    python3 scripts/inject_en_share_bars.py --check   # 干跑：有任何页会被改写则退出码 1（CI 门禁）

页面已有可识别的分享组件（各代遗留版本皆可）时走 share_region.refresh_page 整段替换；
没有时才落到 replace_or_insert_en 的历史版式分支插入。
"""
import argparse
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from share_region import (  # noqa: E402
    page_lang, refresh_page, render_share_block, strip_stray_share_css)

BASE_URL = 'https://www.emuqi.com/blog/'


def replace_or_insert_en(content, share_block):
    """页面没有可识别的分享组件时的历史版式处理（保持原有行为）。"""
    # Case 0: canonical 块但排布特殊（refresh_page 识别不了）——只认带注释标记的完整块
    if 'mqOpenEnWechatModal' in content:
        m = re.search(r'<!-- Canonical English Social Share Bar -->.*?<!-- English Toast -->\s*<div id="mq-en-share-toast".*?</script>', content, re.DOTALL)
        if m:
            return content[:m.start()] + share_block + content[m.end():], 'replaced canonical English share bar'

    # Case 1: <!-- Social Share Bar --> ... social-share-wrap
    if 'class="social-share-wrap"' in content:
        m = re.search(r'(?:<!--\s*Social Share Bar\s*-->\s*)?<div class="social-share-wrap">.*?</div>', content, re.DOTALL)
        if m:
            return content[:m.start()] + share_block + content[m.end():], 'replaced social-share-wrap'

    # Case 2: <!-- 10-Channel Social Share Bar --> or class="social-share"
    if '<!-- 10-Channel Social Share Bar -->' in content:
        m = re.search(r'<!-- 10-Channel Social Share Bar -->\s*<div class="social-share">.*?</div>', content, re.DOTALL)
        if m:
            return content[:m.start()] + share_block + content[m.end():], 'replaced 10-Channel share bar'

    # Case 3: class="share-bar" (e.g. gary-brecka)
    if 'class="share-bar"' in content:
        m = re.search(r'(?:<!--\s*Social Share Bar\s*-->\s*)?<div class="share-bar">.*?</div>\s*</div>', content, re.DOTALL)
        if m:
            return content[:m.start()] + share_block + content[m.end():], 'replaced share-bar'

    # Case 4: <!-- SHARE --> (18 legacy files)
    if '<!-- SHARE -->' in content:
        pos_start = content.find('<!-- SHARE -->')
        # find end of container: it ends right before <!-- GOOGLE ADS or similar
        pos_ads = content.find('<!-- GOOGLE ADS PLACEHOLDER -->', pos_start)
        if pos_ads != -1:
            return content[:pos_start] + share_block + '\n\n    ' + content[pos_ads:], 'replaced legacy <!-- SHARE --> container'
        else:
            # alternative: find </div>\s*</div>
            m = re.search(r'<!-- SHARE -->\s*<div style="[^"]*margin-top:40px[^"]*">.*?</div>\s*</div>', content, re.DOTALL)
            if m:
                return content[:m.start()] + share_block + content[m.end():], 'replaced legacy <!-- SHARE --> via regex'

    # Case 5: solid-hydrogen-procurement-decision-tree-en.html (custom share container)
    pos_tree = content.find('Share this article')
    if pos_tree != -1:
        start_div = content.rfind('<div', 0, pos_tree)
        # count div nesting to find end of this container
        cur = start_div
        depth = 0
        end_pos = -1
        while cur < len(content):
            if content[cur:cur+4] == '<div':
                depth += 1
                cur += 4
            elif content[cur:cur+6] == '</div>':
                depth -= 1
                cur += 6
                if depth == 0:
                    end_pos = cur
                    break
            else:
                cur += 1
        if end_pos != -1:
            return content[:start_div] + share_block + content[end_pos:], 'replaced tree share container'

    # Case 6: No existing share block -> insert before tags or article end or main end
    # Check tags
    m_tags = re.search(r'(<div[^>]*class=[\"\'][^\"\']*tag[^\"\']*[\"\'])', content, re.IGNORECASE)
    if m_tags:
        pos = m_tags.start()
        return content[:pos] + share_block + '\n\n    ' + content[pos:], 'inserted before tags'

    m_back = re.search(r'(<div style="margin-top:28px;text-align:center">\s*<p><a href="index\.html")', content)
    if m_back:
        pos = m_back.start()
        return content[:pos] + share_block + '\n\n    ' + content[pos:], 'inserted before Back to Blog'

    m_main = re.search(r'(</main>)', content, re.IGNORECASE)
    if m_main:
        pos = m_main.start()
        return content[:pos] + share_block + '\n\n  ' + content[pos:], 'inserted before </main>'

    m_art = re.search(r'(</article>)', content, re.IGNORECASE)
    if m_art:
        pos = m_art.start()
        return content[:pos] + share_block + '\n\n  ' + content[pos:], 'inserted before </article>'

    m_foot = re.search(r'(<footer)', content, re.IGNORECASE)
    if m_foot:
        pos = m_foot.start()
        return content[:pos] + share_block + '\n\n' + content[pos:], 'inserted before <footer'

    return content, 'no change'


def run(check=False):
    base_dir = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    blog_dir = os.path.join(base_dir, 'blog')

    files = glob.glob(os.path.join(blog_dir, '*.html'))
    counts = {'EN': 0, 'ZH': 0}
    stale = []

    for f in sorted(files):
        if f.endswith('index.html'):
            continue
        fname = os.path.basename(f)
        with open(f, 'r', encoding='utf-8') as fp:
            c = fp.read()

        if 'http-equiv="refresh"' in c or 'window.location.replace' in c:
            continue

        lang = page_lang(fname, c)
        share_block = render_share_block(fname, c, lang, BASE_URL)
        hit = refresh_page(c, share_block)
        if hit is not None:
            new_c, action = hit
        elif lang == 'zh':
            # Chinese article in blog/：没有可识别组件，只剩历史 <!-- SHARE --> 容器这一种版式
            new_c, action = c, 'no change'
            pos_share = c.find('<!-- SHARE -->')
            if pos_share != -1:
                pos_ads = c.find('<!-- GOOGLE ADS PLACEHOLDER -->', pos_share)
                if pos_ads != -1:
                    new_c, action = c[:pos_share] + share_block + '\n\n    ' + c[pos_ads:], 'replaced legacy <!-- SHARE --> container'
                    new_c = strip_stray_share_css(new_c)
                    action = action if new_c != c else 'no change'
        else:
            new_c, action = replace_or_insert_en(c, share_block)
            new_c = strip_stray_share_css(new_c)

        if new_c != c:
            counts['ZH' if lang == 'zh' else 'EN'] += 1
            stale.append((fname, action))
            if not check:
                with open(f, 'w', encoding='utf-8') as fp:
                    fp.write(new_c)

    for fname, action in stale:
        print(f'{"STALE " if check else ""}{fname}: {action}')

    if check:
        print(f'\nCheck mode: {len(stale)} page(s) would change.')
        return 1 if stale else 0

    print(f'\nDone! Updated {counts["EN"]} English blog articles and {counts["ZH"]} Chinese blog articles.')
    return 0


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--check', action='store_true', help='只体检不改盘，有任何页会被改写则退出码 1')
    args = ap.parse_args()
    raise SystemExit(run(check=args.check))

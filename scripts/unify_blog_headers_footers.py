#!/usr/bin/env python3
"""
MUQI Tech (emuqi.com) Blog Header & Footer Unification Script
Ensures all Chinese (zh/blog/*.html) and English (blog/*-en.html) blog posts
strictly conform to the canonical silver metallic gradient Header and 5-column navy Footer.

Usage
-----
    python3 scripts/unify_blog_headers_footers.py           # 把每页 header/footer 换成当前模板
    python3 scripts/unify_blog_headers_footers.py --check   # 干跑：有任何页会被改写则退出码 1（CI 门禁）
"""

import argparse
import os
import glob
import re

def _alternate_href(content, lang):
    """Return the href of a rel=alternate hreflang=<lang> link, or None.

    The language switcher must mirror the page's own hreflang declaration so the
    visible link and the machine-readable alternate never disagree (the site
    audit flags both sides when they diverge)."""
    for tag in re.findall(r'<link\b[^>]*>', content, re.I):
        if not re.search(r'rel=["\']alternate["\']', tag, re.I):
            continue
        m = re.search(r'hreflang=["\']' + re.escape(lang) + r'["\']', tag, re.I)
        if not m:
            continue
        h = re.search(r'href=["\']([^"\']+)["\']', tag, re.I)
        if h:
            return h.group(1)
    return None


def _is_real_page(path):
    """True only for a genuine article page (not a meta-refresh redirect stub)."""
    if not os.path.exists(path):
        return False
    with open(path, 'r', encoding='utf-8', errors='ignore') as f:
        head = f.read(4000)
    return 'http-equiv="refresh"' not in head and "http-equiv='refresh'" not in head


def _ensure_chrome(content, header_html, footer_html):
    """历史残页补齐：缺 <header> 时在 skip-link 之后插入 canonical 版，顺带清掉 <body> 顶部游离的语言胶囊
    （canonical header 自带语言切换，游离的那颗会与之重复）；缺 <footer> 时补在 </body> 前。"""
    if not re.search(r'<header.*?</header>', content, re.DOTALL):
        m = re.search(r'(<body[^>]*>)\s*(?:<a[^>]*class="lang-pill-opt"[^>]*>.*?</a>\s*)?(<a[^>]*class="skip-link"[^>]*>.*?</a>)?\s*', content, re.S | re.I)
        if m:
            before_body = content[:m.start()]
            content = before_body + m.group(1) + '\n' + (m.group(2) or '') + '\n\n' + header_html + '\n' + content[m.end():]
            if not content.startswith(before_body):  # <body> 之前的整个 <head> 一个字都不能少
                raise SystemExit(f'<head> would be truncated while inserting header; aborted')
    if not re.search(r'<footer.*?</footer>', content, re.DOTALL):
        m = re.search(r'</body>', content, re.I)
        if m:
            content = content[:m.start()] + '\n' + footer_html + '\n' + content[m.start():]
    return content


def _sync_footer(content, canonical_footer, redacted_footer):
    """Preserve either canonical footer or privacy-redacted canonical footer without re-injecting phone numbers."""
    m = re.search(r'<footer.*?</footer>', content, flags=re.DOTALL)
    if not m:
        return content
    if m.group(0) in (canonical_footer, redacted_footer):
        return content
    return content[:m.start()] + redacted_footer + content[m.end():]


def unify_blogs(check=False):
    script_dir = os.path.dirname(os.path.abspath(__file__))
    base_dir = os.path.abspath(os.path.join(script_dir, '..'))
    zh_blog_dir = os.path.join(base_dir, 'zh', 'blog')
    en_blog_dir = os.path.join(base_dir, 'blog')

    with open(os.path.join(base_dir, 'templates', 'canonical_header_zh.html'), 'r', encoding='utf-8') as f:
        tpl_header_zh = f.read()

    with open(os.path.join(base_dir, 'templates', 'canonical_footer_zh.html'), 'r', encoding='utf-8') as f:
        tpl_footer_zh = f.read()

    with open(os.path.join(base_dir, 'templates', 'canonical_header_en.html'), 'r', encoding='utf-8') as f:
        tpl_header_en = f.read()

    with open(os.path.join(base_dir, 'templates', 'canonical_footer_en.html'), 'r', encoding='utf-8') as f:
        tpl_footer_en = f.read()

    # 模板文件以换行结尾，而正则只吞到 </header>/</footer>：不 rstrip 的话每跑一次都会多出一个空行，
    # 脚本永远不幂等，--check 门禁也就永远红。
    tpl_header_zh = tpl_header_zh.rstrip('\n')
    tpl_footer_zh = tpl_footer_zh.rstrip('\n')
    tpl_header_en = tpl_header_en.rstrip('\n')
    tpl_footer_en = tpl_footer_en.rstrip('\n')
    tpl_footer_zh_redacted = tpl_footer_zh.replace('      <p style="font-size:14px;color:#94a3b8;margin-bottom:6px">https://wa.me/8613964416725</p>\n', '')
    tpl_footer_en_redacted = tpl_footer_en.replace('      <p style="font-size:14px;color:#94a3b8;margin-bottom:6px">https://wa.me/8613964416725</p>\n', '')

    stale = []

    def save(filepath, original, content):
        if content != original:
            stale.append(os.path.basename(filepath))
            if not check:
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(content)

    # 1. Process Chinese Blog Articles
    zh_files = glob.glob(os.path.join(zh_blog_dir, '*.html'))
    for filepath in zh_files:
        fname = os.path.basename(filepath)
        if fname == 'index.html':
            continue
        slug = fname[:-5]
        with open(filepath, 'r', encoding='utf-8') as f:
            original = f.read()
        content = original

        # Fix legacy path deviations (idempotent: skip links that already carry the /zh/blog/ prefix)
        content = re.sub(r'(?<!/zh/blog)/hydrogen-infused-membrane-dressings-womens-health\.html', '/zh/blog/hydrogen-infused-membrane-dressings-womens-health.html', content)
        content = re.sub(r'(?<!/zh/blog)/hydrogen-water-technology-comparison\.html', '/zh/blog/hydrogen-water-technology-comparison.html', content)
        content = re.sub(r'href=[\"\']\./?[\"\']', 'href=\"/zh/\"', content)
        content = re.sub(r'href=(["\'])https://www\.instagram\.com/\1', r'href=\1https://www.linkedin.com/company/72043164\1', content)

        # Matching English URL: trust the page's own hreflang alternate first,
        # then fall back to legacy slug conventions (blog/<slug>.html for the
        # pre-2025 EN articles, blog/<slug>-en.html for the newer ones).
        en_target = _alternate_href(content, 'en')
        if not en_target:
            if _is_real_page(os.path.join(en_blog_dir, f'{slug}-en.html')):
                en_target = f'/blog/{slug}-en.html'
            elif _is_real_page(os.path.join(en_blog_dir, f'{slug}.html')):
                en_target = f'/blog/{slug}.html'
            else:
                en_target = '/blog/index.html'

        curr_header = tpl_header_zh.replace('{EN_URL}', en_target)

        # Surgical Header & Footer Replacement
        content = _ensure_chrome(content, curr_header, tpl_footer_zh_redacted)
        content = re.sub(r'<header.*?</header>', curr_header, content, flags=re.DOTALL)
        content = _sync_footer(content, tpl_footer_zh, tpl_footer_zh_redacted)

        save(filepath, original, content)

    # 2. Process English Blog Articles
    en_files = glob.glob(os.path.join(en_blog_dir, '*-en.html'))
    for filepath in en_files:
        fname = os.path.basename(filepath)
        slug = fname[:-8]
        with open(filepath, 'r', encoding='utf-8') as f:
            original = f.read()
        content = original

        zh_target = _alternate_href(content, 'zh-cn') or _alternate_href(content, 'zh')
        if not zh_target:
            if _is_real_page(os.path.join(zh_blog_dir, f'{slug}.html')):
                zh_target = f'/zh/blog/{slug}.html'
            else:
                zh_target = '/zh/blog/index.html'

        content = re.sub(r'href=[\"\']\./?[\"\']', 'href=\"/\"', content)
        content = re.sub(r'href=(["\'])https://www\.instagram\.com/\1', r'href=\1https://www.linkedin.com/company/72043164\1', content)

        curr_header = tpl_header_en.replace('{ZH_URL}', zh_target)

        content = _ensure_chrome(content, curr_header, tpl_footer_en_redacted)
        content = re.sub(r'<header.*?</header>', curr_header, content, flags=re.DOTALL)
        content = _sync_footer(content, tpl_footer_en, tpl_footer_en_redacted)

        save(filepath, original, content)

    if check:
        for name in stale:
            print(f'STALE {name}')
        print(f'\nCheck mode: {len(stale)} page(s) would change.')
        return 1 if stale else 0

    print("✅ All blog headers and footers synchronized with canonical templates.")
    return 0

if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--check', action='store_true', help='只体检不改盘，有任何页会被改写则退出码 1')
    args = ap.parse_args()
    raise SystemExit(unify_blogs(check=args.check))

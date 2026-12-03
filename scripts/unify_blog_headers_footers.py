#!/usr/bin/env python3
"""
MUQI Tech (emuqi.com) Blog Header & Footer Unification Script
Ensures all Chinese (zh/blog/*.html) and English (blog/*-en.html) blog posts
strictly conform to the canonical silver metallic gradient Header and 5-column navy Footer.
"""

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


def unify_blogs():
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

    # 1. Process Chinese Blog Articles
    zh_files = glob.glob(os.path.join(zh_blog_dir, '*.html'))
    for filepath in zh_files:
        fname = os.path.basename(filepath)
        if fname == 'index.html':
            continue
        slug = fname[:-5]
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()

        # Fix legacy path deviations (idempotent: skip links that already carry the /zh/blog/ prefix)
        content = re.sub(r'(?<!/zh/blog)/hydrogen-infused-membrane-dressings-womens-health\.html', '/zh/blog/hydrogen-infused-membrane-dressings-womens-health.html', content)
        content = re.sub(r'(?<!/zh/blog)/hydrogen-water-technology-comparison\.html', '/zh/blog/hydrogen-water-technology-comparison.html', content)
        content = re.sub(r'href=[\"\']\./?[\"\']', 'href=\"/zh/\"', content)
        content = content.replace('https://www.instagram.com/', 'https://www.linkedin.com/company/72043164')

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
        content = re.sub(r'<header.*?</header>', curr_header, content, flags=re.DOTALL)
        content = re.sub(r'<footer.*?</footer>', tpl_footer_zh, content, flags=re.DOTALL)

        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)

    # 2. Process English Blog Articles
    en_files = glob.glob(os.path.join(en_blog_dir, '*-en.html'))
    for filepath in en_files:
        fname = os.path.basename(filepath)
        slug = fname[:-8]
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()

        zh_target = _alternate_href(content, 'zh-cn') or _alternate_href(content, 'zh')
        if not zh_target:
            if _is_real_page(os.path.join(zh_blog_dir, f'{slug}.html')):
                zh_target = f'/zh/blog/{slug}.html'
            else:
                zh_target = '/zh/blog/index.html'

        content = re.sub(r'href=[\"\']\./?[\"\']', 'href=\"/\"', content)
        content = content.replace('https://www.instagram.com/', 'https://www.linkedin.com/company/72043164')

        curr_header = tpl_header_en.replace('{ZH_URL}', zh_target)

        content = re.sub(r'<header.*?</header>', curr_header, content, flags=re.DOTALL)
        content = re.sub(r'<footer.*?</footer>', tpl_footer_en, content, flags=re.DOTALL)

        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)

    print("✅ All blog headers and footers synchronized with canonical templates.")

if __name__ == '__main__':
    unify_blogs()

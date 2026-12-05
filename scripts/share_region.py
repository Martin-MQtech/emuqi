#!/usr/bin/env python3
"""博客页社交分享组件「定位 / 渲染 / 清理」的唯一出处 (2026-12-05)

约定（跨 Agent SSOT）
--------------------
每篇文章页的分享组件必须与 templates/canonical_social_share_{en,zh}.html **逐字一致**，
只允许替换三个占位符：{PAGE_URL} / {PAGE_TITLE} / {QR_IMAGE}。
组件全部内联样式，页面级 <style> 不得再改写它的类名。

本模块存在的原因
----------------
全站 54 个博客页曾混着三代分享组件：旧 JS（缺 mqExecCopy）、英文组件装在中文页、
插入时没带注释标记导致旧脚本报 no change —— 而 CI 没有门禁，漂移不会被发现。
修法 = 整段替换成当前模板，并由注入脚本的 --check 干跑当硬门禁。

注入脚本：inject_en_share_bars.py（blog/）· inject_share_bars.py（zh/blog/）
"""
from __future__ import annotations

import os
import re
import sys
from html.parser import HTMLParser

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_qr import url_to_name  # noqa: E402  二维码文件名公式的唯一出处

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
TEMPLATES = {
    'en': os.path.join(BASE_DIR, 'templates', 'canonical_social_share_en.html'),
    'zh': os.path.join(BASE_DIR, 'templates', 'canonical_social_share_zh.html'),
}
WRAP_CLASS = 'social-share-wrap'
MODAL_ID = re.compile(r'^mq-(en-)?wechat-modal$')
TOAST_ID = re.compile(r'^mq-(en-)?share-toast$')
# 分享区里不该出现这些块级标签；出现说明定位越界，宁可放弃也不误删正文
FORBIDDEN_IN_REGION = re.compile(r'<(?:footer|article|main|h1|h2|section)\b', re.I)
# 页面级 CSS 里一旦出现这些片段，就是在改写分享组件
SHARE_CSS = re.compile(r'social-share|share-pill|mq-en-share|mq-share')


def template(lang: str) -> str:
    with open(TEMPLATES[lang], encoding='utf-8') as f:
        return f.read()


def qr_src(url):
    """页面 URL -> 站内自托管二维码路径（不再走 api.qrserver.com）。"""
    return '/assets/images/qr/' + url_to_name(url)


def fill_share(tpl_share, url, title):
    return (tpl_share.replace('{PAGE_URL}', url)
                     .replace('{PAGE_TITLE}', title)
                     .replace('{QR_IMAGE}', qr_src(url)))


def clean_title(title):
    t = re.sub(r'<[^>]+>', '', title).strip()
    t = t.split('|')[0].split('·')[0].split(' - ')[0].strip()
    return t.replace('"', '&quot;').replace("'", "\\'")


def page_lang(fname, content):
    """与注入脚本的既有判定保持一致：blog/ 里 <html lang="zh-CN"> 的那一篇按中文，其余按英文。"""
    m = re.search(r'<html[^>]*lang=["\']([^"\']+)["\']', content)
    lang = m.group(1) if m else 'en'
    if lang.startswith('zh') or fname == 'hydrogen-patch-opportunity.html':
        return 'zh'
    return 'en'


def render_share_block(fname, content, lang, base_url):
    """渲染该页应有的 canonical 分享块（既定约定）：URL = base_url + 文件名，标题取 <h1>。"""
    m_h1 = re.search(r'<h1[^>]*>(.*?)</h1>', content, re.DOTALL)
    m_t = re.search(r'<title>(.*?)</title>', content, re.S)
    if lang == 'en':
        title = clean_title(m_h1.group(1)) if m_h1 else (clean_title(m_t.group(1)) if m_t else fname[:-5])
    else:
        title = re.sub(r'<[^>]+>', '', m_h1.group(1)).strip() if m_h1 else (
            m_t.group(1).split('·')[0].split('|')[0].strip() if m_t else fname[:-5])
        title = title.replace('"', '&quot;').replace("'", "\\'")
    return fill_share(template(lang), base_url + fname, title)


class _Locator(HTMLParser):
    """只记录三件事的位置：分享条容器、微信弹窗、提示浮层，以及含 function mq 的内联 script。"""

    VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input',
            'link', 'meta', 'param', 'source', 'track', 'wbr'}

    def __init__(self, content):
        super().__init__(convert_charrefs=False)
        self.content = content
        self.line_starts = [0] + [m.end() for m in re.finditer(r'\n', content)]
        self.stack = []       # (标签, 起始偏移)
        self.marks = {}       # 起始偏移 -> [标签, 结束偏移, 属性]

    def _pos(self):
        line, col = self.getpos()
        return self.line_starts[line - 1] + col

    def handle_starttag(self, tag, attrs):
        if tag in self.VOID:
            return
        start = self._pos()
        self.stack.append((tag, start))
        self.marks[start] = [tag, None, dict(attrs)]

    def handle_startendtag(self, tag, attrs):
        pass  # 自闭合标签不占栈

    def handle_endtag(self, tag):
        end = self.content.find('>', self._pos()) + 1
        while self.stack:
            open_tag, start = self.stack.pop()
            self.marks[start][1] = end
            if open_tag == tag:
                break

    def parts(self):
        wrap = modal = toast = None
        for start, (tag, end, attrs) in self.marks.items():
            if end is None or tag != 'div':
                continue
            if WRAP_CLASS in (attrs.get('class') or '').split() and wrap is None:
                wrap = (start, end)
            elif MODAL_ID.match(attrs.get('id') or '') and modal is None:
                modal = (start, end)
            elif TOAST_ID.match(attrs.get('id') or '') and toast is None:
                toast = (start, end)
        scripts = [(s, e[1]) for s, e in self.marks.items()
                   if e[0] == 'script' and e[1] is not None and 'function mq' in self.content[s:e[1]]]
        return wrap, modal, toast, scripts


def _comment_line_above(content, wrap_start):
    """分享条正上方那行若是说明注释（提到 share/分享/social），连同它一起替换，避免留旧标记。"""
    head = content[max(0, wrap_start - 1500):wrap_start]
    m = re.search(r'(?:^|\n)([ \t]*<!--(?:(?!-->)[\s\S])*?-->[ \t]*\n[ \t]*)$', head)
    if not m or not re.search(r'share|分享|social|社交', m.group(1), re.I):
        return wrap_start
    base = wrap_start - len(head)
    return base + m.start() + (1 if m.group(0).startswith('\n') else 0)


def find_share_region(content):
    """定位页面上已有的整段分享组件 -> (start, end)；布局对不上返回 None，交回注入脚本的旧正则分支。

    各代遗留版本的排布相同：分享条容器 → 微信弹窗 → 提示浮层 → 内联 script，四者之间只允许
    空白和注释。任何一环不满足都算识别失败，绝不靠猜去截一段正文。
    """
    loc = _Locator(content)
    try:
        loc.feed(content)
        loc.close()
    except Exception:  # noqa: BLE001  解析失败按「识别不出」处理
        return None
    wrap, modal, toast, scripts = loc.parts()
    if not (wrap and modal and toast and len(scripts) == 1):
        return None
    (ws, we), (ms, me), (ts, te), (ss, se) = wrap, modal, toast, scripts[0]
    if not (ws < we <= ms < me <= ts < te <= ss < se):
        return None
    for gap in (content[we:ms], content[me:ts], content[te:ss]):
        if not re.fullmatch(r'(?:\s|<!--(?:(?!-->)[\s\S])*-->)*', gap):
            return None
    start = _comment_line_above(content, ws)
    # 起点一律落到行首：同一行上包装器前只可能是缩进，把它一起换掉才能与模板逐字一致
    while start > 0 and content[start - 1] in ' \t':
        start -= 1
    region = content[start:se]
    if len(region) > 60000 or FORBIDDEN_IN_REGION.search(region):
        return None
    return (start, se)


def replace_share_region(content, share_block):
    """把已有的分享组件整段换成 share_block；页面没有可识别的组件时返回 None。"""
    region = find_share_region(content)
    if region is None:
        return None
    start, end = region
    return content[:start] + share_block.rstrip('\n') + content[end:]


def refresh_page(content, share_block):
    """整段换成 canonical 分享块，并清掉页面级 <style> 对组件的改写。

    分享条被顶到 <main> 前面的历史残页（访客一打开先看到分享按钮）会被挪回文章末尾。
    返回 (新内容, 动作)；页面没有可识别的分享组件时返回 None。
    """
    region = find_share_region(content)
    if region is None:
        return None
    start, end = region
    original = content
    block = share_block.rstrip('\n')
    main_start = content.find('<main')
    # 只有分享条排在 <main> 之前（正文前面）才需要搬；在 <main> 里面的原位替换，不动它
    if 0 <= main_start and start < main_start:
        content = content[:start].rstrip('\n') + '\n\n' + content[end:].lstrip('\n')
        pos = content.rfind('</main>')
        pos = content.rfind('\n', 0, pos) + 1
        new = content[:pos] + block + '\n\n' + content[pos:]
        action = 'moved into <main> and refreshed to canonical share bar'
    else:
        new = content[:start] + block + content[end:]
        action = 'refreshed to canonical share bar'
    new = strip_stray_share_css(new)
    if new == original:
        action = 'already canonical'
    return new, action


def _is_share_selector(selector):
    parts = [p for p in selector.split(',') if p.strip()]
    return bool(parts) and all(SHARE_CSS.search(p) for p in parts)


def _drop_leading_comment(out):
    """被删规则上方紧邻的说明注释（如 /* Social Share */）一并删掉，避免留孤儿注释。"""
    while out and out[-1].isspace():
        out.pop()
    if out and re.fullmatch(r'/\*(?:(?!\*/)[\s\S])*\*/', out[-1]):
        out.pop()


def strip_share_css(css):
    """删掉 CSS 文本里所有「改写分享组件」的规则；@media 等嵌套块递归处理，空块整块删。"""
    out, i, n = [], 0, len(css)
    while i < n:
        if css.startswith('/*', i):
            j = css.find('*/', i + 2)
            j = n if j < 0 else j + 2
            out.append(css[i:j])
            i = j
            continue
        if css[i].isspace():
            out.append(css[i])
            i += 1
            continue
        j = i
        while j < n and css[j] not in '{;':
            j += 1
        if j >= n:
            out.append(css[i:])
            break
        if css[j] == ';':
            out.append(css[i:j + 1])
            i = j + 1
            continue
        selector = css[i:j]
        if selector.lstrip().startswith('@'):
            depth, k = 0, j
            while k < n:
                if css[k] == '{':
                    depth += 1
                elif css[k] == '}':
                    depth -= 1
                    if depth == 0:
                        break
                k += 1
            if k >= n:
                out.append(css[i:])
                break
            if re.match(r'\s*@(media|supports|document|layer)\b', selector):
                inner = strip_share_css(css[j + 1:k])
                if inner.strip():
                    out.append(css[i:j + 1] + inner + css[k])
            else:
                out.append(css[i:k + 1])
            i = k + 1
            continue
        k = css.find('}', j)
        if k < 0:
            out.append(css[i:])
            break
        if _is_share_selector(selector):
            _drop_leading_comment(out)
        else:
            out.append(css[i:k + 1])
        i = k + 1
    return ''.join(out)


def strip_stray_share_css(content):
    def fix(match):
        css = match.group(2)
        stripped = strip_share_css(css)
        return match.group(1) + stripped + match.group(3)

    return re.sub(r'(<style[^>]*>)(.*?)(</style>)', fix, content, flags=re.S | re.I)


def stray_share_selectors(content):
    """页面级 <style> 里改写分享组件的选择器（供门禁报告）。"""
    found = []
    for block in re.findall(r'<style[^>]*>(.*?)</style>', content, re.S | re.I):
        for sel in re.findall(r'(?:^|\})\s*([^{}@]+?)\s*\{', block):
            if _is_share_selector(sel):
                found.append(sel.strip())
    return found

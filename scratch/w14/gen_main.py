#!/usr/bin/env python3
"""W-14 main.html 生成器：core.html(手写正文) + meta.json(cta/topics) → main.html(含参数化尾部样板)。
用法: python3 -I scratch/w14/gen_main.py <en_slug> [<en_slug>...]
meta.json 需含: zh_slug, zh_title, zh_desc, zh_keywords,
可选: cta_h3, cta_p, cta_href(默认 ../../contact-mqtech-hydrogen-health.html),
      topics=[{"label":"...","href":"../../x.html"}, ...]
"""
import json, os, sys, urllib.parse

W14 = os.path.dirname(os.path.abspath(__file__))

TAIL = '''    <div class="cta">
      <h3>{cta_h3}</h3>
      <p>{cta_p}</p>
      <a href="{cta_href}">联系我们 →</a>
    </div>

    <div style="display:flex;justify-content:space-between;margin-top:32px;padding-top:24px;border-top:1px solid #f0f0f2">
      <a href="/zh/blog/" style="color:#1d4ed8;text-decoration:none;font-size:14px">← 返回博客列表</a>
      <div style="display:flex;gap:8px">
        <a href="https://twitter.com/intent/tweet?text={title_enc}%20%7C%20MUQI&url={url_enc}" target="_blank" rel="noopener noreferrer" style="color:#94a3b8;text-decoration:none;font-size:13px;padding:4px 12px;border:1px solid #e5e7eb;border-radius:6px">X</a>
        <a href="https://www.linkedin.com/sharing/share-offsite/?url={url_enc}" target="_blank" rel="noopener noreferrer" style="color:#94a3b8;text-decoration:none;font-size:13px;padding:4px 12px;border:1px solid #e5e7eb;border-radius:6px">LinkedIn</a>
      </div>
    </div>

      <!-- 文章社交分享栏 -->
<div class="social-share-wrap" style="display:flex; align-items:center; gap:10px; flex-wrap:wrap; margin:40px 0; padding:22px 0; border-top:1px solid #e2e8f0; border-bottom:1px solid #e2e8f0;">
  <span class="social-share-label" style="font-size:14px; font-weight:700; color:#0f172a; margin-right:4px;">分享本文：</span>

  <a href="https://www.linkedin.com/sharing/share-offsite/?url={zh_url}" target="_blank" rel="noopener noreferrer" class="share-pill" style="display:inline-flex; align-items:center; gap:6px; padding:7px 16px; border-radius:20px; background:#f8fafc; color:#334155; text-decoration:none; font-size:13px; font-weight:600; border:1px solid #e2e8f0; transition:all 0.2s;" onmouseover="this.style.background='#0f172a';this.style.color='#fff';this.style.borderColor='#0f172a'" onmouseout="this.style.background='#f8fafc';this.style.color='#334155';this.style.borderColor='#e2e8f0'">LinkedIn</a>

  <a href="https://twitter.com/intent/tweet?url={zh_url}&text={title_enc}" target="_blank" rel="noopener noreferrer" class="share-pill" style="display:inline-flex; align-items:center; gap:6px; padding:7px 16px; border-radius:20px; background:#f8fafc; color:#334155; text-decoration:none; font-size:13px; font-weight:600; border:1px solid #e2e8f0; transition:all 0.2s;" onmouseover="this.style.background='#0f172a';this.style.color='#fff';this.style.borderColor='#0f172a'" onmouseout="this.style.background='#f8fafc';this.style.color='#334155';this.style.borderColor='#e2e8f0'">𝕏 Twitter</a>

  <!-- 微信 -->
  <button type="button" onclick="mqOpenEnWechatModal()" class="share-pill" style="cursor:pointer; display:inline-flex; align-items:center; gap:6px; padding:7px 16px; border-radius:20px; background:#f8fafc; color:#334155; font-size:13px; font-weight:600; border:1px solid #e2e8f0; transition:all 0.2s;" onmouseover="this.style.background='#07c160';this.style.color='#fff';this.style.borderColor='#07c160'" onmouseout="this.style.background='#f8fafc';this.style.color='#334155';this.style.borderColor='#e2e8f0'">
    <svg width="15" height="15" viewBox="0 0 24 24" fill="currentColor"><path d="M8.5 3C4.36 3 1 5.91 1 9.5c0 2.05 1.1 3.88 2.81 5.09-.13.63-.48 2.29-.55 2.65-.09.43.16.42.33.31.25-.16 2.37-1.57 2.76-1.84.67.19 1.4.29 2.15.29.35 0 .69-.02 1.03-.07-.2-.61-.31-1.26-.31-1.93 0-3.87 3.8-7 8.5-7 .35 0 .69.02 1.03.07C18.06 6.06 13.68 3 8.5 3zm-2.25 4a1.25 1.25 0 1 1 0 2.5 1.25 1.25 0 0 1 0-2.5zm5 0a1.25 1.25 0 1 1 0 2.5 1.25 1.25 0 0 1 0-2.5zM16 11c-3.87 0-7 2.69-7 6 0 1.76.88 3.33 2.27 4.41-.1.49-.38 1.77-.44 2.05-.07.33.12.33.26.24.2-.13 1.86-1.22 2.17-1.43.52.15 1.09.23 1.74.23 3.87 0 7-2.69 7-6s-3.13-6-7-6zm-2 3.5a1 1 0 1 1 0 2 1 1 0 0 1 0-2zm4 0a1 1 0 1 1 0 2 1 1 0 0 1 0-2z"/></svg>
    微信
  </button>

  <!-- 小红书 -->
  <button type="button" onclick="mqShareToEnXhs('{title}', '{zh_url}')" class="share-pill" style="cursor:pointer; display:inline-flex; align-items:center; gap:6px; padding:7px 16px; border-radius:20px; background:#f8fafc; color:#334155; font-size:13px; font-weight:600; border:1px solid #e2e8f0; transition:all 0.2s;" onmouseover="this.style.background='#ff2442';this.style.color='#fff';this.style.borderColor='#ff2442';this.querySelector('.red-badge').style.background='rgba(255,255,255,0.25)';this.querySelector('.red-badge').style.color='#fff'" onmouseout="this.style.background='#f8fafc';this.style.color='#334155';this.style.borderColor='#e2e8f0';this.querySelector('.red-badge').style.background='rgba(255,36,66,0.1)';this.querySelector('.red-badge').style.color='#ff2442'">
    <span class="red-badge" style="font-weight:900; font-size:11px; color:#ff2442; background:rgba(255,36,66,0.1); padding:1px 4px; border-radius:4px; transition:all 0.2s;">RED</span>
    小红书
  </button>

  <a href="https://www.facebook.com/sharer/sharer.php?u={zh_url}" target="_blank" rel="noopener noreferrer" class="share-pill" style="display:inline-flex; align-items:center; gap:6px; padding:7px 16px; border-radius:20px; background:#f8fafc; color:#334155; text-decoration:none; font-size:13px; font-weight:600; border:1px solid #e2e8f0; transition:all 0.2s;" onmouseover="this.style.background='#0f172a';this.style.color='#fff';this.style.borderColor='#0f172a'" onmouseout="this.style.background='#f8fafc';this.style.color='#334155';this.style.borderColor='#e2e8f0'">Facebook</a>

  <a href="https://api.whatsapp.com/send?text={title_enc}%20{zh_url}" target="_blank" rel="noopener noreferrer" class="share-pill" style="display:inline-flex; align-items:center; gap:6px; padding:7px 16px; border-radius:20px; background:#f8fafc; color:#334155; text-decoration:none; font-size:13px; font-weight:600; border:1px solid #e2e8f0; transition:all 0.2s;" onmouseover="this.style.background='#0f172a';this.style.color='#fff';this.style.borderColor='#0f172a'" onmouseout="this.style.background='#f8fafc';this.style.color='#334155';this.style.borderColor='#e2e8f0'">WhatsApp</a>

  <a href="https://t.me/share/url?url={zh_url}&text={title_enc}" target="_blank" rel="noopener noreferrer" class="share-pill" style="display:inline-flex; align-items:center; gap:6px; padding:7px 16px; border-radius:20px; background:#f8fafc; color:#334155; text-decoration:none; font-size:13px; font-weight:600; border:1px solid #e2e8f0; transition:all 0.2s;" onmouseover="this.style.background='#0f172a';this.style.color='#fff';this.style.borderColor='#0f172a'" onmouseout="this.style.background='#f8fafc';this.style.color='#334155';this.style.borderColor='#e2e8f0'">Telegram</a>

  <a href="https://reddit.com/submit?url={zh_url}&title={title_enc}" target="_blank" rel="noopener noreferrer" class="share-pill" style="display:inline-flex; align-items:center; gap:6px; padding:7px 16px; border-radius:20px; background:#f8fafc; color:#334155; text-decoration:none; font-size:13px; font-weight:600; border:1px solid #e2e8f0; transition:all 0.2s;" onmouseover="this.style.background='#0f172a';this.style.color='#fff';this.style.borderColor='#0f172a'" onmouseout="this.style.background='#f8fafc';this.style.color='#334155';this.style.borderColor='#e2e8f0'">Reddit</a>

  <!-- 复制链接 -->
  <button type="button" onclick="mqCopyEnArticleLink('{zh_url}')" class="share-pill" style="cursor:pointer; display:inline-flex; align-items:center; gap:6px; padding:7px 16px; border-radius:20px; background:#f8fafc; color:#334155; font-size:13px; font-weight:600; border:1px solid #e2e8f0; transition:all 0.2s;" onmouseover="this.style.background='#0f172a';this.style.color='#fff';this.style.borderColor='#0f172a'" onmouseout="this.style.background='#f8fafc';this.style.color='#334155';this.style.borderColor='#e2e8f0'">
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"></path><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"></path></svg>
    复制链接
  </button>
</div>

<!-- 微信弹窗 -->
<div id="mq-en-wechat-modal" style="display:none; position:fixed; top:0; left:0; width:100%; height:100%; background:rgba(10,22,40,0.65); backdrop-filter:blur(6px); -webkit-backdrop-filter:blur(6px); z-index:99999; align-items:center; justify-content:center; padding:20px; box-sizing:border-box;" onclick="if(event.target===this) mqCloseEnWechatModal()">
  <div style="background:#ffffff; border-radius:16px; padding:32px 28px; max-width:360px; width:100%; text-align:center; box-shadow:0 25px 50px -12px rgba(0,0,0,0.25); position:relative;">
    <button type="button" onclick="mqCloseEnWechatModal()" style="position:absolute; top:14px; right:14px; width:30px; height:30px; border-radius:50%; background:#f1f5f9; border:none; cursor:pointer; font-size:18px; line-height:30px; color:#64748b; transition:all 0.2s;" onmouseover="this.style.background='#e2e8f0';this.style.color='#0f172a'" onmouseout="this.style.background='#f1f5f9';this.style.color='#64748b'">✕</button>
    <div style="display:inline-flex; align-items:center; justify-content:center; width:48px; height:48px; border-radius:50%; background:rgba(7,193,96,0.12); color:#07c160; margin-bottom:12px;">
      <svg width="28" height="28" viewBox="0 0 24 24" fill="currentColor"><path d="M8.5 3C4.36 3 1 5.91 1 9.5c0 2.05 1.1 3.88 2.81 5.09-.13.63-.48 2.29-.55 2.65-.09.43.16.42.33.31.25-.16 2.37-1.57 2.76-1.84.67.19 1.4.29 2.15.29.35 0 .69-.02 1.03-.07-.2-.61-.31-1.26-.31-1.93 0-3.87 3.8-7 8.5-7 .35 0 .69.02 1.03.07C18.06 6.06 13.68 3 8.5 3zm-2.25 4a1.25 1.25 0 1 1 0 2.5 1.25 1.25 0 0 1 0-2.5zm5 0a1.25 1.25 0 1 1 0 2.5 1.25 1.25 0 0 1 0-2.5zM16 11c-3.87 0-7 2.69-7 6 0 1.76.88 3.33 2.27 4.41-.1.49-.38 1.77-.44 2.05-.07.33.12.33.26.24.2-.13 1.86-1.22 2.17-1.43.52.15 1.09.23 1.74.23 3.87 0 7-2.69 7-6s-3.13-6-7-6zm-2 3.5a1 1 0 1 1 0 2 1 1 0 0 1 0-2zm4 0a1 1 0 1 1 0 2 1 1 0 0 1 0-2z"/></svg>
    </div>
    <h3 style="font-size:18px; font-weight:700; color:#0f172a; margin:0 0 6px;">微信扫码分享</h3>
    <p style="font-size:13px; color:#64748b; margin:0 0 18px; line-height:1.5;">用微信扫描二维码，在手机上阅读并分享给好友或朋友圈。</p>
    <div style="background:#f8fafc; border:1px solid #e2e8f0; border-radius:12px; padding:16px; display:inline-block; margin-bottom:18px;">
      <img src="{qr_img}" alt="微信二维码" width="180" height="180" loading="lazy" decoding="async" style="display:block; border-radius:6px;">
    </div>
    <div style="display:flex; gap:10px;">
      <button type="button" onclick="mqCopyEnArticleLink('{zh_url}')" style="flex:1; padding:10px; border-radius:8px; background:#0f172a; color:#ffffff; font-size:13px; font-weight:600; border:none; cursor:pointer; transition:background 0.2s;">复制链接</button>
      <button type="button" onclick="mqCloseEnWechatModal()" style="padding:10px 18px; border-radius:8px; background:#f1f5f9; color:#475569; font-size:13px; font-weight:600; border:1px solid #cbd5e1; cursor:pointer;">关闭</button>
    </div>
  </div>
</div>

<!-- 提示浮层 -->
<div id="mq-en-share-toast" style="display:none; position:fixed; bottom:32px; left:50%; transform:translateX(-50%); background:rgba(15,23,42,0.92); color:#ffffff; padding:12px 24px; border-radius:30px; font-size:13.5px; font-weight:600; box-shadow:0 10px 25px rgba(0,0,0,0.25); backdrop-filter:blur(8px); z-index:999999; align-items:center; gap:8px;">
  <span id="mq-en-toast-icon">✓</span>
  <span id="mq-en-toast-text">链接已复制到剪贴板</span>
</div>

<script>
function mqShowEnToast(text, icon) {{
  var toast = document.getElementById('mq-en-share-toast');
  var txt = document.getElementById('mq-en-toast-text');
  var ico = document.getElementById('mq-en-toast-icon');
  if(!toast) return;
  txt.innerText = text;
  ico.innerText = icon || '✓';
  toast.style.display = 'inline-flex';
  clearTimeout(window._mqEnToastTimer);
  window._mqEnToastTimer = setTimeout(function() {{
    toast.style.display = 'none';
  }}, 3200);
}}

function mqCopyEnArticleLink(url) {{
  var targetUrl = url || window.location.href;
  mqFallbackEnCopy(targetUrl, '链接已复制，可立即分享！');
}}

function mqFallbackEnCopy(text, msg) {{
  if (navigator.clipboard && window.isSecureContext) {{
    navigator.clipboard.writeText(text).then(function() {{
      mqShowEnToast(msg || '已复制到剪贴板！', '✓');
    }}).catch(function() {{
      mqExecEnCopy(text, msg);
    }});
  }} else {{
    mqExecEnCopy(text, msg);
  }}
}}

function mqExecEnCopy(text, msg) {{
  var textArea = document.createElement("textarea");
  textArea.value = text;
  textArea.style.position = "fixed";
  textArea.style.left = "-999999px";
  document.body.appendChild(textArea);
  textArea.focus();
  textArea.select();
  try {{
    document.execCommand('copy');
    mqShowEnToast(msg || '已复制到剪贴板！', '✓');
  }} catch (err) {{
    prompt('请手动复制链接：', text);
  }}
  document.body.removeChild(textArea);
}}

function mqOpenEnWechatModal() {{
  var modal = document.getElementById('mq-en-wechat-modal');
  if(modal) modal.style.display = 'flex';
}}

function mqCloseEnWechatModal() {{
  var modal = document.getElementById('mq-en-wechat-modal');
  if(modal) modal.style.display = 'none';
}}

function mqShareToEnXhs(title, url) {{
  var shareText = title + ' ' + (url || window.location.href) + ' （来自木齐科技官方博客）';
  mqFallbackEnCopy(shareText, '✨ 标题与链接已复制，可粘贴到小红书。');
}}
</script>


    <!-- GOOGLE ADS 广告位 -->
    <div style="margin-top:32px;text-align:center">
      <div style="background:#f9fafb;border:2px dashed #d1d5db;border-radius:12px;padding:40px 20px;color:#9ca3b8;font-size:13px">
        <p style="margin:0 0 4px;font-weight:600;color:#6b7280">广告位</p>
        <p style="margin:0;font-size:11px">Google AdSense — 替换为您的广告代码</p>
      </div>
    </div>


<!-- 相关主题拓展（GEO 关键词语义簇） -->
<div class="topic-clusters" style="margin-top: 60px; padding-top: 30px; border-top: 1px solid rgba(0,0,0,0.08);">
  <h4 style="font-size: 15px; font-weight: 700; color: #1a1a2e; margin-bottom: 16px; text-transform: uppercase; letter-spacing: 0.5px;">探索相关主题</h4>
  <div style="display: flex; flex-wrap: wrap; gap: 10px;">
{topics}
  </div>
</div>
<!-- /相关主题 -->

</article>
</div>
</main>
'''

PILL = '    <a href="{href}" style="display: inline-block; padding: 6px 14px; background: #f1f5f9; color: #475569; font-size: 13px; font-weight: 500; text-decoration: none; border-radius: 999px; transition: all 0.2s; border: 1px solid transparent;" onmouseover="this.style.background=\'#fff\'; this.style.color=\'#f47b20\'; this.style.borderColor=\'#f47b20\'" onmouseout="this.style.background=\'#f1f5f9\'; this.style.color=\'#475569\'; this.style.borderColor=\'transparent\'">{label}</a>'

HEAD = '''<main id="main-content" tabindex="-1" class="blog-article">
<nav aria-label="面包屑导航" style="font-size:13.5px;color:#94a3b8;max-width:860px;margin:28px auto 0;padding:0 24px">
<a href="/zh/" style="color:#1d4ed8;text-decoration:none">首页</a>
<span> / </span>
<a href="/zh/blog/" style="color:#1d4ed8;text-decoration:none">技术博客</a>
<span> / </span>
<span style="color:#0f172a;font-weight:600;">{title}</span>
</nav>
<h1 style="font-size:30px;line-height:1.35;font-weight:800;color:#0f172a;margin:32px auto 14px;max-width:860px;padding:0 24px">{title}</h1>

<div class="wrap">
<article class="card">
'''

def gen(en_slug):
    meta = json.load(open(f'{W14}/parts/{en_slug}.meta.json', encoding='utf-8'))
    core = open(f'{W14}/parts/{en_slug}.core.html', encoding='utf-8').read().strip()
    zh_slug = meta['zh_slug']
    zh_url = f'https://www.emuqi.com/zh/blog/{zh_slug}.html'
    title = meta['zh_title']
    title_enc = urllib.parse.quote(title, safe='')
    url_enc = urllib.parse.quote(zh_url, safe='')
    topics = '\n'.join(PILL.format(**t) for t in meta.get('topics', []))
    # 二维码文件名公式与 scripts/make_qr.py 的 url_to_name 完全一致（勿改）
    qr_img = '/assets/images/qr/' + ('emuqi-com-zh-blog-' + zh_slug)[:70] + '.png'
    tail = TAIL.format(
        cta_h3=meta.get('cta_h3', '对氢健康解决方案感兴趣？'),
        cta_p=meta.get('cta_p', 'OEM/ODM · 定制配方 · 技术咨询'),
        cta_href=meta.get('cta_href', '../../contact-mqtech-hydrogen-health.html'),
        title=title, title_enc=title_enc, url_enc=url_enc, zh_url=zh_url, topics=topics,
        qr_img=qr_img)
    head = HEAD.format(title=title)
    out = f'{W14}/parts/{en_slug}.main.html'
    open(out, 'w', encoding='utf-8').write(head + '\n' + core + '\n\n' + tail)
    print('gen', out)

if __name__ == '__main__':
    for s in sys.argv[1:]:
        gen(s)

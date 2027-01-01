// emuqi.com — MUQI Tech Interactions
// 2026-11-12 audit build: W-03 mobile nav / W-07 consent / W-08 decision facts / W-12 WhatsApp widget
(function () {
  'use strict';

  var isZh = (document.documentElement.lang || '').toLowerCase().indexOf('zh') === 0;

  /* ---------------- W-03: Mobile navigation enhancement ----------------
     The desktop nav is a single flex row (~999px wide). Below 820px it is
     converted to a toggle button + dropdown sheet, only when the row
     actually overflows (idempotent, measured with overrides removed). */
  function initMobileNav() {
    var header = document.querySelector('header');
    if (!header) return;
    var nav = header.querySelector('nav');
    if (!nav) return;

    var wasOn = document.body.classList.contains('mq-mobilenav');
    if (wasOn) document.body.classList.remove('mq-mobilenav');
    var overflows = nav.scrollWidth > nav.clientWidth + 24;
    if (wasOn) document.body.classList.add('mq-mobilenav');

    if (window.innerWidth <= 820 && overflows) {
      document.body.classList.add('mq-mobilenav');
      if (!nav.id) nav.id = 'mqPrimaryNav';
      var btn = document.getElementById('mqNavToggle');
      if (!btn) {
        btn = document.createElement('button');
        btn.id = 'mqNavToggle';
        btn.type = 'button';
        btn.className = 'mq-nav-toggle';
        btn.setAttribute('aria-expanded', 'false');
        btn.setAttribute('aria-controls', nav.id);
        btn.setAttribute('aria-label', isZh ? '打开导航菜单' : 'Open navigation menu');
        btn.innerHTML = '<span class="mq-nav-burger" aria-hidden="true"><i></i><i></i><i></i></span>' +
          '<span class="mq-nav-toggle-label">' + (isZh ? '菜单' : 'Menu') + '</span>';
        if (nav.parentNode === header) { header.insertBefore(btn, nav); } else { header.appendChild(btn); }
        btn.addEventListener('click', function () {
          var open = document.body.classList.toggle('mq-nav-open');
          btn.setAttribute('aria-expanded', open ? 'true' : 'false');
        });
        nav.addEventListener('click', function (e) {
          if (e.defaultPrevented) return;
          if (e.target && e.target.closest && e.target.closest('a')) {
            document.body.classList.remove('mq-nav-open');
            btn.setAttribute('aria-expanded', 'false');
          }
        });
        document.addEventListener('keydown', function (e) {
          if (e.key === 'Escape' && document.body.classList.contains('mq-nav-open')) {
            document.body.classList.remove('mq-nav-open');
            btn.setAttribute('aria-expanded', 'false');
          }
        });
        document.addEventListener('click', function (e) {
          if (!document.body.classList.contains('mq-nav-open')) return;
          if (!header.contains(e.target)) {
            document.body.classList.remove('mq-nav-open');
            btn.setAttribute('aria-expanded', 'false');
          }
        });
      }
    } else {
      document.body.classList.remove('mq-nav-open');
      var b = document.getElementById('mqNavToggle');
      if (b) b.setAttribute('aria-expanded', 'false');
      if (window.innerWidth > 820) document.body.classList.remove('mq-mobilenav');
    }
  }

  /* ---------------- W-07: Cookie consent (accept OR decline) ----------------
     Optional analytics and advertising stay blocked until explicit consent.
     Loaders are centralized here so no page can bypass the consent gate. */
  var analyticsVersion = '20261128';
  var adsPublisherId = 'ca-pub-8740168077394877';
  var currentScriptUrl = document.currentScript && document.currentScript.src ? document.currentScript.src : null;

  function siteAsset(path) {
    if (!currentScriptUrl) return path;
    try { return new URL(path, currentScriptUrl).href; } catch (e) { return path; }
  }

  function getConsent() {
    try { return localStorage.getItem('mq_cookie_consent'); } catch (e) { return null; }
  }

  function setConsentMode(granted) {
    window.dataLayer = window.dataLayer || [];
    window.gtag = window.gtag || function () { window.dataLayer.push(arguments); };
    window.gtag('consent', 'default', {
      analytics_storage: 'denied',
      ad_storage: 'denied',
      ad_user_data: 'denied',
      ad_personalization: 'denied'
    });
    if (granted) {
      window.gtag('consent', 'update', {
        analytics_storage: 'granted',
        ad_storage: 'granted',
        ad_user_data: 'granted',
        ad_personalization: 'granted'
      });
    }
  }

  function loadAnalytics() {
    if (getConsent() !== 'accepted' || window.__muqiAnalyticsLoaderAdded) return;
    if (document.querySelector('script[src*="/assets/js/analytics.js"]')) return;
    window.__muqiAnalyticsLoaderAdded = true;
    var ga = document.createElement('script');
    ga.src = siteAsset('assets/js/analytics.js') + '?v=' + analyticsVersion;
    ga.defer = true;
    document.head.appendChild(ga);
  }

  function loadAds() {
    if (getConsent() !== 'accepted' || window.__muqiAdsLoaderAdded) return;
    if (document.querySelector('script[src*="adsbygoogle.js"]')) return;
    window.__muqiAdsLoaderAdded = true;
    var ads = document.createElement('script');
    ads.async = true;
    ads.src = 'https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=' + encodeURIComponent(adsPublisherId);
    ads.crossOrigin = 'anonymous';
    document.head.appendChild(ads);
  }

  function loadOptionalServices() {
    var accepted = getConsent() === 'accepted';
    setConsentMode(accepted);
    if (accepted) {
      loadAnalytics();
      loadAds();
    }
  }

  function initCookieBanner() {
    loadOptionalServices();
    var banner = document.getElementById('cookie-banner');
    if (!banner) return;
    var consent = getConsent();
    function hide() { banner.classList.add('hidden'); }
    if (consent === 'accepted' || consent === 'rejected') {
      hide();
      return;
    }

    var textEl = banner.querySelector('.cookie-banner-text');
    if (textEl) {
      if (/By continuing/i.test(textEl.textContent)) {
        textEl.innerHTML = 'We use essential cookies for the site to work, and optional analytics only with your consent. Choose <strong>Accept</strong> or <strong>Decline</strong>. Read our <a href="/privacy-policy.html">Privacy Policy</a>.';
      } else if (/继续浏览/.test(textEl.textContent)) {
        textEl.innerHTML = '我们使用网站运行所必需的 Cookie；分析类 Cookie 仅在您同意后启用。您可选择<strong>接受</strong>或<strong>拒绝</strong>。详见<a href="/privacy-policy.html">隐私政策</a>。';
      }
    }

    var actions = banner.querySelector('.cookie-banner-actions');
    var acceptBtn = document.getElementById('cookieAcceptBtn');
    var rejectBtn = document.getElementById('cookieRejectBtn');
    if (actions && acceptBtn && !rejectBtn) {
      rejectBtn = document.createElement('button');
      rejectBtn.type = 'button';
      rejectBtn.id = 'cookieRejectBtn';
      rejectBtn.className = 'cookie-btn-reject';
      rejectBtn.textContent = isZh ? '拒绝' : 'Decline';
      rejectBtn.setAttribute('aria-label', isZh ? '拒绝非必要 Cookie（分析统计将保持关闭）' : 'Decline non-essential cookies (analytics stays off)');
      actions.insertBefore(rejectBtn, acceptBtn);
    }

    if (rejectBtn && !rejectBtn.dataset.mqBound) {
      rejectBtn.dataset.mqBound = '1';
      rejectBtn.addEventListener('click', function () {
        try { localStorage.setItem('mq_cookie_consent', 'rejected'); } catch (e) {}
        setConsentMode(false);
        hide();
      });
    }

    if (acceptBtn && !acceptBtn.dataset.mqBound) {
      acceptBtn.dataset.mqBound = '1';
      acceptBtn.addEventListener('click', function () {
        try { localStorage.setItem('mq_cookie_consent', 'accepted'); } catch (e) {}
        loadOptionalServices();
        banner.style.opacity = '0';
        banner.style.transform = 'translateY(16px)';
        setTimeout(hide, 300);
      });
    }
  }

  /* ---------------- W-12: Floating WhatsApp quick-connect ----------------
     Ships statically on index.html only; injected site-wide here when the
     page does not already provide #waWidget. */
  function initWhatsAppWidget() {
    if (document.getElementById('waWidget') || !document.body) return;
    var aside = document.createElement('aside');
    aside.id = 'waWidget';
    aside.setAttribute('aria-label', isZh ? 'WhatsApp 快捷询盘' : 'WhatsApp Quick Inquiry');
    aside.style.cssText = 'position:fixed;bottom:24px;right:24px;z-index:9999;display:flex;align-items:center';
    var hover = "this.style.transform='translateY(-2px)';this.style.boxShadow='0 12px 28px rgba(37,211,102,0.55)'";
    var out = "this.style.transform='translateY(0)';this.style.boxShadow='0 8px 24px rgba(37,211,102,0.45)'";
    aside.innerHTML =
      '<a href="https://wa.me/8613964416725" target="_blank" rel="noopener noreferrer" style="display:inline-flex;align-items:center;gap:10px;background:#25D366;color:#ffffff;padding:11px 18px;border-radius:9999px;text-decoration:none;font-size:13.5px;font-weight:700;box-shadow:0 8px 24px rgba(37,211,102,0.45);transition:all 0.2s" onmouseover="' + hover + '" onmouseout="' + out + '">' +
      '<span style="display:inline-flex;align-items:center;justify-content:center;width:20px;height:20px"><svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor"><path d="M12.031 6.172c-3.181 0-5.767 2.586-5.768 5.766-.001 1.298.38 2.27 1.019 3.287l-.711 2.598 2.664-.699c.97.529 1.771.815 2.796.815 3.182 0 5.768-2.586 5.769-5.766.001-3.181-2.584-5.768-5.769-5.768zm7.55 5.767c-.002 4.161-3.387 7.545-7.55 7.545-1.314 0-2.573-.342-3.676-.991l-4.081 1.07 1.09-3.98c-.719-1.144-1.1-2.474-1.1-3.844.002-4.161 3.387-7.546 7.55-7.546 4.162 0 7.549 3.385 7.55 7.546z"/></svg></span>' +
      '<span>' + (isZh ? 'WhatsApp 咨询' : 'WhatsApp Us') + '</span>' +
      '<span style="width:8px;height:8px;border-radius:50%;background:#ffffff;display:inline-block;animation:pulseWa 2s infinite"></span>' +
      '</a>';
    document.body.appendChild(aside);
    if (!document.getElementById('pulseWaStyle')) {
      var st = document.createElement('style');
      st.id = 'pulseWaStyle';
      st.textContent = '@keyframes pulseWa { 0% { opacity: 1; transform: scale(1); } 50% { opacity: 0.35; transform: scale(0.8); } 100% { opacity: 1; transform: scale(1); } }';
      document.head.appendChild(st);
    }
  }

  /* ---------------- Site-wide WhatsApp & Email Lead Attribution ----------------
     Automatically pre-fills Project, Category, Page Title, URL, and external
     Referrer into all WhatsApp and mailto:muqizb@gmail.com links so Martin
     immediately knows which site, product, and page every inquiry came from. */
  function getLeadContext() {
    var path = (window.location.pathname || '/').toLowerCase();
    var catEn = 'MUQI Official Website';
    var catZh = '木齐科技官网';
    if (path.indexOf('h2-wellness-hub') !== -1) {
      catEn = 'H2 Wellness Hub'; catZh = '氢健康观察站';
    } else if (path.indexOf('h2report') !== -1) {
      catEn = '2026 Hydrogen Industry Report'; catZh = '2026 氢健康产业报告';
    } else if (path.indexOf('buyer-benchmark') !== -1) {
      catEn = 'Solid-State vs PEM Buyer Benchmark'; catZh = '固态氢采购基准';
    } else if (path.indexOf('agriculture') !== -1) {
      catEn = 'Hydrogen Agriculture Solutions'; catZh = '氢农业方案';
    } else if (path.indexOf('antimicrobial') !== -1) {
      catEn = 'Antimicrobial & Functional Ceramics'; catZh = '抗菌与功能陶瓷';
    } else if (path.indexOf('medical') !== -1 || path.indexOf('dental') !== -1 || path.indexOf('waterline') !== -1) {
      catEn = 'Medical / Dental / Food Waterline Media'; catZh = '医疗口腔与食品水路材料';
    } else if (path.indexOf('certificates') !== -1) {
      catEn = 'Compliance & Lab Test Reports'; catZh = '认证与第三方检测报告';
    } else if (path.indexOf('facts') !== -1) {
      catEn = 'Audited Fact Sheet & Q&A'; catZh = '核验事实与问答';
    } else if (path.indexOf('/blog/') !== -1) {
      catEn = 'Technical Article / Case Study'; catZh = '技术文章与案例';
    } else if (path.indexOf('hydrogen') !== -1 || path.indexOf('ceramic') !== -1 || path.indexOf('product') !== -1 || path.indexOf('icr') !== -1 || path.indexOf('maca') !== -1) {
      catEn = 'Solid-State Hydrogen & Ceramic Media'; catZh = '固态产氢与功能陶瓷产品';
    }

    var refHost = '';
    try {
      if (document.referrer) {
        var rHost = new URL(document.referrer).hostname.replace(/^www\./, '');
        if (rHost && rHost.indexOf('emuqi.com') === -1) {
          refHost = rHost;
          sessionStorage.setItem('mq_first_ref', rHost);
        }
      }
      if (!refHost) refHost = sessionStorage.getItem('mq_first_ref') || '';
    } catch (e) {}

    var title = (document.title || 'MUQI Tech').replace(/\s+/g, ' ').trim();
    if (title.length > 90) title = title.slice(0, 87) + '...';
    var url = 'https://www.emuqi.com' + (window.location.pathname || '/');
    return {
      category: isZh ? catZh : catEn,
      title: title,
      url: url,
      ref: refHost
    };
  }

  function initLeadAttributionLinks() {
    var ctx = getLeadContext();
    var waMsg = isZh
      ? '您好木齐科技，我来自【emuqi.com｜' + ctx.category + '】\n页面：' + ctx.title + '\n链接：' + ctx.url + (ctx.ref ? '\n来源：' + ctx.ref : '') + '\n我想咨询：'
      : 'Hi MUQI Tech, reaching out from [emuqi.com | ' + ctx.category + ']\nPage: ' + ctx.title + '\nURL: ' + ctx.url + (ctx.ref ? '\nRef: ' + ctx.ref : '') + '\nI would like to inquire about: ';

    var waHref = 'https://wa.me/8613964416725?text=' + encodeURIComponent(waMsg);
    document.querySelectorAll('a[href*="wa.me/8613964416725"]').forEach(function (a) {
      a.setAttribute('href', waHref);
    });

    var mailSubject = isZh
      ? '【emuqi.com｜' + ctx.category + '】' + ctx.title
      : '[emuqi.com | ' + ctx.category + '] ' + ctx.title;
    var mailBody = isZh
      ? '您好木齐科技团队，\n\n【项目】木齐科技 (emuqi.com)\n【栏目】' + ctx.category + '\n【页面】' + ctx.title + '\n【链接】' + ctx.url + (ctx.ref ? '\n【来源】' + ctx.ref : '') + '\n\n我想咨询的具体需求：\n'
      : 'Hi MUQI Tech Team,\n\n[Project] MUQI Tech (emuqi.com)\n[Category] ' + ctx.category + '\n[Page] ' + ctx.title + '\n[URL] ' + ctx.url + (ctx.ref ? '\n[Ref] ' + ctx.ref : '') + '\n\nMy inquiry:\n';
    var mailHref = 'mailto:muqizb@gmail.com?subject=' + encodeURIComponent(mailSubject) + '&body=' + encodeURIComponent(mailBody);

    document.querySelectorAll('a[href^="mailto:muqizb@gmail.com"]').forEach(function (a) {
      var cur = a.getAttribute('href') || '';
      if (cur.indexOf('subject=') === -1) {
        a.setAttribute('href', mailHref);
      }
    });
  }

  var RFQ_FORM_SELECTOR = '#homeRfqForm, #b2bInquiryForm, #ceramicBallRfqForm, #macaRfqForm, #mphRfqForm, #bathRfqForm, #maskRfqForm, #cartridgeRfqForm, #appRfqForm, #patchRfqForm, #soapRfqForm, .mq-rfq-form';

  /* ---------------- W-08: B2B decision-relief facts strip ----------------
     Injected above all RFQ forms across home, contact, and product pages.
     Facts only — all six lines already exist on emuqi.com or in llms-full.txt. */
  function initDecisionFacts() {
    var forms = document.querySelectorAll(RFQ_FORM_SELECTOR);
    if (!forms.length) return;
    var facts = isZh
      ? ['⚡ 12 个工作小时内响应', '🧪 样品窗口 5–22 天', '🏭 OEM 批量 20–25 个工作日发货', '🧾 SGS 等第三方检测报告可提供', '💰 最小起订金额 10,000 美元', '📅 产品有效期 12–60 个月（因产品而异）']
      : ['⚡ Response within 12 business hours', '🧪 Sample window 5–22 days', '🏭 OEM batches dispatched in 20–25 business days', '🧾 SGS third-party test reports available', '💰 Minimum order value USD 10,000', '📅 Product validity 12–60 months (varies by product)'];
    forms.forEach(function (anchor, idx) {
      if (!anchor || !anchor.parentNode) return;
      if (anchor.dataset.mqDecisionFactsAdded) return;
      if (anchor.previousElementSibling && (anchor.previousElementSibling.id === 'mqDecisionFacts' || anchor.previousElementSibling.classList.contains('mq-decision-facts'))) {
        anchor.dataset.mqDecisionFactsAdded = '1';
        return;
      }
      anchor.dataset.mqDecisionFactsAdded = '1';
      var strip = document.createElement('div');
      if (idx === 0 && !document.getElementById('mqDecisionFacts')) {
        strip.id = 'mqDecisionFacts';
      }
      strip.className = 'mq-decision-facts';
      strip.setAttribute('role', 'list');
      strip.setAttribute('aria-label', isZh ? '服务与交付事实' : 'Service and delivery facts');
      strip.style.cssText = 'display:flex;flex-wrap:wrap;gap:8px 20px;align-items:center;background:#f1f5f9;border:1px solid #e2e8f0;border-radius:10px;padding:12px 16px;font-size:13px;color:#334155;margin:0 0 18px';
      strip.innerHTML = facts.map(function (f) { return '<span role="listitem">' + f + '</span>'; }).join('');
      anchor.parentNode.insertBefore(strip, anchor);
    });
  }

  /* ---------------- RFQ privacy-safe email intent & copy fallback ---------------- */
  function copyTextToClipboard(text, callback) {
    if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
      navigator.clipboard.writeText(text).then(function () {
        callback(true);
      }, function () {
        fallbackCopy(text, callback);
      });
    } else {
      fallbackCopy(text, callback);
    }
  }

  function fallbackCopy(text, callback) {
    try {
      var ta = document.createElement('textarea');
      ta.value = text;
      ta.setAttribute('readonly', '');
      ta.style.cssText = 'position:fixed;left:-9999px;top:-9999px;opacity:0';
      document.body.appendChild(ta);
      ta.select();
      var ok = document.execCommand('copy');
      document.body.removeChild(ta);
      callback(!!ok);
    } catch (e) {
      callback(false);
    }
  }

  function getOrCreateRfqFeedbackBox(form) {
    var boxId = 'mqRfqFeedback_' + (form.id || 'form');
    var box = document.getElementById(boxId);
    if (!box) {
      box = document.createElement('div');
      box.id = boxId;
      box.className = 'mq-rfq-feedback';
      box.setAttribute('role', 'status');
      box.setAttribute('aria-live', 'polite');
      box.style.cssText = 'margin-top:16px;padding:16px 18px;border-radius:10px;background:#ecfdf5;border:1.5px solid #10b981;color:#065f46;font-size:13.5px;line-height:1.6';
      if (form.parentNode) {
        form.parentNode.insertBefore(box, form.nextSibling);
      } else {
        form.appendChild(box);
      }
    }
    return box;
  }

  function escapeHtmlText(str) {
    return String(str || '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function bindCopyButton(box, fullText, copyLabel, copiedLabel) {
    var copyBtn = box.querySelector('.mq-copy-rfq-btn');
    if (copyBtn) {
      copyBtn.addEventListener('click', function () {
        copyTextToClipboard(fullText, function (ok) {
          if (ok) {
            copyBtn.textContent = copiedLabel;
            setTimeout(function () { copyBtn.textContent = copyLabel; }, 2600);
          }
        });
      });
    }
  }

  function renderRfqSuccessBox(form, ticketId, fullText, waUrl) {
    var box = getOrCreateRfqFeedbackBox(form);
    var safeTicket = escapeHtmlText(ticketId || 'RFQ-RECEIVED');
    var titleText = isZh
      ? '✓ 已收到询盘（单号：' + safeTicket + '）'
      : '✓ Inquiry Received (Ticket: ' + safeTicket + ')';
    var hintHtml = isZh
      ? '我们将在 <strong>12 个工作小时内</strong>回复至您的邮箱。您也可以保留下方询盘备份或通过 WhatsApp 即时沟通：'
      : 'We will reply to your email within <strong>12 business hours</strong>. You can also copy a record of your inquiry or connect directly on WhatsApp:';
    var copyLabel = isZh ? '一键复制询盘内容' : 'Copy Inquiry Details';
    var copiedLabel = isZh ? '已复制 ✓' : 'Copied! ✓';
    var waLabel = isZh ? '通过 WhatsApp 发送' : 'Send via WhatsApp';

    box.innerHTML =
      '<div style="font-weight:700;margin-bottom:6px;font-size:14.5px">' + titleText + '</div>' +
      '<div style="margin-bottom:12px">' + hintHtml + '</div>' +
      '<div style="display:flex;flex-wrap:wrap;gap:10px;align-items:center">' +
        '<button type="button" class="mq-copy-rfq-btn" style="cursor:pointer;padding:9px 16px;border-radius:8px;border:none;background:#059669;color:#ffffff;font-weight:700;font-size:13px">' + copyLabel + '</button>' +
        '<a href="' + waUrl + '" target="_blank" rel="noopener noreferrer" style="display:inline-flex;align-items:center;padding:9px 16px;border-radius:8px;background:#25D366;color:#ffffff;text-decoration:none;font-weight:700;font-size:13px">' + waLabel + '</a>' +
      '</div>';

    bindCopyButton(box, fullText, copyLabel, copiedLabel);
  }

  function renderRfqFallbackBox(form, fullText, waUrl, mailtoUrl) {
    var box = getOrCreateRfqFeedbackBox(form);
    var titleText = isZh
      ? '✓ 询盘内容已生成（已为您保留表单内容，未清空）'
      : '✓ Inquiry Ready (Your form entries have been preserved)';
    var hintHtml = isZh
      ? '请点击下方一键复制询盘内容发送至 <strong>muqizb@gmail.com</strong>、通过 WhatsApp 直连，或打开本机邮件客户端发送：'
      : 'Click below to copy your inquiry details and send them to <strong>muqizb@gmail.com</strong>, send directly via WhatsApp, or open your email client:';
    var copyLabel = isZh ? '一键复制询盘内容' : 'Copy Inquiry Details';
    var copiedLabel = isZh ? '已复制 ✓' : 'Copied! ✓';
    var waLabel = isZh ? '通过 WhatsApp 发送' : 'Send via WhatsApp';
    var mailLabel = isZh ? '打开邮件客户端' : 'Open Email Client';

    box.innerHTML =
      '<div style="font-weight:700;margin-bottom:6px;font-size:14.5px">' + titleText + '</div>' +
      '<div style="margin-bottom:12px">' + hintHtml + '</div>' +
      '<div style="display:flex;flex-wrap:wrap;gap:10px;align-items:center">' +
        '<button type="button" class="mq-copy-rfq-btn" style="cursor:pointer;padding:9px 16px;border-radius:8px;border:none;background:#059669;color:#ffffff;font-weight:700;font-size:13px">' + copyLabel + '</button>' +
        '<a href="' + waUrl + '" target="_blank" rel="noopener noreferrer" style="display:inline-flex;align-items:center;padding:9px 16px;border-radius:8px;background:#25D366;color:#ffffff;text-decoration:none;font-weight:700;font-size:13px">' + waLabel + '</a>' +
        (mailtoUrl ? '<a href="' + mailtoUrl + '" style="display:inline-flex;align-items:center;padding:9px 16px;border-radius:8px;background:#0a1628;color:#ffffff;text-decoration:none;font-weight:700;font-size:13px">' + mailLabel + '</a>' : '') +
      '</div>';

    bindCopyButton(box, fullText, copyLabel, copiedLabel);
  }

  function initRfqForms() {
    var contactForm = document.getElementById('b2bInquiryForm');
    if (contactForm) {
      try {
        var params = new URLSearchParams(window.location.search);
        var category = document.getElementById('interestCategory');
        if (params.get('intent') === 'sample' && category && !category.value) {
          category.value = 'Sample / Evaluation Request';
        }
      } catch (e) {}
    }

    document.querySelectorAll(RFQ_FORM_SELECTOR).forEach(function (form) {
      if (!form || form.dataset.mqRfqBound) return;
      form.dataset.mqRfqBound = '1';
      form.addEventListener('submit', function (event) {
        event.preventDefault();
        var honeypot = form.querySelector('.mq-hp-field');
        if (honeypot && honeypot.value) { form.reset(); return; }

        var submitBtns = Array.prototype.slice.call(form.querySelectorAll('button[type="submit"], input[type="submit"]'));
        var origLabels = submitBtns.map(function (b) { return b.tagName === 'INPUT' ? b.value : b.textContent; });
        var sendingLabel = isZh ? '正在提交询盘...' : 'Sending inquiry...';
        submitBtns.forEach(function (b) {
          b.disabled = true;
          if (b.tagName === 'INPUT') { b.value = sendingLabel; } else { b.textContent = sendingLabel; }
        });

        function restoreSubmitButtons() {
          submitBtns.forEach(function (b, idx) {
            b.disabled = false;
            if (b.tagName === 'INPUT') { b.value = origLabels[idx]; } else { b.textContent = origLabels[idx]; }
          });
        }

        var value = function (id) {
          var field = document.getElementById(id);
          return field ? field.value.trim() : '';
        };
        var ctx = getLeadContext();
        var lines = [];
        var fieldsMap = {};
        var company = '';
        var name = '';
        var email = '';
        var phone = '';
        var interest = '';
        var message = '';

        if (form.id === 'homeRfqForm' || form.id === 'b2bInquiryForm') {
          var isHome = form.id === 'homeRfqForm';
          name = isHome ? value('rfqName') : (value('firstName') + ' ' + value('lastName')).trim();
          email = value(isHome ? 'rfqEmail' : 'workEmail');
          company = value(isHome ? 'rfqCompany' : 'companyName');
          phone = isHome ? '' : value('phoneWhatsApp');
          interest = value(isHome ? 'rfqMaterial' : 'interestCategory');
          message = value(isHome ? 'rfqMessage' : 'inquiryMessage');
          lines.push('Name: ' + name, 'Email: ' + email, 'Company: ' + company);
          if (phone) lines.push('WhatsApp/Phone: ' + phone);
          lines.push('Interest: ' + interest, 'Source Category: ' + ctx.category, 'Source Page: ' + ctx.title, 'Source URL: ' + ctx.url);
          if (ctx.ref) lines.push('Referrer: ' + ctx.ref);
          lines.push('', 'Requirements:', message);
        } else {
          form.querySelectorAll('input, select, textarea').forEach(function (el) {
            if (!el || el.classList.contains('mq-hp-field')) return;
            var t = (el.type || '').toLowerCase();
            if (t === 'submit' || t === 'button' || t === 'reset' || t === 'checkbox' || t === 'radio') return;
            var val = (el.value || '').trim();
            if (!val) return;
            var rawKey = (el.name || el.id || 'Field').replace(/_/g, ' ');
            var label = rawKey.charAt(0).toUpperCase() + rawKey.slice(1);
            lines.push(label + ': ' + val);
            fieldsMap[label] = val;
            var low = rawKey.toLowerCase();
            if (!email && (t === 'email' || low.indexOf('email') !== -1)) email = val;
            if (!name && low.indexOf('name') !== -1 && low.indexOf('company') === -1) name = val;
            if (!company && low.indexOf('company') !== -1) company = val;
            if (!phone && (low.indexOf('phone') !== -1 || low.indexOf('whatsapp') !== -1)) phone = val;
            if (!message && (el.tagName === 'TEXTAREA' || low.indexOf('message') !== -1 || low.indexOf('scope') !== -1 || low.indexOf('note') !== -1 || low.indexOf('quantity') !== -1 || low.indexOf('format') !== -1)) {
              message = message ? (message + ' | ' + val) : val;
            }
            if (!interest && (low.indexOf('category') !== -1 || low.indexOf('application') !== -1 || low.indexOf('branch') !== -1 || low.indexOf('format') !== -1 || low.indexOf('variant') !== -1 || low.indexOf('size') !== -1)) {
              interest = val;
            }
          });
          lines.push('Source Category: ' + ctx.category, 'Source Page: ' + ctx.title, 'Source URL: ' + ctx.url);
          if (ctx.ref) lines.push('Referrer: ' + ctx.ref);
        }

        var subject = '[MUQI | ' + ctx.category + '] B2B Inquiry: ' + (company || name || ctx.title || 'MUQI Ceramics');
        var bodyText = lines.join('\n');
        var fullCopyText = 'To: muqizb@gmail.com\nSubject: ' + subject + '\n\n' + bodyText;
        var mailto = 'mailto:muqizb@gmail.com?subject=' + encodeURIComponent(subject) + '&body=' + encodeURIComponent(bodyText);
        var waUrl = 'https://wa.me/8613964416725?text=' + encodeURIComponent(subject + '\n\n' + bodyText);

        var payload = {
          name: name,
          email: email,
          company: company,
          phone: phone,
          interest: interest || ctx.category,
          message: message || bodyText,
          fields: fieldsMap,
          pageUrl: window.location.href || ctx.url,
          pageTitle: document.title || ctx.title,
          referrer: document.referrer || ctx.ref || '',
          formId: form.id || 'mq-rfq-form',
          submittedAt: new Date().toISOString(),
          _gotcha: '',
          website_hp: ''
        };

        var successEl = document.getElementById(form.id === 'homeRfqForm' ? 'homeRfqSuccess' : (form.id === 'b2bInquiryForm' ? 'formSuccessMsg' : ''));

        function handleFallback() {
          if (getConsent() === 'accepted') {
            window.dataLayer = window.dataLayer || [];
            window.dataLayer.push({ event: 'rfq_email_intent', form: form.id || 'mq-rfq-form', interest: interest || ctx.category });
          }
          if (successEl) successEl.style.display = 'block';
          renderRfqFallbackBox(form, fullCopyText, waUrl, mailto);
        }

        if (typeof window.fetch !== 'function') {
          handleFallback();
          restoreSubmitButtons();
          return;
        }

        var controller = typeof window.AbortController === 'function' ? new window.AbortController() : null;
        var timer = controller ? setTimeout(function () { controller.abort(); }, 8000) : null;

        window.fetch('/api/rfq', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
          signal: controller ? controller.signal : undefined
        }).then(function (resp) {
          return resp.json().catch(function () { return {}; }).then(function (data) {
            return { ok: resp.ok, status: resp.status, data: data };
          });
        }).then(function (res) {
          if (res.ok && res.data && res.data.ok) {
            var ticketId = res.data.ticketId || res.data.id || 'RFQ-RECEIVED';
            if (typeof window.gtag === 'function') {
              window.gtag('event', 'generate_lead', {
                event_category: 'rfq',
                event_label: form.id || 'mq-rfq-form',
                value: 1
              });
            }
            if (getConsent() === 'accepted') {
              window.dataLayer = window.dataLayer || [];
              window.dataLayer.push({ event: 'rfq_api_submitted', form: form.id || 'mq-rfq-form', ticketId: ticketId, interest: interest || ctx.category });
            }
            if (successEl) successEl.style.display = 'block';
            renderRfqSuccessBox(form, ticketId, fullCopyText, waUrl);
          } else {
            handleFallback();
          }
        }).catch(function () {
          handleFallback();
        }).then(function () {
          if (timer) clearTimeout(timer);
          restoreSubmitButtons();
        });
      });
    });
  }

  function initAll() {
    initMobileNav();
    initCookieBanner();
    initRfqForms();
    initWhatsAppWidget();
    initLeadAttributionLinks();
    initDecisionFacts();

    // Unified dropdown support for canonical .dd menus and legacy .dropdown-menu menus.
    document.querySelectorAll('header nav > div').forEach(function (group, index) {
      var trigger = null;
      Array.prototype.forEach.call(group.children, function (child) {
        if (!trigger && child.tagName === 'A') trigger = child;
      });
      var menu = group.querySelector('.dd, .dropdown-menu');
      if (!trigger || !menu || group.dataset.mqDdBound) return;
      group.dataset.mqDdBound = '1';
      var isCanonical = menu.classList.contains('dd');
      if (!menu.id) menu.id = 'mq-dd-menu-' + index;

      function setOpen(open, force) {
        group.classList.toggle('is-open', open);
        if (isCanonical && (window.innerWidth <= 820 || force)) {
          menu.style.display = open ? 'block' : 'none';
        }
        trigger.setAttribute('aria-expanded', open ? 'true' : 'false');
      }

      trigger.setAttribute('aria-haspopup', 'true');
      trigger.setAttribute('aria-expanded', 'false');
      trigger.setAttribute('aria-controls', menu.id);
      trigger.addEventListener('click', function (e) {
        if (window.innerWidth <= 820) {
          e.preventDefault();
          setOpen(!group.classList.contains('is-open'));
        }
      });
      trigger.addEventListener('keydown', function (e) {
        if (e.key === 'ArrowDown') {
          e.preventDefault();
          setOpen(true, true);
          var first = menu.querySelector('a');
          if (first) first.focus();
        }
      });
      group.addEventListener('focusin', function () {
        if (window.innerWidth > 820) trigger.setAttribute('aria-expanded', 'true');
      });
      group.addEventListener('focusout', function (e) {
        if (!group.contains(e.relatedTarget)) {
          trigger.setAttribute('aria-expanded', 'false');
          group.classList.remove('is-open');
          if (isCanonical && window.innerWidth <= 820) menu.style.display = 'none';
        }
      });
      group.addEventListener('keydown', function (e) {
        if (e.key === 'Escape') {
          setOpen(false, true);
          trigger.focus();
        }
      });
    });

    // Product-detail galleries use native buttons and keep alt text in sync.
    document.querySelectorAll('#gallery-thumbs').forEach(function (strip) {
      var heroImg = document.getElementById('gallery-hero');
      if (!heroImg) return;
      strip.querySelectorAll('.gallery-thumb').forEach(function (thumb) {
        thumb.addEventListener('click', function () {
          var image = thumb.querySelector('img');
          if (!image) return;
          heroImg.src = image.src;
          heroImg.alt = image.alt;
          strip.querySelectorAll('.gallery-thumb').forEach(function (item) {
            item.setAttribute('aria-pressed', item === thumb ? 'true' : 'false');
          });
        });
      });
    });

    // Application page thumbnail swap
    document.querySelectorAll('.application-thumbs').forEach(function (strip) {
      var heroImg = strip.closest('.application-product-bg') ? strip.closest('.application-product-bg').querySelector('img') : null;
      if (!heroImg) return;
      strip.querySelectorAll('.gallery-thumb').forEach(function (thumb) {
        thumb.addEventListener('click', function () {
          var image = thumb.querySelector('img');
          if (!image) return;
          heroImg.src = image.src;
          heroImg.alt = image.alt;
          strip.querySelectorAll('.gallery-thumb').forEach(function (item) {
            item.classList.toggle('active', item === thumb);
            item.setAttribute('aria-pressed', item === thumb ? 'true' : 'false');
          });
        });
      });
    });

    // Application page scroll-reveal for product panels
    if ('IntersectionObserver' in window) {
      var panels = document.querySelectorAll('.application-product-panel');
      panels.forEach(function (p) { p.style.opacity = '0'; p.style.transform = 'translateY(24px)'; p.style.transition = 'opacity .6s ease, transform .6s ease'; });
      var io = new IntersectionObserver(function (entries) {
        entries.forEach(function (e) { if (e.isIntersecting) { e.target.style.opacity = '1'; e.target.style.transform = 'translateY(0)'; } });
      }, { threshold: 0.15 });
      panels.forEach(function (p) { io.observe(p); });
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initAll);
  } else {
    initAll();
  }

  var mqResizeTimer;
  window.addEventListener('resize', function () {
    clearTimeout(mqResizeTimer);
    mqResizeTimer = setTimeout(initMobileNav, 200);
  });

  /* ---------------- Resilient image loader (transient 429 / cold-edge retry) ----------------
     When a visitor loads an image-rich article on a cold CDN PoP and origin throttles a burst,
     retry failed <img> loads up to 2 times with jittered backoff, then try <img> fallback
     if a <picture> <source type="image/webp"> failed. */
  (function initImageRetry() {
    function scheduleRetry(img) {
      if (!img || img.tagName !== 'IMG') return;
      var src = img.getAttribute('src');
      if (!src || src.indexOf('data:') === 0) return;
      var attempt = parseInt(img.dataset.mqRetry || '0', 10);
      if (attempt >= 2) return;
      img.dataset.mqRetry = String(attempt + 1);
      if (img.dataset.mqRetryPending === '1') return;
      img.dataset.mqRetryPending = '1';

      var baseDelay = attempt === 0 ? 1400 : 3200;
      var delay = baseDelay + Math.floor(Math.random() * 650);
      setTimeout(function () {
        img.dataset.mqRetryPending = '0';
        var pic = img.parentElement && img.parentElement.tagName === 'PICTURE' ? img.parentElement : null;
        if (attempt === 0) {
          // First retry: keep exact URL so an edge-warmed CDN cache HIT can serve it cleanly.
          if (pic) {
            pic.querySelectorAll('source[srcset]').forEach(function (s) {
              var ss = s.getAttribute('srcset');
              s.setAttribute('srcset', ss);
            });
          }
          img.removeAttribute('src');
          img.setAttribute('src', src);
        } else {
          // Second retry: bypass WebP <source> inside <picture> and retry underlying fallback img with cache-key marker.
          if (pic) {
            pic.querySelectorAll('source[srcset]').forEach(function (s) {
              s.removeAttribute('srcset');
            });
          }
          var sep = src.indexOf('?') === -1 ? '?' : '&';
          img.setAttribute('src', src + sep + '_r=1');
        }
      }, delay);
    }

    document.addEventListener('error', function (e) {
      if (e.target && e.target.tagName === 'IMG') {
        scheduleRetry(e.target);
      }
    }, true);

    function scanBroken() {
      document.querySelectorAll('img').forEach(function (img) {
        if (img.complete && img.naturalWidth === 0 && img.getAttribute('src')) {
          scheduleRetry(img);
        }
      });
    }

    if (document.readyState === 'complete') {
      scanBroken();
    } else {
      window.addEventListener('load', scanBroken);
    }
  })();
})();

// Load MUQI WebMCP Agentic Web Engine once (root-relative for nested pages).
(function () {
  if (document.querySelector('script[src*="/assets/js/muqi-webmcp.js"], script[src*="muqi-webmcp.js"]')) return;
  var mcpScript = document.createElement('script');
  var mcpBase = document.currentScript && document.currentScript.src ? document.currentScript.src : null;
  try {
    mcpScript.src = mcpBase ? new URL('assets/js/muqi-webmcp.js', mcpBase).href : 'assets/js/muqi-webmcp.js';
  } catch (e) {
    mcpScript.src = 'assets/js/muqi-webmcp.js';
  }
  mcpScript.src += '?v=20261128';
  mcpScript.defer = true;
  document.head.appendChild(mcpScript);
})();

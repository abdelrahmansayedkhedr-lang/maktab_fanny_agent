/* ERTH Onboarding — Real Auth + Connect First Agent (Cloud 12 / Local 16 / Custom) */
(function () {
  const ERTH_MASCOT_SVG = `
<svg viewBox="0 0 160 160" fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="ERTH Emblem">
  <defs>
    <linearGradient id="erthShellA" x1="20" y1="16" x2="140" y2="144" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#34D399"/>
      <stop offset="52%" stop-color="#0EA5E9"/>
      <stop offset="100%" stop-color="#6366F1"/>
    </linearGradient>
    <linearGradient id="erthCore" x1="40" y1="40" x2="120" y2="126" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#0F172A"/>
      <stop offset="100%" stop-color="#1E293B"/>
    </linearGradient>
    <radialGradient id="erthGlow" cx="50%" cy="40%" r="55%">
      <stop offset="0%" stop-color="#6EE7B7" stop-opacity=".45"/>
      <stop offset="100%" stop-color="#6EE7B7" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <circle cx="80" cy="80" r="68" fill="url(#erthGlow)"/>
  <!-- Outer geometric architectural diamond-cube -->
  <polygon points="80,14 138,48 138,112 80,146 22,112 22,48" fill="url(#erthShellA)" stroke="#FFFFFF" stroke-opacity=".35" stroke-width="2.5"/>
  <!-- Inner architectural facet -->
  <polygon points="80,28 124,54 124,106 80,132 36,106 36,54" fill="url(#erthCore)"/>
  <!-- Facet drafting lines -->
  <path d="M80 28V52M36 54L56 66M124 54L104 66" stroke="#34D399" stroke-opacity=".45" stroke-width="2" stroke-linecap="round"/>
  <!-- Horizon / foundation bar (ERTH) -->
  <path d="M46 101H114" stroke="#FBBF24" stroke-width="3.5" stroke-linecap="round"/>
  <path d="M56 111H104" stroke="#38BDF8" stroke-width="2.5" stroke-linecap="round" stroke-opacity=".85"/>
  <!-- Friendly original companion eyes -->
  <rect x="57" y="69" width="12" height="17" rx="6" fill="#6EE7B7"/>
  <rect x="91" y="69" width="12" height="17" rx="6" fill="#6EE7B7"/>
  <circle cx="62" cy="74" r="2.2" fill="#064E3B"/>
  <circle cx="96" cy="74" r="2.2" fill="#064E3B"/>
  <!-- Subtle crest dot -->
  <circle cx="80" cy="46" r="4.5" fill="#FBBF24"/>
</svg>`;

  const CLOUD_ICON_SVG = `<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17.5 19H9a7 7 0 1 1 6.71-9h1.79a4.5 4.5 0 1 1 0 9Z"/></svg>`;
  const DESKTOP_ICON_SVG = `<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect width="20" height="14" x="2" y="3" rx="2"/><line x1="8" x2="16" y1="21" y2="21"/><line x1="12" x2="12" y1="17" y2="21"/></svg>`;
  const MAIL_ICON_SVG = `<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect width="20" height="16" x="2" y="4" rx="2"/><path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/></svg>`;
  const GOOGLE_ICON_SVG = `<svg width="20" height="20" viewBox="0 0 24 24"><path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"/><path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/><path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"/><path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"/></svg>`;
  const LINK_ICON_SVG = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>`;

  const I18N = {
    ar: {
      langBtn: 'العربية',
      authSub: 'وكلاء ذكاء اصطناعي شخصيون مختلفون، في محادثة جماعية واحدة',
      btnEmail: 'المتابعة بالبريد الإلكتروني',
      btnGoogle: 'المتابعة بـ Google',
      emailLabel: 'أدخل بريدك الإلكتروني لالدخول بالبريد (6 أرقام) أو رابط سحري:',
      emailSend: 'الدخول بالبريد',
      codePlaceholder: 'أدخل الكود المكون من 6 أرقام',
      verifyBtn: 'تأكيد والدخول',
      legalPrefix: 'بالمتابعة فإنك توافق على',
      terms: 'الشروط',
      privacy: 'سياسة الخصوصية',
      legalAnd: 'و',
      firstTitle: 'ربط أول وكيل',
      firstSub: 'اختر وكيلًا سحابيًا أو محليًا لربطه فعليًا الآن — أو اربط لاحقًا من الروستر في أي وقت.',
      cloudTitle: 'يعمل في السحابة',
      cloudSub: 'الربط هنا مباشرة',
      localTitle: 'يعمل على كمبيوترك',
      localSub: 'الربط في تطبيق ERTH لسطح المكتب',
      more: 'المزيد',
      less: 'عرض أقل',
      customBtn: 'وكيلي غير موجود في القائمة',
      skipLater: 'الربط لاحقًا',
      connected: 'متصل',
      waiting: 'في انتظار الربط',
      notPaired: 'في انتظار الربط',
      installed: 'مثبّت',
      notInstalled: 'غير مثبت على هذا الجهاز',
      cloudTag: 'سحابة — ربط مباشر هنا',
      localTag: 'على كمبيوترك — ربط محلي',
      apiTag: 'API Key',
      tunnelWarn: 'ملاحظة: الجسر يعمل محليًا على 127.0.0.1. إذا كان الوكيل السحابي على الإنترنت فستحتاج رابط HTTPS عام (Tunnel مثل cloudflared أو ngrok) وتضعه في تبويب «الربط والنماذج».',
      close: 'إغلاق',
      logout: 'خروج',
      googleTitle: 'إعداد الدخول عبر Google OAuth',
      googleDesc: 'لم يتم ضبط مفاتيح Google OAuth في ملف .env بعد — لذلك لا يتم تسجيل دخول وهمي.',
      customTitle: 'إضافة وكيل مخصص',
      customName: 'اسم الوكيل (يدعم العربية)',
      customCat: 'التصنيف وطريقة الربط',
      customSave: 'حفظ وإضافة للروستر',
      enterApp: 'فتح مساحة العمل',
    },
    en: {
      langBtn: 'English',
      authSub: 'Different personal AI agents, in one group chat',
      btnEmail: 'Continue with Email',
      btnGoogle: 'Continue with Google',
      emailLabel: 'Enter your email to send a 6-digit code or magic link:',
      emailSend: 'Send verification code',
      codePlaceholder: 'Enter 6-digit code',
      verifyBtn: 'Verify & Continue',
      legalPrefix: 'By continuing, you agree to the',
      terms: 'Terms',
      privacy: 'Privacy Policy',
      legalAnd: 'and',
      firstTitle: 'Connect your first agent',
      firstSub: 'Choose a cloud or local agent to connect for real now — or connect later from the roster.',
      cloudTitle: 'Runs in the cloud',
      cloudSub: 'Connect directly here',
      localTitle: 'Runs on your computer',
      localSub: 'Connect in ERTH desktop app',
      more: 'More',
      less: 'Show less',
      customBtn: 'My agent is not in the list',
      skipLater: 'Connect later',
      connected: 'Connected',
      waiting: 'Waiting to connect',
      notPaired: 'Waiting to connect',
      installed: 'Installed',
      notInstalled: 'Not installed on this device',
      cloudTag: 'Cloud — direct link here',
      localTag: 'On your computer — local link',
      apiTag: 'API Key',
      tunnelWarn: 'Note: The bridge runs locally on 127.0.0.1. If your cloud agent is remote, expose an HTTPS tunnel (e.g. cloudflared/ngrok) and set it in Connections.',
      close: 'Close',
      logout: 'Sign out',
      googleTitle: 'Google OAuth Setup Required',
      googleDesc: 'Google OAuth keys are not configured in .env yet — no fake sign-in is performed.',
      customTitle: 'Add Custom Agent',
      customName: 'Agent name (Arabic or English)',
      customCat: 'Connection type',
      customSave: 'Save & add to roster',
      enterApp: 'Open workspace',
    }
  };

  let LANG = localStorage.getItem('erth_lang') || 'ar';
  let AUTH_USER = null;
  let CATALOG = { cloud: [], local: [], custom: [] };
  let CLOUD_EXPANDED = false;
  let LOCAL_EXPANDED = false;
  let PAIR_POLL_TIMER = null;
  let CUSTOM_CAT = 'cloud';

  const t = k => (I18N[LANG] && I18N[LANG][k]) || I18N.ar[k] || k;
  const q = id => document.getElementById(id);

  function injectDOM() {
    if (q('erthAuthScreen')) return;
    const html = `
<!-- Screen A: ERTH Login / Welcome -->
<div class="erth-overlay" id="erthAuthScreen" role="dialog" aria-modal="true">
  <div class="erth-top">
    <div class="erth-brand-chip">
      <img src="/static/dome.svg" alt="ERTH" class="erth-brand-mini">
      <span>ERTH</span>
      <span class="erth-ver-pill">v8</span>
    </div>
    <div class="erth-top-actions">
      <button class="erth-lang-btn" id="erthLangToggleA" type="button"></button>
    </div>
  </div>
  <div class="erth-auth-center">
    <div class="erth-auth-card">
      <div class="erth-logo-frame">
        <img src="/static/dome.svg" alt="ERTH Brand Logo" class="erth-logo-img">
      </div>
      <h1 class="erth-wordmark">ERTH</h1>
      <p class="erth-auth-sub" id="erthAuthSub"></p>
      <div class="erth-feature-pills" aria-label="ERTH Capabilities">
        <span>🤖 12 سحابي + 16 محلي</span>
        <span>📐 DXF / BIM / BOQ</span>
        <span>🔒 API Keys مشفّرة</span>
      </div>
      <div class="erth-auth-btns">
        <button class="erth-btn-primary" id="erthEmailToggleBtn" type="button">
          ${MAIL_ICON_SVG} <span id="erthEmailBtnTxt"></span>
        </button>
        <div class="erth-email-box open" id="erthEmailBox">
          <label style="font-size:12px;color:#CBD5E1" id="erthEmailLabel"></label>
          <input class="erth-input" type="email" id="erthEmailInput" placeholder="name@example.com" autocomplete="email">
          <button class="erth-btn-sm accent" id="erthEmailSendBtn" type="button"></button>
          <div id="erthEmailNotice"></div>
          <div id="erthCodeStep" style="display:none;flex-direction:column;gap:8px">
            <input class="erth-input" type="text" id="erthCodeInput" maxlength="6" inputmode="numeric" style="text-align:center;letter-spacing:.25em;font-weight:700">
            <button class="erth-btn-sm accent" id="erthVerifyBtn" type="button"></button>
          </div>
        </div>
        <button class="erth-btn-secondary" id="erthGoogleBtn" type="button">
          ${GOOGLE_ICON_SVG} <span id="erthGoogleBtnTxt"></span>
        </button>
      </div>
      <div class="erth-legal">
        <span id="erthLegalPrefix"></span>
        <button type="button" id="erthTermsLink"></button>
        <span id="erthLegalAnd"></span>
        <button type="button" id="erthPrivacyLink"></button>
      </div>
    </div>
  </div>
</div>

<!-- Screen B: Connect Your First Agent -->
<div class="erth-overlay" id="erthFirstAgentScreen" role="dialog" aria-modal="true">
  <div class="erth-top">
    <div style="display:flex;align-items:center;gap:8px">
      <span style="font-size:13px;font-weight:700;color:#6EE7B7;letter-spacing:.08em">ERTH</span>
      <span class="erth-user-pill" id="erthUserPill" style="display:none"></span>
    </div>
    <div class="erth-top-actions">
      <button class="erth-lang-btn" id="erthLangToggleB" type="button"></button>
      <button class="erth-skip-btn" id="erthLogoutBtn" type="button" style="display:none"></button>
      <button class="erth-skip-btn" id="erthSkipTopBtn" type="button"></button>
    </div>
  </div>
  <div class="erth-first-wrap">
    <div class="erth-bubble-head">
      <div class="erth-mascot-bubble"><img src="/static/dome.svg" alt="ERTH" style="width:100%;height:100%;object-fit:cover;border-radius:20px"></div>
      <h2 class="erth-first-title" id="erthFirstTitle"></h2>
      <p class="erth-first-sub" id="erthFirstSub"></p>
    </div>

    <!-- Cloud Card -->
    <section class="erth-card cloud" id="erthCloudCard">
      <div class="erth-card-head">
        <div class="erth-card-ico">${CLOUD_ICON_SVG}</div>
        <div>
          <h3 class="erth-card-title" id="erthCloudTitle"></h3>
          <p class="erth-card-sub" id="erthCloudSub"></p>
        </div>
      </div>
      <div class="erth-grid" id="erthCloudGrid"></div>
      <button class="erth-dashed-btn" id="erthCustomCloudBtn" type="button">
        ${LINK_ICON_SVG} <span id="erthCustomCloudTxt"></span>
      </button>
    </section>

    <!-- Local Computer Card -->
    <section class="erth-card local" id="erthLocalCard">
      <div class="erth-card-head">
        <div class="erth-card-ico">${DESKTOP_ICON_SVG}</div>
        <div>
          <h3 class="erth-card-title" id="erthLocalTitle"></h3>
          <p class="erth-card-sub" id="erthLocalSub"></p>
        </div>
      </div>
      <div class="erth-grid" id="erthLocalGrid"></div>
      <button class="erth-dashed-btn" id="erthCustomLocalBtn" type="button">
        ${LINK_ICON_SVG} <span id="erthCustomLocalTxt"></span>
      </button>
    </section>

    <button class="erth-footer-skip" id="erthSkipBottomBtn" type="button"></button>
  </div>
</div>

<section id="linkScreen" class="erth-overlay" dir="rtl" aria-labelledby="linkTitle">
  <main>
    <button id="pairBack" aria-label="رجوع">→</button>
    <section id="desktopLink">
     <button id="desktopLater">لاحقًا</button>
     <div class="laptop"><img src="/static/dome.svg" width="65" alt=""><b>ERTH Desktop</b><a href="/download" target="_blank">Download</a></div>
     <h2 id="deskTitle"></h2><p>يمكنك فتح هذا الرابط في متصفح كمبيوترك لتنزيل تطبيق سطح المكتب.</p>
     <div class="address"><a id="deskURL" dir="ltr" target="_blank"></a><button id="copyURL">نسخ الرابط</button></div>
     <button id="deskMail">✉ إرسال الرابط إلى بريدي</button>
     <button id="deskChange"></button><p id="deskStatus"></p>
     <button id="directLocal">فتح رفيق الجسر المحلي وتفاصيل CLI</button>
    </section>
    <div id="linkIcon"></div>
    <h2 id="linkTitle"></h2>
    <article>
      <div class="linkStep"><span id="sentMark">1</span><b id="sendTitle"></b></div>
      <details id="previewText"><summary>عرض الرسالة</summary><textarea readonly id="linkMessage" aria-label="رسالة الإعداد"></textarea></details>
      <div class="linkActions"><button id="copyMessage">نسخ الرسالة مرة أخرى</button><button id="shareMessage">مشاركة</button><button id="pairHelp">؟</button></div>
      <aside id="linkHint"></aside>
      <a id="companion" target="_blank" rel="noopener" hidden>فتح رفيق سطح المكتب</a>
      <details id="cliInfo" hidden><summary>تفاصيل CLI والتثبيت</summary><div id="cliSteps"></div></details>
      <hr>
      <div class="linkStep"><span id="inboxMark">2</span><b id="keyTitle"></b></div>
      <button id="copyKey">نسخ المفتاح</button>
      <div id="linkState" role="status"></div>
      <div id="linkFeedback" role="alert"></div>
      <button id="changeAgent"></button>
      <button id="revokeKey" hidden>إلغاء المفتاح</button>
    </article>
    <button id="later">الربط لاحقًا</button>
  </main>
</section>

<!-- Custom Agent Modal -->
<div class="erth-modal-bg" id="erthCustomModal">
  <div class="erth-modal">
    <h3 id="erthCustomTitle"></h3>
    <label style="font-size:12px;color:#CBD5E1" id="erthCustomNameLbl"></label>
    <input class="erth-input" id="erthCustomNameInput" placeholder="مثال: مهندس الواجهات أو MyAgent">
    <label style="font-size:12px;color:#CBD5E1" id="erthCustomCatLbl"></label>
    <select class="erth-input" id="erthCustomCatSelect">
      <option value="cloud">سحابة — ربط مباشر هنا</option>
      <option value="local">على كمبيوترك — ربط محلي</option>
      <option value="api">API Key</option>
    </select>
    <div id="erthCustomNotice"></div>
    <div class="erth-modal-actions">
      <button class="erth-btn-sm" id="erthCustomCloseBtn" type="button"></button>
      <button class="erth-btn-sm accent" id="erthCustomSaveBtn" type="button"></button>
    </div>
  </div>
</div>

<!-- Google OAuth Setup Guide Modal -->
<div class="erth-modal-bg" id="erthGoogleModal">
  <div class="erth-modal">
    <h3 id="erthGoogleModalTitle"></h3>
    <p id="erthGoogleModalDesc"></p>
    <div id="erthGoogleSteps" class="erth-alert warn"></div>
    <div class="erth-modal-actions">
      <button class="erth-btn-sm" id="erthGoogleCloseBtn" type="button"></button>
    </div>
  </div>
</div>

<!-- Legal (Terms / Privacy) Modal -->
<div class="erth-modal-bg" id="erthLegalModal">
  <div class="erth-modal">
    <h3 id="erthLegalTitle"></h3>
    <div id="erthLegalBody" style="font-size:12.5px;line-height:1.8;color:#CBD5E1"></div>
    <div class="erth-modal-actions">
      <button class="erth-btn-sm accent" id="erthLegalCloseBtn" type="button"></button>
    </div>
  </div>
</div>
`;
    document.body.insertAdjacentHTML('beforeend', html);
    bindEvents();
  }

  function applyLang() {
    document.documentElement.lang = LANG;
    document.documentElement.dir = LANG === 'ar' ? 'rtl' : 'ltr';
    localStorage.setItem('erth_lang', LANG);

    q('erthLangToggleA').textContent = '🌐 ' + t('langBtn');
    q('erthLangToggleB').textContent = '🌐 ' + t('langBtn');
    q('erthAuthSub').textContent = t('authSub');
    q('erthEmailBtnTxt').textContent = t('btnEmail');
    q('erthGoogleBtnTxt').textContent = t('btnGoogle');
    q('erthEmailLabel').textContent = t('emailLabel');
    q('erthEmailSendBtn').textContent = t('emailSend');
    q('erthCodeInput').placeholder = t('codePlaceholder');
    q('erthVerifyBtn').textContent = t('verifyBtn');
    q('erthLegalPrefix').textContent = t('legalPrefix');
    q('erthTermsLink').textContent = t('terms');
    q('erthLegalAnd').textContent = t('legalAnd');
    q('erthPrivacyLink').textContent = t('privacy');

    q('erthFirstTitle').textContent = t('firstTitle');
    q('erthFirstSub').textContent = t('firstSub');
    q('erthCloudTitle').textContent = t('cloudTitle');
    q('erthCloudSub').textContent = t('cloudSub');
    q('erthLocalTitle').textContent = t('localTitle');
    q('erthLocalSub').textContent = t('localSub');
    q('erthCustomCloudTxt').textContent = t('customBtn');
    q('erthCustomLocalTxt').textContent = t('customBtn');
    q('erthSkipTopBtn').textContent = t('enterApp');
    q('erthSkipBottomBtn').textContent = t('skipLater');
    q('erthLogoutBtn').textContent = t('logout');

    q('erthCustomTitle').textContent = t('customTitle');
    q('erthCustomNameLbl').textContent = t('customName');
    q('erthCustomCatLbl').textContent = t('customCat');
    q('erthCustomSaveBtn').textContent = t('customSave');
    q('erthCustomCloseBtn').textContent = t('close');
    q('erthGoogleModalTitle').textContent = t('googleTitle');
    q('erthGoogleModalDesc').textContent = t('googleDesc');
    q('erthGoogleCloseBtn').textContent = t('close');
    q('erthLegalCloseBtn').textContent = t('close');

    renderCatalog();
  }

  function tileInitials(label) {
    const clean = String(label || 'AG').replace(/[^\w\u0600-\u06FF ]/g, '').trim();
    const parts = clean.split(/\s+/);
    if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase();
    return clean.slice(0, 2).toUpperCase();
  }

  function renderCatalog() {
    const cg = q('erthCloudGrid');
    const lg = q('erthLocalGrid');
    if (!cg || !lg) return;

    const customCloud = (CATALOG.custom || []).filter(x => x.category === 'cloud');
    const customLocal = (CATALOG.custom || []).filter(x => x.category === 'local');
    const allCloud = [...(CATALOG.cloud || []), ...customCloud];
    const allLocal = [...(CATALOG.local || []), ...customLocal];

    const cloudShown = CLOUD_EXPANDED ? allCloud : allCloud.slice(0, CATALOG.cloud_collapsed || 4);
    cg.innerHTML = cloudShown.map(a => {
      const st = a.connected ? 'ok' : (a.bridge_status === 'waiting' ? 'wait' : 'off');
      const stTxt = a.connected ? t('connected') : t('waiting');
      return `<button type="button" class="erth-tile" data-cloud-id="${a.id}" data-label="${esc(a.label)}">
        <div class="erth-tile-top">
          <div class="erth-tile-badge" style="background:${a.color || '#6366F1'}">${esc(tileInitials(a.label))}</div>
          <span class="erth-status-pill ${st}">${stTxt}</span>
        </div>
        <div class="erth-tile-name" dir="auto">${esc(a.label)}</div>
        <div class="erth-tile-meta">${t('cloudTag')}</div>
      </button>`;
    }).join('') + `<button type="button" class="erth-more-btn" id="erthCloudMoreBtn">${CLOUD_EXPANDED ? t('less') : t('more')}</button>`;

    const localShown = LOCAL_EXPANDED ? allLocal : allLocal.slice(0, CATALOG.local_collapsed || 8);
    lg.innerHTML = localShown.map(a => {
      const isInst = Boolean(a.installed);
      const st = a.connected || isInst ? 'ok' : 'off';
      const stTxt = window.ERTH_OFFLINE ? t('localTag') : a.connected ? t('connected') : a.category === 'local' && !a.cmd ? t('waiting') : (isInst ? t('installed') : t('notInstalled'));
      return `<button type="button" class="erth-tile" data-local-id="${a.id}">
        <div class="erth-tile-top">
          <div class="erth-tile-badge" style="background:${a.color || '#8B5CF6'}">${esc(tileInitials(a.label))}</div>
          <span class="erth-status-pill ${st}">${stTxt}</span>
        </div>
        <div class="erth-tile-name" dir="auto">${esc(a.label)}</div>
        <div class="erth-tile-meta">${a.cmd ? `CLI: ${a.cmd}` : t('localTag')}</div>
      </button>`;
    }).join('') + `<button type="button" class="erth-more-btn" id="erthLocalMoreBtn">${LOCAL_EXPANDED ? t('less') : t('more')}</button>`;

    q('erthCloudMoreBtn')?.addEventListener('click', () => { CLOUD_EXPANDED = !CLOUD_EXPANDED; renderCatalog(); });
    q('erthLocalMoreBtn')?.addEventListener('click', () => { LOCAL_EXPANDED = !LOCAL_EXPANDED; renderCatalog(); });

    cg.querySelectorAll('[data-cloud-id]').forEach(btn => {
      btn.addEventListener('click', () => openCloudPairing(btn.dataset.cloudId, btn.dataset.label));
    });
    lg.querySelectorAll('[data-local-id]').forEach(btn => {
      const agent = allLocal.find(x => x.id === btn.dataset.localId);
      btn.addEventListener('click', () => openCloudPairing(agent.id));
    });
  }

  async function refreshCatalog() {
    if (window.ERTH_OFFLINE) {
      CATALOG = window.ERTH_OFFLINE;
      renderCatalog();
      return;
    }
    try {
      const r = await fetch('/api/agents/catalog');
      const j = await r.json();
      if (j.ok) {
        CATALOG = j;
        renderCatalog();
      }
    } catch (_) {}
  }

  let linkEpoch = 0;
  async function openCloudPairing(agentId) {
    const epoch = ++linkEpoch;
    clearInterval(PAIR_POLL_TIMER);
    const current = () => epoch === linkEpoch;
    const feedback = msg => { if (current()) q('linkFeedback').textContent = msg; };
    const call = async action => {
      const res = await fetch('/api/link/' + action, {
        method:'POST', headers:{'Content-Type':'application/json'},
        body:JSON.stringify({agent_id:agentId})
      });
      const data = await res.json();
      if (!res.ok) throw Error(data.error);
      return data;
    };
    let data;
    try { data = await call('prepare'); }
    catch (e) { if(current()) alert(e.message); return; }
    if (!current()) return;
    const label = data.label.replace(" (CLI)","");
    const mark = (id, done, number) => {
      q(id).classList.toggle('done', done);
      q(id).textContent = done ? '✓' : number;
    };
    const display = d => {
      if (!current()) return;
      mark('inboxMark', !!d.connected, 2);
      q('linkState').textContent = d.connected
        ? ['متصل', d.intro, d.every && 'كل ' + d.every + ' دقائق'].filter(Boolean).join(' · ')
        : 'في انتظار الربط';
      q('revokeKey').hidden = !d.bridge_status;
      q('copyKey').hidden = !!d.connected;
    };
    q('linkIcon').textContent = tileInitials(label);
    q('linkIcon').style.backgroundColor = data.color;
    const two=['muse','instinct'].includes(agentId);
    const manus=['manus','manus_cue'].includes(agentId);
    const general=!two&&!manus&&!data.local;
    const screen=q('linkScreen');
    screen.classList.toggle('desktopPair',data.local && CATALOG.local.some(a=>a.id===agentId));
    screen.classList.toggle('generic',general);
    screen.classList.toggle('single',!two);
    q('previewText').open=false;
    q('linkTitle').textContent=two?'ربط '+label+' في خطوتين':general?'انسخ هذا وأرسله إلى وكيلك'+ (CATALOG.custom?.some(a=>a.id===agentId)?" · "+label:""):'انسخ هذا وأرسله إلى '+label;
    q('sendTitle').textContent=two?'إرسال هذه الرسالة في محادثة جديدة مع '+label:label+' · يمكنك نسخه ثم إرساله إلى وكيلك.';
    q('copyMessage').textContent=two?'نسخ الرسالة وفتح '+label:'نسخ';
    q('copyMessage').classList.remove('copied');
    q('linkMessage').value=data.message;
    q('linkMessage').scrollTop=0;
    q('keyTitle').textContent=two?'فتح البطاقة التي يرسلها '+label+' ولصق المفتاح فيها':'انسخ المفتاح منفصلًا إلى خزنة الوكيل فقط';
    q('changeAgent').textContent=general?'تريد الاختيار من القائمة؟ تغيير':'لست '+label+'؟ تغيير';
    q('deskChange').textContent=q('changeAgent').textContent;
    q('deskTitle').textContent='ربط '+label+' في تطبيق ERTH لسطح المكتب';
    const url=location.origin+'/download';
    q('deskURL').href=q('deskURL').textContent=url;
    const note=s=>q('deskStatus').textContent=s;
    note('يلزم تشغيل الخادم على الكمبيوتر. 127.0.0.1 يعمل على الجهاز نفسه فقط.');
    q('copyURL').onclick=async()=>{try{await navigator.clipboard.writeText(url);note('تم نسخ الرابط')}catch{note('تعذر النسخ التلقائي. انسخ العنوان يدويًا.')}};
    q('deskMail').onclick=async()=>{
      try{
        const d=await(await fetch('/api/desktop/email',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'})).json();
        note(d.message||d.error)
      }catch{note('تعذر الاتصال بالخادم')}
    };
    q('deskChange').onclick=q('pairBack').onclick=()=>q('changeAgent').click();
    q('desktopLater').onclick=()=>q('later').click();
    q('directLocal').onclick=()=>screen.classList.remove('desktopPair');
    q('pairHelp').onclick=()=>feedback('يجب أن يكون وكيلك قادرًا على تشغيل الأكواد أو إرسال طلبات الويب. استخدم خزنة الوكيل للمفتاح.');
    q('linkHint').textContent = data.local
      ? (data.installed ? 'CLI متاح على الجهاز · ' + data.cmd : 'استخدم رفيق سطح المكتب على نفس الجهاز · لا يوجد CLI مكتشف')
      : 'الوكيل السحابي لا يصل إلى 127.0.0.1. اضبط نفق HTTPS في الربط والنماذج.';
    if(manus)q('linkHint').textContent='يُعد '+label+' نفسه وفق هذه الرسالة، ولا حاجة إلى ملء أي شيء.';
    if(general)q('linkHint').textContent='يجب أن يكون وكيلك قادرًا على تشغيل الأكواد أو إرسال طلبات الويب.';
    q('companion').hidden = !data.local;
    if(two)q('pairHelp').onclick=()=>{
      const url=prompt('رابط HTTPS لمحادثتك مع '+label+' على هذا الجهاز. لا تُدخل أسرارًا.',localStorage.getItem('erth_open_'+agentId)||'');
      if(url===null)return;
      if(!url)return localStorage.removeItem('erth_open_'+agentId);
      try{
        const v=new URL(url);
        if(v.protocol!=='https:'||v.username||v.password||v.search||v.hash)throw Error();
        localStorage.setItem('erth_open_'+agentId,v.href);
        feedback('تم حفظ الرابط محليًا')
      }catch{feedback('أدخل رابط HTTPS دون معاملات أو كلمة مرور')}
    };
    q('companion').href = data.base + '/static/companion.html?agent=' + encodeURIComponent(agentId);
    const cli = CATALOG.local.find(item => item.id === agentId);
    q('cliInfo').hidden = !cli;
    q('cliSteps').textContent = cli?.path || cli?.install_steps_ar || '';
    mark('sentMark', false, 1);
    feedback('');
    display(data);
    q('linkScreen').classList.add('open'); screen.scrollTop=0;
    function leave() {
      ++linkEpoch;
      clearInterval(PAIR_POLL_TIMER);
      q('linkScreen').classList.remove('open');
      window.pollRoster?.();
    }
    q('changeAgent').onclick = () => { leave(); openFirstAgent(); };
    q('later').onclick = () => { leave(); q('erthSkipBottomBtn').click(); };
    async function send(share) {
      try {
        if (share) await navigator.share({text:data.message});
        else await navigator.clipboard.writeText(data.message);
        if (!current()) return;
        if(!share){
          mark('sentMark', true, 1);
          q('copyMessage').classList.add('copied');
          if(two){
            const address=localStorage.getItem('erth_open_'+agentId);
            if(address)window.open(address,'_blank','noopener,noreferrer');
            else return feedback('نُسخت الرسالة. افتح '+label+' يدويًا أو اضبط رابط محادثتك من زر ؟');
          }
        }
        feedback('');
      } catch (_) { feedback(share ? 'لم تتم المشاركة. جرّب النسخ.' : 'تعذر النسخ. استخدم HTTPS أو localhost واسمح بالحافظة.'); }
    }
    q('copyMessage').onclick = () => send(false);
    q('shareMessage').onclick = () => send(true);
    q('copyKey').onclick = async () => {
      if (!navigator.clipboard) return feedback('استخدم HTTPS أو localhost للنسخ الآمن.');
      if (!q('revokeKey').hidden && !confirm('إنشاء مفتاح جديد يلغي المفتاح السابق. متابعة؟')) return;
      q('copyKey').disabled = true;
      try {
        const {key} = await call('issue');
        if (!current()) return;
        q('revokeKey').hidden = false;
        await navigator.clipboard.writeText(key);
        feedback('تم النسخ. استخدم خزنة الوكيل فقط.');
      } catch (_) { feedback('تعذر النسخ. تحقق من صلاحية الحافظة وأعد المحاولة.'); }
      finally { q('copyKey').disabled = false; }
    };
    q('revokeKey').onclick = async () => {
      if (!confirm('إلغاء مفتاح هذا الوكيل؟')) return;
      try { await call('revoke'); display({}); feedback('تم إلغاء المفتاح'); }
      catch (e) { feedback(e.message); }
    };
    PAIR_POLL_TIMER = setInterval(async () => {
      try { display(await call('prepare')); }
      catch (_) { display({}); feedback('تعذّر التحقق من الجسر'); }
    }, 2000);
  }

  function openCustomModal(cat) {
    CUSTOM_CAT = cat;
    q('erthCustomCatSelect').value = cat;
    q('erthCustomNameInput').value = '';
    q('erthCustomNotice').innerHTML = '';
    q('erthCustomModal').classList.add('open');
  }

  function showLegal(kind) {
    const isTerms = kind === 'terms';
    q('erthLegalTitle').textContent = isTerms ? t('terms') : t('privacy');
    q('erthLegalBody').innerHTML = isTerms
      ? `<p><b>ERTH</b> هو تطبيق مكتب فني محلي يعمل بالكامل على جهازك.</p><ul style="padding-inline-start:18px;margin:8px 0"><li>الوكلاء السحابيون يتصلون عبر جسر محلي ولا يُظهر التطبيق حالة «متصل» إلا بعد أول قراءة موثّقة لصندوق الوارد.</li><li>الوكلاء المحليون يُستدعون عبر PATH أو رفيق سطح المكتب وتُعرض أي أخطاء بوضوح.</li><li>أنت المسؤول عن مفاتيح API الخاصة بك وحفظها داخل ملف <code>.env</code> المحلي.</li></ul>`
      : `<p><b>سياسة الخصوصية لتطبيق ERTH المحلي:</b></p><ul style="padding-inline-start:18px;margin:8px 0"><li>جميع ملفات اللوحات والتقارير والـ sessions تُخزّن محليًا على جهازك فقط.</li><li>مفاتيح API لا تُرسل لأي جهة غير المزوّد الذي اخترته، ولا تُطبع كاملة في الشات أو السجلات.</li><li>لا توجد أي إعلانات أو تتبع خارجي في هذا التطبيق.</li></ul>`;
    q('erthLegalModal').classList.add('open');
  }

  function bindEvents() {
    q('erthLangToggleA').addEventListener('click', () => { LANG = LANG === 'ar' ? 'en' : 'ar'; applyLang(); });
    q('erthLangToggleB').addEventListener('click', () => { LANG = LANG === 'ar' ? 'en' : 'ar'; applyLang(); });

    q('erthEmailToggleBtn').addEventListener('click', () => {
      q('erthEmailBox').classList.toggle('open');
      q('erthEmailInput').focus();
    });

    q('erthEmailSendBtn').addEventListener('click', async () => {
      const email = q('erthEmailInput').value.trim();
      const notice = q('erthEmailNotice');
      notice.innerHTML = '';
      try {
        const r = await fetch('/api/auth/email/request', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email }),
        });
        const j = await r.json();
        if (!j.ok) {
          notice.innerHTML = `<div class="erth-alert err">${j.error || 'خطأ'}</div>`;
          return;
        }
        if (j.smtp_sent) {
          notice.innerHTML = `<div class="erth-alert">${j.message}</div>`;
        } else {
          notice.innerHTML = `<div class="erth-alert warn">${j.message}<br>كود التحقق المحلي: <b style="font-size:15px;letter-spacing:.15em">${j.local_code}</b></div>`;
        }
        if(j.local_mode && j.magic_link){
          const magic=document.createElement('a');
          magic.href='/api/auth/magic'+new URL(j.magic_link).search;
          magic.textContent='فتح رابط الدخول المحلي';
          magic.style='display:block;color:#9ee7ff;min-height:44px';
          notice.append(magic);
        }
        q('erthCodeStep').style.display = 'flex';
        q('erthCodeInput').focus();
      } catch (e) {
        notice.innerHTML = `<div class="erth-alert err">${e}</div>`;
      }
    });

    q('erthVerifyBtn').addEventListener('click', async () => {
      const email = q('erthEmailInput').value.trim();
      const code = q('erthCodeInput').value.trim();
      const notice = q('erthEmailNotice');
      try {
        const r = await fetch('/api/auth/email/verify', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email, code }),
        });
        const j = await r.json();
        if (!j.ok) {
          notice.innerHTML = `<div class="erth-alert err">${j.error || 'رمز غير صحيح'}</div>`;
          return;
        }
        AUTH_USER = j.user;
        q('erthAuthScreen').classList.remove('open');
        localStorage.setItem('erth_onboarding_done','1'); window.peopleHome();
      } catch (e) {
        notice.innerHTML = `<div class="erth-alert err">${e}</div>`;
      }
    });

    q('erthGoogleBtn').addEventListener('click', async () => {
      try {
        const r = await fetch('/api/auth/google/status');
        const j = await r.json();
        if (j.configured) {
          window.location.href = '/api/auth/google/start';
          return;
        }
        const steps = LANG === 'ar' ? (j.setup_steps_ar || []) : (j.setup_steps_en || []);
        q('erthGoogleSteps').innerHTML = steps.map((s, i) => `<div>${i + 1}) ${s}</div>`).join('');
        q('erthGoogleModal').classList.add('open');
      } catch (e) {
        q('erthGoogleSteps').textContent = String(e);
        q('erthGoogleModal').classList.add('open');
      }
    });

    q('erthTermsLink').addEventListener('click', () => showLegal('terms'));
    q('erthPrivacyLink').addEventListener('click', () => showLegal('privacy'));
    q('erthLegalCloseBtn').addEventListener('click', () => q('erthLegalModal').classList.remove('open'));
    q('erthGoogleCloseBtn').addEventListener('click', () => q('erthGoogleModal').classList.remove('open'));

    q('erthCustomCloudBtn').addEventListener('click', () => openCustomModal('cloud'));
    q('erthCustomLocalBtn').addEventListener('click', () => openCustomModal('local'));
    q('erthCustomCloseBtn').addEventListener('click', () => q('erthCustomModal').classList.remove('open'));
    q('erthCustomSaveBtn').addEventListener('click', async () => {
      const label = q('erthCustomNameInput').value.trim();
      const category = q('erthCustomCatSelect').value;
      const notice = q('erthCustomNotice');
      if (!label) {
        notice.innerHTML = `<div class="erth-alert err">يرجى إدخال اسم الوكيل.</div>`;
        return;
      }
      try {
        const r = await fetch('/api/config/custom_agent', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ label, category }),
        });
        const j = await r.json();
        if (!j.ok) {
          notice.innerHTML = `<div class="erth-alert err">${j.error || 'خطأ'}</div>`;
          return;
        }
        q('erthCustomModal').classList.remove('open');
        await refreshCatalog();
        if (typeof window.pollRoster === 'function') window.pollRoster();
        if (category === 'cloud' || category === 'local') {
          openCloudPairing(j.agent.id, j.agent.label);
        }
      } catch (e) {
        notice.innerHTML = `<div class="erth-alert err">${e}</div>`;
      }
    });


    const skip = () => {
      localStorage.setItem('erth_onboarding_done', '1');
      q('erthFirstAgentScreen').classList.remove('open');
      if(!document.querySelector('#social')?.hidden)window.peopleHome();
    };
    q('erthSkipTopBtn').addEventListener('click', skip);
    q('erthSkipBottomBtn').addEventListener('click', skip);

    q('erthLogoutBtn').addEventListener('click', async () => {
      await fetch('/api/auth/logout', { method: 'POST' });
      AUTH_USER = null;
      localStorage.removeItem('erth_onboarding_done');
      q('erthFirstAgentScreen').classList.remove('open');
      openAuth();
    });
  }

  function openAuth() {
    injectDOM();
    applyLang();
    q('erthFirstAgentScreen').classList.remove('open');
    q('erthAuthScreen').classList.add('open');
  }

  async function openFirstAgent() {
    injectDOM();
    applyLang();
    q('erthAuthScreen').classList.remove('open');
    if (AUTH_USER && AUTH_USER.email) {
      q('erthUserPill').textContent = AUTH_USER.email;
      q('erthUserPill').style.display = 'inline-block';
      q('erthLogoutBtn').style.display = 'inline-block';
    } else {
      q('erthUserPill').style.display = 'none';
      q('erthLogoutBtn').style.display = 'none';
    }
    q('erthFirstAgentScreen').classList.add('open');
    await refreshCatalog();
  }

  // Expose API so top header button or tests can open any screen directly
  window.ERTH = {
    openAuth,
    openFirstAgent, openCloudPairing,
    openCustomModal,
    refreshCatalog,
    expandCloud: (v = true) => { CLOUD_EXPANDED = v; renderCatalog(); },
    expandLocal: (v = true) => { LOCAL_EXPANDED = v; renderCatalog(); },
    setLang: (l) => { LANG = l === 'en' ? 'en' : 'ar'; applyLang(); },
  };

  window.addEventListener('DOMContentLoaded', async () => {
    injectDOM();
    applyLang();
    if (window.ERTH_OFFLINE) {
      const browse = document.createElement('button');
      browse.className = 'erth-btn-secondary';
      browse.textContent = 'استعراض الوكلاء على الجهاز';
      browse.onclick = openFirstAgent;
      document.querySelector('.erth-auth-btns').append(browse);
      document.addEventListener('click', e => {
        if (e.target.closest('[data-local-id],[data-cloud-id],#erthGoogleBtn,#erthEmailToggleBtn,#erthEmailSendBtn,#erthCustomCloudBtn,#erthCustomLocalBtn,#erthSkipTopBtn,#erthSkipBottomBtn')) {
          e.stopPropagation();
          window.connectOffice();
        }
      }, true);
      openAuth();
      return;
    }
    // Add compact "ربط وكيل / الدخول" button inside main topbar
    const kpis = document.querySelector('header.topbar .theme-dots');
    if (kpis && !q('erthHdrOpenBtn')) {
      const btn = document.createElement('button');
      btn.id = 'erthHdrOpenBtn';
      btn.className = 'erth-hdr-btn';
      btn.type = 'button';
      btn.textContent = 'ERTH · ربط وكيل';
      btn.onclick = () => openFirstAgent();
      kpis.parentNode.insertBefore(btn, kpis);
    }

    try {
      const r = await fetch('/api/auth/me');
      const j = await r.json();
      AUTH_USER = j.authenticated ? j.user : null;
    } catch (_) {}

    const params = new URLSearchParams(window.location.search);
    if (params.get('screen') === 'auth') {
      openAuth();
    } else if (params.get('screen') === 'first_agent' || params.get('welcome') === '1') {
      openFirstAgent();
    } else if (!AUTH_USER && !localStorage.getItem('erth_onboarding_done')) {
      openAuth();
    } else if(params.get('screen')!=='office') {
      window.peopleHome();
    }
  });
})();

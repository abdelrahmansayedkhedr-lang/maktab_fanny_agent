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
      langBtn: 'EN',
      authSub: 'وكلاء ذكاء اصطناعي شخصيون مختلفون، في محادثة جماعية واحدة',
      btnEmail: 'المتابعة بالبريد الإلكتروني',
      btnGoogle: 'المتابعة باستخدام Google',
      emailLabel: 'أدخل بريدك الإلكتروني لإرسال كود التحقق (6 أرقام) أو رابط سحري:',
      emailSend: 'إرسال كود التحقق',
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
      pairTitle: 'ربط سحابي حقيقي',
      pairCopyAr: 'نسخ الرسالة (عربي)',
      pairCopyEn: 'نسخ الرسالة (EN)',
      pairWaiting: 'في انتظار الربط — بانتظار أول نبضة Heartbeat حقيقية من الوكيل.',
      pairConnected: 'متصل ✓ وصلت نبضة حقيقية من الوكيل.',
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
      langBtn: 'عربي',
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
      pairTitle: 'Real Cloud Pairing',
      pairCopyAr: 'Copy Message (AR)',
      pairCopyEn: 'Copy Message (EN)',
      pairWaiting: 'Waiting for a real heartbeat from the agent… Status stays waiting until received.',
      pairConnected: 'Connected ✓ Real heartbeat received from the agent.',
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
  let ACTIVE_PAIR_MSG = { ar: '', en: '' };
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
      <img src="/static/erth_logo_pro.jpg" alt="ERTH" class="erth-brand-mini">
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
        <img src="/static/erth_logo_pro.jpg" alt="ERTH Brand Logo" class="erth-logo-img">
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
        <div class="erth-email-box" id="erthEmailBox">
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
      <div class="erth-mascot-bubble"><img src="/static/erth_logo_pro.jpg" alt="ERTH" style="width:100%;height:100%;object-fit:cover;border-radius:20px"></div>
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

<!-- Cloud Pairing Modal -->
<div class="erth-modal-bg" id="erthPairModal">
  <div class="erth-modal">
    <h3 id="erthPairModalTitle"></h3>
    <div id="erthPairStatusAlert" class="erth-alert warn"></div>
    <div class="erth-code-box">
      <span class="erth-code-val" id="erthPairCodeVal">----</span>
      <button class="erth-btn-sm accent" id="erthPairCopyCodeBtn" type="button">نسخ الكود</button>
    </div>
    <div id="erthPairTunnelWarn" class="erth-alert warn" style="display:none"></div>
    <textarea class="erth-textarea" id="erthPairMessage" readonly></textarea>
    <div class="erth-modal-actions">
      <button class="erth-btn-sm" id="erthPairCopyArBtn" type="button"></button>
      <button class="erth-btn-sm" id="erthPairCopyEnBtn" type="button"></button>
      <button class="erth-btn-sm" id="erthPairCloseBtn" type="button"></button>
    </div>
  </div>
</div>

<!-- Local Agent Modal -->
<div class="erth-modal-bg" id="erthLocalModal">
  <div class="erth-modal">
    <h3 id="erthLocalModalTitle"></h3>
    <div id="erthLocalModalBody" style="font-size:12.5px;line-height:1.7;color:#CBD5E1"></div>
    <div class="erth-modal-actions">
      <button class="erth-btn-sm accent" id="erthLocalBridgeBtn" type="button">إنشاء كود ربط عبر الجسر</button>
      <button class="erth-btn-sm" id="erthLocalCloseBtn" type="button"></button>
    </div>
  </div>
</div>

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

    q('erthPairCopyArBtn').textContent = t('pairCopyAr');
    q('erthPairCopyEnBtn').textContent = t('pairCopyEn');
    q('erthPairCloseBtn').textContent = t('close');
    q('erthLocalCloseBtn').textContent = t('close');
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
      return `<button type="button" class="erth-tile" data-cloud-id="${a.id}" data-label="${a.label}">
        <div class="erth-tile-top">
          <div class="erth-tile-badge" style="background:${a.color || '#6366F1'}">${tileInitials(a.label)}</div>
          <span class="erth-status-pill ${st}">${stTxt}</span>
        </div>
        <div class="erth-tile-name">${a.label}</div>
        <div class="erth-tile-meta">${t('cloudTag')}</div>
      </button>`;
    }).join('') + `<button type="button" class="erth-more-btn" id="erthCloudMoreBtn">${CLOUD_EXPANDED ? t('less') : t('more')}</button>`;

    const localShown = LOCAL_EXPANDED ? allLocal : allLocal.slice(0, CATALOG.local_collapsed || 8);
    lg.innerHTML = localShown.map(a => {
      const isInst = Boolean(a.installed);
      const st = isInst ? 'ok' : 'off';
      const stTxt = a.category === 'local' && !a.cmd ? t('waiting') : (isInst ? t('installed') : t('notInstalled'));
      return `<button type="button" class="erth-tile" data-local-id="${a.id}">
        <div class="erth-tile-top">
          <div class="erth-tile-badge" style="background:${a.color || '#8B5CF6'}">${tileInitials(a.label)}</div>
          <span class="erth-status-pill ${st}">${stTxt}</span>
        </div>
        <div class="erth-tile-name">${a.label}</div>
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
      btn.addEventListener('click', () => openLocalDetail(agent));
    });
  }

  async function refreshCatalog() {
    try {
      const r = await fetch('/api/agents/catalog');
      const j = await r.json();
      if (j.ok) {
        CATALOG = j;
        renderCatalog();
      }
    } catch (_) {}
  }

  async function openCloudPairing(agentId, label) {
    if (PAIR_POLL_TIMER) { clearInterval(PAIR_POLL_TIMER); PAIR_POLL_TIMER = null; }
    q('erthPairModalTitle').textContent = `${t('pairTitle')} — ${label}`;
    q('erthPairStatusAlert').className = 'erth-alert warn';
    q('erthPairStatusAlert').textContent = t('pairWaiting');
    q('erthPairCodeVal').textContent = '…';
    q('erthPairMessage').value = '';
    q('erthPairModal').classList.add('open');

    try {
      const r = await fetch('/api/pair', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ agent_id: agentId, agent: agentId, label }),
      });
      const j = await r.json();
      if (!j.ok) {
        q('erthPairStatusAlert').className = 'erth-alert err';
        q('erthPairStatusAlert').textContent = j.error || 'تعذّر إنشاء كود الربط';
        return;
      }
      ACTIVE_PAIR_MSG = { ar: j.message_ar || '', en: j.message_en || '' };
      q('erthPairCodeVal').textContent = j.code;
      q('erthPairMessage').value = LANG === 'ar' ? ACTIVE_PAIR_MSG.ar : ACTIVE_PAIR_MSG.en;
      const tw = q('erthPairTunnelWarn');
      if (j.tunnel_needed) {
        tw.style.display = 'block';
        tw.textContent = t('tunnelWarn');
      } else {
        tw.style.display = 'none';
      }
      const code = j.code;
      PAIR_POLL_TIMER = setInterval(async () => {
        try {
          const sr = await fetch(`/bridge/${encodeURIComponent(code)}/status`);
          const sj = await sr.json();
          if (sj.ok && sj.connected) {
            q('erthPairStatusAlert').className = 'erth-alert';
            q('erthPairStatusAlert').textContent = t('pairConnected');
            clearInterval(PAIR_POLL_TIMER);
            PAIR_POLL_TIMER = null;
            refreshCatalog();
            if (typeof window.pollRoster === 'function') window.pollRoster();
          }
        } catch (_) {}
      }, 2000);
    } catch (e) {
      q('erthPairStatusAlert').className = 'erth-alert err';
      q('erthPairStatusAlert').textContent = String(e);
    }
  }

  function openLocalDetail(agent) {
    if (!agent) return;
    q('erthLocalModalTitle').textContent = agent.label;
    const body = q('erthLocalModalBody');
    if (agent.installed) {
      body.innerHTML = `<div class="erth-alert">✓ مثبّت ومكتشف فعليًا في PATH<br>الأمر: <code>${agent.cmd}</code><br>المسار: <code>${agent.path}</code></div><p style="margin-top:10px">يمكنك استدعاؤه مباشرة من الشات عبر <code>@${agent.id}</code> أو ربطه كـ«رفيق سطح مكتب» عبر الجسر المحلي بالزر أدناه.</p>`;
    } else if (agent.cmd) {
      const steps = agent.install_steps_ar || `ثبّت أداة ${agent.label} على جهازك وأضف مسارها إلى PATH.`;
      body.innerHTML = `<div class="erth-alert warn">⚠ غير مثبت على هذا الجهاز (الأمر <code>${agent.cmd}</code> غير موجود في PATH).</div><p style="margin-top:10px"><b>خطوات التثبيت والتفعيل:</b><br>${steps}</p><p style="margin-top:6px">أو اضغط الزر أدناه لإنشاء كود ربط عبر <b>تطبيق ERTH لسطح المكتب</b> على نفس الجهاز.</p>`;
    } else {
      body.innerHTML = `<div class="erth-alert">${t('localTag')}</div><p style="margin-top:10px">وكيل محلي مخصص. يمكنك إنشاء كود ربط له عبر جسر ERTH أو ضبط Webhook / مزود نموذج من تبويب «الربط والنماذج».</p>`;
    }
    q('erthLocalBridgeBtn').onclick = () => {
      q('erthLocalModal').classList.remove('open');
      openCloudPairing(agent.id, agent.label);
    };
    q('erthLocalModal').classList.add('open');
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
      ? `<p><b>ERTH</b> هو تطبيق مكتب فني محلي يعمل بالكامل على جهازك.</p><ul style="padding-inline-start:18px;margin:8px 0"><li>الوكلاء السحابيون يتصلون عبر جسر محلي ولا يُظهر التطبيق حالة «متصل» إلا بعد نبضة حقيقية.</li><li>الوكلاء المحليون يُستدعون عبر PATH الحقيقي فقط وتُعرض أي أخطاء بوضوح.</li><li>أنت المسؤول عن مفاتيح API الخاصة بك وحفظها داخل ملف <code>.env</code> المحلي.</li></ul>`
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
        openFirstAgent();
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

    q('erthPairCopyCodeBtn').addEventListener('click', () => navigator.clipboard?.writeText(q('erthPairCodeVal').textContent.trim()));
    q('erthPairCopyArBtn').addEventListener('click', () => {
      q('erthPairMessage').value = ACTIVE_PAIR_MSG.ar;
      navigator.clipboard?.writeText(ACTIVE_PAIR_MSG.ar);
    });
    q('erthPairCopyEnBtn').addEventListener('click', () => {
      q('erthPairMessage').value = ACTIVE_PAIR_MSG.en;
      navigator.clipboard?.writeText(ACTIVE_PAIR_MSG.en);
    });
    q('erthPairCloseBtn').addEventListener('click', () => {
      q('erthPairModal').classList.remove('open');
      if (PAIR_POLL_TIMER) { clearInterval(PAIR_POLL_TIMER); PAIR_POLL_TIMER = null; }
    });
    q('erthLocalCloseBtn').addEventListener('click', () => q('erthLocalModal').classList.remove('open'));

    const skip = () => {
      localStorage.setItem('erth_onboarding_done', '1');
      q('erthFirstAgentScreen').classList.remove('open');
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
    openFirstAgent,
    openCustomModal,
    refreshCatalog,
    expandCloud: (v = true) => { CLOUD_EXPANDED = v; renderCatalog(); },
    expandLocal: (v = true) => { LOCAL_EXPANDED = v; renderCatalog(); },
    setLang: (l) => { LANG = l === 'en' ? 'en' : 'ar'; applyLang(); },
  };

  window.addEventListener('DOMContentLoaded', async () => {
    injectDOM();
    applyLang();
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
    } else if (!localStorage.getItem('erth_onboarding_done')) {
      await refreshCatalog();
      if (!CATALOG.any_connected) openFirstAgent();
    }
  });
})();

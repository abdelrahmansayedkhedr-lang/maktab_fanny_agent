# ERTH — منصة المكتب الفني متعددة الوكلاء (إصدار إنتاجي نظيف)

منصة **ERTH** المحلية متعددة الوكلاء للمكتب الفني والهندسة — **بدون أي مزود Stub افتراضي أو ردود مخترعة**:
- **توثيق التصميم:** [SYSTEM_DESIGN.md](SYSTEM_DESIGN.md) و[DESIGN_SYSTEM.md](DESIGN_SYSTEM.md).
- **الربط الحقيقي للنماذج (10 مزودي HTTP حقيقيين):** Gemini, OpenRouter, OpenAI, Anthropic, Grok, DeepSeek, Groq, FreeLLM, OpenAI-Compatible, Ollama.
- **الكتالوج الموحّد (12 سحابي + 16 محلي):** جسر ربط حقيقي (`heartbeat` / `inbox` / `message` / `status`) + كشف `PATH` فعلي عبر `shutil.which`.
- **المشروع التجريبي للاختبار:** يظهر بزر صريح فقط ويمر عبر نفس مسار الحصر والمانيفست الكائني الحقيقي.
- **عزل أدوات الاختبار:** جميع ملفات `Mock` محصورة في `tools/` ومعلّمة بـ `_TEST.py` ولا تُستدعى افتراضيًا أبدًا.

## التشغيل على ويندوز
```powershell
powershell -ExecutionPolicy Bypass -File install_windows.ps1
run.bat
```
أو لوضع الموبايل (مع رمز وصول عشوائي تلقائي محفوظ في `.access_token`):
```bash
python webapp.py --lan --port 8765
```

## جدول التحقق الصريح (اتجرب هنا فعليًا / محتاج جهاز المستخدم)

| الاختبار | الحالة والنتيجة |
|---|---|
| 1. فك نظيف + venv جديد + `main.py --selftest` | ✅ اتجرب هنا: `wall_len 100.0`, `floor_area 101.06`, `openings 12.96`, `n_columns 9`, إجمالي `469732.4 ج.م` |
| 2. بدون مفتاح API → خطأ عربي واضح بلا رد مخترع | ✅ اتجرب هنا: `لا يوجد مزود مضبوط لهذا الوكيل — املأ المفتاح في تبويب الربط والنماذج` |
| 3. اختبار بروتوكول المزودين محليًا (`tools/mock_providers_server_TEST.py`) | ✅ اتجرب هنا (بروتوكول محلي فقط): Gemini ✓, OpenAI-compatible ✓, `AUTH_401` ✓ |
| 4. جسر حي (`Muse` بـ `agent_id` + وكيل عربي بـ `agent`) | ✅ اتجرب هنا ونجح (`heartbeat` ← `connected` ← `message`) |
| 5. كشف `PATH` الحقيقي للـ 16 وكيلًا محليًا | ✅ اتجرب هنا (`0/16` مثبّت داخل حاوية Linux — صادق تمامًا) |
| 6. دخول البريد (كود خاطئ 400 / صحيح 200) + Google OAuth | ✅ اتجرب هنا (`smtp_sent: false`, `google_configured: false`) |
| 7. التصديرات الكائنية (`tools/verify_exports.py`) | ✅ اتجرب هنا: `DXF INSERT=78, LINE=0`, `ATTRIB: ['16.0', '8.0']`, `IFC IFCREINFORCINGBAR=45`, `STL 78/78`, `Excel 45 صف` |
| 8. حماية LAN | ✅ اتجرب هنا: `localhost 200`, `LAN بلا رمز 401`, `LAN بالرمز 200` |
| 9. سكرين شوت حقيقية ديسكتوب وموبايل `390×844` | ✅ اتجرب هنا في `screenshots/` |
| 10. ملف `ERTH_v7_android.apk` / Android Emulator | ⚠️ غير مبني هنا: لا توجد حزم `@capacitor/android` مثبتة ولا Android Emulator في هذه البيئة (راجع `README_ANDROID_INSTALL_AR.md`) |
| ملف السلم الحقيقي `Stair(1&2)HOTEL-4thFLOOR-PART01(2).dwg` | ⚠️ غير موجود في هذه البيئة (لم يُختبر — المتوقع عند رفعه: 648 خط سلم و219 درجة و968.02م حوائط و0 درابزين) |
| تشغيل `Revit` / `AutoCAD COM` / `ASD` الفعلي | 🖥️ محتاج جهاز المستخدم (ويندوز + البرامج مثبتة) |
| إرسال SMTP حقيقي وGoogle OAuth ومفاتيح API الحية | 🔑 محتاج جهاز المستخدم (ملف `.env` بمفاتيحك) |

# تصميم النظام (SYSTEM DESIGN) — منصة ERTH

## 1. النظرة العامة والمعمارية الطبقية
تعتمد منصة **ERTH** على فصل واضح بين ثلاث طبقات مستقلة دون أي خلط في المسؤوليات:

1. **طبقة العرض (Frontend — `static/`)**:
   - ملفات HTML/CSS/JS للعرض والتفاعل فقط (`index.html`, `erth_onboarding.js`, `erth_onboarding.css`, `sw.js`, `manifest.webmanifest`, وأصول الشعار والخط `Cairo`).
   - **ممنوع** تنفيذ أي منطق حصر كميات أو تسعير أو تصدير أو قراءة DWG داخل المتصفح.
   - تعرض الحالة القادمة من الخادم فقط، وتبث الأخطاء العربية الصريحة كما هي دون إخفائها.

2. **طبقة الـ API الرفيعة (API Layer — `webapp.py`)**:
   - خادم `ThreadingHTTPServer` محلي يعمل على `127.0.0.1:8765` افتراضيًا، أو `0.0.0.0:8765` مع تفعيل `--lan` وحماية الرمز العشوائي التلقائي.
   - مسؤول فقط عن: استقبال HTTP، التحقق من الجلسة ورمز LAN، توجيه الطلبات إلى خدمات `core/`، وإرجاع JSON أو ملفات ثنائية (مع منع Path Traversal).

3. **طبقة الخدمات النقية (Backend Services — `core/`)**:
   - **ممنوع** تضمين أي HTML/CSS داخل خدمات `core/`.
   - الوحدات الأساسية:
     - `core/dxf_reader.py` & `core/dwg_convert.py`: قراءة DXF وتحويل DWG مع احترام `INSUNITS`.
     - `core/element_plan.py`: بناء **المانيفست الكائني (Element Manifest JSON)** كمصدر حقيقة واحد.
     - `core/boq.py`, `core/stair_boq.py`, `core/rebar.py`: الحصر الصافي والتسعير وحساب التسليح.
     - `core/rft_engine.py`: استوديو التسليح RFT وجدول تفريد الحديد BBS.
     - `core/exports.py`, `core/report.py`: تصدير كائني (`DXF Blocks + ATTRIB`, `IFC`, `STL`, `Excel`, `Word`, `PDF`).
     - `core/providers.py`: عملاء HTTP حقيقيون لـ 10 مزودي نماذج (Gemini, OpenRouter, OpenAI, Anthropic, Grok, DeepSeek, Groq, FreeLLM, OpenAI-Compatible, Ollama) مع مهلة زمنية وإعادة محاولة محدودة وتصنيف أخطاء عربي.
     - `core/local_agents.py`: الكتالوج الموحّد (12 سحابي + 16 محلي) وكشف `PATH` الحقيقي عبر `shutil.which` وتشغيل CLI عبر `subprocess`.
     - `core/workspace_bridge.py` يحفظ بصمات المفاتيح والرسائل ومؤشر القراءة في SQLite، ويملأ قالب `core/pair_message.txt`.
     - `core/bridge.py`: جسر الربط الخارجي (`create_pairing`, `heartbeat`, `inbox`, `message`, `status`).
     - `core/auth.py`: دخول حقيقي بالبريد (SMTP أو وضع محلي صريح) وGoogle OAuth 2.0 عبر `.env`.
     - `core/revit_bridge.py`, `core/autocad_bridge.py`, `core/asd_bridge.py`: جسور البرامج الهندسية الحقيقية على ويندوز (بدون أي Mocks في الإنتاج).
     - `core/windows_detect.py`: كشف فعلي لتطبيقات ويندوز (`Revit`, `AutoCAD`, `ASD`, `ODAFileConverter`).

## 2. مصدر الحقيقة الواحد (Object Manifest)
كل المخرجات الهندسية والرسومية تُشتق من بنية `plan` موحّدة:
- كل عنصر يمتلك: `id`, `name`, `type` (`wall`, `column`, `slab`, `stair`, `door`, `window`), `dimensions`, `material`, `host`, `layer`, `geometry`, `rebar`.
- نفس المانيفست يغذّي:
  1. معاينة `2D` و`3D` التفاعلية بالمؤشر المتحرك.
  2. حصر الكميات `BOQ` والتسعير.
  3. تصديرات `DXF (INSERT + ATTRIB, LINE=0)`, `IFC`, `STL + JSON`, `Excel BBS`, `PDF`, `Word`, و`pyRevit`.
- **قاعدة صارمة**: لا يوجد سكتش عرض منفصل؛ «المشروع التجريبي للاختبار» يُحمّل بزر صريح فقط ويمر عبر نفس مسار الكود الحقيقي تمامًا.

## 3. عقود الـ API الأساسية
| Method | Endpoint | الوظيفة |
|---|---|---|
| `GET` | `/api/auth/me` | حالة الجلسة الحالية |
| `POST` | `/api/auth/email/request` | إرسال كود 6 أرقام ورابط سحري (SMTP أو محلي صريح) |
| `POST` | `/api/auth/email/verify` | التحقق من الكود وإنشاء الجلسة |
| `GET` | `/api/auth/google/status` / `start` / `callback` | Google OAuth 2.0 حقيقي |
| `GET` | `/api/agents/catalog` | الكتالوج الموحّد (12 سحابي + 16 محلي مع كشف `PATH` فعلي) |
| `GET` | `/api/roster` | قائمة الوكلاء النشطين وحالاتهم |
| `GET` | `/api/config/connections` | حالة المزودين (المفاتيح مُقنّعة فقط + آخر اختبار) |
| `POST` | `/api/config/save` | حفظ المفاتيح في `.env` المحلي وتخصيصات الـ Tunnel |
| `POST` | `/api/config/assign` | ربط وكيل محدد بمزود وموديل معين |
| `POST` | `/api/config/test` | اختبار اتصال HTTP حقيقي بمزود مع زمن وتصنيف خطأ |
| `POST` | `/api/config/custom_agent` | إضافة وكيل مخصص (يدعم العربية) |
| `POST` | `/api/link/prepare`, `issue`, `revoke` | إدارة محلية لكل وكيل. الإصدار وحده يعيد المفتاح مرة واحدة مع منع التخزين المؤقت |
| `GET` | `/api/v1/inbox` | مصادقة Bearer وتأكيد الاتصال واستعراض الجديد منذ قراءة المجموعة |
| `GET`, `POST` | `/api/v1/groups/main/messages` | مجموعة مساحة العمل. قيد فريد على الوكيل وopKey |
| `PATCH`, `PUT` | `/api/v1/me`, `/api/v1/checkin` | النبذة ودورية التفقد التي يبلّغ عنها الوكيل |
| `GET` | `/install/{agent}.md` | دليل الوكيل |
| `POST` | `/api/pair` | توليد كود `XXXX-XXXX` (يقبل `agent` و`agent_id`) |
| `POST` | `/bridge/{code}/heartbeat` | تحديث وقت النبضة فقط |
| `GET` | `/bridge/{code}/inbox` | سحب الرسائل و`@mentions` للوكيل |
| `POST` | `/bridge/{code}/message` | نشر رد الوكيل في الشات باسمه |
| `GET` | `/bridge/{code}/status` | حالة كود الربط الحالية |
| `POST` | `/api/chat` | إرسال رسالة وتوجيهها للوكيل المربوط (خطأ عربي صريح عند غياب المزود) |
| `POST` | `/api/upload` / `/api/runfile` | رفع وتشغيل ملف DXF/DWG حقيقي |
| `POST` | `/api/demo` | تحميل «مشروع تجريبي للاختبار» صريح فقط |
| `POST` | `/api/export` | تصدير كائني (`model`, `section`, `ifc`, `stl`, `revit_pkg`) |
| `GET` | `/download/{filename}` | تحميل آمن من `output/` |
| `GET` | `/api/windows/status` | كشف تطبيقات ويندوز من `core/windows_detect.py` |
| `GET` | `/api/revit/status` / `/api/asd/status` | حالة جسور Revit وASD |

## 4. الأمان وسيناريوهات الفشل
- **المفاتيح والأسرار**: تُحفظ في `.env` على جهاز المستخدم فقط، ولا تُطبع في السجلات ولا تُعاد كاملة عبر HTTP (فقط `••••XXXX`). ملفات `.env`, `agent_assignments.json`, `.access_token`, `.erth_sessions.json` مستبعدة في `.gitignore`.
- **حماية LAN**: عند تشغيل `--lan` أو أي عنوان غير `localhost`، يُولّد رمز وصول عشوائي ويُحفظ في `.access_token`. الطلبات من `localhost` تعود `200 OK`، وأي IP آخر بدون الرمز يعود `401 Unauthorized`، وبالرمز الصحيح `200 OK`.
- **عدم ابتلاع الأخطاء**:
  - لا يوجد مزود `Stub` افتراضي؛ غياب المفتاح يعيد: `لا يوجد مزود مضبوط لهذا الوكيل — املأ المفتاح في تبويب الربط والنماذج`.
  - أخطاء HTTP تُصنّف بالعربية (`401` مفتاح غير صالح، `429` حصة منتهية، `404` موديل غير موجود، شبكة/مهلة).
  - الميزات الخاصة بويندوز تعود برسالة صادقة: `متاح فقط على ويندوز`.
- **عزل أدوات الاختبار**: جميع ملفات `Mock` محصورة داخل `tools/` ومعلّمة بلاحقة `_TEST.py` ولا تُستدعى افتراضيًا أبدًا.

## عقود مكتبة المشروع

تستخدم واجهة سطح المكتب والهاتف `static/knowledge.js` وطبقة HTTP الحالية في `webapp.py`. تحوّل `api/knowledge.py` الطلبات إلى خدمات `rag/` و`ai/` و`monitoring/`. يبقى FastAPI في backend خدمة مستقلة بعقودها السابقة. يوفر تحقق أنواع وOpenAPI وWebSocket، لكن تشغيله بدل الخادم المحلي سيغيّر الاتصال الحالي ومسارات التقارير. لم تتكرر قاعدة المعرفة فيه.

كل المسارات التالية POST JSON تحت `/api/knowledge/` وتتطلب project غير فارغ. يعيد الخادم 400 للمدخلات غير الصالحة و401 لعميل LAN بلا رمز و413 للحجم الزائد. لا تتاح عبر منفذ النفق الخاص بالوكلاء. المشروع فلتر منطقي داخل مكتب موثوق وليس حدًا أمنيًا بين مستخدمين مستقلين.

| المسار | المدخلات والنتيجة |
|---|---|
| index | file وcontent بصيغة Base64 حتى 12 MB. discipline وlevel وdate بصيغة ISO وkind من spec/price/quantity/rebar اختيارية. استبدال نفس الاسم داخل المشروع بمعاملة واحدة |
| list وremove | قائمة ملفات ببصمة وعدد المقاطع. الحذف يتطلب file |
| ask | query حتى 140 حرفًا، نفس الفلاتر، limit من 1 إلى 5، approve_rerank للموافقة الصريحة. يرجع plan وtrace_id |
| poll وcancel وresume | trace_id. الحالة queued أو running أو done أو stopped أو error. إيقاف تعاوني عند حدود العقد. النتيجة answer وsources وsteps. الاستكمال المكلف يحتاج موافقة جديدة |
| monitor وrollback | آخر 20 مهمة للمشروع ونسخ التعليمات. version يغيّر الاختيار العام للمهام التالية |
| discover وtool | اكتشاف أدوات المراجع أو استدعاء name وarguments للقراءة ضمن المشروع |

تتسلسل كتابات التصدير والجسور في عامل واحد. يطلب الإرسال إلى Revit وCAD وASD تأكيد الواجهة وترويسة X-ERTH-Approval بقيمة write. لا تُعد هذه الترويسة بديلًا للمصادقة. الأداة الخارجية تحتاج البرنامج الحقيقي. رابط التنزيل يظهر بعد إنتاج الملف. يدعم LAN نموذج POST بكوكي HttpOnly والترويسة X-Access-Token، وتبقى صيغ الاستعلام القديمة للتوافق فقط. استخدم ترويسة Bearer للوكلاء لتجنب ظهور المفتاح في سجل عنوان الطلب.

## التغييرات في 1.1

اختير Edge في وضع التطبيق مع pystray لاستعمال خادم Python نفسه في Windows. يبقى الخادم المحلي على 8765 بعد إغلاق النافذة ويعرض الرفيق إشعارات للذكر والتسليم ما دام قيد التشغيل. الخروج من الدرج ينهي الخادم. يشغّل الشات CLI عند طلبه بمهلة 300 ثانية. لا يقرأ الرفيق حسابات الخدمات الخارجية أو يضمن تشغيل جدولة لديها. للاستخدام الشبكي شغّل webapp.py مع --lan في جلسة مستقلة عن الرفيق وعلى منفذ مختلف عند الحاجة.

| المسار | الوظيفة |
|---|---|
| POST /api/people | يتطلب جلسة. عمليات list/edit/add/group/send عبر core/people.py. فحص العضوية قبل القراءة والنشر. آخر 200 رسالة للغرفة |
| GET /download وGET /api/desktop | صفحة توزيع الحزمة المصدرية وحجمها وبصمتها. الملف الثابت في /ERTH-Windows.zip |
| POST /api/desktop/email | بريد صاحب الجلسة عبر SMTP أو خطأ صريح |
| GET /api/sim/events | يُحوّل خطة التصدير لعناصر العرض. لا يعرض مثالًا إلا عند طلب source=showcase |
| GET /download/manifest | ملف العناصر بعد تصدير STL |

تُخزّن هوية المستخدم المحلية ببصمة تجمع البريد ومعرف جهاز عشوائي. لا تستخدم وضع البريد المحلي لإثبات الهوية. دردشات الأشخاص مفصولة عن مجموعة main المخصصة للوكلاء. لطلبات الوكلاء 120 طلبًا خلال 60 ثانية لكل وكيل مصرح به. المهام الجماعية محدودة بـ16 مهمة قيد الانتظار والتنفيذ وعاملين. كتابات CAD والحصر تتسلسل بعامل واحد. يعود آخر 400 سجل من رسائل الجسر عند التشغيل. نواتج النماذج العابرة لا تُحفظ في سجل الجسر تلقائيًا.

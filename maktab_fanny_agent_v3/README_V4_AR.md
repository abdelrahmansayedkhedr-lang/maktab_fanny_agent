# وكيل المكتب الفني — Maktab Fanny Studio v4 (Building 4 × Pachat × RFT)

## الجديد في v4

1. **واجهة المحاكاة الحية (طراز Building 4):**
   - مسقط أفقي 2D ملوّن مع **Event-Log Replay** (تشغيل / إيقاف / إعادة / +1 / سرعة ×1–×5 / شريط تمرير).
   - مصغّر **3D · LIVE** عائم في الزاوية + تبويب **منظور 3D** تفاعلي.
   - شريط علوي بعدّادات حية (`ELEMENTS`, `MESSAGES`, `CURRENT PASS`, `ERRORS`).
   - تبويب **مراجعة الواجهات** مع جداول `Pass 1 / Pass 2 / Pass 3`.
   - شريط جانبي دائري لـ **26 وكيل** (11+ تخصصي + BIM + Core + CLI + Cloud + مخصصين).
   - **3 ثيمات فورية:** أبيض / أزرق (Blueprint) / أسود (Dark).

2. **مركز الربط والنماذج (زي Pachat وأفضل):**
   - **11 مزود API:** `Gemini`, `OpenRouter (200+ نموذج)`, `OpenAI`, `Anthropic Claude`, `xAI Grok`, `DeepSeek`, `Groq`, `FreeLLM`, `OpenAI-Compatible`, `Ollama` محلي، و`Stub`.
   - حفظ المفاتيح محليًا داخل `.env` فقط + زر **اختبار الاتصال** لكل مزود.
   - **مصفوفة ربط مستقلة لكل وكيل** (Provider + Model + Webhook URL) + زر إضافة وكلاء مخصصين.
   - **جسر Pachat** للوكلاء السحابيين (`Muse`, `Instinct`, `hyv.`, `Cue`, `Manus`, `Grok Agent`) مع دعم رابط `HTTPS Tunnel`.
   - شات موحّد **`PROJECT CHAT`** بـ 5 أنماط تنسيق (منها **`round_table` — الكل يكلم بعض**) وأسهم تسليم **`FROM → TO`**.

3. **استوديو التسليح الإنشائي RFT + BBS (طراز EL RFT):**
   - 14 نوع عنصر (قواعد منفصلة/مشتركة/شريطية، لبشة + Drop Pits، خوازيق، أشاير، أعمدة + كانات داخلية، حوائط، كمرات بسيطة/مستمرة/مائلة/متغيرة المقطع، بلاطات فلات/Drop Panels/فتحات، هوردي، رامب).
   - عمليات: **`Prepare` مشروع كامل**، توليد **الكانات الداخلية**، **`Lap Splice & Staggering`**، **إلغاء الوصلات**، **`Split Rebar`**، حديد إضافي علوي/سفلي، **`Detailing` (Plans / Sections / Callouts)**.
   - معاينة قطاع + **Rebar Bending Details** بأزرار **Thick/Thin** و**الألوان حسب القطر**.
   - تصدير **`BBS` (Excel/CSV + JSON)** + سكربت **`rft_revit_build.py`** لـ pyRevit.

## التشغيل على ويندوز
1. فك الضغط (أو اسحب من GitHub).
2. ادخل مجلد `maktab_fanny_agent_v3` واضغط دبل كليك على **`run.bat`**.
3. افتح تبويب **«الربط والنماذج»** لإدخال مفاتيح API أو ربط الوكلاء الخارجيين، ثم جرّب **المسقط 2D** و**تسليح RFT + BBS**.

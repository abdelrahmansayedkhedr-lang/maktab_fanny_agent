# تعليمات تشغيل ERTH على أندرويد

## 1. الوضع الأسرع: PWA (بدون بناء APK)
1. على جهاز الكمبيوتر، شغّل الخادم بوضع الشبكة المحلية:
   ```bash
   python webapp.py --lan --port 8765
   ```
2. سيظهر لك رابط يبدأ بـ `http://192.168.x.x:8765/?token=...` (يُقرأ الرمز العشوائي من `ERTH_ACCESS_TOKEN` أو ملف `.access_token` المحلي).
3. افتح الرابط في Chrome على هاتف أندرويد على نفس شبكة Wi-Fi، ثم اختر **«إضافة إلى الشاشة الرئيسية»**.

## 2. التشغيل داخل الهاتف نفسه: Termux
```bash
pkg install python
pip install -r requirements-android.txt
bash install_termux.sh
```

## 3. بناء ملف APK عبر Capacitor (Debug APK)
> **تصريح صريح:** لا يتضمن المستودع ملف `ERTH_v7_android.apk` مُجمّعًا لأن حزم `@capacitor/core` و`@capacitor/android` غير مثبتة مسبقًا في بيئة البناء السحابية هذه ولا يوجد Android Emulator فيها.
> يمكنك بناء الـ APK محليًا بدون أي أسرار أو روابط ساندبوكس مضمّنة كالتالي:
```bash
npm install @capacitor/core @capacitor/cli @capacitor/android
npx cap add android
npx cap sync android
cd android && ./gradlew assembleDebug
```
بعد التثبيت اليدوي للـ Debug APK، أدخل عنوان سيرفر الكمبيوتر (`http://192.168.x.x:8765`) ورمز الوصول العشوائي من إعدادات التطبيق (تُحفظ على الهاتف فقط في `localStorage`).

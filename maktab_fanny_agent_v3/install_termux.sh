#!/data/data/com.termux/files/usr/bin/bash
# -*- coding: utf-8 -*-
# سكربت تثبيت وتشغيل «وكيل المكتب الفني v5» على موبايل أندرويد عبر Termux
# الاستخدام:  bash install_termux.sh
set -e

echo "=============================================="
echo "  تثبيت وكيل المكتب الفني (v5) على Termux"
echo "=============================================="
echo ""

# 1) تحديث الحزم الأساسية في Termux
echo "[1/5] تحديث حزم Termux..."
pkg update -y && pkg upgrade -y

# 2) تثبيت بايثون و git
echo "[2/5] تثبيت Python و Git..."
pkg install -y python git

# 3) إنشاء بيئة افتراضية venv
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"
echo "[3/5] إنشاء بيئة افتراضية .venv..."
if [ ! -d ".venv" ]; then
  python -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate

# 4) تثبيت المكتبات (تخطي مكتبات ويندوز فقط تلقائيًا)
echo "[4/5] تثبيت المكتبات الأساسية (ezdxf / openpyxl / python-docx)..."
pip install --upgrade pip
pip install -r requirements-android.txt || {
  echo "[تنبيه] تعذر تثبيت بعض المكتبات الاختيارية — السيرفر الأساسي يعمل بدونهـا."
}
# matplotlib قد يحتاج بناء إضافي على بعض أجهزة أندرويد، لذا نثبته اختياريًا
pip install matplotlib || echo "[معلومة] تم تخطي matplotlib (اختياري)."

# 5) ملحوظة بوابات المنصات على أندرويد
echo ""
echo "[5/5] تم التثبيت بنجاح ✓"
echo "----------------------------------------------"
echo "ملحوظة مهمة (بوابات المنصات على أندرويد):"
echo "  - Revit / AutoCAD COM / ASD: متاحة فقط على ويندوز."
echo "  - البديل على أندرويد: صمّم واحصر وسلّح هنا، وصدّر"
echo "    DXF / IFC / BBS / pyRevit لفتحهم على جهاز ويندوز."
echo "----------------------------------------------"
echo "للتشغيل الآن:"
echo "  source .venv/bin/activate"
echo "  python webapp.py --no-browser"
echo "ثم افتح المتصفح على:  http://127.0.0.1:8765/"
echo "ويمكنك تثبيت الصفحة كـ تطبيق PWA من قائمة المتصفح (Add to Home Screen)."
echo "=============================================="

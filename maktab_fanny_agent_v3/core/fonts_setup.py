# -*- coding: utf-8 -*-
"""تحميل خط Cairo المُجمّع داخل الحزمة (fonts/) — من غير أي تثبيت على النظام.
على ويندوز بنستخدم AddFontResourceW؛ وعلى لينكس بنضيف المجلد لـ fontconfig مؤقتًا.
لو الخط مش موجود لأي سبب بنرجع لخط نظام بديل عربي (Tahoma) من غير ما البرنامج يقع.
"""
import os, sys, ctypes

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_DIR = os.path.join(HERE, "fonts")
FONT_FILES = ["Cairo-Regular.ttf", "Cairo-Bold.ttf", "Cairo-SemiBold.ttf"]


def ensure_cairo():
    """يحاول تسجيل خطوط Cairo. يرجع True لو نجح."""
    loaded = False
    if sys.platform.startswith("win"):
        try:
            add = ctypes.windll.gdi32.AddFontResourceW
            for name in FONT_FILES:
                p = os.path.join(FONT_DIR, name)
                if os.path.exists(p):
                    if add(p):
                        loaded = True
        except Exception:
            loaded = False
    else:
        # Linux/macOS (للتجربة والسكرين شوت هنا): نسخة مجلد الخطوط لـ fontconfig
        try:
            import subprocess
            fc_dir = os.path.expanduser("~/.fonts")
            os.makedirs(fc_dir, exist_ok=True)
            import shutil
            for name in FONT_FILES:
                src = os.path.join(FONT_DIR, name)
                if os.path.exists(src):
                    shutil.copy(src, os.path.join(fc_dir, name))
                    loaded = True
            if loaded:
                subprocess.run(["fc-cache", "-f"], capture_output=True, timeout=60)
        except Exception:
            loaded = False
    return loaded


def cairo_family():
    """اسم عائلة الخط المستخدم في الواجهة: Cairo لو متاح، وإلا Tahoma (ويندوز) / Noto Sans Arabic."""
    # فحص سريع عبر tkfont إن وُجد
    try:
        import tkinter.font as tkfont
        fams = set(tkfont.families())
        if "Cairo" in fams:
            return "Cairo"
    except Exception:
        pass
    if sys.platform.startswith("win"):
        return "Tahoma"
    return "Noto Sans Arabic"

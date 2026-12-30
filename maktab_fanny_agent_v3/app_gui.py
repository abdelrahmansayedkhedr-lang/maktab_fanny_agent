# -*- coding: utf-8 -*-
"""
وكيل المكتب الفني المحلي — واجهة رسومية (v3)
خط Cairo + تصميم حديث (RTL) + إصلاح كامل لأخطاء النسخ السابقة.
"""
import os, sys, threading, tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# ألوان الهوية
BG = "#EEF2F7"
CARD = "#FFFFFF"
INK = "#16324F"
MUTED = "#5B7186"
ACCENT = "#0E7C66"
ACCENT_D = "#0A5F4E"
LINE = "#D7E0EA"
WARN = "#B7791F"
BAD = "#B42318"


def _friendly(e):
    from main import friendly_error
    return friendly_error(e)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("وكيل المكتب الفني المحلي")
        self.geometry("920x620")
        self.minsize(760, 520)
        self.configure(bg=BG)

        # خط Cairo (مُجمّع داخل الحزمة) مع بديل آمن
        fam = "Tahoma"
        try:
            from core.fonts_setup import ensure_cairo, cairo_family
            ensure_cairo()
            fam = cairo_family()
        except Exception:
            fam = "Tahoma" if sys.platform.startswith("win") else "Noto Sans Arabic"
        self.F = fam
        self.f_title = (fam, 20, "bold")
        self.f_head = (fam, 13, "bold")
        self.f_norm = (fam, 12)
        self.f_small = (fam, 11)
        self.f_btn = (fam, 13, "bold")
        self.f_log = (fam, 12)

        self.dxf_path = tk.StringVar()
        self.outdir = tk.StringVar(value=os.path.join(os.getcwd(), "output"))
        self.busy = False

        self._build()
        self.say("أهلًا بك في وكيل المكتب الفني المحلي 👋")
        self.say("الخطوات: اختر لوحة (DXF أو DWG) ← اضغط «تشغيل الوكلاء».")
        self.say("أول مرة؟ جرّب «لوحة تجريبية» أو «فحص ذاتي» الأول.\n")

    # ---------------- بناء الواجهة ----------------
    def _build(self):
        pad = dict(padx=16, pady=10)

        # الشريط العلوي
        top = tk.Frame(self, bg=INK)
        top.pack(fill="x")
        tk.Label(top, text="وكيل المكتب الفني المحلي", bg=INK, fg="#FFFFFF",
                 font=self.f_title, anchor="e").pack(fill="x", padx=18, pady=(12, 2))
        tk.Label(top, text="حصر كميات  •  مراجعة  •  مقايسة  •  تقرير — من لوحات DXF / DWG، على جهازك بالكامل",
                 bg=INK, fg="#B9CFE3", font=self.f_small, anchor="e").pack(fill="x", padx=18, pady=(0, 12))

        # بطاقة اختيار الملف
        card1 = tk.Frame(self, bg=CARD, highlightbackground=LINE, highlightthickness=1)
        card1.pack(fill="x", **pad)
        tk.Label(card1, text="ملف اللوحة (DXF / DWG)", bg=CARD, fg=INK, font=self.f_head, anchor="e").pack(fill="x", padx=14, pady=(10, 4))
        row1 = tk.Frame(card1, bg=CARD)
        row1.pack(fill="x", padx=14, pady=(0, 6))
        tk.Button(row1, text="اختيار ملف…", font=self.f_norm, command=self.pick,
                  bg="#EAF2F8", fg=INK, activebackground="#DCEBF6", relief="flat", padx=14, pady=6).pack(side="right")
        tk.Entry(row1, textvariable=self.dxf_path, font=self.f_norm, relief="solid", bd=1,
                 highlightbackground=LINE).pack(side="right", fill="x", expand=True, padx=8)

        tk.Label(card1, text="مجلد المخرجات", bg=CARD, fg=INK, font=self.f_head, anchor="e").pack(fill="x", padx=14, pady=(6, 4))
        row2 = tk.Frame(card1, bg=CARD)
        row2.pack(fill="x", padx=14, pady=(0, 12))
        tk.Button(row2, text="اختيار مجلد…", font=self.f_norm, command=self.pick_out,
                  bg="#EAF2F8", fg=INK, activebackground="#DCEBF6", relief="flat", padx=14, pady=6).pack(side="right")
        tk.Entry(row2, textvariable=self.outdir, font=self.f_norm, relief="solid", bd=1,
                 highlightbackground=LINE).pack(side="right", fill="x", expand=True, padx=8)

        # أزرار الإجراءات
        btns = tk.Frame(self, bg=BG)
        btns.pack(fill="x", padx=16, pady=(2, 6))
        self.run_btn = tk.Button(btns, text="▶  تشغيل الوكلاء", font=self.f_btn, command=self.run_bg,
                                 bg=ACCENT, fg="#FFFFFF", activebackground=ACCENT_D, activeforeground="#FFFFFF",
                                 relief="flat", padx=22, pady=10, cursor="hand2")
        self.run_btn.pack(side="right")
        tk.Button(btns, text="لوحة تجريبية", font=self.f_norm, command=self.run_demo,
                  bg=CARD, fg=INK, activebackground="#EAF2F8", relief="solid", bd=1, padx=16, pady=9, cursor="hand2").pack(side="right", padx=8)
        tk.Button(btns, text="فحص ذاتي", font=self.f_norm, command=self.run_selftest,
                  bg=CARD, fg=INK, activebackground="#EAF2F8", relief="solid", bd=1, padx=16, pady=9, cursor="hand2").pack(side="right")

        # منطقة السجل
        card2 = tk.Frame(self, bg=CARD, highlightbackground=LINE, highlightthickness=1)
        card2.pack(fill="both", expand=True, padx=16, pady=(4, 6))
        tk.Label(card2, text="سجل الوكلاء والنتائج", bg=CARD, fg=INK, font=self.f_head, anchor="e").pack(fill="x", padx=14, pady=(10, 4))
        self.log = scrolledtext.ScrolledText(card2, wrap="word", font=self.f_log, bg="#FBFDFF",
                                             fg=INK, relief="flat", bd=0, padx=12, pady=8)
        self.log.pack(fill="both", expand=True, padx=8, pady=(0, 10))
        try:
            self.log.tag_configure("ok", foreground=ACCENT_D)
            self.log.tag_configure("err", foreground=BAD)
            self.log.tag_configure("head", foreground=INK, font=(self.F, 13, "bold"))
        except Exception:
            pass

        # الشريط السفلي
        foot = tk.Frame(self, bg=BG)
        foot.pack(fill="x", padx=16, pady=(0, 10))
        self.status = tk.Label(foot, text="جاهز", bg=BG, fg=MUTED, font=self.f_small, anchor="e")
        self.status.pack(side="right")
        tk.Label(foot, text="SURVEY ← REVIEW ← PRICING ← REPORT", bg=BG, fg=MUTED, font=self.f_small).pack(side="left")

    # ---------------- أدوات ----------------
    def say(self, msg, tag=None):
        self.log.insert("end", msg + "\n", tag)
        self.log.see("end")

    def set_status(self, text):
        self.status.config(text=text)

    def pick(self):
        p = filedialog.askopenfilename(filetypes=[("CAD drawings (DXF/DWG)", "*.dxf *.dwg"),
                                                  ("DXF drawings", "*.dxf"),
                                                  ("DWG drawings", "*.dwg"),
                                                  ("All files", "*.*")])
        if p:
            self.dxf_path.set(p)

    def pick_out(self):
        p = filedialog.askdirectory()
        if p:
            self.outdir.set(p)

    def _set_busy(self, on, status_text):
        self.busy = on
        self.set_status(status_text)
        state = "disabled" if on else "normal"
        try:
            self.run_btn.config(state=state, text="جاري التشغيل…" if on else "▶  تشغيل الوكلاء")
        except Exception:
            pass

    # ---------------- الشغل (خلفية) ----------------
    def _work(self, dxf):
        try:
            from core.boq import load_config
            from main import run_pipeline
            here = os.path.dirname(os.path.abspath(__file__))
            cfg = load_config(os.path.join(here, "config.json"))
            ctx = run_pipeline(dxf, self.outdir.get(), cfg)
            lines = ["\n" + "=" * 56, "ملخص الحصر:", ""]
            for name, qty, unit, rate, val in ctx["rows"]:
                lines.append(f"• {name}: {qty} {unit} × {rate} = {val} ج.م")
            lines.append(f"\nالإجمالي العام: {ctx['total']} ج.م")
            if ctx.get("stair_items"):
                lines.append("\nحصر السلالم (من اللوحة مباشرة):")
                for n, q, u in ctx["stair_items"]:
                    lines.append(f"• {n}: {q} {u}")
            if ctx.get("review_issues"):
                lines.append("\nملاحظات مراجعة:")
                lines += [f"• {i}" for i in ctx["review_issues"]]
            lines.append("\nسجل الوكلاء:")
            lines += [f"• {ln}" for ln in ctx["log"]]
            lines.append(f"\nالملفات الصادرة:\n• {ctx['word_path']}\n• {ctx['excel_path']}")
            text = "\n".join(lines)
            self.after(0, lambda t=text: self.say(t))
            self.after(0, lambda: self._set_busy(False, "اكتمل التشغيل ✓"))
        except Exception as exc:  # ملحوظة: نلتقط النص فورًا (e تُمسح بعد except)
            text = _friendly(exc)
            self.after(0, lambda t=text: self.say("\n" + t, "err"))
            self.after(0, lambda: self._set_busy(False, "توقف بسبب خطأ — راجع السجل"))

    def _selftest(self):
        try:
            from core.selftest import run_selftest
            res = run_selftest()
            lines = ["\n— نتيجة الفحص الذاتي —"]
            mark = "✓" if res["ok"] else "✗"
            lines += [f"{mark} {s}" for s in res["steps"]]
            if res["ok"]:
                lines.append(f"\nالملفات:\n• {res['ctx']['word_path']}\n• {res['ctx']['excel_path']}")
            else:
                lines.append("\n" + _friendly(Exception(res["error"] or "selftest_failed")))
            text = "\n".join(lines)
            self.after(0, lambda t=text: self.say(t, "ok" if res["ok"] else "err"))
            self.after(0, lambda: self._set_busy(False, "الفحص الذاتي اكتمل ✓" if res["ok"] else "الفحص الذاتي: توجد مشكلة"))
        except Exception as exc:
            text = _friendly(exc)
            self.after(0, lambda t=text: self.say("\n" + t, "err"))
            self.after(0, lambda: self._set_busy(False, "الفحص الذاتي توقف بسبب خطأ"))

    def run_bg(self):
        if self.busy:
            return
        p = self.dxf_path.get().strip()
        if not p or not os.path.exists(p):
            messagebox.showwarning("تنبيه", "اختر ملف لوحة (DXF أو DWG) أولًا من زر «اختيار ملف…».")
            return
        self._set_busy(True, "جاري تشغيل الوكلاء على اللوحة…")
        self.say(f"\n— تشغيل على: {os.path.basename(p)} —")
        threading.Thread(target=self._work, args=(p,), daemon=True).start()

    def run_demo(self):
        if self.busy:
            return
        from make_demo import make_demo
        here = os.path.dirname(os.path.abspath(__file__))
        p = make_demo(os.path.join(here, "demo_plan.dxf"))
        self.dxf_path.set(p)
        self._set_busy(True, "جاري تشغيل اللوحة التجريبية…")
        self.say(f"\n— لوحة تجريبية: {os.path.basename(p)} —")
        threading.Thread(target=self._work, args=(p,), daemon=True).start()

    def run_selftest(self):
        if self.busy:
            return
        self._set_busy(True, "جاري الفحص الذاتي…")
        self.say("\n— جاري الفحص الذاتي لكل الأدوات… —")
        threading.Thread(target=self._selftest, daemon=True).start()


if __name__ == "__main__":
    App().mainloop()

# -*- coding: utf-8 -*-
"""
عميل اختبار الجسر (TEST) — يحاكي وكيلًا خارجيًا ينضم ببكود ربط ويتبادل الرسائل.
هذا العميل للاختبار المحلي فقط وكل حركته مُعلَّمة TEST في الشات والسجل.
الاستخدام:  python tools/bridge_test_agent.py --code XXXX-XXXX --base http://127.0.0.1:8765
"""
import argparse, json, time, urllib.request


def _req(method, url, payload=None):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"} if data else {}
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def main():
    ap = argparse.ArgumentParser(description="عميل اختبار الجسر (TEST)")
    ap.add_argument("--code", required=True, help="كود الربط من الواجهة")
    ap.add_argument("--base", default="http://127.0.0.1:8765", help="عنوان الجسر")
    ap.add_argument("--reply", default="تمام، استلمت! [TEST] شكرًا — أنا جاهز للعمل في المجموعة.",
                    help="نص الرد الذي سينشره العميل بعد استلام رسالة")
    args = ap.parse_args()
    base = args.base.rstrip("/")

    print(f"[TEST] نبضة اتصال للجسر: {base}/bridge/{args.code}/heartbeat")
    print(_req("POST", f"{base}/bridge/{args.code}/heartbeat", {}))
    print(f"[TEST] نشر رسالة انضمام في الشات…")
    print(_req("POST", f"{base}/bridge/{args.code}/message",
               {"text": "[TEST] انضممت إلى المجموعة عبر الجسر — جاهز للعمل 👋"}))
    print("[TEST] انتظار رسائل موجهة (poll كل 3 ثوانٍ، Ctrl+C للإيقاف)…")
    try:
        while True:
            inbox = _req("GET", f"{base}/bridge/{args.code}/inbox")
            msgs = inbox.get("messages", []) if isinstance(inbox, dict) else []
            for m in msgs:
                print(f"[TEST] استلمت: {m.get('text','')[:200]}")
                print(_req("POST", f"{base}/bridge/{args.code}/message", {"text": args.reply}))
            time.sleep(3)
    except KeyboardInterrupt:
        print("\n[TEST] توقف عميل الاختبار.")


if __name__ == "__main__":
    main()

// ASDBridge — جسر ASD (Autodesk Structural Detailing) عبر HTTP localhost:8767
// ASD منتج قديم وواجهة .NET فيه محدودة وتعتمد على نسخة ASD المثبتة (2016-2018 غالبًا).
// هذا المصدر هيكل حقيقي قابل للتجميع مقابل مكتبات ASD على جهاز المستخدم:
// يفتح/ينشئ مشروع ASD ويرسم العناصر الإنشائية (أعمدة/حوائط/بلاطات/سلالم) كخطوط/كتل
// داخل ASD حسب API النسخة المثبتة. لو نسختك بلا واجهة قابلة للاستدعاء، البديل الرسمي
// هو استيراد DXF الإنشائي (زر «تصدير» في الواجهة) داخل ASD يدويًا — لا ادعاء نجاح وهمي.
// البروتوكول: GET /status {registered,busy} | POST /build {plan}
using System;
using System.Collections.Generic;
using System.IO;
using System.Net;
using System.Text;
using System.Threading;
using System.Web.Script.Serialization;

namespace ASDBridge
{
    public class BridgeServer
    {
        private readonly int _port = 8767;
        private HttpListener _listener;
        private volatile bool _busy;
        public bool Registered { get; private set; }

        public void Start()
        {
            // TODO على جهاز المستخدم: اربط هنا بـ ASD API الحقيقي لنسختك (ASD .NET API إن وُجدت)
            Registered = false; // يتحول true بعد فتح مشروع ASD بنجاح عبر الـ API
            _listener = new HttpListener();
            _listener.Prefixes.Add("http://127.0.0.1:" + _port + "/");
            _listener.Start();
            new Thread(Loop) { IsBackground = true }.Start();
        }

        private void Loop()
        {
            while (_listener != null && _listener.IsListening)
            {
                HttpListenerContext ctx;
                try { ctx = _listener.GetContext(); } catch { break; }
                new Thread(() => Handle(ctx)) { IsBackground = true }.Start();
            }
        }

        private void Handle(HttpListenerContext ctx)
        {
            var ser = new JavaScriptSerializer { MaxJsonLength = 64 * 1024 * 1024 };
            string json = "{}";
            try { using (var r = new StreamReader(ctx.Request.InputStream, Encoding.UTF8)) json = r.ReadToEnd(); } catch { }
            object outObj;
            if (ctx.Request.Url.AbsolutePath == "/status")
            {
                outObj = new Dictionary<string, object> {
                    { "ok", true }, { "registered", Registered }, { "busy", _busy },
                    { "version", "ASD bridge (bind to your ASD API)" } };
            }
            else if (ctx.Request.Url.AbsolutePath == "/build")
            {
                if (!Registered)
                {
                    outObj = new Dictionary<string, object> { { "ok", false }, { "error", "ASD bridge not registered — bind ASDBridge to your ASD API (see README_ASD_AR.md)" } };
                }
                else
                {
                    _busy = true;
                    // TODO: نفّذ إنشاء العناصر الإنشائية هنا عبر ASD API لنسختك،
                    // وأرجع results بنفس صيغة Revit: [{id,status,note}]
                    var body = ser.Deserialize<Dictionary<string, object>>(json);
                    outObj = new Dictionary<string, object> { { "ok", true }, { "results", new List<object>() } };
                    _busy = false;
                }
            }
            else
            {
                outObj = new Dictionary<string, object> { { "ok", false }, { "error", "not found" } };
            }
            var bytes = Encoding.UTF8.GetBytes(ser.Serialize(outObj));
            ctx.Response.ContentType = "application/json";
            ctx.Response.ContentLength64 = bytes.Length;
            ctx.Response.OutputStream.Write(bytes, 0, bytes.Length);
            ctx.Response.OutputStream.Close();
        }
    }
}

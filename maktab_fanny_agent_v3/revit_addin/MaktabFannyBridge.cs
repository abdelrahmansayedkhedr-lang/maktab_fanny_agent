// -*- coding: utf-8 -*-
// MaktabFannyBridge — إضافة Revit حقيقية (ExternalApplication + HTTP localhost:8766)
// تُبنى على جهاز المستخدم بـ Visual Studio مقابل RevitAPI.dll الخاصة بإصدار Revit لديه.
// البروتوكول: GET /status | POST /build {plan} | POST /clear {ids}
// الإنشاء داخل Transaction حقيقية في Revit، ونتيجة كل عنصر تُرجع كما هي للشات.
// ملحوظة صادقة: لم تُختبر داخل Revit حقيقي في بيئة البناء (Linux بلا Revit) —
// التحقق النهائي على جهاز المستخدم بعد التجميع. راجع README_REVIT_AR.md.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Net;
using System.Text;
using System.Threading;
#if NETFRAMEWORK
using System.Web.Script.Serialization;
#else
using System.Text.Json;
#endif
using Autodesk.Revit.DB;
using Autodesk.Revit.UI;
using Autodesk.Revit.DB.Structure;

namespace MaktabFannyBridge
{
    public class App : IExternalApplication
    {
        public static BridgeServer Server;
        public static ExternalEvent Evt;
        public static BuildHandler Handler;

        public Result OnStartup(UIControlledApplication app)
        {
            Handler = new BuildHandler();
            Evt = ExternalEvent.Create(Handler);
            Server = new BridgeServer(8766, this);
            Server.Start();
            return Result.Succeeded;
        }

        public Result OnShutdown(UIControlledApplication app)
        {
            try { Server?.Stop(); } catch { }
            return Result.Succeeded;
        }
    }

    public class BuildHandler : IExternalEventHandler
    {
        public string GetName() { return "MaktabFanny Build Handler"; }
        public void Execute(UIApplication uiapp)
        {
            var req = BridgeServer.PendingPlan;
            if (req == null) return;
            try { req.Run(uiapp.ActiveUIDocument.Document); }
            catch (Exception ex) { req.Results.Clear(); req.Error = ex.Message; }
            req.Done.Set();
        }
    }

    public class BuildRequest
    {
        public Dictionary<string, object> Plan;
        public List<Dictionary<string, object>> Results = new List<Dictionary<string, object>>();
        public string Error;
        public ManualResetEvent Done = new ManualResetEvent(false);

        public void Run(Document doc)
        {
            var elements = Plan["elements"] as System.Collections.IEnumerable;
            var level = new FilteredElementCollector(doc).OfClass(typeof(Level)).Cast<Level>().FirstOrDefault();
            var wallType = new FilteredElementCollector(doc).OfClass(typeof(WallType)).Cast<WallType>().FirstOrDefault();
            FamilySymbol colType = null;
            foreach (var fs in new FilteredElementCollector(doc).OfClass(typeof(FamilySymbol)).Cast<FamilySymbol>())
            {
                try { if (fs.Family.Name.ToLower().Contains("column")) { colType = fs; break; } }
                catch { }
            }
            double wallH = 3.0;
            if (Plan.ContainsKey("wall_height")) wallH = Convert.ToDouble(Plan["wall_height"]);
            wallH /= 0.3048;
            var created = new Dictionary<string, Element>();
            using (var t = new Transaction(doc, "MaktabFanny Build"))
            {
                t.Start();
                if (colType != null && !colType.IsActive) colType.Activate();
                foreach (Dictionary<string, object> el in elements)
                {
                    string id = Convert.ToString(el["id"]);
                    string type = Convert.ToString(el["type"]);
                    string name = el.ContainsKey("name") ? Convert.ToString(el["name"]) : id;
                    try
                    {
                        if (type == "wall" && el.ContainsKey("x1") && wallType != null && level != null)
                        {
                            var curve = Line.CreateBound(
                                Point(el,"x1","y1"),
                                Point(el,"x2","y2"));
                            var w = Wall.Create(doc, curve, wallType.Id, level.Id, wallH, 0.0, false, false);
                            SetMark(w, id, name); created[id] = w;
                            Results.Add(Ok(id, "Wall created, Mark=" + id));
                        }
                        else if (type == "column" && colType != null && level != null)
                        {
                            double x = el.ContainsKey("x") ? Convert.ToDouble(el["x"]) : Convert.ToDouble(el["x1"]);
                            double y = el.ContainsKey("y") ? Convert.ToDouble(el["y"]) : Convert.ToDouble(el["y1"]);
                            var c = doc.Create.NewFamilyInstance(new XYZ(x/0.3048, y/0.3048, 0), colType, level, Autodesk.Revit.DB.Structure.StructuralType.Column);
                            SetMark(c, id, name); created[id] = c;
                            Results.Add(Ok(id, "Column created, Mark=" + id));
                        }
                        else if (type == "stair" && el.ContainsKey("x1") && wallType != null && level != null)
                        {
                            Results.Add(new Dictionary<string, object> { {"id",id},{"status","skipped"},{"note","native stair needs runs, landings and elevations"} });
                        }
                        else if (type == "rebar")
                        {
                            string hostId = el.ContainsKey("host_id") ? Convert.ToString(el["host_id"]) : "";
                            Element host;
                            if (!created.TryGetValue(hostId, out host))
                            {
                                Results.Add(new Dictionary<string, object> { { "id", id }, { "status", "skipped" }, { "note", "host not created yet: " + hostId } });
                            }
                            else
                            {
                                var dims = el["dimensions"] as Dictionary<string, object>;
                                double diaMm = dims != null && dims.ContainsKey("diameter_mm") ? Convert.ToDouble(dims["diameter_mm"]) : 12;
                                var bt = RebarTypeFor(doc, diaMm);
                                if (bt == null)
                                {
                                    Results.Add(new Dictionary<string, object> { { "id", id }, { "status", "skipped" }, { "note", "no RebarBarType for diameter " + diaMm + "mm in project" } });
                                }
                                else
                                {
                                    var geo = el["geometry"] as Dictionary<string, object>;
                                    if (geo == null || !geo.ContainsKey("x1") || Point(geo,"x1","y1").IsAlmostEqualTo(Point(geo,"x2","y2"))) {
                                        Results.Add(new Dictionary<string, object> { {"id",id},{"status","skipped"},{"note","requires bar path, cover and placement"} });
                                        continue;
                                    }
                                    var curve = Line.CreateBound(Point(geo,"x1","y1"),Point(geo,"x2","y2"));
                                    var rb = Rebar.CreateFromCurves(doc, RebarStyle.Standard, bt, null, null, host,
                                        XYZ.BasisZ, new List<Curve>{curve}, RebarHookOrientation.Left, RebarHookOrientation.Left, true, true);
                                    SetMark(rb, id, name);
                                    Results.Add(Ok(id, "Rebar created in host " + hostId + ", Mark=" + id));
                                }
                            }
                        }
                        else if (type == "slab")
                        {
                            Results.Add(new Dictionary<string, object> { { "id", id }, { "status", "skipped" }, { "note", "floor needs closed outline in Revit" } });
                        }
                        else if (type == "door" || type == "window")
                        {
                            Results.Add(new Dictionary<string, object> { { "id", id }, { "status", "skipped" }, { "note", type + " needs host wall + family type in Revit" } });
                        }
                        else
                        {
                            Results.Add(new Dictionary<string, object> { { "id", id }, { "status", "skipped" }, { "note", "type not creatable from line data: " + type } });
                        }
                    }
                    catch (Exception ex)
                    {
                        Results.Add(new Dictionary<string, object> { { "id", id }, { "status", "error" }, { "note", ex.Message } });
                    }
                }
                if(t.Commit()!=TransactionStatus.Committed) throw new InvalidOperationException("Revit transaction was not committed");
            }
        }

        static Dictionary<string, object> Ok(string id, string note)
        { return new Dictionary<string, object> { { "id", id }, { "status", "ok" }, { "note", note } }; }

        static XYZ Point(Dictionary<string,object> e,string x,string y)
        { return new XYZ(Convert.ToDouble(e[x])/0.3048,Convert.ToDouble(e[y])/0.3048,0); }

        static void Tag(Element el, string id)
        {
            try { var p = el.LookupParameter("MF_ID"); if (p != null) p.Set(id); } catch { }
        }

        static void SetMark(Element el, string id, string name)
        {
            // Mark = رقم العنصر، Comments = اسمه — نفس المانيفست في كل صيغة
            var mark=el.get_Parameter(BuiltInParameter.ALL_MODEL_MARK);
            if(mark==null || !mark.Set(id)) throw new InvalidOperationException("Mark unavailable");
            try { var p = el.LookupParameter("Comments"); if (p != null) p.Set(name); } catch { }
            Tag(el, id);
        }

        static RebarBarType RebarTypeFor(Document doc, double diaMm)
        {
            foreach (var t in new FilteredElementCollector(doc).OfClass(typeof(RebarBarType)).Cast<RebarBarType>())
            {
                try { if (Math.Abs(t.BarModelDiameter * 304.8 - diaMm) < 0.6) return t; } catch { }
            }
            return null;
        }
    }

    public class BridgeServer
    {
        private HttpListener _listener;
        private Thread _thread;
        private readonly int _port;
        private readonly App _app;
        public static BuildRequest PendingPlan;
        private volatile bool _busy;

        public BridgeServer(int port, App app) { _port = port; _app = app; }

        public void Start()
        {
            _listener = new HttpListener();
            _listener.Prefixes.Add("http://127.0.0.1:" + _port + "/");
            _listener.Start();
            _thread = new Thread(Loop) { IsBackground = true };
            _thread.Start();
        }

        public void Stop() { try { _listener.Stop(); } catch { } }

        private void Loop()
        {
            while (_listener.IsListening)
            {
                HttpListenerContext ctx;
                try { ctx = _listener.GetContext(); }
                catch { break; }
                new Thread(() => { try { Handle(ctx); } catch { ctx.Response.Abort(); } }) { IsBackground = true }.Start();
            }
        }

#if !NETFRAMEWORK
        private static object Decode(JsonElement v) {
            switch(v.ValueKind) {
                case JsonValueKind.Object: return v.EnumerateObject().ToDictionary(p=>p.Name,p=>Decode(p.Value));
                case JsonValueKind.Array: return v.EnumerateArray().Select(Decode).ToArray();
                case JsonValueKind.Number: return v.GetDouble();
                default: return v.ToString();
            }
        }
#endif
        private readonly object gate = new object();
        private void Handle(HttpListenerContext ctx)
        {
#if NETFRAMEWORK
            var ser = new JavaScriptSerializer { MaxJsonLength = 64 * 1024 * 1024 };
#endif
            string json = "{}";
            try
            {
                using (var r = new StreamReader(ctx.Request.InputStream, Encoding.UTF8))
                    json = r.ReadToEnd();
            }
            catch { }
            object outObj;
            if (ctx.Request.Url.AbsolutePath == "/status")
            {
                outObj = new Dictionary<string, object> {
                    { "ok", true }, { "busy", _busy },
                    { "revit_version", "Revit (see API version at runtime)" },
                    { "document", "active document in Revit UI" } };
            }
            else if (ctx.Request.Url.AbsolutePath == "/build")
            {
                if(ctx.Request.HttpMethod!="POST" || ctx.Request.Headers["X-ERTH-Approval"]!="write" || ctx.Request.Headers["Origin"]!=null) {
                    ctx.Response.StatusCode=403; ctx.Response.Close(); return;
                }
                lock(gate) {
                    if(_busy || (PendingPlan!=null && !PendingPlan.Done.WaitOne(0))) {
                        ctx.Response.StatusCode=409; ctx.Response.Close(); return;
                    }
                    _busy=true;
                }
                try {
#if NETFRAMEWORK
                    var body = ser.Deserialize<Dictionary<string, object>>(json);
#else
                    using var parsed=JsonDocument.Parse(json);
                    var body=(Dictionary<string,object>)Decode(parsed.RootElement);
#endif
                    var req = new BuildRequest { Plan = body["plan"] as Dictionary<string, object> };
                    PendingPlan=req;
                    if(App.Evt.Raise()!=ExternalEventRequest.Accepted) {
                        req.Done.Set();
                        throw new InvalidOperationException("Revit event rejected");
                    }
                    if(!req.Done.WaitOne(TimeSpan.FromMinutes(9)))
                        throw new TimeoutException("Execution state unknown. Check Revit before retrying.");
                    outObj = new Dictionary<string, object> {
                        { "ok", req.Error == null }, { "error", req.Error ?? "" }, { "results", req.Results } };
                } catch(Exception ex) {
                    outObj=new {ok=false,error=ex.Message};
                } finally { _busy=false; }
            }
            else if (ctx.Request.Url.AbsolutePath == "/clear")
            {
                outObj = new Dictionary<string, object> { { "ok", false }, { "note", "delete MF_ID elements manually in Revit or extend handler" } };
            }
            else
            {
                outObj = new Dictionary<string, object> { { "ok", false }, { "error", "not found" } };
            }
#if NETFRAMEWORK
            string payload = ser.Serialize(outObj);
#else
            string payload = JsonSerializer.Serialize(outObj);
#endif
            var bytes = Encoding.UTF8.GetBytes(payload);
            ctx.Response.ContentType = "application/json";
            ctx.Response.ContentLength64 = bytes.Length;
            ctx.Response.OutputStream.Write(bytes, 0, bytes.Length);
            ctx.Response.OutputStream.Close();
        }
    }
}

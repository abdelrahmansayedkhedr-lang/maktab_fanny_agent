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
using System.Web.Script.Serialization;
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
            catch (Exception ex) { req.Error = ex.Message; }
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
                try { if (fs.Family.Name.ToLower().Contains("column")) { colType = fs; fs.Activate(); break; } }
                catch { }
            }
            double wallH = 3.0;
            if (Plan.ContainsKey("wall_height")) wallH = Convert.ToDouble(Plan["wall_height"]);
            int stairIdx = 0;
            var created = new Dictionary<string, Element>();
            using (var t = new Transaction(doc, "MaktabFanny Build"))
            {
                t.Start();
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
                                new XYZ(Convert.ToDouble(el["x1"]), Convert.ToDouble(el["y1"]), 0),
                                new XYZ(Convert.ToDouble(el["x2"]), Convert.ToDouble(el["y2"]), 0));
                            var w = Wall.Create(doc, curve, wallType.Id, level.Id, wallH, 0.0, false, false);
                            SetMark(w, id, name); created[id] = w;
                            Results.Add(Ok(id, "Wall created, Mark=" + id));
                        }
                        else if (type == "column" && colType != null && level != null)
                        {
                            double x = el.ContainsKey("x") ? Convert.ToDouble(el["x"]) : Convert.ToDouble(el["x1"]);
                            double y = el.ContainsKey("y") ? Convert.ToDouble(el["y"]) : Convert.ToDouble(el["y1"]);
                            var c = doc.Create.NewFamilyInstance(new XYZ(x, y, 0), colType, level, Autodesk.Revit.DB.Structure.StructuralType.Column);
                            SetMark(c, id, name); created[id] = c;
                            Results.Add(Ok(id, "Column created, Mark=" + id));
                        }
                        else if (type == "stair" && el.ContainsKey("x1") && wallType != null && level != null)
                        {
                            double z = 0.18 * (stairIdx + 1);
                            var curve = Line.CreateBound(
                                new XYZ(Convert.ToDouble(el["x1"]), Convert.ToDouble(el["y1"]), z - 0.18),
                                new XYZ(Convert.ToDouble(el["x2"]), Convert.ToDouble(el["y2"]), z - 0.18));
                            var w = Wall.Create(doc, curve, wallType.Id, level.Id, 0.18, 0.0, false, false);
                            SetMark(w, id, name); created[id] = w;
                            stairIdx++;
                            Results.Add(Ok(id, "Stair tread created, Mark=" + id));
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
                                    double gx1 = geo != null && geo.ContainsKey("x1") ? Convert.ToDouble(geo["x1"]) : (el.ContainsKey("x") ? Convert.ToDouble(el["x"]) : 0);
                                    double gy1 = geo != null && geo.ContainsKey("y1") ? Convert.ToDouble(geo["y1"]) : (el.ContainsKey("y") ? Convert.ToDouble(el["y"]) : 0);
                                    double gx2 = geo != null && geo.ContainsKey("x2") ? Convert.ToDouble(geo["x2"]) : gx1;
                                    double gy2 = geo != null && geo.ContainsKey("y2") ? Convert.ToDouble(geo["y2"]) : gy1;
                                    var curve = Line.CreateBound(new XYZ(gx1, gy1, 0.1), new XYZ(gx2, gy2, 0.1));
                                    var rb = Rebar.CreateFromCurves(doc, RebarShape.Standard, bt, host, curve, new XYZ(0, 0, 1), new XYZ(1, 0, 0), false, false);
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
                t.Commit();
            }
        }

        static Dictionary<string, object> Ok(string id, string note)
        { return new Dictionary<string, object> { { "id", id }, { "status", "ok" }, { "note", note } }; }

        static void Tag(Element el, string id)
        {
            try { var p = el.LookupParameter("MF_ID"); if (p != null) p.Set(id); } catch { }
        }

        static void SetMark(Element el, string id, string name)
        {
            // Mark = رقم العنصر، Comments = اسمه — نفس المانيفست في كل صيغة
            try { var p = el.LookupParameter("Mark"); if (p != null) p.Set(id); } catch { }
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
                new Thread(() => Handle(ctx)) { IsBackground = true }.Start();
            }
        }

        private void Handle(HttpListenerContext ctx)
        {
            var ser = new JavaScriptSerializer { MaxJsonLength = 64 * 1024 * 1024 };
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
                _busy = true;
                var body = ser.Deserialize<Dictionary<string, object>>(json);
                PendingPlan = new BuildRequest { Plan = body["plan"] as Dictionary<string, object> };
                App.Evt.Raise();
                PendingPlan.Done.WaitOne(TimeSpan.FromMinutes(10));
                var req = PendingPlan;
                outObj = new Dictionary<string, object> {
                    { "ok", req.Error == null }, { "error", req.Error ?? "" }, { "results", req.Results } };
                _busy = false;
            }
            else if (ctx.Request.Url.AbsolutePath == "/clear")
            {
                outObj = new Dictionary<string, object> { { "ok", true }, { "note", "delete MF_ID elements manually in Revit or extend handler" } };
            }
            else
            {
                outObj = new Dictionary<string, object> { { "ok", false }, { "error", "not found" } };
            }
            string payload = ser.Serialize(outObj);
            var bytes = Encoding.UTF8.GetBytes(payload);
            ctx.Response.ContentType = "application/json";
            ctx.Response.ContentLength64 = bytes.Length;
            ctx.Response.OutputStream.Write(bytes, 0, bytes.Length);
            ctx.Response.OutputStream.Close();
        }
    }
}

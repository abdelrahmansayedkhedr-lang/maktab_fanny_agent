// NETLOAD in an AutoCAD-based ASD host. Imports structural DXF objects only.
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Net;
using System.Text;
using System.Threading;
using System.Web.Script.Serialization;
using Autodesk.AutoCAD.DatabaseServices;
using Autodesk.AutoCAD.Runtime;
using Cad = Autodesk.AutoCAD.ApplicationServices.Core.Application;
using Document = Autodesk.AutoCAD.ApplicationServices.Document;

namespace ASDBridge
{
    public class BridgeServer : IExtensionApplication
    {
        static readonly object Gate = new object();
        static HttpListener listener;
        static Document target;
        static Job pending;
        class Job {
            public byte[] Dxf;
            public string[] Ids;
            public ManualResetEvent Done = new ManualResetEvent(false);
            public object Result;
            public bool Running;
        }
        public void Initialize() {
            listener = new HttpListener();
            listener.Prefixes.Add("http://127.0.0.1:8767/");
            listener.Start();
            Cad.Idle += Process;
            new Thread(Loop) {IsBackground=true}.Start();
        }
        public void Terminate() {
            Cad.Idle -= Process;
            listener.Close();
        }

        [CommandMethod("ERTHASD")]
        public static void Register() {
            lock(Gate) {
                if(pending!=null) return;
                target=Cad.DocumentManager.MdiActiveDocument;
                target.Editor.WriteMessage("\nERTH structural DXF import enabled for this document.");
            }
        }

        static void Loop() {
            while(listener.IsListening) {
                HttpListenerContext ctx;
                try {ctx=listener.GetContext();} catch {return;}
                ThreadPool.QueueUserWorkItem(_=>{
                    try {Handle(ctx);} catch {ctx.Response.StatusCode=400;ctx.Response.Close();}
                });
            }
        }
        static void Handle(HttpListenerContext ctx) {
            var ser=new JavaScriptSerializer {MaxJsonLength=64000000};
            var req=ctx.Request;
            object result;
            if(req.Url.AbsolutePath=="/status") {
                lock(Gate) result=new {ok=true,registered=target!=null,busy=pending!=null,mode="structural-dxf"};
            } else if(req.HttpMethod=="POST" && req.Url.AbsolutePath=="/build" &&
                      req.Headers["X-ERTH-Approval"]=="write" && req.Headers["Origin"]==null &&
                      req.ContentLength64>0 && req.ContentLength64<=ser.MaxJsonLength) {
                Dictionary<string,object> data;
                using(var reader=new StreamReader(req.InputStream,Encoding.UTF8))
                    data=ser.Deserialize<Dictionary<string,object>>(reader.ReadToEnd());
                var plan=(Dictionary<string,object>)data["plan"];
                var ids=new List<string>();
                foreach(Dictionary<string,object> el in (IEnumerable)plan["elements"]) {
                    if(!new HashSet<string>{"wall","floor","slab","column","stair","rebar"}.Contains((string)el["type"]))
                        throw new InvalidDataException();
                    ids.Add((string)el["id"]);
                }
                var job=new Job{Dxf=Convert.FromBase64String((string)data["dxf"]),Ids=ids.ToArray()};
                lock(Gate) {
                    if(target==null || pending!=null) {ctx.Response.StatusCode=409;ctx.Response.Close();return;}
                    pending=job;
                }
                if(!job.Done.WaitOne(TimeSpan.FromMinutes(8))) {
                    lock(Gate) if(pending==job && !job.Running)pending=null;
                    result=new {ok=false,error="Timeout. Check drawing before retrying."};
                } else result=job.Result;
            } else {ctx.Response.StatusCode=403;ctx.Response.Close();return;}
            byte[] body=Encoding.UTF8.GetBytes(ser.Serialize(result));
            ctx.Response.ContentType="application/json";
            ctx.Response.ContentLength64=body.Length;
            ctx.Response.OutputStream.Write(body,0,body.Length);
            ctx.Response.Close();
        }

        static void Process(object sender,EventArgs args) {
            Job job;
            lock(Gate) {
                job=pending;
                if(job==null || job.Running)return;
                job.Running=true;
            }
            var path=Path.Combine(Path.GetTempPath(),Guid.NewGuid()+".dxf");
            try {
                if(target!=Cad.DocumentManager.MdiActiveDocument || !target.Editor.IsQuiescent)
                    throw new InvalidOperationException("Select the registered idle drawing.");
                File.WriteAllBytes(path,job.Dxf);
                var seen=new HashSet<string>();
                using(target.LockDocument())
                using(var source=new Database(false,true)) {
                    source.DxfIn(path,path+".log");
                    var ids=new ObjectIdCollection();
                    using(var tr=source.TransactionManager.StartTransaction()) {
                        var model=(BlockTableRecord)tr.GetObject(SymbolUtilityServices.GetBlockModelSpaceId(source),OpenMode.ForRead);
                        foreach(ObjectId id in model) {
                            ids.Add(id);
                            var block=tr.GetObject(id,OpenMode.ForRead) as BlockReference;
                            if(block==null)continue;
                            foreach(ObjectId a in block.AttributeCollection) {
                                var att=(AttributeReference)tr.GetObject(a,OpenMode.ForRead);
                                if(att.Tag=="ID")seen.Add(att.TextString);
                            }
                        }
                        tr.Commit();
                    }
                    if(seen.Count==0 || !seen.SetEquals(job.Ids))throw new InvalidDataException("DXF ID mismatch");
                    var map=new IdMapping();
                    source.WblockCloneObjects(ids,SymbolUtilityServices.GetBlockModelSpaceId(target.Database),
                        map,DuplicateRecordCloning.MangleName,false);
                    foreach(ObjectId id in ids)
                        if(!map[id].IsCloned)throw new InvalidOperationException("Partial import. Review drawing before retrying.");
                }
                var results=new List<object>();
                foreach(var id in job.Ids)results.Add(new {id,status="ok",note="DXF block imported into ASD host"});
                job.Result=new {ok=true,results};
            } catch(System.Exception e) {
                job.Result=new {ok=false,error=e.Message};
            } finally {
                try {File.Delete(path); File.Delete(path+".log");} catch {}
                lock(Gate) pending=null;
                job.Done.Set();
            }
        }
    }
}

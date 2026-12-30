(() => {
  const panel = document.createElement('dialog');
  panel.id='knowledge';
  panel.dir='rtl';
  panel.innerHTML=`
    <header><div><small>ERTH / RAG</small><h2>مكتبة المشروع</h2></div>
      <button data-id="close" aria-label="إغلاق">✕</button></header>
    <main>
      <aside>
        <label>المشروع<input data-id="project" value="المكتب الفني" maxlength="100"></label>
        <details open><summary>بيانات الملف وفلاتر البحث</summary>
          <div class="kfields">
            <label>التخصص<input data-id="discipline" placeholder="الكل"></label>
            <label>طبقة الرسم<input data-id="layer" placeholder="WALLS"></label>
            <label>رقم العنصر<input data-id="element" placeholder="WA0001"></label>
            <label>المستوى<input data-id="level" placeholder="الكل"></label>
            <label>نوع المصدر<select data-id="kind"><option value="">الكل</option><option value="spec">مواصفات</option><option value="price">أسعار</option><option value="quantity">كميات</option><option value="rebar">تسليح</option></select></label>
            <label>التاريخ<input type="date" data-id="date"></label>
          </div>
        </details>
        <label class="kadd">＋ إضافة مستند<input type="file" data-id="upload" accept=".pdf,.docx,.xlsx,.txt,.md,.dxf,.dwg,.json,.csv" hidden></label>
        <small>PDF · DOCX · XLSX · DXF · DWG · JSON · TXT · CSV · MD</small>
        <section data-id="files"></section>
      </aside>
      <article>
        <form><label>اسأل عن بند أو كمية
          <input data-id="query" required maxlength="140" placeholder="ما مقاومة الخرسانة؟"></label>
          <div class="krow"><button class="kprimary" data-id="submit">بحث موثّق</button>
          <button type="button" data-id="cancel" hidden>إيقاف</button>
          <label><input type="checkbox" data-id="remote" disabled> إعادة ترتيب بمزود</label></div>
        </form>
        <p role="status" data-id="notice"></p>
        <section data-id="results"></section>
        <details data-id="monitor"><summary>مراقبة المهام وإصدارات التعليمات</summary>
          <div class="krow"><select aria-label="الإصدار" data-id="version"></select><button data-id="apply">تفعيل الإصدار</button></div>
          <button type="button" data-id="traces">تنزيل سجل الأدوات والأعطال</button>
          <small>التكلفة غير متاحة · التوكنات تقديرية</small>
          <section data-id="runs"></section>
        </details>
      </article>
    </main>`;
  document.body.append(panel);
  const el = id => panel.querySelector('[data-id="'+id+'"]');
  const note = msg => el('notice').textContent=msg;
  const add = (parent,tag,text) => {
    const item=document.createElement(tag);
    item.textContent=text;
    parent.append(item);
    return item;
  };
  const filters = () => Object.fromEntries(['project','discipline','level','kind','date','query','layer','element'].map(k=>[k,el(k).value.trim()]));
  let current, epoch=0;
  const handle = fn => async event => {
    try {await fn(event);} catch(e){note(e.message);}
  };
  async function api(action, data={}) {
    const r=await fetch('/api/knowledge/'+action,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({...filters(),...data})});
    const value=await r.json();
    if (!r.ok) throw Error(value.error);
    return value;
  }
  async function monitor() {
    const project=filters().project;
    const state=await api('monitor');
    if (filters().project!==project) return;
    el('version').replaceChildren();
    for(const [v,hash] of Object.entries(state.versions)){
      add(el('version'),'option',v+' · '+hash.slice(0,10)).value=v;
    }
    el('version').value=state.version;
    el('remote').disabled=!state.rerank;
    el('remote').title=state.rerank?'اختياري':'معطل حتى ضبط ERTH_RERANK_PROVIDER';
    el('traces').onclick=()=>{
      if(project!==filters().project)return;
      const file=new Blob([JSON.stringify({runs:state.runs,calls:state.calls},null,2)],{type:'application/json'});
      const a=document.createElement('a');
      a.download='erth-monitor.json';a.href=URL.createObjectURL(file);a.click();
      setTimeout(()=>URL.revokeObjectURL(a.href),1000);
    };
    el('runs').replaceChildren();
    for(const run of state.runs){
      const card=add(el('runs'),'div','');
      add(card,'b',run.status+' · '+run.version+' · '+run.latency+' ms · '+run.tokens+' tokens');
      add(card,'code',run.trace_id);
      add(card,'small',run.steps.map(s=>s.node+' ('+s.ms+' ms)').join(' → '));
      if(run.status==='done'){
        add(card,'button','استعراض الأدلة').onclick=handle(async()=>{
          const prior=await api('poll',{trace_id:run.trace_id});
          if(prior.project!==filters().project) return;
          el('results').replaceChildren();
          add(el('results'),'b',prior.args.query);
          add(el('results'),'p',prior.answer);
          el('results').scrollIntoView({block:'nearest'});
        });
      }
      if (run.status==='stopped' || run.status==='error') {
        add(card,'button','استكمال').onclick=handle(()=>ask(run.trace_id));
      }
    }
  }
  async function refresh(){
    const project=filters().project;
    const {files}=await api('list');
    if (project!==filters().project) return;
    el('files').replaceChildren();
    if (!files.length) add(el('files'),'p','أضف أول مصدر للمشروع');
    for(const f of files){
      const row=add(el('files'),'div','');
      add(row,'b',f.file);
      add(row,'small',[f.discipline,f.level,f.date,f.count+' مقطع'].filter(Boolean).join(' · '));
      add(row,'button','حذف').onclick=handle(async()=>{
        if(confirm('حذف '+f.file+' من الفهرس؟')){
          await api('remove',{file:f.file});
          el('results').replaceChildren();
          await refresh();
        }
      });
    }
    await monitor();
  }
  async function ask(resume){
    if(el('remote').checked && !confirm('السماح بإرسال السؤال والمقاطع المسترجعة للمزود المضبوط؟')) return;
    const id=++epoch;
    el('submit').disabled=true;
    el('results').replaceChildren();
    try{
      const job=await api(resume?'resume':'ask',{trace_id:resume,approve_rerank:el('remote').checked});
      current=job.trace_id;
      el('cancel').hidden=false;
      note('الخطة · '+job.plan.join(' ← '));
      while(id===epoch){
        await new Promise(r=>setTimeout(r,300));
        const result=await api('poll',{trace_id:current});
        if(id!==epoch) return;
        if(['queued','running'].includes(result.status)) continue;
        note(result.error || result.review || (result.status==='stopped'?'توقفت المهمة':result.sources.length?'النتائج الموثّقة · '+result.sources.length:result.answer));
        if(result.status==='done') for(const hit of result.sources){
          const card=add(el('results'),'div','');
          add(card,'b',hit.citation);
          add(card,'p',hit.text);
          add(card,'small','BM25 '+hit.bm25+' · Cosine '+hit.cosine+' · RRF '+hit.score);
        }
        if (matchMedia('(max-width:720px)').matches) panel.querySelector('form').scrollIntoView({block:'nearest'});
        await monitor();
        break;
      }
    }finally{el('submit').disabled=false;el('cancel').hidden=true;}
  }
  el('close').onclick=()=>panel.close();
  document.querySelector('#openKnowledge').onclick=handle(async()=>{panel.showModal();await refresh();});
  el('project').oninput=()=>{epoch++;el('results').replaceChildren();el('files').replaceChildren();el('runs').replaceChildren();note('');};
  el('project').onchange=handle(refresh);
  el('apply').onclick=handle(async()=>{await api('rollback',{version:el('version').value});await monitor();note('تم تفعيل الإصدار '+el('version').value);});
  el('cancel').onclick=handle(()=>api('cancel',{trace_id:current}));
  panel.querySelector('form').onsubmit=handle(e=>{e.preventDefault();return ask();});
  el('upload').onchange=handle(async()=>{
    const file=el('upload').files[0];
    el('upload').value='';
    if(!file) return;
    if(file.size>12000000) throw Error('الحد 12 ميجابايت');
    if([...el('files').querySelectorAll('b')].some(b=>b.textContent===file.name) && !confirm('استبدال الملف السابق؟')) return;
    const data=filters();
    note('جارٍ فهرسة المستند محليًا…');
    const content=await new Promise((resolve,reject)=>{
      const reader=new FileReader();
      reader.onload=()=>resolve(reader.result.split(',')[1]);
      reader.onerror=reject;reader.readAsDataURL(file);
    });
    await api('index',{...data,file:file.name,content});
    if (matchMedia('(max-width:720px)').matches) panel.querySelector('aside details').open=false;
    note('تمت الفهرسة محليًا');
    await refresh();
  });
})();

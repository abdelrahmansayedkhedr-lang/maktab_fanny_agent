function teamName(id){
  return ({user:'أنت',system:'أداة النظام',manager:'المدير',team:'الفريق',report_tool:'أداة التقارير'})[id]||agentInfo(id).label||id
}
function approvalHeaders(){
  return {'Content-Type':'application/json','X-ERTH-Approval':'write','X-ERTH-Drawing':SIM?.drawing_id||''}
}
function showBoard(open){
  $('#chatDock').classList.toggle('expanded',open)
  $('#taskBoard').hidden=!open
  $('#managerBtn').textContent=open?'العودة للمسقط':'المدير والمهام'
  if(open)refreshBoard()
  fitCanvases()
}
const states={waiting:'في الانتظار',working:'شغال',done:'خلص',failed:'فشل',retry:'محتاج إعادة',blocked:'مدخلات ناقصة',running:'قيد التنفيذ',writing:'حفظ الملفات',approval:'بانتظار الموافقة',cancelled:'ملغي',conflict:'تعارض',advisory:'رأي للمراجعة',idle:'جاهز'}
function member(id){
  const a=agentInfo(id)
  return `<i style="background:${esc(a.color)}"></i>${esc(teamName(id))}`
}
let lastTeam='',boardVersion=0
async function managerPost(method,data,approval=false){
  const r=await fetch('/api/manager/'+method,{method:'POST',headers:approval?approvalHeaders():{'Content-Type':'application/json'},body:JSON.stringify(data)})
  if(!r.ok){alert((await r.json()).error);return false}
  await refreshBoard()
  return true
}
async function refreshBoard(){
  const pane=$('#taskBoard'),version=++boardVersion
  try{
    const {run,settings,roles}=await(await fetch('/api/manager',{cache:'no-store'})).json()
    if(version!==boardVersion)return
    const key=JSON.stringify([run,settings,ROSTER.map(a=>[a.id,a.connected,a.provider,a.status])])
    if(lastTeam===key)return
    lastTeam=key
    const tasks=run?.tasks||[]
    const members=ROSTER.filter(a=>roles.includes(a.id)||a.connected||tasks.some(t=>t.owner===a.id))
    const roster=members.map(a=>{
      const assigned=tasks.filter(t=>t.owner===a.id)
      const state=assigned.find(t=>t.status==='working')?.status||assigned.at(-1)?.status
      const availability=a.connected?'جسر':a.webhook_url?'Webhook':a.provider||'غير مربوط'
      return `<span>${member(a.id)} · ${esc(states[state]||availability)}</span>`
    }).join('')
    const header=`<header><b>المدير المركزي</b><span>${(run?.automatic??settings.automatic)?'توزيع تلقائي':'توزيع يدوي'} · ${run?'جولة '+run.round+' من '+run.limit+' · '+states[run.state]:'لا توجد مهمة نشطة'}</span><button id="teamSettings" class="btn">إعدادات الفريق</button></header>`
    const table=tasks.map(t=>`<tr><td>${t.priority}</td><td>${esc(t.title)}</td><td>${member(t.owner)}</td><td class="${t.status}">${states[t.status]}</td><td>${esc(t.inputs)} · ${esc(t.deps.map(k=>agentInfo(k).code).join('، ')||'مستقل')}</td><td>${esc(t.expected)}</td><td>${esc(t.via||'—')} ${t.attempts.length}</td></tr>`).join('')
    const actions=run?.state==='approval'?'<button class="btn btn-primary" data-choice="approve">أوافق على كتابة Word وExcel</button>':run?.state==='conflict'?'<button class="btn" data-choice="revise">١ مراجعة المدخلات</button>':''
    const last=run?.state==="done"?esc(run.decision):run?.events.filter(e=>e.sender==='manager'&&e.target==='user').slice(-2).map(e=>esc(e.text)).join(' · ')||''
    pane.innerHTML=header+'<div class="teamRoster">'+roster+'</div>'+(run?`<div class="teamTable"><table><thead><tr><th>أولوية</th><th>المهمة</th><th>المسؤول</th><th>الحالة</th><th>المدخلات والاعتماديات</th><th>المخرج المتوقع</th><th>المزود والمحاولات</th></tr></thead><tbody>${table}</tbody></table></div><footer>${last} ${actions?actions+' <button class="btn" data-choice="cancel">٢ إلغاء</button>':''}</footer>`:'<footer>ارفع لوحة ثم اطلب «حصر وتسعير اللوحة». اربط المختصين من مصفوفة الربط قبل إرسال الطلب.</footer>')
    $('#teamSettings').onclick=()=>teamSettings(settings,roles)
    pane.querySelectorAll('[data-choice]').forEach(b=>b.onclick=async()=>{
      b.disabled=true
      try{await managerPost('resolve',{choice:b.dataset.choice,id:run.id},b.dataset.choice==='approve')}finally{b.disabled=false}
    })
    if(run&&['conflict','approval'].includes(run.state)&&pane.hidden&&pane.dataset.shown!==run.id){
      pane.dataset.shown=run.id;showBoard(true)
    }
  }catch{lastTeam='';pane.textContent='تعذر تحديث مهام المدير'}
}
function teamSettings(s,roles){
  const modal=document.createElement('dialog')
  modal.id='teamDialog'
  const check=(key,label)=>`<label><input type="checkbox" name="${key}" ${s[key]?'checked':''}> ${label}</label>`
  const choices=ROSTER.filter(a=>roles.includes(a.id)||a.connected||a.webhook_url||a.provider)
  modal.innerHTML=`<form><h3>إعدادات المدير</h3>${check('enabled','تشغيل المدير تلقائيًا')}${check('automatic','التوزيع التلقائي وإعادة الإسناد')}${check('all','إلزام كل التخصصات بدل المختصين فقط')}
  <label>حد الجولات <input type="number" required name="rounds" min="1" max="3" value="${s.rounds}"></label>
  <button type="button" id="bindCalc" class="btn">ربط التخصصات غير المربوطة بحسابات اللوحة المحلية</button>
  <fieldset><legend>توزيع يدوي</legend>${roles.map(r=>`<label>${esc(teamName(r))}<select class="mini" name="${r}">${choices.map(a=>`<option value="${esc(a.id)}" ${a.id===(s.manual[r]||r)?'selected':''}>${esc(a.label)}</option>`).join('')}</select></label>`).join('')}</fieldset>
  <button class="btn btn-primary">حفظ للطلبات التالية</button> <button type="button" class="btn">إلغاء</button></form>`
  document.body.append(modal)
  const f=modal.querySelector('form')
  const toggle=()=>f.querySelector('fieldset').hidden=f.elements.automatic.checked
  f.elements.automatic.onchange=toggle;toggle()
  f.querySelector('#bindCalc').onclick=async()=>{
    if(!confirm('ربط التخصصات الفارغة بمزود حسابات HTTP محلي للحصر والتسعير فقط؟ لا يتضمن نموذج لغة.'))return
    if(await managerPost('local',{},true)){await pollRoster();await refreshBoard();modal.close()}
  }
  f.querySelector('button[type=button]:last-child').onclick=()=>modal.close()
  f.onsubmit=async e=>{
    e.preventDefault()
    const data=new FormData(f)
    if(await managerPost('settings',{enabled:data.has('enabled'),automatic:data.has('automatic'),all:data.has('all'),rounds:Number(data.get('rounds')),manual:Object.fromEntries(roles.map(k=>[k,data.get(k)]))}))modal.close()
  }
  modal.onclose=()=>modal.remove()
  modal.showModal()
}
$('#managerBtn').onclick=()=>showBoard($('#taskBoard').hidden)
setInterval(()=>{if(!$('#taskBoard').hidden)refreshBoard()},550)

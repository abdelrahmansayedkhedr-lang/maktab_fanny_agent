(() => {
 const root=document.createElement('section'), modal=document.createElement('dialog')
 root.id='social'; root.hidden=true; modal.id='peopleDialog'
 document.body.append(root,modal)
 const get=k=>localStorage.getItem('erth_'+k)
 const save=(k,v)=>localStorage.setItem('erth_'+k,v)
 const tr=(ar,en)=>get('lang')==='en'?en:ar
 const title=()=>[tr('المحادثات','Chats'),tr('جهات الاتصال','Contacts'),tr('الملف الشخصي','Profile')]
 const paths=['M21 11a9 9 0 0 1-13 8l-6 2 2-6A9 9 0 1 1 21 11Z','M3 21v-2a6 5 0 0 1 12 0v2M9 4a4 4 0 1 1 0 8 4 4 0 1 1 0-8M16 5q6 3 0 7M17 15q5 1 4 6','M4 21v-1a8 6 0 0 1 16 0v1M12 3a4.5 4.5 0 1 1 0 9 4.5 4.5 0 1 1 0-9','M12 5v14M5 12h14','M10 3a7 7 0 1 0 0 14 7 7 0 1 0 0-14M15 15l6 6','M3 20l1-5L16 3l5 5-12 12-6 1M14 5l5 5','M3 21v-1a6 5 0 0 1 12 0v1M9 4a4 4 0 1 1 0 8 4 4 0 1 1 0-8M16 11h7M19.5 7.5v7','M8 8h12v13H8zM4 16V4h12']
 const icon=i=>`<svg viewBox="0 0 24 24" width="22" height="22" stroke="currentColor" stroke-width="1.8" fill="none" stroke-linecap="round" stroke-linejoin="round"><path d="${paths[i]}"/></svg>`
 const btn=(key,label,cls='')=>`<button type="button" data-do="${esc(key)}" class="${cls}">${label}</button>`
 const add=()=>tr('إضافة صديق','Add friend'), pair=()=>tr('ربط وكيل','Link agent')
 const empty=()=>tr('لا توجد رسائل بعد','No messages yet')
 const pref=()=>({
  alerts:['♧',tr('الإشعارات','Notifications'),[tr('إيقاف','Off'),tr('تشغيل','On')]],
  examples:[icon(0),title()[0],[tr('عرض الأمثلة','Show examples'),tr('إخفاء الأمثلة','Hide examples')]],
  mode:['◐',tr('المظهر','Appearance'),[tr('تلقائي','Auto'),tr('داكن','Dark'),tr('فاتح','Light')]],
  size:['AA',tr('حجم نص المحادثات','Message size'),[tr('قياسي','Standard'),tr('صغير','Small'),tr('كبير','Large')]],
  lang:['◎',tr('اللغة','Language'),['العربية','English']]
 })
 const value=k=>k==='lang'?Number(get('lang')==='en'):Number(get(k)||0)
 const os=matchMedia('(prefers-color-scheme:light)')
 function theme(){
  const light=value('mode')===2||(!value('mode')&&os.matches)
  document.body.classList.toggle('day',light)
  document.body.style.setProperty('--chatFont',['15px','13px','19px'][value('size')])
  if(get('mode')!==null)setTheme(light?'light':'dark')
 }
 os.onchange=theme; theme()
 let invite='',tab=0,me=null,rooms=[],room='',linked=false,latest={},lastNote=0,seq=0
 const name=()=>esc(me?.name||tr('أنا','Me'))
 function avatar(){
  const photo=me&&localStorage.getItem('photo_'+me.id)
  return `<span class="face">${photo?.startsWith('data:image/jpeg;base64,')?' <img src="'+esc(photo)+'">':name().slice(0,1).toUpperCase()}</span>`
 }
 function row(id,n,body,time='',sample=false){
  return btn(id,`<span class="mosaic">${id==='office'?'<img src="/static/dome.svg">':sample?'<i>K</i><i>T</i><i>J</i><i>✦</i>':esc(n[0])}</span><span class="excerpt"><strong>${esc(n)} ${sample?'<small>'+tr('مثال','Example')+'</small>':''}</strong><span>${esc(body||empty())}</span></span><time>${esc(time)}</time>`,'thread')
 }
 const samples=()=>[[tr('الغرفة 419','Room 419'),tr('Codex: تم @Kevin: انخفض الملخص من 380 كلمة...','Codex: Done @Kevin: Summary down from 380 words…'),'12:48'],[tr('فريق المتجر','Store team'),tr('Muse: تحديث الموردين: تم التواصل مع 5، ورد 3 📦','Muse: Suppliers contacted 5, replied 3 📦'),'10:25']]
 function list(){
  const threads=root.querySelector('.threads')
  if(!threads)return
  threads.innerHTML=(tab===0?row('office',tr('وكلاء ','Agents of ')+(me?.name||'ERTH'),latest.text,latest.ts):'')+
    rooms.filter(r=>tab===0||r.friend).map(r=>row('room:'+r.id,r.name,r.preview,r.stamp?new Date(r.stamp*1000).toTimeString().slice(0,5):'')).join('')+
    (!tab&&!value('examples')?samples().map(([n,b,t],i)=>row('sample:'+i,n,b,t,true)).join(''):'')
  const term=root.querySelector('input')?.value.toLowerCase()||''
  for(const el of threads.children)el.hidden=!el.textContent.toLowerCase().includes(term)
 }
 function profile(){
  return `<div class="identity">${avatar()}<small>${tr('شخص','Person')}</small><h2>${name()}</h2>${esc(me?.bio||'')}
   ${me?btn('id',icon(7)+' ERTH ID '+me.id,'idcopy'):btn('login',tr('تسجيل الدخول','Sign in'),'outline')}</div>
   ${btn('edit',icon(5)+tr('تعديل الملف الشخصي','Edit profile'),'outline')}
   ${btn('invite',icon(6)+tr('دعوة الأصدقاء','Invite friends'),'outline')}
   <h3>${tr('وكلائي','My agents')}</h3>${btn('pair',icon(3)+pair()+' ‹','outline')}
   <h3>${tr('الإعدادات','Settings')}</h3><div class="settings">
   <a href="https://x.com/ERTH_ai" rel="noopener noreferrer" target="_blank">◁ ${tr('ما الجديد','What’s new')} <b>•</b><span dir="ltr">@ERTH_ai 𝕏</span></a>
   ${Object.entries(pref()).map(([k,[ic,l,opts]])=>btn('set:'+k,ic+' '+l+'<span>'+opts[value(k)]+' ‹</span>')).join('')}</div>
   ${me?btn('logout',tr('تسجيل خروج','Log out'),'outline'):''}`
 }
 function render(){
  root.innerHTML=`<div class="scroll">${tab===2?profile():`<div class="head">${btn(tab?'add':'new',icon(tab?6:3),'plus')}${tab?title()[1]:'ERTH'}</div>
  ${!tab?`<div class="stories">${btn('tab:2',avatar()+tr('أنا','Me'))}${btn('pair','<span>'+icon(3)+'</span>'+pair())}</div>
   <label class="query">${icon(4)}<input placeholder="${tr('بحث','Search')}"></label>
   ${linked||get('dismissed')?'':`<div class="banner">${btn('dismiss','×','dismiss')}${btn('pair','<span><i>✳</i><i>◈</i><i>M</i><i>✦</i></span><strong>'+tr('ربط أول وكيل','Link first agent')+'</strong>'+tr('يمكنك ربط الوكيل الذي تستخدمه بالفعل. يستغرق ذلك دقيقة تقريبًا.','Link the agent you already use. It takes about a minute.'))}</div>`}`:
  rooms.some(r=>r.friend)?'':`<div class="nobody"><img src="/static/friends.svg"><h2>${tr('لا أصدقاء بعد','No friends yet')}</h2><p>${tr('بعد إضافة الأصدقاء يمكنك إجراء محادثة خاصة معهم، أو ضمهم إلى مجموعة للعمل معًا.','Add friends to chat privately or work together in a group.')}</p>${btn('add',add(),'white')}</div>`}
   <div class="threads"></div>`}</div>
   <nav>${title().map((v,i)=>btn('tab:'+i,icon(i)+v,i===tab?'selected':'')).join('')}</nav>`
  list()
 }
 async function api(data={}){
  const id=++seq
  const d=await(await fetch('/api/people',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)})).json()
  if(d.error)throw Error(d.error)
  if(seq!==id)return
  const changed=rooms.length!==d.rooms.length
  me=d.me; invite=d.invite; rooms=d.rooms
  if(changed)render();else list()
  return d
 }
 function box(label,html){
  modal.innerHTML=btn('close','×','close')+'<h3>'+label+'</h3>'+html
  if(!modal.open)modal.showModal()
 }
 function form(action,fields){
  return `<form data-action="${action}">${fields}<button class="white">${tr('حفظ','Save')}</button></form>`
 }
 function showNotes(d){
  if(!d||!room||d.room!==room)return
  const panel=modal.querySelector('.notes')
  if(!panel||lastNote===d.notes.at(-1)?.id)return
  panel.innerHTML=d.notes.map(n=>`<p class="${me.id===n.sender?'mine':''}"><b>${esc(n.name)}</b><br>${esc(n.body)}</p>`).join('')||empty()
  if(lastNote&&value('alerts')&&window.Notification?.permission==='granted'&&d.notes.at(-1)?.sender!==me.id)new Notification('ERTH',{body:tr('رسالة جديدة','New message')})
  lastNote=d.notes.at(-1)?.id
  panel.scrollTop=panel.scrollHeight
 }
 function chat(d){
  room=d.room; lastNote=0
  box(esc(rooms.find(r=>r.id===room).name),`<div class="notes"></div><form data-action="send"><input name="text" autocomplete="off" required maxlength="4000"><button class="white">${tr('إرسال','Send')}</button></form>`)
  showNotes(d)
 }
 modal.onclose=()=>{room=''}
 modal.onsubmit=async e=>{
  e.preventDefault()
  const f=e.target, action=f.dataset.action
  const data=Object.fromEntries(new FormData(f))
  const photo=data.photo; delete data.photo
  try{
   if(photo?.size){
    const img=await createImageBitmap(photo),cv=document.createElement('canvas')
    cv.width=cv.height=140; cv.getContext('2d').drawImage(img,0,0,140,140)
    localStorage.setItem('photo_'+me.id,cv.toDataURL('image/jpeg'))
   }
   const d=await api({action,room,...data})
   if(action==='send'){f.reset();showNotes(d)}
   else if(action==='edit'){modal.close();render()}
   else if(d)chat(d)
  }catch(err){alert(err.message)}
 }
 async function click(e){
  const key=e.target.closest('[data-do]')?.dataset.do
  if(!key)return
  const [act,k,n]=key.split(':')
  try{
   if(act==='tab'){tab=Number(k);render();return}
   if(act==='close')return modal.close()
   if(act==='pair')return ERTH.openFirstAgent()
   if(act==='office')return office()
   if(act==='dismiss'){save('dismissed','1');render();return}
   if(act==='sample')return box(esc(samples()[k][0])+' · '+tr('مثال','Example'),esc(samples()[k][1]))
   if(act==='new')return box(title()[0],btn('add',add(),'outline')+btn('group',tr('مجموعة جديدة','New group'),'outline')+btn('office',tr('المكتب الفني','Technical office'),'outline'))
   if(act==='set'){
    const [,l,opts]=pref()[k]
    return box(l,opts.map((v,i)=>btn('option:'+k+':'+i,(i===value(k)?'✓ ':'')+v,'outline')).join(''))
   }
   if(act==='option'){
    if(k==='lang')ERTH.setLang(+n?'en':'ar')
    else {
     if(k==='alerts'&&+n&&(!window.Notification||await Notification.requestPermission()!=='granted'))throw Error(tr('الإشعارات غير متاحة','Notifications unavailable'))
     save(k,n)
    }
    theme();modal.close();render();return
   }
   if(act==='logout'){await fetch('/api/auth/logout',{method:'POST'});localStorage.removeItem('erth_onboarding_done');return location.replace('/?screen=auth')}
   if(!me){modal.close();return ERTH.openAuth()}
   if(act==='room')return chat(await api({room:k}))
   if(act==='id'||act==='invite'){
    const text=act==='id'?me.id:(location.hostname==='127.0.0.1'||location.hostname==='localhost'?invite:location.origin)+'/?friend='+me.id
    try{await navigator.clipboard.writeText(text);box(tr('تم النسخ','Copied'),esc(text))}catch{box(tr('انسخ يدويًا','Copy manually'),esc(text))}
   }
   if(act==='edit')box(name(),form('edit',`<input name="name" value="${name()}" maxlength="80" required><input name="bio" value="${esc(me.bio)}" placeholder="${tr('نبذة','Bio')}"><input type="file" name="photo" accept="image/*">`))
   if(act==='add'||act==='group')box(act==='add'?add():tr('مجموعة جديدة','New group'),form(act,(act==='group'?`<input name="title" placeholder="${tr('اسم المجموعة','Group name')}" required>`:'')+`<input name="members" placeholder="${act==='add'?tr('الاسم أو ERTH ID','Name or ERTH ID'):tr('الأرقام مفصولة بفاصلة ,','Comma-separated IDs')}" value="${esc(new URLSearchParams(location.search).get('friend')||'')}" required>`))
  }catch(err){alert(err.message)}
 }
 root.onclick=modal.onclick=click;root.oninput=list
 function office(){
  modal.close();root.hidden=true;document.body.classList.remove('withPeople');fitCanvases()
 }
 async function open(){
  me=null;rooms=[];tab=0
  try{await api()}catch{}
  try{linked=(await(await fetch('/api/agents/catalog')).json()).any_connected}catch{}
  root.hidden=false;document.body.classList.add('withPeople');render();fitCanvases()
  if(me&&new URLSearchParams(location.search).has('friend')){tab=1;render();root.querySelector('[data-do="add"]').click()}
 }
 window.peopleHome=open
 document.querySelector('#goHome').onclick=open
 window.addEventListener('erth-message',e=>{
  if(e.detail.agent==='system')return
  latest={...e.detail,text:e.detail.tldr||e.detail.text}
  if(!root.hidden)list()
 })
 setInterval(async()=>{
  if(root.hidden||!me||document.querySelector('.erth-overlay.open')||modal.querySelector('input:focus:not([name=text])'))return
  try{showNotes(await api({room}))}catch{}
 },4000)
})()

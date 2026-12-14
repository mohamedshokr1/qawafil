/* ===== قوافل — منطق الواجهة ===== */
const MONTHS=['يناير','فبراير','مارس','أبريل','مايو','يونيو','يوليو','أغسطس','سبتمبر','أكتوبر','نوفمبر','ديسمبر'];
const DAYS=['الأحد','الاثنين','الثلاثاء','الأربعاء','الخميس','الجمعة','السبت'];

/* النهاردة بيتقرا من ساعة الموبايل، مش مكتوب في الكود */
const NOW=new Date();
const TODAY=new Date(NOW.getFullYear(),NOW.getMonth(),NOW.getDate());

const d=s=>{const[a,b,c]=String(s).split('-').map(Number);return new Date(a,b-1,c)};
const day=x=>Math.round((x-TODAY)/864e5);
const fmt=s=>{const x=(typeof s==='string')?d(s):s;return x.getDate()+' '+MONTHS[x.getMonth()]};
/* اسم اليوم بيتحسب من التاريخ نفسه */
const wdDate=x=>{try{const s=x.toLocaleDateString('ar-EG',{weekday:'long'});if(s&&/[\u0600-\u06FF]/.test(s))return s}catch(e){}return DAYS[x.getDay()]};
const wd=s=>wdDate((typeof s==='string')?d(s):s);

/* بحث عربي: اسماعيلية = الإسماعيلية، فريج = فريج، الخ */
const norm=s=>(s==null?'':String(s))
  .replace(/[\u064B-\u0652\u0670\u0640]/g,'')
  .replace(/[أإآٱ]/g,'ا').replace(/ى/g,'ي').replace(/ة/g,'ه')
  .replace(/[^\p{L}\p{N}]+/gu,' ').trim().toLowerCase();

const pl=n=>n===1?'قافلة واحدة':n===2?'قافتين':(n>=3&&n<=10)?n+' قوافل':n+' قافلة';
const rel=x=>{const n=day(x);return n===0?'النهاردة':n===1?'بكرة':n===2?'بعد يومين':(n>=3&&n<=10)?'بعد '+n+' أيام':'بعد '+n+' يوم'};
const CHEV='<svg class="chev" width="7" height="11" viewBox="0 0 7 11" fill="none"><path d="M6 1L1.5 5.5 6 10" stroke="currentColor" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"/></svg>';
const SPEC_ORDER=['الباطنة','الأطفال','الرمد','الأسنان','النساء والتوليد','الجلدية','العظام','الجراحة','الأنف والأذن','تنظيم الأسرة'];
function normSpec(s){
  if(/نساء/.test(s))return 'النساء والتوليد';
  if(/أنف/.test(s))return 'الأنف والأذن';
  return s;
}

/* قافلة واحدة متكررة في مصدرين = كارت واحد */
function dedupe(list){
  const out=[];
  for(const c of list){
    const key=norm(c.governorate)+'|'+norm(c.village||c.facility||c.markaz||'');
    const f=d(c.date_from),t=d(c.date_to);
    const hit=out.find(o=>o.key===key&&o.f<=t&&f<=o.t);
    if(!hit){out.push({...c,key,f,t});continue}
    hit.f=new Date(Math.min(hit.f,f)); hit.t=new Date(Math.max(hit.t,t));
    hit.date_from=hit.f.getFullYear()+'-'+String(hit.f.getMonth()+1).padStart(2,'0')+'-'+String(hit.f.getDate()).padStart(2,'0');
    hit.date_to=hit.t.getFullYear()+'-'+String(hit.t.getMonth()+1).padStart(2,'0')+'-'+String(hit.t.getDate()).padStart(2,'0');
    const sp=[...(hit.specialties||[]),...(c.specialties||[])];
    hit.specialties=[...new Set(sp)];
    const map=new Map();
    [...(hit.sources||[]),...(c.sources||[])].forEach(s=>{if(s&&s.url&&!map.has(s.url))map.set(s.url,s)});
    hit.sources=[...map.values()];
    hit.services=[...new Set([...(hit.services||[]),...(c.services||[])])];
  }
  return out;
}

const CONVOYS=dedupe(DATA.convoys).map((c,i)=>{
  const f=c.f,t=c.t;
  let st='upcoming';
  if(t<TODAY)st='past'; else if(f<=TODAY&&t>=TODAY)st='today';
  const markaz=c.markaz?(c.markaz===c.governorate?'مركز '+c.markaz:c.markaz):null;
  const where=[c.facility||null,c.village||null,markaz].filter(Boolean).join(' · ')||c.governorate;
  return {...c,i,f,t,st,
    specs:[...new Set((c.specialties||[]).map(normSpec))],
    where,
    hay:norm([c.governorate,c.markaz,c.village,c.facility,where,...(c.specialties||[]),...(c.services||[])].join(' ')),
    src:(c.sources||[])[0]||null};
}).sort((a,b)=>a.f-b.f);

const GOVS=['الكل',...DATA.governorates];
const WHEN=[['today','النهاردة'],['tomorrow','بكرة'],['week','الأسبوع ده'],['upcoming','الجاي كله']];
const st={gov:'الكل',q:'',spec:null,when:'upcoming'};
const $=s=>document.querySelector(s);

function tagOf(c){
  if(c.st==='today')return `<span class="tag">النهاردة${c.t.getTime()!==c.f.getTime()?' — آخر يوم':''}</span>`;
  if(c.st==='past')return `<span class="tag past">انتهت</span>`;
  return `<span class="tag soon">${rel(c.f)}</span>`;
}
function rowHTML(c,showGov,i){
  const dd=c.f.getTime()!==c.t.getTime()?`<bdi dir="ltr">${c.f.getDate()}–${c.t.getDate()}</bdi> ${MONTHS[c.f.getMonth()]}`:`${c.f.getDate()} ${MONTHS[c.f.getMonth()]}`;
  const gov=showGov&&!c.where.includes(c.governorate)?` <em>· ${c.governorate}</em>`:'';
  return `<li class="row ${c.st==='past'?'dim':''}" data-i="${c.i}" style="animation-delay:${Math.min(i||0,8)*35}ms">
    <span class="d">${dd}</span><span class="p">${c.where}${gov}</span>${CHEV}</li>`;
}
function pickHero(){
  const pool=CONVOYS.filter(c=>st.gov==='الكل'||c.governorate===st.gov);
  const live=pool.filter(c=>c.st==='today').sort((a,b)=>a.t-b.t);
  if(live.length)return live[0];
  return pool.filter(c=>c.st==='upcoming')[0]||null;
}
function renderHero(){
  const c=pickHero(),h=$('#hero');
  if(!c){
    const past=CONVOYS.filter(x=>(st.gov==='الكل'||x.governorate===st.gov)&&x.st==='past').pop();
    h.innerHTML=`<p class="eyebrow">أقرب قافلة ليك</p>
      <h1 class="place" style="font-size:19px;margin-top:8px">مفيش قافلة منشورة${st.gov==='الكل'?'':` في ${st.gov}`} دلوقتي</h1>
      <p class="meta">${past?`آخر واحدة كانت ${fmt(past.date_from)} في ${past.markaz}.`:'مفيش أي قافلة مسجّلة.'} الإعلانات بتنزل قبل القافلة بأيام.</p>
      <button class="cta" id="notify"><span>فعّل التنبيه وأنا أقولك أول ما تنزل</span>${CHEV}</button>`;
    $('#notify').onclick=()=>toast('التنبيه شغال على المتصفح ده بس في الديمو');
    return;
  }
  const heroDate=c.st==='today'?TODAY:c.f;
  const multi=c.f.getTime()!==c.t.getTime();
  const sub=c.st==='today'?'':(multi?`إلى ${c.t.getDate()} ${MONTHS[c.t.getMonth()]}`:'');
  h.innerHTML=`<p class="eyebrow">أقرب قافلة ليك</p>
    <div class="daterow"><span class="dnum">${heroDate.getDate()}</span><span class="dmonth">${MONTHS[heroDate.getMonth()]}</span>
      ${sub?`<span class="dash">${sub}</span>`:''}</div>
    <h1 class="place">${c.where}</h1>
    <p class="meta"><span>${wdDate(heroDate)}</span>${c.where.includes(c.governorate)?'':`<span>·</span><span>${c.governorate}</span>`}${tagOf(c)}</p>
    ${c.specs.length?'':'<p class="meta warnline"><span>الإعلان مذكرش التخصصات — كلم المديرية قبل ما تروح</span></p>'}
    <hr>
    <div class="srcrow"><span>${c.src?`الإعلان: ${c.src.name} · ${fmt(c.src.published_at)}`:'مفيش مصدر مسجّل'}</span>
      ${c.src?`<a href="${c.src.url}" target="_blank" rel="noopener">افتح الخبر ↗</a>`:''}</div>
    <button class="cta" data-i="${c.i}"><span>${c.specs.length?'التخصصات وإيه اللي تجيبه':'التفاصيل والمصدر'}</span>${CHEV}</button>`;
  h.querySelector('.cta').onclick=e=>openSheet(+e.currentTarget.dataset.i);
}
function renderLists(){
  const hero=pickHero();
  const heroGov=hero?hero.governorate:(st.gov==='الكل'?null:st.gov);
  const up=CONVOYS.filter(c=>c.st!=='past'&&(!hero||c.i!==hero.i));
  const same=heroGov?up.filter(c=>c.governorate===heroGov).slice(0,3):up.slice(0,3);
  const other=up.filter(c=>c.governorate!==heroGov).slice(0,2);
  const lab=$('#nextlabel'); if(lab)lab.textContent=heroGov?'بعد كده في '+heroGov:'بعد كده';
  $('#next').innerHTML=same.length?same.map((c,i)=>rowHTML(c,false,i)).join(''):'<li class="emptyrow">مفيش قوافل تانية منشورة في المحافظة دي.</li>';
  $('#other').innerHTML=other.length?other.map((c,i)=>rowHTML(c,true,i)).join(''):'<li class="emptyrow">مفيش قوافل في محافظات تانية دلوقتي.</li>';
  document.querySelectorAll('.row').forEach(r=>r.onclick=()=>openSheet(+r.dataset.i));
}
function inWhen(c){
  if(st.when==='today')return c.st==='today';
  if(st.when==='tomorrow')return day(c.f)<=1&&day(c.t)>=1;
  if(st.when==='week')return c.t>=TODAY&&day(c.f)<=7;
  if(st.when==='upcoming')return c.st!=='past';
  return true;
}
function base(){ /* الفلتر اللي بيتحسب عليه أرقام الشيبس */
  return CONVOYS.filter(c=>{
    if(st.gov!=='الكل'&&c.governorate!==st.gov)return false;
    if(st.spec&&!c.specs.includes(st.spec))return false;
    if(!inWhen(c))return false;
    return true;
  });
}
function renderFilters(){
  const govCnt=g=>CONVOYS.filter(c=>inWhen(c)&&(g==='الكل'||c.governorate===g)).length;
  $('#govchips').innerHTML=GOVS.map(g=>`<button class="chip" data-gov="${g}" aria-pressed="${st.gov===g}">${g==='الكل'?'كل المحافظات':g}<span class="cn">${govCnt(g)}</span></button>`).join('');
  const whenCnt=w=>CONVOYS.filter(c=>{
    if(st.gov!=='الكل'&&c.governorate!==st.gov)return false;
    if(st.spec&&!c.specs.includes(st.spec))return false;
    const save=st.when; st.when=w; const ok=inWhen(c); st.when=save; return ok;
  }).length;
  $('#whenchips').innerHTML=WHEN.map(([k,l])=>`<button class="chip" data-when="${k}" aria-pressed="${st.when===k}">${l}<span class="cn">${whenCnt(k)}</span></button>`).join('');
  $('#specchips').innerHTML=SPEC_ORDER.map(s=>`<button class="chip" data-spec="${s}" aria-pressed="${st.spec===s}">${s}</button>`).join('');
  document.querySelectorAll('#govchips .chip').forEach(b=>b.onclick=()=>{st.gov=b.dataset.gov;renderAll()});
  document.querySelectorAll('#whenchips .chip').forEach(b=>b.onclick=()=>{st.when=b.dataset.when;renderAll()});
  document.querySelectorAll('#specchips .chip').forEach(b=>b.onclick=()=>{st.spec=st.spec===b.dataset.spec?null:b.dataset.spec;renderAll()});
}
function filtered(){
  const toks=norm(st.q).split(' ').filter(Boolean);
  return base().filter(c=>toks.length?toks.every(t=>c.hay.includes(t)):true);
}
function nearestElsewhere(){
  return CONVOYS.filter(c=>c.st!=='past'&&(st.gov==='الكل'||c.governorate!==st.gov))[0]||null;
}
function renderResults(){
  const list=filtered();
  $('#count').textContent=list.length?pl(list.length):'مفيش نتايج';
  $('#results').innerHTML=list.map((c,i)=>rowHTML(c,st.gov==='الكل',i)).join('');
  $('#results').querySelectorAll('.row').forEach(r=>r.onclick=()=>openSheet(+r.dataset.i));
  const active=st.gov!=='الكل'||st.spec||st.q.trim()||st.when!=='upcoming';
  $('#reset').hidden=!active;
  const govLabel=st.gov==='الكل'?'في مصر':`في ${st.gov}`;
  if(list.length){$('#emptystate').innerHTML='';return}
  const alt=nearestElsewhere();
  $('#emptystate').innerHTML=`<div class="empty"><h3>مفيش قافلة ${govLabel} بالمطلوب ده</h3>
    <p>الإعلانات بتنزل قبل القافلة بأيام، ومش كل محافظة بتنشر جدول شهري.</p>
    ${alt?`<div class="altrow" data-i="${alt.i}"><span class="ad">${alt.f.getTime()!==alt.t.getTime()?`<bdi dir="ltr">${alt.f.getDate()}–${alt.t.getDate()}</bdi> ${MONTHS[alt.f.getMonth()]}`:`${alt.f.getDate()} ${MONTHS[alt.f.getMonth()]}`}</span>
      <span class="ap">${alt.where} <em>· ${alt.governorate}</em></span>${CHEV}</div>`:''}
    <button id="notify2">فعّل التنبيه</button></div>`;
  const n=$('#notify2'); if(n)n.onclick=()=>toast('التنبيه شغال على المتصفح ده بس في الديمو');
  const a=document.querySelector('.altrow'); if(a)a.onclick=()=>openSheet(+a.dataset.i);
}
function renderMini(){
  const c=pickHero();
  if(!c){$('#mini').classList.remove('on');return}
  const dt=c.st==='today'?TODAY:c.f;
  $('#minitxt').innerHTML=`<b>${rel(dt)} · ${fmt(dt)}</b><span>${c.where}</span>`;
  $('#minibtn').onclick=()=>openSheet(c.i);
}
function renderAll(){
  $('#govname').textContent=st.gov==='الكل'?'كل المحافظات':st.gov;
  renderHero();renderLists();renderFilters();renderResults();renderMini();
}

const pad2=n=>String(n).padStart(2,'0');
const icsDate=x=>x.getFullYear()+pad2(x.getMonth()+1)+pad2(x.getDate());
function icsHref(c){
  const end=new Date(c.t.getFullYear(),c.t.getMonth(),c.t.getDate()+1);
  const desc=['قافلة طبية مجانية — '+c.governorate,
    c.specs.length?'التخصصات: '+c.specs.join('، '):'الإعلان مذكرش التخصصات',
    'الحضور بالأولوية، مش حجز مسبق.',
    c.src?'المصدر: '+c.src.url:''].filter(Boolean).join('\\n');
  const L=['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//Qawafil//AR//','CALSCALE:GREGORIAN','BEGIN:VEVENT',
    'UID:'+encodeURIComponent(c.id)+'@qawafil','DTSTAMP:'+icsDate(TODAY)+'T000000Z',
    'DTSTART;VALUE=DATE:'+icsDate(c.f),'DTEND;VALUE=DATE:'+icsDate(end),
    'SUMMARY:قافلة طبية مجانية — '+c.where,
    'LOCATION:'+c.where+'، '+c.governorate+'، مصر',
    'DESCRIPTION:'+desc,'END:VEVENT','END:VCALENDAR'];
  return 'data:text/calendar;charset=utf-8,'+encodeURIComponent(L.join('\r\n'));
}
const mapsHref=c=>'https://www.google.com/maps/search/?api=1&query='+encodeURIComponent(c.where.replace(/ · /g,' ')+' '+c.governorate+' مصر');

function openSheet(i){
  const c=CONVOYS.find(x=>x.i===i); if(!c)return;
  const saved=localStorage.getItem('saved-'+c.id)==='1';
  const specs=c.specs.length?`<div class="chips">${c.specs.map(s=>`<span class="chip flat">${s}</span>`).join('')}</div>`
    :`<div class="honest">الإعلان مذكرش التخصصات — كلم المديرية قبل ما تروح.</div>`;
  const svc=(c.services||[]).length?`<p class="svc">${c.services.join('، ')}</p>`:'';
  const src=(c.sources||[]).map(s=>`<div class="srcpanel" style="margin-bottom:9px">
      <div class="nm">${s.name}</div><div class="dt">${fmt(s.published_at)} · خبر منشور</div>
      <a href="${s.url}" target="_blank" rel="noopener">افتح الإعلان الأصلي ↗</a></div>`).join('')
    ||'<div class="honest">مفيش مصدر مسجّل للقافلة دي.</div>';
  const share='https://wa.me/?text='+encodeURIComponent(`${c.where} — ${fmt(c.date_from)}${c.f.getTime()!==c.t.getTime()?' إلى '+fmt(c.date_to):''}\nقافلة طبية مجانية (${c.governorate})\n${c.src?c.src.url:''}`);
  $('#sheetbody').innerHTML=`
    <p class="sh-date">${wdDate(c.f)} · ${fmt(c.date_from)}${c.f.getTime()!==c.t.getTime()?' — '+fmt(c.date_to):''}</p>
    <h3>${c.where}</h3>
    <p class="sh-meta">${c.governorate}${c.place_note?' · '+c.place_note:''}</p>
    <div style="margin-top:10px">${tagOf(c)}</div>
    <hr>
    <p class="sh-lab">التخصصات</p>${specs}
    ${svc?`<p class="sh-lab" style="margin-top:16px">كمان في القافلة</p>${svc}`:''}
    <p class="sh-lab" style="margin-top:20px">مين قال الكلام ده؟</p>${src}
    <div class="honest">دي قافلة كشف مجاني، مش حجز. الحضور بالأولوية، ومفيش رقم تليفون في الإعلان.</div>
    <div class="acts">
      <a class="act" href="${icsHref(c)}" download="qafila-${c.date_from}.ics"><span class="r">ضيفها في تقويم موبايلك</span>${CHEV}</a>
      <a class="act" href="${mapsHref(c)}" target="_blank" rel="noopener"><span class="r">افتح المكان في الخرايط</span>${CHEV}</a>
      <a class="act" href="${share}" target="_blank" rel="noopener"><span class="r">ابعت المكان على واتساب</span>${CHEV}</a>
      <button class="act" id="remind" aria-pressed="${saved}"><span class="r">فكرني قبلها بيوم</span><span>${saved?'مفعّل':CHEV}</span></button>
    </div>`;
  const rb=$('#remind');
  rb.onclick=()=>{
    const on=localStorage.getItem('saved-'+c.id)==='1';
    localStorage.setItem('saved-'+c.id,on?'0':'1');
    rb.setAttribute('aria-pressed',!on);
    rb.innerHTML=`<span class="r">فكرني قبلها بيوم</span><span>${!on?'مفعّل':CHEV}</span>`;
    toast(!on?'هنفكرك قبلها بيوم':'شيلنا التذكير');
  };
  $('#sheet').classList.add('on');$('#scrim').classList.add('on');
}
function closeSheet(){$('#sheet').classList.remove('on');$('#scrim').classList.remove('on')}
$('#scrim').onclick=closeSheet;$('#xclose').onclick=closeSheet;
document.addEventListener('keydown',e=>{if(e.key==='Escape')closeSheet()});
let tt;
function toast(m){const t=$('#toast');t.textContent=m;t.classList.add('on');clearTimeout(tt);tt=setTimeout(()=>t.classList.remove('on'),2200)}

$('#q').addEventListener('input',e=>{st.q=e.target.value;renderResults()});
$('#reset').onclick=()=>{st.gov='الكل';st.spec=null;st.q='';st.when='upcoming';$('#q').value='';renderAll()};
function openPicker(){
  const cnt=g=>CONVOYS.filter(c=>c.st!=='past'&&(g==='الكل'||c.governorate===g)).length;
  $('#sheetbody').innerHTML=`<p class="sh-date">المحافظة</p><h3 style="margin-bottom:14px">إنت فين؟</h3>`+
    GOVS.map(g=>`<button class="pickrow" data-gov="${g}" data-on="${st.gov===g?1:0}">
      <span>${g==='الكل'?'كل المحافظات':g}</span><span class="n">${cnt(g)?`${cnt(g)} ${cnt(g)===1?'قافلة':'قوافل'} جاية`:'مفيش قوافل'}</span></button>`).join('');
  $('#sheetbody').querySelectorAll('.pickrow').forEach(b=>b.onclick=()=>{
    st.gov=b.dataset.gov;closeSheet();renderAll();
    toast('بقت: '+(st.gov==='الكل'?'كل المحافظات':st.gov));
  });
  $('#sheet').classList.add('on');$('#scrim').classList.add('on');
}
$('#govbtn').onclick=openPicker;

/* شريط أقرب قافلة بيظهر لما الهيرو يغيب */
if('IntersectionObserver' in window){
  new IntersectionObserver(([e])=>{
    $('#mini').classList.toggle('on',!e.isIntersecting&&window.scrollY>80);
  },{rootMargin:'-8px 0px 0px 0px'}).observe($('#hero'));
}
const upd=$('#upd'); if(upd)upd.textContent=fmt(DATA.generated_at);
renderAll();

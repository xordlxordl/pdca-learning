const $=id=>document.getElementById(id)
let ko=!navigator.language.startsWith('en'),profile='codex',days=28,cached,seq=0
const t=(k,e)=>ko?k:e
const pct=(n,d)=>d?Number((100*n/d).toFixed(1))+'%':'—'
const pp=v=>v==null?'—':(v>0?'+':'')+Number(v.toFixed(2))+' %p'
const rate=s=>pct(s.passed,s.n)
const card=(label,num,desc)=>'<article><div class="label">'+label+'</div><div class="metric">'+num+'</div><p>'+desc+'</p></article>'
function bar(label,s,color){
  return '<div class="rate"><div class="row"><span>'+label+'</span><b>'+s.passed+' / '+s.n+' · '+rate(s)+'</b></div><div class="bar"><svg viewBox="0 0 100 10" preserveAspectRatio="none"><rect height="10" width="'+(s.percent||0)+'" fill="'+color+'"/></svg></div></div>'
}
function trend(series){
  const entries=Object.entries(series)
  const max=Math.max(1,...entries.map(([,s])=>s.prompts)),w=426/entries.length
  let html='<svg viewBox="0 0 476 180" role="img" aria-labelledby="trend chartLabel">'
  for(const v of new Set([0,Math.round(max/2),max])){
    let y=143-126*v/max
    html+='<path d="M33 '+y+'H464" stroke="#dfe9eb"/><text x="26" y="'+(y+4)+'" text-anchor="end" font-size="12" fill="#567">'+v+'</text>'
  }
  entries.forEach(([date,s],i)=>{
    const x=34+w*(i+.5),b=Math.min(w*.23,18)
    const hint=date+' · '+t('질문','Prompts')+' '+s.prompts+' · '+t('초기','Initial')+' '+s.initial+' · '+t('현재','Live')+' '+s.live
    html+='<g><title>'+hint+'</title>'
    ;[s.prompts,s.initial,s.live].forEach((v,j)=>{
      const h=126*v/max
      html+='<rect x="'+(x+b*(j-1.5))+'" width="'+b+'" y="'+(143-h)+'" height="'+h+'" rx="1" fill="'+['#b5c8cf','#5563b1','#007866'][j]+'"/>'
    })
    html+='<rect x="'+(x-w/2)+'" y="5" width="'+w+'" height="139" fill="transparent"/></g>'
    if(i%Math.ceil(entries.length/6)===0)html+='<text font-size="12" x="'+x+'" y="166" text-anchor="middle" fill="#567">'+date.slice(5).replace('-','/')+'</text>'
  })
  $('chart').innerHTML=html+'</svg>'
}
function render(){
  if(!cached)return
  const data=cached.profiles[profile]
  document.documentElement.lang=ko?'ko':'en'
  $('language').textContent=ko?'EN':'한국어'
  $('title').textContent=t('학습 효과','Learning outcomes')
  $('timestamp').textContent=cached.as_of.replace('T',' ')+' · '+t('이 PC 기준 · 30초마다 갱신','Local time · Refreshes every 30s')
  $('range').innerHTML=[1,7,28,90].map(n=>'<option value="'+n+'" '+(days===n?'selected':'')+'>'+(n===1?t('오늘','Today'):t('최근 '+n+'일','Last '+n+' days'))+'</option>').join('')
  document.querySelectorAll('[data-profile]').forEach(el=>el.setAttribute('aria-pressed',el.dataset.profile===profile))
  $('error').hidden=!data.error
  $('body').hidden=!!data.error
  if(data.error){$('error').textContent=t('기록을 읽을 수 없습니다. 파일 형식과 권한을 확인하세요.','Cannot read this profile. Check permissions and data format.');return}
  const r=data.report,m=data.totals,a=r.all,delta=r.adjusted_delta_pp
  $('kpis').innerHTML=card(t('보정 통과율 차이','Adjusted difference'),pp(delta),t('비교 그룹 '+r.overlap_strata+'개 · 가중치 '+r.overlap_weight,r.overlap_strata+' shared groups · Weight '+r.overlap_weight))+
    card(t('검증한 작업','Tasks checked'),a.reuse.n+a.baseline.n,t('교훈 재사용 ','With reuse ')+a.reuse.n)+
    card(t('새로 일치한 질문','Newly matched prompts'),t(m.gained+'건',m.gained),t('초기에만 일치한 질문 '+m.lost+'건','Initial-only prompts '+m.lost))+
    card(t('도움이 된 추천','Helpful ratings'),m.up+' / '+(m.up+m.down),t('미평가 ','Unrated ')+(m.live-m.up-m.down))
  $('compare').textContent=t('최초 통과율','First-attempt pass rate')
  $('explain').textContent=t('아래는 전체 비율입니다. 상단 차이는 프로젝트와 작업 유형을 맞춰 계산합니다.','Raw rates below. The adjusted difference matches projects and task types.')
  $('rates').innerHTML=bar(t('교훈 미사용','Without reuse'),a.baseline,'#5563b1')+bar(t('교훈 재사용','With reuse'),a.reuse,'#007866')
  $('caution').textContent=delta==null?t('두 그룹에 공통된 작업 유형과 프로젝트가 있어야 비교할 수 있습니다.','No comparable tasks yet. Both groups need the same project and task type.'):r.overlap_weight<10?t('비교 표본이 적습니다. 개선이나 악화를 판단하기 이릅니다.','Small overlap. Too early to infer a change.'):t('관찰값입니다. 난이도나 기록 누락의 영향을 받을 수 있습니다.','Observational results may reflect task difficulty or incomplete records.')
  $('trend').textContent=t('같은 질문에서 찾은 교훈','Same questions, two indexes')
  $('chartLabel').textContent=t('질문 '+m.prompts+' · 동일 질문 반복 '+m.repeat+' · 응답 종료 '+m.stops,'Prompts '+m.prompts+' · Exact repeats '+m.repeat+' · Stops '+m.stops)
  if(m.prompts)trend(data.series)
  else $('chart').innerHTML='<div class="empty">'+t('아직 수집된 질문이 없습니다. 플러그인과 훅을 활성화한 뒤 새 세션에서 질문해 보세요.','No prompts received. Enable the plugin and hooks, then start a new session.')+'</div>'
  $('legend').innerHTML='<span>'+t('질문','Prompts')+' '+m.prompts+'</span><span><i class="dot initial"></i>'+t('첫 질문 기준','Initial index')+' '+pct(m.initial,m.prompts)+'</span><span><i class="dot"></i>'+t('당시 최신 교훈','Live index')+' '+pct(m.live,m.prompts)+'</span>'
  $('feedbackTitle').textContent=t('추천 교훈 평가','Review suggestions')
  $('hook').textContent=data.last?t('마지막 훅 ','Last hook ')+data.last.replace('T',' '):t('훅 수신 대기','Waiting for hooks')
  $('detail').textContent=t('도움 안 됨을 누르면 같은 버전의 교훈은 자동 추천에서 빠집니다. 다시 누르면 취소됩니다.','Not helpful mutes that version for future suggestions. Click again to undo.')
  $('list').replaceChildren()
  if(data.muted.length){
    const details=document.createElement('details'), summary=document.createElement('summary')
    summary.textContent=t('자동 추천 제외 내역 · 전체 기간 ','Muted suggestions · All dates ')+data.muted.length
    details.append(summary)
    data.muted.forEach(row=>{
      const line=document.createElement('div'),btn=document.createElement('button')
      line.className='item'
      line.textContent=row.lesson+' · '+row.stamp.replace('T',' ')
      btn.textContent=t('제외 취소','Undo mute')
      btn.onclick=()=>submitVote(row.id,0,btn)
      line.append(btn)
      details.append(line)
    })
    $('list').append(details)
  }
  if(!data.rows.length&&!data.muted.length)$('list').innerHTML='<div class="empty">'+t('추천한 교훈이 생기면 여기에서 평가할 수 있습니다.','Suggestions will appear here for review.')+'</div>'
  data.rows.forEach(row=>{
    const el=document.createElement('div')
    el.className='item'
    el.innerHTML='<div><strong></strong><div class="minor"></div></div><div class="votes"></div>'
    el.querySelector('strong').textContent=row.lesson
    const checked=row.verified==null?t('이전 버전','Inactive'):row.verified?t('재검증 완료','Verified'):t('재검증 전','Unchecked')
    el.querySelector('.minor').textContent=row.stamp.replace('T',' ')+' · '+checked+' · '+(row.initial?t('초기에도 일치','Initial match'):t('신규 일치','New match'))+(row.repeated?t(' · 반복 질문',' · Repeat'):'')
    for(const v of [1,-1]){
      const btn=document.createElement('button')
      btn.textContent=v===1?t('도움 됨','Helpful'):t('도움 안 됨','Not helpful')
      btn.setAttribute('aria-pressed',row.vote===v)
      btn.onclick=()=>submitVote(row.id,row.vote===v?0:v,btn)
      el.querySelector('.votes').append(btn)
    }
    $('list').append(el)
  })
  $('foot').textContent=t('로컬 전용 · 대화 원문 저장 안 함 · 교훈 일치와 응답 종료 횟수는 작업 성공으로 집계하지 않습니다.','Local only · No conversation text stored · Matches and stops do not count as task successes.')
}
async function submitVote(id,vote,btn){
  btn.disabled=true
  try{
    const result=await fetch('/api/vote',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({profile,id,vote})})
    if(!result.ok)throw Error()
    await refresh()
  }catch{btn.disabled=false;showError()}
}
function showError(){$('error').hidden=false;$('error').textContent=t('새 데이터를 가져오지 못했습니다. 로컬 서버를 확인하세요.','Could not refresh. Check your local server.')}
async function refresh(){
  const id=++seq
  try{
    const response=await fetch('/api/report?days='+days)
    if(!response.ok)throw Error()
    const json=await response.json()
    if(id===seq){cached=json;render()}
  }catch{showError()}
}
$('refresh').onclick=refresh
$('language').onclick=()=>{ko=!ko;render()}
$('profiles').onclick=e=>{if(e.target.dataset.profile){profile=e.target.dataset.profile;render()}}
$('range').onchange=e=>{days=Number(e.target.value);refresh()}
refresh()
setInterval(()=>{if(!document.hidden&&!document.querySelector('.feedback:focus-within,details[open]'))refresh()},30000)

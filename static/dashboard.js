const $ = s => document.querySelector(s)
const colors = ['#3868ce','#8654cd','#009083','#818da7','#b74399','#cb7700','#df4735','#177993']
const color = p => colors[$('#filter').selectedIndex ? $('#filter').selectedIndex-1 : p.index]
const pct = n => n == null ? '—' : n.toFixed(2)+'%'
const ms = n => n == null ? '—' : Math.round(n).toLocaleString('en-US')+' ms'
const cost = p => p.cost_usd == null ? '—' : p.cost_usd.toLocaleString('en-US',{style:'currency',currency:'USD'})
const flag = p => p.cost_incomplete ? '<em>Incomplete</em>' : ''
const dot = p => '<i style="background:'+color(p)+'"></i>'+p.service
const card = (title,value,note) => '<article>'+title+'<b>'+value+'</b><p>'+note+'</p></article>'

function chart(list){
  const max = Math.max(1,...list.flatMap(p=>p.trend.map(t=>t.p95_ms)))
  const step = Math.ceil(max/40)*10
  const x = i=>60+i*144
  const y = n=>184-42*n/step
  let svg = ''
  for(let i=0;i<=4;i++){
    const h=y(i*step)
    svg+='<path d="M54 '+h+'H936" stroke="#e1e7ef"/><text x="44" y="'+(h+4)+'" text-anchor="end">'+i*step+'</text>'
  }
  list[0].trend.forEach((t,i)=>svg+='<text x="'+x(i)+'" y="211" text-anchor="middle">'+t.date.slice(5)+'</text>')
  for(const p of list){
    let prev=null
    p.trend.forEach(({date,p95_ms:n},i)=>{
      if(n==null){prev=null;return}
      const point=x(i)+' '+y(n)
      if(prev) svg+='<path stroke="'+color(p)+'" stroke-width="2.6" d="M'+prev+'L'+point+'"/>'
      svg+='<circle cx="'+x(i)+'" cy="'+y(n)+'" r="4" fill="'+color(p)+'"><title>'+p.service+' · '+date+' · '+ms(n)+'</title></circle>'
      prev=point
    })
  }
  $('svg').innerHTML=svg
  $('#legend').innerHTML=list.map(p=>'<span>'+dot(p)+'</span>').join('')
}

async function get(url){
  const response=await fetch(url)
  if(!response.ok) throw Error('Unable to load '+url)
  return response.json()
}
function fail(e){$('#error').textContent=e.message}
let version=0
async function update(){
  const id=++version
  const d=await get('/api/usage?service='+encodeURIComponent($('#filter').value))
  if(id!==version)return
  const list=d.services
  list.forEach((p,index)=>p.index=index)
  const k=list.find(p=>p.service===d.kpi_service)
  $('#period').textContent=d.start+' — '+d.end
  $('#cards').innerHTML=card('Error rate',pct(d.error_pct),d.errors.toLocaleString()+' errors over the period')+
    card('Total cost · USD',cost(d),flag(d)+' Known costs for the period')+
    card(list.length > 1 ? 'Worst service p95 (7-day mean)' : '7-day mean of daily p95',ms(k.recent.p95_ms),(list.length>1?'Worst service · ':'')+k.service)
  chart(list)
  $('#comparison').textContent='Last 7 days vs. preceding '+d.baseline_days+' days. Latency is the mean daily p95 per service.'
  $('tbody').innerHTML=list.sort((a,b)=>b.alerts.length-a.alerts.length).map(p=>
    '<tr>'+[dot(p),pct(p.recent.error_pct),pct(p.baseline.error_pct),ms(p.recent.p95_ms),ms(p.baseline.p95_ms),
      cost(p)+' '+flag(p),p.alerts.map(a=>'<em>'+a+'</em>').join(' ')||'<em class="good">Stable</em>']
    .map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('')
}
$('#filter').onchange=()=>update().catch(fail)
update().catch(fail)
get('/api/issues').then(d=>{
  $('#count').textContent='· '+d.issues.length+' findings across all services'
  for(const i of d.issues){
    const r=i.record||i
    const line=document.createElement('p')
    line.textContent=[r.date,r.service,i.type.replaceAll('_',' '),i.row?'Row '+i.row:'',i.note||(i.kept_row?'Kept row '+i.kept_row:'')].filter(Boolean).join(' · ')
    $('#issues').append(line)
  }
}).catch(fail)

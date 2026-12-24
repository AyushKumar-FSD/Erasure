'use strict'
const $ = id => document.getElementById(id)
const dlg = document.querySelector('dialog')
const isolated = document.documentElement.hasAttribute('data-isolated')
let session
const icons = {
  studio:'M3 5h18v14H3z M3 10h18 M9 10v9 M6 7.5h.1',
  website:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0 M3 12h18 M12 3q-8 9 0 18 8-9 0-18',
  planner:'M3 4h7v7H3z M14 4h7v7h-7z M3 15h7v6H3z M14 15h7v6h-7z',
  customers:'M15 21v-2a5 5 0 0 0-5-5H7a5 5 0 0 0-5 5v2 M12.5 7.5a4 4 0 1 1-8 0 4 4 0 1 1 8 0 M16 4a4 4 0 0 1 0 7.5 M17 14a5 5 0 0 1 5 5v2',
  graph:'M9 2h6v6H9z M2 16h6v6H2z M16 16h6v6h-6z M12 8v4M5 16v-4h14v4',
  policies:'M12 2Q8 5 3 5v6q0 7 9 11 9-4 9-11V5q-5 0-9-3z M8 12l2.5 2.5L16 9',
  ledger:'M6 4H4v17h16V4h-3 M8 2h8v5H8z M8 12h8 M8 16h6',
  proof:'M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-2 2 M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l2-2',
  scan:'M3 8V4a1 1 0 0 1 1-1h4 M16 3h4a1 1 0 0 1 1 1v4 M21 16v4a1 1 0 0 1-1 1h-4 M8 21H4a1 1 0 0 1-1-1v-4 M2 12h20',
  db:'M3 6a9 3.5 0 1 0 18 0 9 3.5 0 1 0-18 0 M3 6v12a9 3.5 0 0 0 18 0V6 M3 12a9 3.5 0 0 0 18 0',
  help:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0 M9 9a3 3 0 1 1 5 2.25q-2 1-2 2.75 M12 17v.1',
  moon:'M21 13A9 9 0 0 1 11 3 9.1 9.1 0 1 0 21 13Z',
  sun:'M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0 M12 2v2 M12 20v2 M2 12h2 M20 12h2 M5 5l1.5 1.5 M17.5 17.5 19 19 M19 5l-1.5 1.5 M6.5 17.5 5 19',
  user:'M16 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0 M4 21v-1a6 6 0 0 1 6-6h4a6 6 0 0 1 6 6v1',
  table:'M4 3h16a1 1 0 0 1 1 1v16a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1z M3 9h18 M3 15h18 M10 9v12',
  file:'M14 2H5v20h14V7z M14 2v6h5 M9 12h6 M9 16h4',
  down:'M6 9l6 6 6-6', right:'M9 6l6 6-6 6', close:'M6 6l12 12M6 18 18 6', plus:'M12 5v14M5 12h14', minus:'M5 12h14',
  expand:'M9 4H4v5 M15 4h5v5 M20 15v5h-5 M4 15v5h5',menu:'M3 6h18M3 12h18M3 18h18',
  search:'M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0 M16 16l5 5',
  filter:'M3 6h4m4 0h10M3 18h10m4 0h4M9 4a2 2 0 1 1 0 4 2 2 0 1 1 0-4M15 16a2 2 0 1 1 0 4 2 2 0 1 1 0-4',
  download:'M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5', check:'M4 12l5 5L20 6',
  copy:'M9 9h12v12H9z M5 15H3V3h12v2', refresh:'M20 5v6h-6 M20 11a8 8 0 1 0-1 5',
  delete:'M3 6h18 M9 6V3h6v3 M5 6l1 15h12l1-15 M10 10v7 M14 10v7',
  anonymize:'M3 3l18 18 M9 5q7-2 13 7l-3 4 M15 18q-7 3-13-6l3-4 M10 10a3 3 0 0 0 4 4',
  retain:'M5 10h14v11H5z M8 10V7a4 4 0 0 1 8 0v3 M12 15v2',skip:'M6 5l10 7-10 7z M19 5v14',
}
const icon = (name, size=18) => `<svg aria-hidden="true" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="${icons[name]}"/></svg>`
const esc = value => String(value ?? '').replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
const stamp = value => new Date(value).toLocaleString('en-GB',{day:'numeric',month:'short',year:'numeric',hour:'2-digit',minute:'2-digit',second:'2-digit'})
const title = value => value[0].toUpperCase()+value.slice(1)
const button = (action,text,symbol,cls='') => `<button class="${cls}" data-do="${action}">${icon(symbol)}${text}</button>`
const small = (action,label,symbol) => `<button class="icon-only" data-do="${action}" title="${label}" aria-label="${label}">${icon(symbol,17)}</button>`
const pages = {studio:'Demo studio',website:'Customer view',planner:'Erasure planner',customers:'Customers',graph:'Schema graph',policies:'Policies',ledger:'Request ledger',proof:'Proof log',scan:'Residue scan'}
const actions = ['delete','anonymize','retain','skip']
const badge = a => actions.includes(a)
  ? `<span class="badge ${a}">${icon(a,14)}${title(a)}</span>` : '<span class="badge unclassified">Unclassified</span>'
const search = text => `<label class="search">${icon('search',17)}<input type="search" placeholder="${text}" aria-label="${text}"></label>`
const hashBox = hash => `<div class="hash"><code>${esc(hash)}</code>${small('copy','Copy hash','copy')}</div>`
let view, data, historyData, residue, busy=false, zoom=1, observer, toastTimer
function page(){
  const key=location.hash.slice(1).split('/').at(-1)
  return Object.hasOwn(pages,key)?key:'studio'
}
const routeTo = (key,site=data.schema) => key==='studio'?'#studio':`#${site}/${key}`
const scoped = () => data.tables.filter(t=>t.before!==null)
const ruleFor = t => actions.includes(t.rule.action) ? t.rule.action : 'unclassified'
const sums = () => scoped().reduce((s,t)=>{s[ruleFor(t)]=(s[ruleFor(t)]||0)+t.before;return s}, {})
const changes = () => scoped().reduce((sum,t)=>sum+t.changed,0)
const sumRows = () => scoped().reduce((sum,t)=>sum+t.before,0)
function impact(){
  if(data.blockers.length) return 'Execution blocked. No customer records have changed.'
  const deleted=scoped().filter(t=>t.rule.action==='delete').reduce((n,t)=>n+t.changed,0)
  const cleared=changes()-deleted
  return `${sumRows()} linked rows · ${deleted} ${data.executed?'deleted':'to delete'} · ${cleared} ${data.executed?'anonymized':'to anonymize'} · ${sumRows()-changes()} unchanged`
}

$('nav').innerHTML=Object.entries(pages).map(([key,text])=>
  (key==='website'?'<h2 id="workspace">Workspace</h2>':key==='ledger'?'<h2>Audit</h2>':'')+
  `<a data-page="${key}" href="#${key}">${icon(key,19)}${text}</a>`).join('')
$('help').innerHTML=icon('help',19)+'How it works'
document.querySelector('[data-do="menu"]').innerHTML=icon('menu',24)
function theme(dark){
  document.documentElement.classList.toggle('dark',dark)
  $('theme').innerHTML=icon(dark?'sun':'moon',19)+(dark?'Light mode':'Dark mode')
  localStorage.setItem('erasure-theme',dark?'dark':'light')
}
theme(localStorage.getItem('erasure-theme')==='dark')

function toast(text){
  clearTimeout(toastTimer)
  $('toast').textContent=text
  $('toast').hidden=false
  toastTimer=setTimeout(()=>$('toast').hidden=true,3000)
}
function modal(name,body){
  if(!dlg.open) dlg.scrollTop=0
  $('dialog-body').innerHTML=`<div class="modal-head"><h2 id="dialog-title">${esc(name)}</h2>${small('close','Close','close')}</div>${body}<p id="modal-error" role="alert" hidden></p>`
  dlg.showModal()
}
function failure(message){
  const box=dlg.open?$('modal-error'):$('alert')
  box.innerHTML=esc(message)+(dlg.open?'':button('reload','Reload','refresh'))
  box.hidden=false
  if(!dlg.open) window.scrollTo(0,0)
}
function connection(ok){
  $('database').innerHTML=`<span class="db-icon">${icon('db',20)}</span><div><strong>${isolated?'Private session':'Local demo'}</strong><span>${ok?'PostgreSQL '+esc(view.version.split(' ')[0]):'Disconnected'}</span></div><i class="${ok?'online':''}" title="${ok?'Connected':'Offline'}"></i>`
}
async function post(route,body){
  const headers={'Content-Type':'application/json'}
  if(session) headers['X-Demo-CSRF']=session.csrf
  const response=await fetch('/api/'+route,{method:'POST',headers,body:JSON.stringify(body)})
  const answer=await response.json()
  if(!response.ok){
    if(response.status===503) connection(false)
    if(isolated && [401,403].includes(response.status)){
      session=null
      view=data=historyData=residue=null
      connection(false)
      if(dlg.open) dlg.close()
      $('content').innerHTML=''
    }
    throw new Error(answer.error)
  }
  return answer
}
async function request(route,body={}){
  if(busy) return
  busy=true
  $('alert').hidden=true
  $('content').setAttribute('aria-busy','true')
  const submit=dlg.querySelector('.primary,.danger')
  if(submit) submit.disabled=true
  if(route==='reset') submit.textContent='Restoring…'
  try{
    if(isolated && !session) session=await post('session',{})
    if(route==='reset'){
      await post('reset',{confirm:'RESET'})
      history.replaceState(null,'','#studio')
      location.reload()
      return
    }
    const answer=await post(route,{site:data?.schema||'wallet',...body})
    if(route==='history') historyData=answer
    else if(route==='scan') residue=answer
    else {
      view=answer
      data=view.record
      historyData=null
      residue=data.executed?{hits:data.hits,at:data.at}:null
      if(dlg.open) dlg.close()
    }
    connection(true)
    return true
  }catch(error){
    if(error instanceof TypeError) connection(false)
    if(route==='execute' && dlg.open) dlg.close()
    failure(error instanceof TypeError ? 'Connection lost. Check the request ledger before retrying.' : error.message)
    if(!view) $('content').innerHTML='<p class="loading">Reload the dashboard to try again.</p>'
  }finally{
    busy=false
    if(submit) submit.disabled=false
    if(route==='reset') submit.textContent='Reset my demo'
    $('content').setAttribute('aria-busy','false')
  }
}

function heading(text,tools=''){
  return `<header><div><h1>${pages[page()]}</h1><p>${text}</p></div><div class="tools">${tools}</div></header>`
}
const picker = () => `<button class="picker" data-do="choose">${icon('user')}Customer #${view.customer}${icon('down',16)}</button>`
function planner(){
  let controls=picker(), notice=''
  if(data.executed){
    controls+=button('download','Download report','download','primary')
    notice=`<div class="notice success"><div><strong>Erasure completed</strong><p>${changes()} rows changed. Proof #${data.proof[0]} verified. ${Object.keys(data.hits).length} tables have format matches across the schema.</p></div>
      <a href="${routeTo('scan')}">Review scan</a>${button('reload','New preview','refresh')}</div>`
  }else if(data.hash){
    controls+=button('download','Report','download')
    if(!data.blockers.length && changes()) controls+=button('review','Review & execute','policies','primary')
    notice=`<div class="notice"><div><strong>Dry run · ${changes()} proposed changes</strong><p>Plan SHA-256</p>${hashBox(data.hash)}</div>${button('reload','New preview','refresh')}</div>`
  }else if(!data.blockers.length && changes()){
    controls+=button('generate','Generate plan','file','primary')
  }else if(!changes() && !data.blockers.length){
    notice='<div class="notice">No further changes are planned for this customer. Retained and skipped records are still listed.</div>'
  }
  if(data.blockers.length) notice+=`<div class="notice warning">${data.blockers.map(esc).join('<br>')}</div>`
  return heading(impact(),controls)+notice+
    `<div class="overview">${graphPanel()}${breakdown()}</div>`+tablePanel()
}

function breakdown(){
  const totals=sums(), total=sumRows()
  let start=0
  const list=actions.concat(totals.unclassified?['unclassified']:[])
  const arcs=list.map(a=>{
    if(!totals[a]) return ''
    const length=totals[a]*100/total
    const arc=`<circle cx="90" cy="90" r="73" class="${a}" pathLength="100" stroke-dasharray="${Math.max(length-0.72,.04)} 100" stroke-dashoffset="${-start}" />`
    start+=length
    return arc
  }).join('')
  return `<section class="panel breakdown"><div class="panel-head"><h2>Rows by policy</h2></div>
    <div class="distribution"><div class="donut"><svg viewBox="0 0 180 180" aria-hidden="true"><circle cx="90" cy="90" r="73" class="ring"/>${arcs}</svg><div><strong>${total}</strong><span>${data.executed?'Rows before':'Total rows'}</span></div></div>
    <div class="legend">${list.map(a=>`<div class="${a}"><i></i><span>${title(a)}</span><b>${totals[a]||0}</b></div>`).join('')}</div></div></section>`
}
function graphPanel(large=false){
  return `<section class="panel diagram ${large?'large':''}">
    <div class="panel-head"><h2>Relationship graph</h2><span class="count">${scoped().length} tables</span>
    <div class="zoom">${small('out','Zoom out','minus')}${small('in','Zoom in','plus')}${small(large?'reset':'expand',large?'Reset zoom':'Expand graph',large?'refresh':'expand')}</div></div>
    <div class="viewport" id="viewport" tabindex="0" aria-label="Scrollable foreign-key graph"><div id="canvas"></div></div></section>`
}
function graph(){
  const edges=data.edges.filter(e=>!e.external && scoped().some(t=>t.name===e.parent))
  const layers=[[data.root]], seen=new Set([data.root])
  for(const group of layers){
    const next=[]
    for(const name of group)for(const e of edges){
      if(e.parent===name&&!seen.has(e.child)){seen.add(e.child);next.push(e.child)}
    }
    if(next.length) layers.push(next)
  }
  const canvas=$('canvas')
  const tables=new Map(scoped().map(t=>[t.name,t]))
  canvas.innerHTML='<svg id="wires" aria-hidden="true"></svg>'
  const nodes=new Map()
  for(const [name,t] of tables){
    const b=document.createElement('button')
    b.className='node '+(name===data.root?'root':ruleFor(t))
    b.dataset.table=name
    b.innerHTML=(name===data.root?icon('customers',16):'<i></i>')+esc(name)
    b.title=title(ruleFor(t))+' · '+t.before+(t.before===1?' row':' rows')+' before'
    canvas.append(b)
    nodes.set(name,b)
  }
  function layout(){
    const w=layers.map(group=>Math.max(...group.map(n=>nodes.get(n).offsetWidth)))
    const height=Math.max($('viewport').clientHeight,Math.max(...layers.map(g=>g.length))*48+30)
    const width=Math.max($('viewport').clientWidth,w.reduce((a,b)=>a+b,0)+50+36*(w.length-1))
    canvas.style.width=width+'px'
    canvas.style.height=height+'px'
    canvas.style.zoom=zoom
    const gap=(width-50-w.reduce((a,b)=>a+b,0))/(w.length-1||1)
    const pos=new Map()
    let left=25
    layers.forEach((group,level)=>{
      group.forEach((name,i)=>{
        const b=nodes.get(name), x=left+(w[level]-b.offsetWidth)/2
        let y=height/2
        if(level===1) y=15+(i+.5)*(height-30)/group.length
        if(level>1){
          const parent=edges.find(e=>e.child===name&&layers[level-1].includes(e.parent)).parent
          const related=group.filter(n=>edges.some(e=>e.parent===parent&&e.child===n))
          const offset=related.indexOf(name)-(related.length-1)/2
          y=Math.max(43+(related.length-1)*32,Math.min(height-42-(related.length-1)*32,pos.get(parent).y))+offset*64
        }
        b.style.left=x+'px'
        b.style.top=(y-b.offsetHeight/2)+'px'
        pos.set(name,{x,y,end:x+b.offsetWidth,branch:left+w[level]+gap/2})
      })
      left+=gap+w[level]
    })
    $('wires').innerHTML=edges.map(e=>{
      const a=pos.get(e.parent), b=pos.get(e.child)
      const back=a.x>b.x
      let d
      if(e.child===e.parent) d=`M${a.end-53} ${a.y-17}v-8q0-9 9-9h25q9 0 9 9v9`
      else if(back) d=`M${a.x} ${a.y+8}C${a.x-20} ${a.y+29} ${b.end+20} ${b.y+29} ${b.end} ${b.y+8}`
      else{
        const mid=a.branch
        const r=Math.sign(b.y-a.y)*Math.min(9,Math.abs(b.y-a.y)/2)
        d=`M${a.end} ${a.y}H${mid-Math.abs(r)}Q${mid} ${a.y} ${mid} ${a.y+r}V${b.y-r}Q${mid} ${b.y} ${mid+Math.abs(r)} ${b.y}H${b.x}`
      }
      return `<path d="${d}" ${back?'stroke-dasharray="4 3"':''}/>`
    }).join('')
  }
  observer=new ResizeObserver(layout)
  observer.observe($('viewport'))
  document.fonts.ready.then(()=>{if(canvas.isConnected) layout()})
}

function ruleText(t){
  const r=t.rule
  if(r.action==='retain') return esc(r.reason)+' · until '+esc(r.until)
  if(r.action==='anonymize') return 'Clear '+r.columns.map(c=>`<code>${esc(c)}</code>`).join(', ')
  if(r.action==='skip') return 'Leave matched rows unchanged'
  if(r.action==='delete') return r.processed_at?'Keep logs for at least '+(view.timing.minimum_log_days??366)+' days from '+esc(r.processed_at):'Delete matched rows'
  return 'No rule defined'
}
function tablePanel(policy=false){
  const rows=scoped().map(t=>`<tr data-action="${ruleFor(t)}" data-name="${esc(t.name)}">
    <td><button class="row-link" data-table="${esc(t.name)}">${icon('table',17)}<code>${esc(t.name)}</code></button><small class="description">${esc(descriptions[t.name])}</small></td>
    <td>${badge(ruleFor(t))}</td>${policy?'':`<td class="numeric">${t.before}</td>`}
    ${!policy&&data.executed?`<td class="numeric">${t.changed}</td><td class="numeric">${t.after}</td>`:''}
    <td>${ruleText(t)}</td><td>${icon('right',16)}</td></tr>`).join('')
  return `<section class="panel table-panel"><div class="panel-head"><div><h2>${policy?'Table policies':'Table actions'}</h2>
    <small>${data.executed?'Select a table to see remaining values.':'Select a table to inspect fields and proposed changes.'}</small></div>
    <div class="filters">${search('Search tables')}<label class="select">${icon('filter',16)}<select aria-label="Filter by action" id="action">
    <option value="">All actions</option>${actions.map(a=>`<option value="${a}">${title(a)}</option>`).join('')}</select>${icon('down',15)}</label></div></div>
    <div class="scroll"><table><thead><tr><th>Table name</th><th>Action</th>${policy?'':`<th class="numeric">${data.executed?'Before':'Rows'}</th>`}
    ${!policy&&data.executed?'<th class="numeric">Changed</th><th class="numeric">After</th>':''}<th>Policy details</th><th></th></tr></thead><tbody>${rows}</tbody></table></div>
    <div class="empty" id="no-results" hidden>No tables match these filters.</div></section>`
}
function customerList(){
  return `<div class="customer-list">${view.customers.map(c=>`<button data-customer="${c.id}" data-name="${esc(c.id+' '+(c.name||'')+' Customer #'+c.id)}">
    <span class="avatar">${icon('user',20)}</span><span><strong>Customer #${c.id}</strong><small>${esc(c.name||'Personal fields cleared')}</small>
    <span class="example-hint">${c.name?lessonFor(c.id)[1]:'Review the remaining account'}</span></span>
    ${c.id===view.customer?'<span class="selected">Selected</span>':icon('right',17)}</button>`).join('')}</div>
    <p class="empty" id="no-customers" hidden>No matching customer. Try another name or ID.</p>`
}
function details(name,index=0){
  const t=data.tables.find(t=>t.name===name)
  const links=data.edges.filter(e=>e.parent===name||e.child===name)
  const lines=links.map(e=>`<div class="edge-line"><code>${esc(e.child)} (${esc(e.source.join(', '))})</code> references <code>${esc(e.parent)} (${esc(e.target.join(', '))})</code><small>ON DELETE ${esc(e.on_delete)}${e.deferrable?' · Deferrable':''}</small></div>`).join('')
  modal(data.schema+'.'+name,`<p>${esc(descriptions[name])} · Customer #${view.customer}</p>
    ${t.before===null?'<p>No foreign-key path to this customer. Only the schema-wide scan checks this table.</p>':
    `<div class="tools">${badge(ruleFor(t))}<span>${t.before} matched${data.executed?' before':''} · ${t.changed} ${data.executed?'changed':'proposed'}${data.executed?' · '+t.after+' after':''}</span></div><p>${ruleText(t)}</p>`}
    ${fieldComparison(t,index)}
    ${t.triggers.length?`<p>Enabled triggers · <code>${esc(t.triggers.join(', '))}</code></p>`:''}
    <h3>Foreign keys</h3>${lines||'<p>No foreign keys.</p>'}`)
  dlg.querySelector('[aria-pressed=true]')?.focus({preventScroll:true})
}
function relationLabel(id){
  for(const [schema,site] of Object.entries(view.sites)){
    if(Object.hasOwn(site.tables,id)) return `${esc(schema)}.${esc(site.tables[id])} <small>· ${esc(id)}</small>`
  }
  return esc(id)
}
function historyView(){
  const {ledger,proofs,chain}=historyData
  if(page()==='ledger'){
    const body=ledger.map((r,i)=>{
      const state=['proven','executed','planned','verified','received'].find(k=>r[k])
      return `<tr><td><button class="row-link" data-request="${i}"><code>${esc(r.id.slice(0,8))}</code></button></td><td><span class="badge ${state==='proven'?'anonymize':'skip'}">${title(state)}</span></td>
        <td>${stamp(r.received)}</td><td>${stamp(r[state])}</td><td>${small('request-'+i,'View request','right')}</td></tr>`
    }).join('')
    return heading(isolated?'Requests from all three websites in this session.':'Requests from all demo websites and the CLI.',button('refresh','Refresh','refresh'))+
      `<section class="panel scroll"><table><thead><tr><th>Request ID</th><th>Status</th><th>Received</th><th>Last event</th><th></th></tr></thead><tbody>${body}</tbody></table>
      ${!body?'<p class="empty">No requests yet. Generate a plan to record one.</p>':''}</section>`
  }
  const records=proofs.map(p=>`<details class="panel proof"><summary>Proof #${p.seq} · ${stamp(p.payload.at)} · ${p.payload.tables.reduce((s,t)=>s+t.changed,0)} rows changed</summary>
    <p>Request <code>${esc(p.payload.request)}</code></p><h3>Entry hash</h3>${hashBox(p.hash)}<h3>Previous hash</h3>${hashBox(p.previous)}
    <div class="scroll"><table><thead><tr><th>Current table · Relation ID</th><th>Action</th><th>Before</th><th>Changed</th><th>After</th></tr></thead><tbody>
      ${p.payload.tables.map(t=>`<tr><td>${relationLabel(t.relation)}</td><td>${badge(t.action)}</td><td>${t.before}</td><td>${t.changed}</td><td>${t.after}</td></tr>`).join('')}
    </tbody></table></div></details>`).join('')
  return heading(isolated?'One SHA-256 chain covers all three websites in this session.':'One SHA-256 chain covers all demo websites and the CLI.',button('refresh','Verify chain','policies','primary'))+
    `<div class="notice success"><div><strong>${chain[0]?'Proof chain verified':'No proof entries yet'}</strong>
    <p>${chain[0]} verified · Checked ${stamp(Date.now())}</p>${chain[0]?hashBox(chain[1]):''}</div></div>${records}`
}
function scanView(){
  const lines=Object.entries(residue.hits).map(([name,counts])=>`<tr><td><code>${esc(name)}</code></td><td>${counts.email}</td><td>${counts.phone}</td><td>${counts.aadhaar}</td><td>${counts.pan}</td></tr>`).join('')
  return heading('Search every '+brand()+' table for identifier formats across all customers.',button('rescan','Run scan','scan','primary'))+
    `<section class="panel"><div class="panel-head"><h2>Matching rows</h2><span class="sub">${stamp(residue.at)}</span></div>
    <div class="scroll"><table><thead><tr><th>Table</th><th>Email</th><th>Mobile</th><th>Aadhaar format</th><th>PAN format</th></tr></thead><tbody>${lines}</tbody></table></div>
    ${lines?'':'<p class="empty">No matching formats found.</p>'}</section><p class="info">One record can match several formats. Results include unrelated customers and unlinked tables. Review matches separately before deciding whether any further action is needed.</p>`
}
function requestDetails(i){
  const r=historyData.ledger[i]
  modal('Request '+r.id.slice(0,8),`<code>${esc(r.id)}</code><dl>${['received','verified','planned','executed','proven'].map(key=>
    `<dt>${title(key)}</dt><dd>${r[key]?stamp(r[key]):'—'}</dd>`).join('')}</dl>${r.plan_hash?'<h3>Plan hash</h3>'+hashBox(r.plan_hash):''}`)
}
function display(){
  observer?.disconnect()
  zoom=1
  const key=page()
  document.title=pages[key]+(key==='studio'?'':' · '+brand())+' · Erasure'
  $('workspace').textContent=brand()
  for(const a of $('nav').querySelectorAll('a')){
    a.href=routeTo(a.dataset.page)
    if(a.dataset.page===key) a.setAttribute('aria-current','page')
    else a.removeAttribute('aria-current')
  }
  const views={
    studio, website, planner, ledger:historyView, proof:historyView, scan:scanView,
    customers:()=>heading('Choose a synthetic customer to preview their records.')+
      `<section class="panel"><div class="panel-head"><h2>${brand()} customers</h2>${search('Search name or ID')}</div>${customerList()}</section>`,
    policies:()=>heading('Rules from the '+brand()+' policy file. Changes require a new plan.')+
      `<div class="notice"><div><strong>Retention settings</strong><p>Inactivity notice · ${view.timing.notice_hours??48} hours minimum &nbsp; / &nbsp; Processing logs · ${view.timing.minimum_log_days??366} days minimum</p></div></div>`+tablePanel(true),
    graph:()=>heading('Select a table to inspect its keys, constraints and policy.',picker())+graphPanel(true)+
      `<div class="outside">Outside traversal ${data.tables.filter(t=>t.before===null).map(t=>`<button data-table="${esc(t.name)}">${esc(t.name)}</button>`).join('')||'None'}</div>`,
  }
  const banner=isolated?`<div class="session-bar"><span>${icon('db',17)}<span><strong>Private demo</strong> · Expires after ${session.idleMinutes} minutes of inactivity</span></span>
    ${button('ask-reset','Reset demo','refresh')}</div>`:''
  $('content').innerHTML=banner+(key==='studio'?'':breadcrumbs(key))+views[key]()
  if($('canvas')) graph()
}
async function navigate(){
  if(busy) return
  if(dlg.open) dlg.close()
  menu(false)
  $('alert').hidden=true
  window.scrollTo(0,0)
  const key=page()
  const site=location.hash.slice(1).split('/')[0]
  const wanted=Object.hasOwn(scenarios,site)?site:data?.schema||'wallet'
  if(data?.schema!==wanted && !await request('preview',{customer:null,site:wanted})) return
  if(['ledger','proof'].includes(key) && !await request('history')) return
  if(key==='scan'&&!residue&&!await request('scan')) return
  if(page()!==key) return navigate()
  display()
}
function menu(open){
  $('rail').classList.toggle('open',open)
  document.querySelector('[data-do="menu"]').setAttribute('aria-expanded',open)
}
function confirmDialog(execution){
  const counts=sums()
  const summary=`<p>${brand()} · Customer <strong>#${view.customer}</strong> · ${scoped().length} tables</p>
    <p>${impact()}</p><h3>Rows by policy</h3>
    <div class="mini-stats">${actions.map(a=>`<span>${badge(a)}<b>${counts[a]||0}</b></span>`).join('')}</div>`
  if(execution){
    modal('Confirm erasure',summary+`<p>This commits ${changes()} changes to ${isolated?'your private demo database':'the local demo'}. Review the plan and paste its entire SHA-256 hash below to confirm.</p>
    ${hashBox(data.hash)}<label for="confirmation">Confirm plan hash</label>
    <input id="confirmation" spellcheck="false" autocomplete="off" maxlength="64" placeholder="Paste the 64-character hash">
    <div class="modal-actions"><button data-do="close">Cancel</button><button class="danger" data-do="execute" disabled>Execute erasure</button></div>`)
  }else{
    modal('Generate dry-run plan',summary+`<p>This records a request and calculates a one-time plan hash. Customer records will stay unchanged.</p>
    <label class="verify"><input id="verified" type="checkbox">I have verified this demo customer’s request.</label>
    <div class="modal-actions"><button data-do="close">Cancel</button><button class="primary" data-do="plan" disabled>Generate plan</button></div>`)
  }
}
function filter(){
  const root=dlg.open?dlg:$('content')
  const text=root.querySelector('input[type="search"]').value.toLowerCase().trim()
  const action=root.querySelector('select')?.value
  let count=0
  for(const el of root.querySelectorAll('[data-name]')){
    el.hidden=!el.dataset.name.toLowerCase().includes(text)||!!(action&&el.dataset.action!==action)
    if(!el.hidden)count++
  }
  root.querySelector('.empty').hidden=count!==0
}
document.addEventListener('input',e=>{
  if(e.target.matches('input[type="search"], #action')) filter()
  if(e.target.id==='verified') dlg.querySelector('[data-do="plan"]').disabled=!e.target.checked
  if(e.target.id==='confirmation') dlg.querySelector('[data-do="execute"]').disabled=e.target.value!==data.hash
})
function download(){
  const url=URL.createObjectURL(new Blob([view.report],{type:'text/html;charset=utf-8'}))
  const link=document.createElement('a')
  link.href=url
  link.download='erasure-'+(data.executed?'proof':'plan')+'-'+data.hash.slice(0,8)+'.html'
  link.click()
  setTimeout(()=>URL.revokeObjectURL(url),1000)
}
document.addEventListener('click',async e=>{
  const el=e.target.closest('button, a, tr[data-name]')
  if(!el) return
  if(busy){ e.preventDefault(); return }
  const op=el.dataset.do
  if(el.matches('.skip-link')){ e.preventDefault(); $('main').focus(); return }
  if(el.matches('a')){ menu(false);return }
  if(el.dataset.example) return openExample(el.dataset.example)
  if(el.dataset.table||el.matches('tr[data-name]')) return details(el.dataset.table||el.dataset.name,Number(el.dataset.index||0))
  if(el.dataset.request) return requestDetails(el.dataset.request)
  if(op?.startsWith('request-')) return requestDetails(op.slice(8))
  if(el.dataset.customer){
    if(await request('preview',{customer:Number(el.dataset.customer)})){
      if(page()==='customers') location.hash=routeTo('planner')
      else display()
    }
    return
  }
  switch(op){
    case 'menu': menu(!$('rail').classList.contains('open'));break
    case 'close': dlg.close();break
    case 'theme': theme(!document.documentElement.classList.contains('dark'));break
    case 'help': modal('How Erasure works',`<p>Each website has a separate PostgreSQL schema and policy. All customer data is synthetic.</p>
      <h3>Choose a website and customer</h3><p>Open a customer record to see its database fields. Preview erasure to follow foreign keys and inspect each table’s policy.</p>
      <h3>Generate a plan</h3><p>Verify the request, then review each table. Any blocker prevents execution.</p>
      <h3>Confirm the exact hash</h3><p>Execution rechecks the data inside one transaction. Review the proof log and scan for unlinked identifiers afterwards.</p>`);break
    case 'choose': modal('Select customer',search('Search name or ID')+customerList());dlg.querySelector('input').focus();break
    case 'expand':location.hash=routeTo('graph');break
    case 'in':case 'out':case 'reset':
      zoom=op==='reset'?1:Math.max(.5,Math.min(2,zoom+(op==='in' ? .25 : -.25)))
      $('canvas').style.zoom=zoom
      if(zoom===1)$('viewport').scrollTo(0,0)
      break
    case 'ask-reset':
      modal('Reset your demo?',`<p>This replaces all three websites in your session with their original synthetic records. Your plans, request history and proofs will be discarded across tabs. Download any reports you want to keep first.</p>
        <div class="modal-actions"><button data-do="close">Cancel</button><button class="danger" data-do="confirm-reset">Reset my demo</button></div>`)
      break
    case 'confirm-reset': if(isolated && dlg.open) await request('reset');break
    case 'reload':
      if(isolated && !session) location.reload()
      else if(await request('preview',{customer:view?.customer??null})) await navigate()
      break
    case 'generate': confirmDialog(false);break
    case 'review': confirmDialog(true);break
    case 'plan':
      if($('verified').checked && await request('plan',{customer:view.customer,verified:true})) display()
      break
    case 'execute':
      if($('confirmation').value===data.hash && await request('execute',{customer:view.customer,hash:$('confirmation').value})) display()
      break
    case 'download': download();break
    case 'copy':
      try{await navigator.clipboard.writeText(el.previousElementSibling.textContent);el.innerHTML=icon('check');el.setAttribute('aria-label','Copied')}
      catch{const sel=window.getSelection();sel.selectAllChildren(el.previousElementSibling);toast('Hash selected. Copy it using your keyboard.')}
      break
    case 'rescan':if(await request('scan')){display();toast('Scan complete')}break
    case 'refresh':if(await request('history')){display();toast(page()==='proof'?'Proof chain verified':'Ledger refreshed')}break
  }
})
dlg.addEventListener('cancel',e=>{if(busy)e.preventDefault()})
window.addEventListener('hashchange',navigate)
navigate()

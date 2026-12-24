'use strict'
const scenarios={
  wallet:{
    category:'Digital wallet', mark:'M2 20V4h4l6 9 6-9h4v16h-5v-8l-5 7-5-7v8z',
    story:'Trace a payment from a wallet to its accounting records.',
    activity:'payments', label:'Payment history', related:['cards','accounts','tickets','journal'],
    example:102, table:'payments', lesson:'Clear a payment note', action:'anonymize',
    intro:'The payment amount stays in the database. The memo can contain personal details, so the policy clears just that field.'
  },
  shop:{
    category:'Home & living', mark:'M3 22V10A8 8 0 0 1 11 2h11v5H11a3 3 0 0 0-3 3h11v5H8v7z',
    story:'Remove delivery details while keeping the tax invoice.',
    activity:'orders', label:'Order history', related:['addresses','line_items','saved_items','invoices'],
    example:201, table:'invoices', lesson:'Keep a tax invoice', action:'retain',
    intro:'The store keeps the invoice under a sample tax hold. Open orders in the planner to see which delivery fields it clears.'
  },
  travel:{
    category:'Travel booking', mark:'M0 21 10 3l4 7 2-4 8 15h-5L16 15l-3 6H8l4-7-2-3-5 10Z',
    story:'See how recent activity can put an erasure on hold.',
    activity:'bookings', label:'Stay history', related:['guests','saved_stays','activity','receipts'],
    example:302, table:'activity', lesson:'Check a recent booking enquiry',
    intro:'A processing log must reach the minimum age before removal. One recent event can block the entire transaction.'
  }
}
const descriptions={
  customers:'Account profile and contact details',kyc_checks:'Identity verification records',
  accounts:'Wallet accounts and nicknames',cards:'Cards linked by holder and account',
  payments:'Payment amounts and personal notes',journal:'Protected accounting entries',
  invoices:'Tax charged on each purchase',tickets:'Support requests and last replies',
  messages:'Support conversations and reply threads',sessions:'Signed-in devices',
  processing_log:'Dated processing events',preferences:'Account display preferences',
  import_queue:'Unlinked partner imports',addresses:'Locations and delivery instructions',
  orders:'Purchases and recipient details',line_items:'Products and gift notes per order',
  saved_items:'Products on the wish list',reviews:'Product ratings and comments',
  newsletter:'Email subscriptions',store_settings:'Language and currency settings',
  courier_export:'Unlinked courier contacts',bookings:'Reservations and special requests',
  guests:'Guest names per reservation',receipts:'Payment records for each stay',
  saved_stays:'Bookmarked properties',alerts:'Destination email alerts',
  activity:'Dated account and booking events',partner_queue:'Unlinked travel partner contacts'
}
const examplesByCustomer={
  101:['messages','Follow a support thread','Replies link to earlier messages. The ticket also points back to the final message, creating a cycle.'],
  103:['accounts','Inspect a two-column key','The customer and account number identify an account together. A matching account number alone could belong to someone else.'],
  202:['line_items','Find an empty gift note','The policy targets the gift message. When it is already NULL, the item counts as a match but needs no update.'],
  203:['line_items','Clear a gift message','The message can identify the recipient. The product and quantity stay on the order.'],
  204:['saved_items','Explore a wish list without orders','A customer can save products without buying anything. The wish list still belongs to this account.'],
  301:['guests','Trace a two-person stay','One booking can link to several guests. Follow each guest back to the booking and check that the receipt stays.'],
  303:['bookings','Clear a special request','The policy clears the booking contact and special request while keeping the property and arrival date.'],
  304:['alerts','Find alerts without a booking','Even with no stays, this customer can have an email alert. Inspect the address used for notifications.']
}
function lessonFor(id){
  const s=scenarios[data.schema]
  return examplesByCustomer[id]||[s.table,s.lesson,s.intro]
}
const brand = (site=data.schema) => esc(view.sites[site].brand)
const mark = site => `<svg class="mark ${site}" width="24" height="24" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="${scenarios[site].mark}"/></svg>`
const dateLabel = value => new Date(value).toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'})
const rupees = paise => (paise/100).toLocaleString('en-IN',{style:'currency',currency:'INR',minimumFractionDigits:0})

function studio(){
  const sites=Object.keys(view.sites)
  const cards=sites.map(site=>{
    const info=view.sites[site], s=scenarios[site]
    return `<a class="site-card panel" href="${routeTo('website',site)}" aria-label="Open ${brand(site)} website">
      <img src="/${site}.svg" width="600" height="330" alt="">
      <div class="site-copy">
        <h2>${mark(site)}${brand(site)}</h2><span class="category">${s.category}</span>
        <p>${s.story}</p>
        <div class="site-stats">${icon('table',16)} ${Object.keys(info.tables).length} tables <i></i>${icon('customers',16)} ${info.customers} customers</div>
        <span class="open-site">Open website</span>
      </div></a>`
  }).join('')
  const examples=sites.map(site=>{
    const s=scenarios[site]
    return `<button data-example="${site}"><span class="mini-logo ${site}">${mark(site)}</span>
      <span class="example-label">${s.lesson}<small>${brand(site)} · Customer #${s.example}</small></span>
      <code>${site}.${s.table}</code>${s.action?badge(s.action):`<span class="badge delete">${icon('retain',14)}Age check</span>`}${icon('right',17)}</button>`
  }).join('')
  return heading('Choose a fictional website to explore how Erasure handles a customer’s data.',button('help','How it works','help'))+
    `<div class="gallery">${cards}</div>
    <section class="examples"><h2>Guided examples</h2><p>Jump straight to a table and compare its fields before and after a proposed erasure.</p>
    <div class="panel">${examples}</div></section>
    <p class="local-note">${icon('db',16)} Mintline, Forma and Northstay are fictional demos using synthetic PostgreSQL records. They have no affiliation with any real business or website.</p>`
}
async function openExample(site){
  const s=scenarios[site]
  if(!await request('preview',{site,customer:s.example})) return
  history.pushState(null,'',routeTo('planner'))
  await navigate()
  const rows=view.samples[s.table].rows
  details(s.table,site==='travel'?Math.max(0,rows.length-1):0)
}
function breadcrumbs(key){
  const label=['ledger','proof'].includes(key)?'All websites':`<a href="${routeTo('website')}">${brand()}</a>`
  return `<div class="crumb"><a href="#studio">Demo studio</a>${icon('right',14)}${label}</div>`
}
function activityRow(name,r,index){
  let item,meta,amount
  if(name==='payments'){
    item=r.memo||'Payment'
    meta='Payment #'+r.id+' · Account '+r.account
    amount=rupees(r.paise)
  }else if(name==='orders'){
    item=r.item
    meta='Order #'+r.id+' · '+dateLabel(r.placed)
    amount=rupees(r.total_paise)
  }else{
    item=r.property
    meta='Booking #'+r.id+' · '+dateLabel(r.arrival)
    amount=r.nights+' nights'
  }
  return `<button data-table="${name}" data-index="${index}"><span>${esc(item)}<small>${esc(meta)}</small></span><b>${esc(amount)}</b>${icon('right',16)}</button>`
}
function website(){
  const site=data.schema,s=scenarios[site],profile=view.samples.customers.rows[0]
  const [table,lesson,explanation]=data.executed||!changes()&&!data.blockers.length?
    ['customers','Review the remaining account','Check the profile for cleared fields, then open the planner to see which records remain.']:lessonFor(profile.id)
  const activity=view.samples[s.activity].rows.map((r,i)=>activityRow(s.activity,r,i)).join('')
  const review=data.executed?'View proof & report':data.hash?'Review plan':'Preview erasure'
  return heading('Explore a synthetic account. Select any record to see its database fields.',picker()+`<a class="primary" href="${routeTo('planner')}">${icon('planner')}${review}</a>`)+
    `<section class="portal panel ${site}">
      <div class="profile">
        <div class="profile-copy">
          <h2>${mark(site)}${brand()}</h2>
          <h3>${esc(profile.display_name||'Personal fields cleared')}</h3>
          <p>${esc(profile.email||'No email on file')}</p>
          <small>Customer #${profile.id} · Joined ${dateLabel(profile.joined)}</small>
          <button data-table="customers">${icon('table',16)}Inspect profile</button>
        </div><img src="/${site}.svg" width="600" height="330" alt="">
      </div>
      <div class="portal-body"><section><h2>${s.label}</h2>${activity||'<p class="empty">No matching '+s.activity+' for this account.</p>'}</section>
        <section><h2>Related records</h2>${s.related.map(name=>{
          const t=data.tables.find(table=>table.name===name)
          return `<button data-table="${name}">${title(name.replaceAll('_',' '))}<b>${t.after??t.before}</b>${icon('right',16)}</button>`
        }).join('')}</section>
      </div>
    </section>
    <div class="lesson"><div><strong>${data.blockers.length?'Erasure blocked':lesson}</strong>
      <p>${data.blockers.length?data.blockers.map(esc).join(' '):explanation}</p></div>
      <button data-table="${table}" data-index="${table==='activity'&&data.blockers.length?Math.max(0,view.samples[table].rows.length-1):0}">Inspect ${table}</button></div>`
}

function fieldComparison(t,index){
  const sample=view.samples[t.name],row=sample.rows[index]
  const [target,,intro]=lessonFor(view.customer)
  const blocked=data.blockers.length>0
  const explanation=t.name===target&&row?intro:''
  const pages=sample.rows.map((_,i)=>`<button data-index="${i}" data-table="${esc(t.name)}" aria-pressed="${index===i}">Row ${i+1}</button>`).join('')
  const priority=key=>t.rule.columns?.includes(key)||t.rule.processed_at===key?0:1
  const fields=Object.entries(sample.columns).sort(([a],[b])=>priority(a)-priority(b)).map(([key,type])=>{
    const pk=t.key.includes(key),fk=data.edges.some(e=>e.child===t.name&&e.source.includes(key))
    const label=[pk?'PK':'',fk?'FK':'',sample.required.includes(key)?'Required':'Nullable'].filter(Boolean).join(' · ')
    const value=row?.[key]
    const current=value==null?'<code class="null">NULL</code>':key===t.rule.processed_at?stamp(value):esc(value)
    let outcome='Unchanged'
    if(!blocked){
      if(t.rule.action==='delete') outcome='<b class="delete">Row removed</b>'
      if(t.rule.columns?.includes(key)&&value!==null) outcome='<b class="anonymize">Clear to NULL</b>'
      if(t.rule.action==='retain') outcome='Retained'
    }else outcome='Blocked'
    return `<tr><td><code>${esc(key)}</code><small>${esc(type)} · ${label}</small></td>
      ${row?`<td>${current}</td>${data.executed?'':`<td>${outcome}</td>`}`:''}</tr>`
  }).join('')
  return `<div class="inspection">
    ${explanation?`<p class="lesson">${explanation}</p>`:''}
    ${blocked?`<p class="warning">No changes can run. ${data.blockers.map(esc).join(' ')}</p>`:''}
    <h3>${Object.keys(sample.columns).length} columns · ${sample.total} rows in this table</h3>
    ${!row?`<p>${t.before===null?'Unlinked row values are hidden.':'No rows match this customer.'}</p>`:''}
    ${sample.rows.length>1?`<div class="row-pages">${pages}</div>`:''}
    <div class="scroll"><table><thead><tr><th>Column &amp; type</th>${row?' <th>Current value</th>'+(data.executed?'':'<th>Proposed result</th>'):''}</tr></thead><tbody>${fields}</tbody></table></div>
    <small>PK = primary key · FK = foreign key${row?' · Up to 3 matching rows shown':''}</small>
  </div>`
}

'use strict';
(() => {
const $ = id => document.getElementById(id);
const escape = s => String(s).replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;',"'":'&#39;','"':'&quot;'}[c]));
const fmt = n => n.toLocaleString('en-US');
const pad = n => String(n).padStart(2,'0');
const icons = {
  book:'M12 6C9 4 5 4 2 5v14c3-1 7-1 10 1 3-2 7-2 10-1V5c-3-1-7-1-10 1v14',
  down:'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5',
  chart:'M3 20h18M6 15V9m6 6V4m6 11v-4',
  question:'M22 12A10 10 0 1 1 2 12a10 10 0 0 1 20 0M9 9a3 3 0 1 1 5 2c-1.5 1-2 1.3-2 3m0 3v.3',
  search:'M17 10.5a6.5 6.5 0 1 1-13 0 6.5 6.5 0 0 1 13 0M15 15l6 6',
  forward:'m9 6 6 6-6 6',back:'m15 6-6 6 6 6',arrow:'M3 12h17m-6-6 6 6-6 6',
  external:'M5 19 19 5M7 5h12v12',x:'m5 5 14 14M19 5 5 19',
  cut:'M9 7a3.2 3.2 0 1 1-6.4 0A3.2 3.2 0 0 1 9 7Zm0 10a3.2 3.2 0 1 1-6.4 0A3.2 3.2 0 0 1 9 17ZM8 9l13 11M8 15 21 4',
  link:'M10 13a5 5 0 0 0 7 0l3-3a5 5 0 0 0-7-7l-2 2m3 6a5 5 0 0 0-7 0l-3 3a5 5 0 0 0 7 7l2-2',
  check:'m4 12 5 5L20 6',save:'M6 3h12v18l-6-4-6 4z',undo:'M3 11a9 9 0 1 1 2 7M3 4v7h7',
  globe:'M22 12A10 10 0 1 1 2 12a10 10 0 0 1 20 0M2 12h20M12 2q9 10 0 20-9-10 0-20',
  pencil:'m4 16 12-12 4 4-12 12-5 1zm10-10 4 4',
  lens:'M2 12Q12 -2 22 12 12 26 2 12Zm13 0a3 3 0 1 1-6 0 3 3 0 1 1 6 0'
};
const icon = name => `<svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${icons[name]}"/></svg>`;
document.querySelectorAll('[data-icon]').forEach(el=>el.outerHTML=icon(el.dataset.icon));
const edition=window.CUTLINE;
const original=edition?.original && new URLSearchParams(location.search).get('review')==='original';
const data=original?{...edition,...edition.original}:edition;
if (!data?.findings?.length) {
  $('fallback').textContent='No verified edition found. Build one with review.py and open its index.html.';
  return;
}
const {chapters,findings,meta,reference,rejected}=data;
const isTest=meta.provider==='reference';
const distance=meta.distance||1;
if(edition.original){
  $('mode').hidden=false;
  $('mode').innerHTML=`<a href="?review=distance" ${original?'':'aria-current="page"'}>32+ chapters</a><a href="?review=original" ${original?'aria-current="page"':''}>Any distance</a>`;
}
const bookWords=chapters.reduce((s,ch)=>s+ch.words,0);
const chapter=n=>chapters[n-1];
const group=n=>findings.filter(f=>f.cut===n).sort((a,b)=>a.later-b.later);
const available=meta.focus.filter(n=>group(n).length);
const saved=new Set(), notes=new Map();
const editionKey='cutline:1:'+meta.responseSHA256;
let persistent=true;
try {
  const previous=JSON.parse(localStorage.getItem(editionKey)||'{}');
  for(const f of findings) {
    if(previous.paragraphs?.includes(f.cut+'.'+f.setup.p)) saved.add(f.cut+'.'+f.setup.p);
    if(typeof previous.notes?.[f.id]==='string') notes.set(f.id,previous.notes[f.id]);
  }
} catch { persistent=false; }
function persist(){
  try { localStorage.setItem(editionKey,JSON.stringify({paragraphs:[...saved],notes:Object.fromEntries(notes)})); }
  catch { persistent=false; }
}
const initial=available.includes(30)?30:available[0];
let cut=initial, active=group(cut)[0], budget=20000, restored=false, timer;
function flash(msg){
  $('toast').textContent=msg; $('toast').hidden=false;
  clearTimeout(timer); timer=setTimeout(()=>$('toast').hidden=true,2600);
}
const savedFor=f=>saved.has(f.cut+'.'+f.setup.p);
const ptext=(n,p)=>chapter(n).paragraphs[p-1];
const wordcount=s=>s.trim().split(/\s+/).length;
const keepNumbers=()=>[...new Set(group(cut).filter(savedFor).map(f=>f.setup.p))].sort((a,b)=>a-b);
const reduction=()=>restored?0:chapter(cut).words-keepNumbers().reduce((s,p)=>s+wordcount(ptext(cut,p)),0);
const pending=()=>restored?[]:group(cut).filter(f=>!savedFor(f));
const label=f=>({cause:'Plot logic', recognition:'Recognition',echo:'Echo'})[f.kind];
function select(n, id){
  if(!available.includes(n)) return;
  if(n!==cut) restored=false;
  cut=n; active=group(n).find(f=>f.id===id)||group(n)[0];
  render();
  if(location.hash!=='#test') history.replaceState(null,'','#desk/'+n+'/'+active.id);
}
$('title').textContent=data.title;
$('author').textContent=data.author;
$('size').textContent=fmt(bookWords)+' words  ·  '+chapters.length+' chapters';
$('modelBadge').innerHTML=icon('chart')+(isTest?'Reference data only':`Savant · ${fmt(meta.inputTokens)} input tokens`)+icon('forward');
$('fallback').hidden=true;
$('cutCount').textContent=available.length+' options';
$('info').setAttribute('aria-label','How it works');
$('credit').textContent=isTest?'Reference fixture • No model output':`SubQ Savant   /   ${fmt(meta.inputTokens)} input tokens   /   1 request`;
function render(){
  $('shelf').innerHTML=available.map(n=>`<button data-cut="${n}" aria-pressed="${cut===n}"><b>${pad(n)}</b><span>${escape(chapter(n).title)}</span>${n===cut?icon('cut'):''}</button>`).join('');
  renderHero(); renderMap(); renderEvidence();
  for(const id of ['shelf','scenes']){
    const parent=$(id), selected=parent.querySelector('[aria-pressed=true]');
    if(parent.scrollWidth > parent.clientWidth) {
      parent.scrollLeft+=selected.getBoundingClientRect().left-parent.getBoundingClientRect().left-(parent.clientWidth-selected.clientWidth)/2;
    }
  }
}
function renderHero(){
  const ch=chapter(cut);
  $('hero').className=restored?'restored':'';
  $('hero').innerHTML=`<div class="cap eyebrow">${icon(restored?'undo':'cut')} ${restored?'Restored':'Trial cut'} &nbsp; / &nbsp; Chapter ${pad(cut)}</div>
   <h2>${escape(ch.title)}</h2>
   <div class="impact"><strong>${reduction()?'−':''}${fmt(reduction())} words</strong><span>${pending().length} later ${pending().length===1?'link':'links'} to review</span></div>
   <div class="row controls">
    <button id="restore">${icon(restored?'cut':'undo')}${restored?'Cut chapter':'Restore chapter'}</button>
   <button class="plain" data-read="${cut}">Read chapter ${icon('arrow')}</button>
   </div>`;
}
function renderMap(){
  const rows=group(cut), targets=[...new Set(rows.map(r=>r.later))];
  const max=Math.max(...chapters.map(c=>c.words));
  const left=n=>(n-.5)*100/chapters.length;
  const reach=Math.max(...targets)-cut;
  const curves=targets.slice().reverse().map((n,i)=>{
    const x=left(cut)*10, y=left(n)*10;
    const h=71-(32+46*Math.sqrt((n-cut)/reach))*(1-i*.07);
    const highlight=n===active.later;
    const kept=rows.filter(r=>r.later===n).every(savedFor);
    return `<path class="arch ${highlight?'strong':''} ${kept?'kept':''}" d="M${x} 72 C${x+(y-x)*.18} ${h},${y-(y-x)*.18} ${h},${y} 72" />`;
  }).join('');
  // Combine neighboring labels on narrow screens without moving their endpoints.
  const width=$('plot').clientWidth||740;
  const labels=[cut,active.later,...targets.filter(n=>n!==active.later)];
  const visible=[];
  for(const n of labels) if(visible.every(p=>Math.abs(left(p)-left(n))*width/100>39))visible.push(n);
  $('plot').innerHTML=`<div class="row between maphead"><h2>Chapter map</h2><span class="legend"><span>${restored?'Restored':'Cut'}</span><span>Later scene</span></span></div>
  <div class="graph ${restored?'muted':''}">
  <svg class="curves" viewBox="0 0 1000 74" preserveAspectRatio="none" aria-hidden="true">${curves}</svg>
  <div class="bars">${chapters.map(({title,words},i)=>`<span class="${i+1===cut?'origin':targets.includes(i+1)?'point':''}" style="height:${4+23*words/max}px" title="${i+1} · ${escape(title)} · ${fmt(words)} words"></span>`).join('')}</div>
  ${[cut,...targets].map(n=>`<button style="left:${left(n)}%" class="pin ${n===cut?'source':n===active.later?'selected':''}" ${n===cut?`data-read="${n}"`:`data-id="${rows.find(r=>r.later===n).id}"`} aria-label="Chapter ${n}, ${escape(chapter(n).title)}" title="${escape(chapter(n).title)}">${visible.includes(n)?`<b>${pad(n)}</b>`:''}</button>`).join('')}
  <small class="axis">1</small><small class="axis end">${chapters.length}</small></div>
  <div class="mapfoot row between"><span>${chapters.length} chapters <em>·</em> Bar height shows word count</span><b>${icon('link')} ${reach} chapters to last link</b></div>`;
}
function quote(f,side){
  const setup=side==='setup',n=setup?f.cut:f.later, a=f[side];
  return `<button class="quote ${side}" data-read="${n}" data-p="${a.p}" data-side="${side}">
    <span class="row between cap">${setup?'Setup':'Payoff'} · Ch. ${n} &nbsp; ¶${a.p} ${icon('external')}</span>
    <q>${escape(a.quote)}</q>
  </button>`;
}
function renderEvidence(){
  const rows=group(cut),f=active;
  $('sceneCount').textContent=rows.length;
  $('scenes').innerHTML=rows.map(r=>`<button data-id="${r.id}" aria-pressed="${r.id===f.id}">
    <span class="cap">Ch. ${r.later} <em>·</em> ${restored?'Restored':savedFor(r)?'Kept':label(r)}</span>
    <span>${escape(r.title)}</span>${icon(savedFor(r)||restored?'check':'forward')}</button>`).join('');
  $('detail').innerHTML=`<div class="row between"><span class="cap connection">${icon('link')} Chapter ${cut} ${icon('arrow')} ${f.later}</span>
    <button class="plain checked" id="verify">${icon('check')} 2 quotes matched</button></div>
    <h2>${escape(f.title)}</h2>
    <p>${escape(f.loss)}</p>
    <div class="quotes">${quote(f,'setup')}${quote(f,'payoff')}</div>
    ${f.check?`<div class="cross"><b>Second reading · Codex</b> ${escape(f.check)}</div>`:''}
    <a class="rankline" href="#test">${icon('chart')}Later passage ranks #${fmt(f.rank)} in keyword search · ${fmt(f.budget)} words to reach it ${icon('forward')}</a>
    <div class="repair"><div class="cap">${icon('pencil')} Editor’s note</div>
      <p>${escape(f.repair)}</p>
      <div class="row"><button class="primary" id="save" ${restored?'disabled':''}>${icon(savedFor(f)||restored?'check':'save')}${restored?'Chapter restored':savedFor(f)?'Remove saved passage':'Keep setup passage'}</button>
      <button id="note" class="plain">${notes.get(f.id)?'Edit note':'Add note'}</button></div>
      <small>${restored?'All setup passages are back in the manuscript.':`${fmt(wordcount(ptext(cut,f.setup.p)))} words ${savedFor(f)?'kept from':'in'} paragraph ${f.setup.p}. Check transitions after editing.`}</small>
      ${notes.get(f.id)?`<p class="personal">${escape(notes.get(f.id))}</p>`:''}
    </div>`;
}

function dialog(title,markup,wide=false){
  $('modalTitle').textContent=title;
  $('modal').classList.toggle('wide',wide);
  $('content').innerHTML=markup;
  if(!$('modal').open)$('modal').showModal();
  $('content').scrollTop=0;
}
function read(n,p,side){
  const ch=chapter(n);
  const anchor=side?active[side].quote:null;
  const html=ch.paragraphs.map((text,i)=>{
    let body=escape(text);
    if(i+1===p && anchor){
      const k=text.indexOf(anchor);
      if(k!==-1) body=escape(text.slice(0,k))+'<mark>'+escape(anchor)+'</mark>'+escape(text.slice(k+anchor.length));
    }
    return `<p id="p-${i+1}" class="${p===i+1?'current':''}"><sup>${i+1}</sup>${body}</p>`;
  }).join('');
  dialog('Read the manuscript',`<div class="paging row">
   <button class="plain" data-read="${n-1}" aria-label="Previous chapter" ${n===1?'disabled':''}>${icon('back')}</button>
   <select id="chapterSelect" aria-label="Go to chapter">${chapters.map((c,i)=>`<option value="${i+1}" ${i+1===n?'selected':''}>${i+1} · ${escape(c.title)}</option>`).join('')}</select>
   <button class="plain" data-read="${n+1}" aria-label="Next chapter" ${n===chapters.length?'disabled':''}>${icon('forward')}</button>
  </div><div class="reader">${html}</div>`,true);
  $('chapterSelect').onchange=e=>read(+e.target.value);
  if(p)($('p-'+p)?.querySelector('mark')||$('p-'+p))?.scrollIntoView({block:'center'});
}
function testPage(){
  $('test').innerHTML=`<div class="testintro">
  <span class="cap">${icon('chart')} Context test</span>
  <h1>Which clues survive retrieval?</h1>
  <p>Start with a chapter an editor wants to cut. Search the rest of the book using the full chapter as a query, then check whether the later passages fit within a reading budget.</p>
  ${edition.original?`<p class="other">Viewing ${original?'the original review':'the 32+ chapter challenge'}. <a href="${original?'?review=distance':'?review=original'}#test">Compare the ${original?'long-distance challenge':'original review and its 14 reference passages'} →</a></p>`:''}</div>
  <div class="study">
   <section class="panel compare">
    <div class="row between"><label class="cap" for="budget">Retrieved words per cut</label><output id="budgetVal" for="budget"></output></div>
    <input type="range" id="budget" min="1000" max="150000" step="1000" value="${budget}">
    <div id="scores"></div>
   </section>
   <section class="panel receipt">
    <span class="cap">${icon('globe')} ${isTest?'Development fixture':'Savant run receipt'}</span>
    <h2>${isTest?'Reference only':fmt(meta.inputTokens)+' input tokens'}</h2>
    <p>${isTest?'No model run in this fixture.':`${escape(meta.model)} · one request · ${fmt(meta.outputTokens)} output tokens · ${Math.round(meta.elapsedSeconds)}s`}</p>
    <p>${fmt(bookWords)} words across ${chapters.length} chapters. ${findings.length} links passed the checks. ${rejected.length} record${rejected.length===1?'':'s'} excluded.</p>
    <button class="plain" id="verify">See method and hashes ${icon('forward')}</button>
   </section>
  </div><div id="results"></div>`;
  $('budget').oninput=e=>{ budget=+e.target.value; score(); };
  score();
}
function score(){
  $('budgetVal').textContent=fmt(budget);
  const exposed=items=>items.filter(x=>x.budget<=budget).length;
  const bar=(title,amt,total,cls)=>`<div class="measure"><div class="row between"><span>${title}</span><b>${amt} / ${total}</b></div><div class="track"><div class="${cls}" style="width:${amt*100/total}%"></div></div></div>`;
  $('scores').innerHTML=bar('Later quotes within BM25 budget',exposed(findings),findings.length,'teal')+
    (reference.length?bar('Reference passages within BM25 budget',exposed(reference),reference.length,'rust'):'')+
    `<p>This measures what the search returns. It does not score a second model or test every retrieval method.</p>`;
  const table=(rows,refs)=>`<div class="testlist"><div class="tablerow cap"><span>Chapters</span><span>${refs?'Reference connection':'Linked scene'}</span><span>Rank</span><span>Words needed</span></div>
    ${rows.map(f=>`<${refs?'div':'button'} class="tablerow" ${refs?'':`data-open="${f.id}"`}>
     <span>${f.cut} → ${f.later}</span><span>${escape(refs?f.note:f.title)}${refs?'':icon('external')}</span>
     <span>#${f.rank}</span><span class="${f.budget<=budget?'found':'missed'}">${fmt(f.budget)} ${icon(f.budget<=budget?'check':'x')}</span>
    </${refs?'div':'button'}>`).join('')}</div>`;
  $('results').innerHTML=`<h2>${isTest?'Test fixture':'Source-checked links'}</h2><p>Select a row to inspect both passages. The last column is the cumulative length through that result, in words. ${icon('check')} means the passage fits.</p>${table(findings,false)}
  ${reference.length?`<h2>Independent reading list</h2><p>${reference.filter(r=>r.pair).length} of ${reference.length} chapter pairs also occur in the checked output. ${reference.filter(r=>r.exact).length} use the exact same two paragraphs. These are overlap counts. Scenes can support more than one interpretation.</p>${table(reference,true)}`:''}`;
}
function method(){
  dialog('How Cutline works',`<h3>Try a chapter cut</h3>
  <p>Choose one of the ${available.length} reviewed chapters. Select a later scene to see what it draws from the cut. Open either quotation to read it in context. The book contains spoilers throughout.</p>
  <h3>One read per review</h3>
  ${edition.original?'<p>This edition contains two separate Savant requests. The original allowed any later scene. The second required a gap of at least 32 chapters. Each desk and context test reports only its selected run. Notes labeled “Second reading” are separate Codex checks of Savant’s claims.</p>':''}
  <p>${isTest?'This page is using a reference fixture only.':`SubQ Savant received all ${chapters.length} chapters in one request. We asked it to consider ${meta.focus.length} deletions independently. It proposed the connections, short quotations and repairs.`} The desk replays that review offline. You can keep original paragraphs, add notes and export the current cut. Each cut is its own experiment.</p>
  <h3>What counts as a match?</h3>
  <p>Both quotations must match one unique sequence of at least four words in their named chapters, ignoring case, spacing and punctuation. The payoff must come later. We show the book’s own text. A match confirms the words, not the interpretation. Check the passages before editing. Saving a passage marks it for your draft and does not guarantee continuity.</p>
  <h3>How the context test works</h3>
  <p>For each cut we group later paragraphs into blocks of at least 220 words, except chapter ends. BM25 ranks them using words of three or more characters from the entire cut, weighted by log frequency. We count words through the complete block containing the quote. The query chapter is free. The reference list was selected before inference.</p>
  <h3>Bring your own book</h3><p>Use the Python command in the <a href="https://github.com/aniketgrimdall-cell/cutline#readme" target="_blank" rel="noreferrer">repository</a> to review your manuscript. Only send text you have permission to share. This viewer makes no model calls.</p>
  <details><summary>Inspect SHA-256 hashes and exclusions</summary>
  ${['manuscript','prompt','response'].map(k=>`<p>${k}<br><code>${escape(meta[k+'SHA256'])}</code></p>`).join('')}
  <p>Excluded records<br>${rejected.map(r=>`#${r.id} · ${escape(r.reason)}`).join('<br>')||'None'}</p></details>`);
}
function download(filename,body){
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([body],{type:'text/plain;charset=utf-8'}));
  a.download=filename; a.click(); setTimeout(()=>URL.revokeObjectURL(a.href),1500);
}
function saveDraft(){
  const kept=keepNumbers();
  const draft=chapters.map((ch,i)=>{
    const paragraphs=i+1!==cut||restored?ch.paragraphs:kept.map(p=>ch.paragraphs[p-1]);
    return paragraphs.length?'## '+ch.title+'\n\n'+paragraphs.join('\n\n'):'';
  }).filter(Boolean).join('\n\n')+'\n';
  download(`cutline-${cut}-draft.md`,draft);
}
function saveReport(){
  const lines=[data.title+' / '+data.author, `CHAPTER ${cut} · ${chapter(cut).title}`,
   restored?'Restored in full.':`Trial cut · ${fmt(reduction())} words removed · ${fmt(bookWords-reduction())} words remain.`,
   'Model: '+meta.model,'Manuscript SHA-256: '+meta.manuscriptSHA256,'Review all transitions. Saved passages are raw excerpts.',''];
  for(const f of group(cut))lines.push(f.title+' / '+label(f),
   `[${restored?'RESTORED':savedFor(f)?'PASSAGE KEPT':'REVIEW'}] Ch. ${cut} ¶${f.setup.p} → Ch. ${f.later} ¶${f.payoff.p}`,
   '“'+f.setup.quote+'”','“'+f.payoff.quote+'”',f.loss,f.repair,f.check?'Second reading (Codex): '+f.check:'',notes.get(f.id)||'','');
  if(!restored) for(const p of keepNumbers())lines.push('Retain ¶'+p,ptext(cut,p),'');
  download(`cutline-${cut}-plan.txt`,lines.join('\n'));
}
function exportMenu(){
  const kept = keepNumbers().length, remaining = pending().length;
  dialog('Export this cut',`<span class="cap">Chapter ${cut} · ${escape(chapter(cut).title)}</span>
  <h3>${restored?'Full chapter restored':fmt(reduction())+' words removed'}</h3>
  <p>${restored?'The draft includes every chapter.':`${kept} paragraph${kept===1?'':'s'} retained. ${remaining} link${remaining===1?'':'s'} still to review. The draft uses the original text in sequence, with the rest of chapter ${cut} omitted. Check for rough transitions.`}</p>
  <p>${persistent?'Notes and selections are saved in this browser.':'Local saving is unavailable. Export before leaving.'} Other chapters are unchanged.</p>
  <div class="row exports"><button id="planDownload" class="primary">${icon('down')} Plan (.txt)</button><button id="draftDownload">${icon('book')} Draft (.md)</button></div>`);
}
function router(){
  const test=location.hash==='#test';
  $('desk').hidden=test; $('test').hidden=!test;
  $('export').hidden=test;
  for(const [el,on] of [[$('deskTab'),!test],[$('testTab'),test]]) {
    if(on)el.setAttribute('aria-current','page'); else el.removeAttribute('aria-current');
  }
  if(test)testPage();
  else {
    $('test').innerHTML='';
    const [,n,id]=location.hash.split('/');
    if(available.includes(+n))select(+n,+id);else render();
  }
  window.scrollTo(0,0);
}
document.addEventListener('click',e=>{
  const el=e.target.closest('button'); if(!el)return;
  const d=el.dataset;
  if(d.cut){
    select(+d.cut);
    $('shelf').querySelector('[aria-pressed=true]').focus({preventScroll:true});

  }
  if(d.id){
    const wasPin=el.classList.contains('pin');
    select(cut,+d.id);
    $(wasPin?'plot':'scenes').querySelector(`[data-id="${+d.id}"]`)?.focus({preventScroll:true});
  }
  if(d.open){const f=findings.find(r=>r.id===+d.open);location.hash='desk/'+f.cut+'/'+f.id;}
  if(d.read)read(+d.read,+d.p,d.side);
  switch(el.id){
    case 'export': exportMenu();break;
    case 'info':case 'verify':method();break;
    case 'openBook':read(1);break;
    case 'planDownload':saveReport();break;
    case 'draftDownload':saveDraft();break;
    case 'close':$('modal').close();break;
    case 'restore':
      restored=!restored;render();$('restore').focus({preventScroll:true});break;
    case 'save':{
      const k=cut+'.'+active.setup.p;
      if(saved.has(k))saved.delete(k);else saved.add(k);
      persist();render();
      $('save').focus({preventScroll:true});
      flash((saved.has(k)?'Kept':'Removed')+' paragraph '+active.setup.p+' · '+fmt(reduction())+' words cut');
      break;
    }
    case 'note':
      dialog('Editorial note',`<label for="memo">${escape(active.title)}</label>
       <textarea id="memo" rows="5" maxlength="2000" placeholder="Add a transition or flag a question…">${escape(notes.get(active.id)||'')}</textarea>
       <button class="primary" id="memoSave">Save note</button>`);
      $('memo').focus();break;
    case 'memoSave':
      notes.set(active.id,$('memo').value.trim());persist();$('modal').close();renderEvidence();flash('Note saved to this cut');break;
  }
});
$('modal').addEventListener('click',e=>{
  if(e.target===$('modal')){const r=$('modal').getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)$('modal').close();}
});
window.addEventListener('hashchange',router);
new ResizeObserver(()=>{if(!$('desk').hidden)renderMap()}).observe($('work'));
router();
})();

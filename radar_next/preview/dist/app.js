'use strict';
const viewButtons=[...document.querySelectorAll('[data-view]')];
const panels=[...document.querySelectorAll('[data-panel]')];
function showView(view){
 if(!panels.some(p=>p.id===view))view='desk';
 panels.forEach(p=>p.hidden=p.id!==view);
 viewButtons.forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.view===view)));
}
const mode=new URLSearchParams(location.search).get('view');
showView(mode||'desk');
viewButtons.forEach(b=>b.addEventListener('click',()=>showView(b.dataset.view)));
let selected=document.querySelector('.decision-card[data-action]')?.id || null;
const filterButtons=[...document.querySelectorAll('[data-filter]')];
const cards=[...document.querySelectorAll('.decision-card[data-action]')];
const evidenceButtons=[...document.querySelectorAll('[data-select]')];
let edition;
const dataPromise=fetch('edition.json').then(r=>{if(!r.ok)throw new Error('Evidence data unavailable');return r.json()}).then(x=>edition=x);
function updateInspector(c){
 document.querySelector('#inspect-title').textContent=c.name;
 document.querySelector('#inspect-fresh').textContent=c.freshness;
 document.querySelector('#inspect-evidence').textContent=c.evidence;
 document.querySelector('#inspect-limit').textContent=c.caveat;
 document.querySelector('#inspect-next').textContent=c.decision;
 const receiptHost=document.querySelector('#inspect-receipts');
 if(receiptHost){
   receiptHost.replaceChildren();
   if(c.receipts?.length){
     const block=document.createElement('div');block.className='fact-receipts';
     const heading=document.createElement('p');heading.className='eyebrow';heading.textContent='CAPTURED EVIDENCE RECEIPTS · '+c.receipts.length+' SPANS';block.append(heading);
     const note=document.createElement('p');note.className='receipt-note';note.textContent='Exact excerpt hashes and offsets in the frozen source body. Semantic support and reviewer identity unassessed.';block.append(note);
     const ul=document.createElement('ul');c.receipts.forEach(r=>{const li=document.createElement('li');const strong=document.createElement('strong');strong.textContent=r.role.replaceAll('_',' ')+': ';li.append(strong,document.createTextNode(r.value));const meta=document.createElement('small');meta.textContent='Span '+r.start+'–'+r.end+' · body '+r.body_sha256.slice(0,12)+' · span '+r.span_sha256.slice(0,12);li.append(meta);ul.append(li)});block.append(ul);receiptHost.append(block);
   }
 }
 const el=document.querySelector('#inspect-links');el.replaceChildren();
 c.sources.forEach((s,i)=>{if(i)el.append(document.createTextNode(' · '));const a=document.createElement('a');a.href=s.url;a.textContent=s.label;a.target='_blank';a.rel='noopener noreferrer';el.append(a)});
}
async function selectCard(id, toggle=true){
 const same=selected===id;selected=id;
 const button=evidenceButtons.find(b=>b.dataset.select===id);
 const open=toggle&&same&&button.getAttribute('aria-expanded')==='true';
 evidenceButtons.forEach(b=>b.setAttribute('aria-expanded',String(b===button&&!open)));
 document.querySelectorAll('.mobile-receipt').forEach(p=>p.hidden=p.id!=='receipt-'+id||open);
 try{await dataPromise;const c=edition.cards.find(c=>c.id===id);if(c&&selected===id)updateInspector(c)}catch{{const el=document.querySelector('#inspect-evidence');if(el)el.textContent='Evidence data file unavailable. Follow the primary source links on each card.'}}
}
evidenceButtons.forEach(b=>b.addEventListener('click',()=>selectCard(b.dataset.select)));
filterButtons.forEach(b=>b.addEventListener('click',()=>{
 const f=b.dataset.filter;filterButtons.forEach(x=>x.setAttribute('aria-pressed',String(x===b)));
 cards.forEach(c=>c.hidden=f!=='ALL'&&c.dataset.action!==f);
 const first=cards.find(c=>!c.hidden); if(first&&!cards.find(c=>c.id===selected&&!c.hidden))selectCard(first.id,false);
}));
const frame=document.querySelector('.mail-envelope iframe');
function fitEmail(){try{if(frame.contentDocument?.body){const h=frame.contentDocument.body.scrollHeight; if(h>0)frame.style.height=h+'px'}}catch{/* standalone email link remains available */}}
frame.addEventListener('load',fitEmail);
const phone=document.querySelector('#phone-mode');
phone.addEventListener('click',()=>{const active=phone.getAttribute('aria-pressed')==='true';phone.setAttribute('aria-pressed',String(!active));document.querySelector('#mail-envelope').classList.toggle('phone',!active);requestAnimationFrame(fitEmail)});
viewButtons.forEach(b=>b.addEventListener('click',()=>{if(b.dataset.view==='email')requestAnimationFrame(fitEmail)}));
window.addEventListener('resize',fitEmail);

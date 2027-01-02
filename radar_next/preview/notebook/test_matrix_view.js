/* Offline synthetic DOM test; uses only the checked, public-source-derived catalog. */
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const ctx=vm.createContext({});vm.runInContext(fs.readFileSync(__dirname+"/matrix_catalog.js","utf8"),ctx);
const catalog=vm.runInContext("RadarMatrixCatalog",ctx);
class Node{
 constructor(tag){this.tagName=tag;this.children=[];this.listeners={};this._text="";this.dataset={};this.checked=false;this.disabled=false;}
 set textContent(v){this._text=String(v);this.children=[]}get textContent(){return this._text+this.children.map(c=>c.textContent).join("")}
 append(...nodes){this.children.push(...nodes)}replaceChildren(...nodes){this._text="";this.children=nodes}
 setAttribute(k,v){this[k]=String(v)}addEventListener(k,fn){this.listeners[k]=fn}trigger(k){this.listeners[k]?.({preventDefault(){}})}focus(){}
 querySelectorAll(tag){return this.children.flatMap(child=>[...(child.tagName===tag?[child]:[]),...child.querySelectorAll(tag)])}
}
global.document={createElement:t=>new Node(t),createTextNode:v=>{const n=new Node("#text");n.textContent=v;return n}};
const m=require("./matrix.js");
function entry(item_id){const item=catalog.items[item_id];return {itemId:item_id,asOf:"",before:{id:item.observation,bodySha:item.body_sha,date:item.capture_date},after:{id:item.observation,bodySha:item.body_sha,date:item.capture_date,title:item.name}}}
const six=Object.keys(catalog.items);
const p={id:"synthetic-matrix",evidence:[entry("arxiv:2612.45380"),entry("arxiv:2612.47170"),entry("arxiv:2612.43893"),entry("arxiv:2612.47147"),entry("arxiv:2612.44332"),{itemId:"arxiv:unknown",before:null,after:null}]};
const view=m.view(p,catalog);
assert.equal(view.querySelectorAll("table").length,1);
assert.ok(view.textContent.includes("PACA")&&view.textContent.includes("Selection Regret"));
assert.ok(view.textContent.includes("Incompatible")||view.textContent.includes("incompatible"));
assert.ok(!view.textContent.includes("900 pairs"));
const later=view.querySelectorAll("input").find(n=>!n.dataset.item);assert.equal(later.checked,false);
later.checked=true;later.trigger("change");assert.ok(view.textContent.includes("900 pairs")&&view.textContent.includes("Jan 2 later reading"));
const select=id=>{const input=view.querySelectorAll("input").find(n=>n.dataset.item===id);assert.ok(input&&!input.disabled);input.checked=true;input.trigger("change")};
select(p.evidence[2].itemId);select(p.evidence[3].itemId);select(p.evidence[5].itemId);
assert.ok(view.textContent.includes("Not established")&&view.textContent.includes("No structured captured-row receipt"));
assert.ok(view.querySelectorAll("input").find(n=>n.dataset.item===p.evidence[4].itemId).disabled);
assert.ok(view.textContent.includes("3.378/5")&&view.textContent.includes("12.5 success points"));
m.resetLater();const reDraw=m.view(p,catalog);assert.equal(reDraw.querySelectorAll("input").find(n=>!n.dataset.item).checked,false);assert.ok(!reDraw.textContent.includes("900 pairs"));
const hiddenP={id:"hidden",evidence:[{...p.evidence[0],asOf:"2026-12-28",before:null,after:{...p.evidence[0].after,id:"older-ref",title:"Historical title"}},p.evidence[1]]};const hidden=m.view(hiddenP,catalog);assert.ok(hidden.textContent.includes("Historical title"));assert.ok(!hidden.textContent.includes("PACA"));assert.ok(!hidden.textContent.includes("Same body"));const lt=hidden.querySelectorAll("input").find(n=>!n.dataset.item);lt.checked=true;lt.trigger("change");assert.ok(hidden.textContent.includes("PACA"));m.clear();const reset=m.view(p,catalog);assert.equal(reset.querySelectorAll("input").filter(n=>n.dataset.item&&n.checked).length,2);
assert.equal(reset.querySelectorAll("input").find(n=>!n.dataset.item).checked,false);
console.log("PASS: synthetic comparison UI two selected by default; later context explicit, five max and sixth disabled, unknown visible, distinct values and clear reset.");

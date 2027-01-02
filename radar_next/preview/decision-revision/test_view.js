"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path"),vm=require("node:vm");
const read=n=>JSON.parse(fs.readFileSync(path.join(__dirname,"../../evals/decision_revision",n),"utf8"));
const ids={};function node(){return {textContent:"",children:[],append(...x){this.children.push(...x)},addEventListener(e,f){this[e]=f}}}
const document={createElement:node,getElementById:id=>ids[id]??=node()};const env=vm.createContext({document,URL});
vm.runInContext(fs.readFileSync(path.join(__dirname,"app.js"),"utf8").replace(/^read\(.*$/gm,""),env);
env.showActual(read("loopnpo.json"));
assert.equal(ids.captures.children.length,2);assert.ok(ids.delta.textContent.startsWith("0 percentage point"));
assert.ok(ids["actual-decision"].children.some(x=>x.textContent==="TEST → TEST"));
env.showSynthetic(read("results.json"));
const scenario=ids.synthetic.children[1],line=ids.synthetic.children[2];
assert.equal(scenario.value,"threshold_crossed");assert.ok(line.children.some(x=>x.textContent.includes("CANDIDATE CHANGE")));
assert.throws(()=>env.showActual({...read("loopnpo.json"),item_id:"unknown"}),/Unexpected scope/);
assert.throws(()=>env.showSynthetic({...read("results.json"),scope:"heldout"}),/Unexpected synthetic scope/);
console.log("Decision-revision view receipt contract passed");

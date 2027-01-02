"use strict";
const fs=require("node:fs"),path=require("node:path"),vm=require("node:vm"),assert=require("node:assert/strict");
const root=path.join(__dirname,"../../evals/applied-research-demo/blind_recovery_0707");
const receipt=JSON.parse(fs.readFileSync(path.join(root,"scores.json"),"utf8"));
const ids={};function n(){return {textContent:"",children:[],append(...x){this.children.push(...x)}}}
const vmctx=vm.createContext({document:{createElement:n,getElementById:id=>ids[id]??=n()},URL});
vm.runInContext(fs.readFileSync(path.join(__dirname,"app.js"),"utf8").replace(/^fetch\(.*$/gm,""),vmctx);
vmctx.showBlind(receipt);
const grid=ids["blind-results"].children[1];
const labels=grid.children.map(x=>x.textContent);
assert.ok(labels.includes("12/24")&&labels.includes("20/24")&&labels.includes("24/24"));
assert.ok(labels.includes("4/16")&&labels.includes("8/8"));
assert.throws(()=>vmctx.showBlind({...receipt,case_variants:25}),/Unexpected challenge scope/);
console.log("Blind view frozen-score contract passed");

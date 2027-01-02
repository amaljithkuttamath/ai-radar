"use strict";
const fs=require("node:fs"),path=require("node:path"),vm=require("node:vm"),assert=require("node:assert/strict");
const root=path.join(__dirname,"../../evals/reader_proxy_dec30_0720");
const read=n=>JSON.parse(fs.readFileSync(path.join(root,n),"utf8"));
function node(){return {textContent:"",children:[],style:{},append(...x){this.children.push(...x)}}}
const ids={};const env=vm.createContext({document:{createElement:node,getElementById:id=>ids[id]??=node()},URL});
vm.runInContext(fs.readFileSync(path.join(__dirname,"app.js"),"utf8").replace(/^Promise\.all\(.*$/gm,"").replace(/^read\("rewrite\.json"\).*$/gm,""),env);
env.show(read("scores.json"),read("questions.json"),read("arm-origins.json"));
assert.equal(ids.comparison.children.length,2);assert.equal(ids.gaps.children.length,6);
assert.ok(ids.comparison.children[0].children.some(c=>c.textContent==="2/6"));
assert.ok(ids.comparison.children[1].children.some(c=>c.textContent==="5/6"));
assert.throws(()=>env.show({...read("scores.json"),scope:"human_study"},read("questions.json"),read("arm-origins.json")),/Unmatched receipt/);
console.log("Historical reader diagnostic scope contract passed");
const rewrite=JSON.parse(fs.readFileSync(path.join(root,"../reader-post-diagnostic-2026-12-30/rewrite.json"),"utf8"));
env.showRewrite(rewrite);
assert.equal(ids.rewrite.children.length,7);
assert.ok(ids.rewrite.children[6].textContent.includes("Authored after seeing fixed diagnostic questions and gold"));
assert.throws(()=>env.showRewrite({...rewrite,mode:"prospective_heldout"}),/Unexpected rewrite scope/);
console.log("Post-diagnostic rewrite view scope contract passed");

"use strict";
const assert=require("node:assert/strict"),trial=require("./trial.js");
const cases=require("../../evals/evidence_to_test/cases.json"),recorded=require("../../evals/evidence_to_test/result.json");
const result=trial.run(cases);
assert.deepEqual(result.baseline,recorded.results.holdout.baseline);
assert.deepEqual(result.candidate,recorded.results.holdout.candidate);
assert.equal(result.real_tool_calls,0);assert.equal(result.publication_eligible,false);
console.log("PASS: browser-local simulation matches recorded Python holdout results exactly; no remote action.");

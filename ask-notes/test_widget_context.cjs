// Use the production readers with controlled viewport coordinates. Run with node --test.
const {test} = require("node:test");
const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const path = require("node:path");
const source = readFileSync(path.join(__dirname, "practice.js"), "utf8");
function method(name, next) {
  const start = source.indexOf("function " + name + "("), end = source.indexOf(next, start);
  assert.ok(start >= 0 && end > start);
  return source.slice(start, end);
}
const pageAt = new Function("script", "location", method("pageAtAddress","const page =") + "; return pageAtAddress();");
const current = new Function("topics","firstTopic","page","readingHash","window","innerHeight","document",
  method("currentReading","function normalized") + ";return currentReading();");
const host = "https://math.example", bookPath = "/Math-1334---Calculus/";
const exam = "lectures/exam-3-review.html", squeeze = "lectures/05-squeeze-theorem.html";
function live(url) {
  return pageAt({src:host + bookPath + "assets/ask-notes/practice.js?v=version",
    dataset:{page:"lectures/related-rates.html"}}, new URL(host + url));
}
function node(id, top, bottom) {
  return {id, getBoundingClientRect: () => ({top,bottom,height:bottom-top})};
}
function reading(page, records, {scrollY=20, total=2000, hash=""}={}) {
  const topics = new Map([[page,{node:node("quarto-document-content",-100,800)}], ...records]);
  return current(topics,page,page,hash,{scrollY},600,{documentElement:{scrollHeight:total}});
}

test("the actual Pages URL wins over stale metadata, including roots and preview URLs", () => {
  assert.equal(live(bookPath + exam + "?v=previous#products-and-powers"), exam);
  assert.equal(live(bookPath + "lectures/exam-3-review/"), exam);
  assert.equal(live(bookPath), "index.html");
  assert.equal(live(bookPath + "lecture-pdfs.html"), "lecture-pdfs.html");
  assert.equal(live("/other/lectures/exam-3-review.html"), "");
  assert.equal(pageAt({src:"",dataset:{page:exam}},new URL("file:///tmp/pilot.html")), exam);
});

test("a footer keeps its last real problem, with and without a fragment", () => {
  const eleven = exam + "#choosing-a-limit-method", twelve = exam + "#products-and-powers";
  const records = [[eleven,{node:node("choosing-a-limit-method",-250,250)}],
                   [twelve,{node:node("products-and-powers",279,490)}]];
  assert.equal(reading(exam,records,{scrollY:800,total:1400}),twelve);
  assert.equal(reading(exam,records,{scrollY:800,total:1400,hash:"#products-and-powers"}),twelve);
  assert.equal(reading(exam,records),eleven);
  assert.equal(reading(exam,[[twelve,{node:node("products-and-powers",-400,-25)}]]),twelve);
});

test("the visible embedded example survives a shared heading, a closed solution and a change of heading", () => {
  const parent = squeeze + "#the-squeeze-theorem", next = squeeze + "#trigonometric-limits";
  const rows = [[parent,{node:node("the-squeeze-theorem",-420,320)}],
    [next,{node:node("trigonometric-limits",340,1200)}],
    [parent+"::1",{node:node("squeeze-ask-1",-310,-282),parent}],
    [parent+"::2",{node:node("squeeze-ask-2",90,110),parent}],
    [parent+"::3",{node:node("closed",0,0),parent}]];
  assert.equal(reading(squeeze,rows),parent+"::2");
  rows[1][1].node=node("trigonometric-limits",110,880);
  rows[0][1].node=node("the-squeeze-theorem",-400,100);
  assert.equal(reading(squeeze,rows),next);
});

test("an explicitly named problem is distinct from the viewport and a stale autocomplete choice", () => {
  const named = exam + "#related-rates-a-sliding-ladder", visible = exam + "#products-and-powers";
  const target = new Function("numbered","normalized","filledReading","filledView","chat","getReading",
    method("questionTarget","function requestCode") + ";return questionTarget;");
  const pick = target(q => q.includes("4") ? {candidates:[named]} : undefined, s => s, named, named, true, () => visible);
  assert.equal(pick("solution to problem 4",visible),named);
  assert.equal(pick("help me here",visible),visible);
});

test("the answered exercise has one link even when the model only suggests its passage", () => {
  const readings = new Function(method("answerReadings", "async function askTutor") + ";return answerReadings;")();
  const target = {href:exam + "#products-and-powers",title:"Exam 3 review · 12. Products and powers"};
  const other = {id:2,href:"lectures/lhopitals-rule.html",title:"L’Hôpital’s rule"};
  const focus = {...target,part:"a"};
  const data = {answerFocus:focus,sources:Object.freeze([]),suggestedReading:target};
  assert.deepEqual([...readings(data)].map(item => item.label), ["Exercise · " + target.title + " · Part (a)"]);
  assert.equal(data.sources.length,0);
  const cited = Object.freeze([{...target,id:1}]);
  assert.deepEqual([...readings({answerFocus:target,sources:cited,suggestedReading:other})].map(item => item.label),
    ["Exercise · " + target.title,"Suggested reading · " + other.title]);
  assert.deepEqual([...readings({sources:cited,suggestedReading:target})].map(item => item.label),[target.title]);
});

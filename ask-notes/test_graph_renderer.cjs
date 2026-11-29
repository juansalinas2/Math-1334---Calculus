// Offline checks for the same SVG renderer used by Ask. Run with node --test.
const {readFileSync} = require("node:fs");
const path = require("node:path");
const {test} = require("node:test");
const assert = require("node:assert/strict");

class TestElement {
  constructor(tag, text = "") { this.tag = tag; this.textContent = text; this.attrs = {}; this.children = []; }
  append(...items) { this.children.push(...items); }
  setAttribute(name, value) { this.attrs[name] = String(value); }
  nodes(tag) { return this.children.flatMap(n => [...(n.tag === tag ? [n] : []), ...n.nodes(tag)]); }
}
const source = readFileSync(path.join(__dirname, "practice.js"), "utf8");
const start = source.indexOf("    function graphFigure(");
const end = source.indexOf("    function showFigure(", start);
assert.ok(start >= 0 && end > start);
const make = (tag, text) => new TestElement(tag, text);
const document = {createElementNS(ns, tag) { assert.equal(ns, "http://www.w3.org/2000/svg"); return make(tag); }};
const render = new Function("element", "document", source.slice(start, end) + "\nreturn graphFigure;")(make, document);
const line = {title:"y = x + 1", description:"The line passes through (0, 1).",
  xRange:[-2, 2], yRange:[-1, 3], segments:[[[-2, -1], [0, 1], [2, 3]]]};

test("coordinates, axis labels and accessible text agree with the data", () => {
  const figure = render(line);
  assert.deepEqual(figure.nodes("polyline").map(p => p.attrs.points), ["0.00,162.00 131.00,81.00 262.00,0.00"]);
  assert.equal(figure.nodes("svg")[0].attrs["aria-label"], line.description);
  assert.equal(figure.nodes("svg")[1].attrs.overflow, "hidden");
  assert.deepEqual(figure.nodes("text").map(n => n.textContent), ["-2", "0", "2", "-1", "1", "3", "x", "y"]);
  assert.equal(figure.nodes("figcaption")[0].textContent, line.title);
});

test("an open hole breaks the curve and stays distinct from the function value", () => {
  const figure = render({...line, segments:[[[-2,-1],[0,1]],[[0,1],[2,3]]],
    points:[{x:0,y:1,open:true,label:"Hole"}, {x:0,y:2,open:false}]});
  assert.equal(figure.nodes("polyline").length, 2);
  const [open, closed] = figure.nodes("circle");
  assert.equal(open.attrs.class, "rr-graph-open");
  assert.equal(closed.attrs.class, "rr-graph-closed");
  assert.equal(open.attrs.cx, closed.attrs.cx);
  assert.ok(Number(open.attrs.cy) > Number(closed.attrs.cy));
  assert.ok(figure.nodes("p").some(p => p.textContent.includes("Open point at (0, 1).")));
});

test("separate branches and both asymptotes of the reciprocal stay separate", () => {
  const figure = render({...line, xRange:[-2,2], yRange:[-2,2],
    segments:[[[-2,-.5],[-.5,-2]],[[.5,2],[2,.5]]], asymptotes:{vertical:[0],horizontal:[0]}});
  assert.equal(figure.nodes("polyline").length, 2);
  assert.equal(figure.nodes("line").filter(n => n.attrs.class === "rr-graph-asymptote").length, 2);
  assert.equal(figure.nodes("line").filter(n => n.attrs.class === "rr-graph-axis").length, 0);
});

test("a slant asymptote uses its slope and intercept in data coordinates", () => {
  const figure = render({...line, asymptotes:{slant:[{slope:2,intercept:1}]}});
  const [lineNode] = figure.nodes("line").filter(n => n.attrs.class === "rr-graph-asymptote");
  assert.deepEqual([lineNode.attrs.x1,lineNode.attrs.y1,lineNode.attrs.x2,lineNode.attrs.y2], ["0","243","262","-81"]);
  assert.ok(figure.nodes("p").some(p => p.textContent.includes("Slant asymptote y = 2x + 1.")));
});

test("invalid values are ignored, and titles and point labels remain text", () => {
  for (const data of [null, {...line, xRange:[1,1]}, {...line, yRange:[NaN,1]},
    {...line, segments:[[[0,0],[Infinity,0]]]}, {...line, points:[{x:0,y:0,open:"yes"}]},
    {...line, segments:[Array(6001).fill([0,0])]}, {...line, asymptotes:{vertical:"0"}}]) {
    assert.equal(render(data), undefined);
  }
  const title = "<image href='https://unused.example/figure'>";
  const figure = render({...line,title,points:[{x:0,y:1,label:title}]});
  assert.equal(figure.nodes("image").length, 0);
  assert.equal(figure.nodes("figcaption")[0].textContent, title);
  assert.ok(figure.nodes("title")[0].textContent.includes(title));
});

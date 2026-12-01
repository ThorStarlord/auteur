import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";

const source = fs.readFileSync(new URL("../src/auteur/beginner/browser/studio.js", import.meta.url), "utf8");
const start = source.indexOf("  var genreKnowledgeEpoch = 0;");
const end = source.indexOf("  function refreshGenreKnowledge(", start);
assert.ok(start >= 0 && end > start);
class Element {
  constructor(tag) { this.tag = tag; this.children = []; this.textContent = ""; }
  appendChild(child) { this.children.push(child); }
  replaceChildren() { this.children = []; this.textContent = ""; }
}
function texts(el) { return [el.textContent, ...el.children.flatMap(texts)]; }
function setup() {
  const root = new Element("div"), status = new Element("p");
  const context = vm.createContext({
    document: {createElement: tag => new Element(tag)},
    $: id => id === "architecture-genre-content" ? root : status,
  });
  vm.runInContext(source.slice(start, end), context);
  return {root, status, render: context.renderGenreKnowledge, renderNode: context.renderNodeGenreContributions,
    renderFull: context.renderFullGenreContributions, renderRevision: context.renderGenreContributionRevision};
}
const live = {status:"ready", packs:[{pack_id:"fantasy",version:"0.1.0",content_hash:"hash",
  source_ref:"resource",knowledge:{display_name:"<img onerror=bad()>",description:"Advisory",
  audience_promises:[{description:"Wonder"}], narrative_engines:[{name:"Encounter",description:"Discover",core_conflict:"Control"}],
  scene_functions:[{name:"Meeting",description:"Act",narrative_impact:"Learn"}],
  failure_modes:[{name:"Travelogue",description:"Repetition",revision_direction:"Vary"}],
  revision_strategies:[{name:"Local value",description:"Complete an experience"}]}}]};
test("live selection is a preview with actual craft material and text-only markup", () => {
  const {root,status,render} = setup();
  render({live});
  assert.match(status.textContent, /Current saved selection/);
  const lines = texts(root);
  assert.ok(lines.some(t => t.includes("preview")));
  assert.ok(lines.includes("<img onerror=bad()> · 0.1.0"));
  assert.ok(lines.includes("Wonder"));
  assert.ok(lines.some(t => t.includes("Tension: Control")));
  assert.ok(lines.some(t => t.includes("Try: Vary")));
});
test("matching applied context does not duplicate a preview", () => {
  const {root,render} = setup();
  render({live,applied:{request_sha256:"applied",context:live},live_matches_applied:true});
  assert.equal(root.children.length,1);
  assert.ok(texts(root).some(t => t.includes("applied working Architecture")));
});
test("pending, historical and invalid selections remain separate", () => {
  const {root,status,render} = setup();
  render({live:{status:"invalid",error:"Unknown"},applied:{request_sha256:"a",context:live},
    pending:{request_sha256:"b",context:live}});
  assert.match(status.textContent,/Unknown/);
  assert.equal(root.children.length,2);
  assert.ok(texts(root).includes("Request: a"));
  assert.ok(texts(root).includes("Request: b"));
  render({live:null,applied:{request_sha256:"a",context:live}});
  assert.match(status.textContent,/historical/);
  render(null);
  assert.equal(root.children.length,0);
  assert.match(status.textContent,/No genre packs selected/);
});

test("node attribution resolves the exact applied request, never a mismatched source", () => {
  const {root,renderNode} = setup();
  const captured = {status:"ready",packs:[{pack_id:"fantasy",version:"0.1.0",content_hash:"hash",
    knowledge:{narrative_engines:[{id:"encounter",name:"Encounter"}]}}]};
  const node = {genre_contributions:[{pack_id:"fantasy",section:"narrative_engines",item_id:"encounter",
    role:"decline",application:"<img onerror=bad()>",tradeoff:"Preserve autonomy"}]};
  renderNode(root,node,{request_sha256:"a",context:captured},"a");
  assert.ok(texts(root).includes("decline · Encounter"));
  assert.ok(texts(root).includes("Proposed application: <img onerror=bad()>"));
  assert.ok(texts(root).some(t => t.includes("Captured source: fantasy@0.1.0")));
  root.replaceChildren();
  renderNode(root,node,{request_sha256:"b",context:captured},"a");
  assert.ok(texts(root).some(t => t.includes("no live substitution")));
  assert.ok(!texts(root).some(t => t.includes("Captured source:")));
  root.replaceChildren();
  renderNode(root,{},null,"a");
  assert.equal(root.children.length,0);
});

test("Full Architecture and pending revision show only recorded contribution differences", () => {
  const {root,renderFull,renderRevision} = setup();
  const row = {pack_id:"fantasy",section:"narrative_engines",item_id:"encounter",
    role:"adapt",application:"Keep wonder",tradeoff:"Fewer clues"};
  const before={nodes:[{id:"engine",title:"Encounters",category:"engine",genre_contributions:[row]}]};
  const context={status:"ready",packs:[{pack_id:"fantasy",version:"0.1.0",content_hash:"first",
    knowledge:{narrative_engines:[{id:"encounter",name:"Encounter",description:"Participatory discovery"}]}}]};
  const applied={request_sha256:"a",context};
  const pending={request_sha256:"b",context};
  renderFull(root,before,applied,"a");
  assert.ok(texts(root).includes("Genre-grounded narrative decisions"));
  assert.ok(texts(root).includes("Source mechanism: Participatory discovery"));
  root.replaceChildren();
  renderRevision(root,before,before,applied,pending,"a","b");
  assert.equal(root.children.length,0);
  renderRevision(root,before,{nodes:[{id:"engine",title:"Encounters",category:"engine"}]},
    applied,pending,"a","b");
  assert.ok(texts(root).includes("After (not applied): no recorded contributions"));
  root.replaceChildren();
  const changed={request_sha256:"b",context:{...context,packs:[{...context.packs[0],content_hash:"second"}]}};
  renderRevision(root,before,before,applied,changed,"a","b");
  assert.ok(texts(root).some(t => t.includes("SHA-256 first")));
  assert.ok(texts(root).some(t => t.includes("SHA-256 second")));
});

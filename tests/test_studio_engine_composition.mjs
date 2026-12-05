import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";

const source = fs.readFileSync(new URL("../src/auteur/beginner/browser/studio.js",import.meta.url),"utf8");
const start = source.indexOf("  function engineCompositionRecords(");
const end = source.indexOf("  function inspectCompositionRecord(",start);
assert.ok(start >= 0 && end > start);
class Element {
  constructor(tag) { this.tag=tag; this.children=[]; this.textContent=""; this.events={}; }
  appendChild(child) { this.children.push(child); }
  addEventListener(kind,fn) { this.events[kind]=fn; }
}
const context=vm.createContext({document:{createElement:tag=>new Element(tag)}});
vm.runInContext(source.slice(start,end),context);
const {engineCompositionRecords,compositionExperienceRows,compositionInquiryTarget,
  renderEngineComposition,renderEngineCompositionRevision}=context;
function all(el){return [el,...el.children.flatMap(all)];}
function texts(el){return all(el).map(e=>e.textContent);}
const design={role:"co_governing",purpose:"<img onerror=bad()>",activation:"New arrival",
  state_change:"Local practices change",continuation:"New obligations or finite closure",exhaustion_or_cost:"Repetition"};
const composition={kind:"productive_independence",mechanism:"Discovery need not be evidence",tradeoff:"Fewer clues"};
const candidate={nodes:[{id:"e",title:"Encounter",category:"engine",engine_design:design},
  {id:"f",title:"Mystery",category:"engine"},{id:"experience",title:"Wonder",category:"reader_experience"}],
  links:[{id:"e-f",source:"e",target:"f",engine_composition:composition},{id:"e-x",source:"e",target:"experience"}],
  phases:[{id:"p",title:"Arrival",development:[{dimension:"experiential",engine_ids:["e"],movement:"Wonder expands",condition_or_cost:"Leave space"}]}]};
test("records retain exact identity and do not infer composition for generic links",()=>{
  const rows=engineCompositionRecords(candidate);
  assert.equal(rows.length,3);
  assert.equal(rows[0].source,"nodes/e/engine_design");
  assert.equal(rows[1].source,"links/e-f/engine_composition");
  assert.equal(rows[2].source,"phases/p/development");
  assert.equal(engineCompositionRecords({nodes:[{id:"e",category:"engine"}]}).length,0);
});
test("full inspection labels source and proposal, text only",()=>{
  const root=new Element("div");
  renderEngineComposition(root,candidate,"a",null,null);
  assert.ok(texts(root).some(t=>t.includes("not proven causal effects")));
  assert.ok(texts(root).includes("Artistic purpose: <img onerror=bad()>"));
  assert.deepEqual(all(root).filter(e=>e.tag==="h4").map(e=>e.textContent),
    ["Reader experience and recorded mechanisms","Engine anatomy","Engine relationships","Development across phases"]);
  assert.equal(all(root).filter(e=>e.className==="engine-composition-source").length,3);
  assert.equal(all(root).filter(e=>e.textContent==="Source record").length,3);
  assert.ok(texts(root).includes("Standing: Preserves autonomous value; not a causal dependency."));
  assert.ok(texts(root).includes("experiential movement: Wonder expands"));
  assert.ok(texts(root).some(t=>t.includes("Response a")));
});
test("focused inspection follows explicit neighbors only and keeps the response in navigation",()=>{
  const root=new Element("div"), calls=[];
  renderEngineComposition(root,candidate,"applied",{kind:"node",id:"experience"},(...args)=>calls.push(args));
  assert.ok(texts(root).includes("Encounter · Narrative engine"));
  assert.ok(!texts(root).some(t=>t.includes("Arrival · Phase development")));
  const button=all(root).find(e=>e.tag==="button");
  assert.ok(button);button.events.click();
  assert.deepEqual(calls,[["node","e","applied"]]);
  const phase=new Element("div");
  renderEngineComposition(phase,candidate,"applied",{kind:"phase",id:"p"},()=>{});
  assert.ok(texts(phase).includes("Arrival · Phase development"));
  assert.ok(!texts(phase).includes("Encounter · Narrative engine"));
});
test("revision compares explicit record values and labels sides without pending navigation",()=>{
  const root=new Element("div");
  renderEngineCompositionRevision(root,candidate,candidate,"a","b");
  assert.equal(root.children.length,0);
  const revised=JSON.parse(JSON.stringify(candidate));
  revised.nodes[0].engine_design.continuation="Finite closure";
  delete revised.links[0].engine_composition;
  renderEngineCompositionRevision(root,candidate,revised,"a","b");
  assert.equal(root.children.length,2);
  assert.ok(texts(root).includes("After (not applied): no recorded composition"));
  assert.ok(texts(root).includes("Renewal or closure: Finite closure"));
  assert.ok(texts(root).some(t=>t.includes("Response a")));
  assert.ok(texts(root).some(t=>t.includes("Response b")));
  assert.ok(!all(root).some(e=>e.tag==="button"));
});

test("experience reading path follows only direct recorded engine links",()=>{
  const [row]=compositionExperienceRows(candidate);
  assert.equal(row.experience.id,"experience");
  assert.equal(row.connections.length,1);
  assert.equal(row.connections[0].engine.id,"e");
  const root=new Element("div"), calls=[];
  renderEngineComposition(root,candidate,"applied",null,null,(intent,sha)=>calls.push({intent,sha}));
  const button=all(root).find(e=>e.textContent==="Explore this reader experience");
  button.events.click();
  assert.equal(calls[0].sha,"applied");
  assert.equal(JSON.stringify(calls[0].intent.anchors),'[{"kind":"node","id":"experience"}]');
  assert.equal(calls[0].intent.operation,"explore");
  const unlinked={...candidate,links:[]};
  assert.equal(compositionExperienceRows(unlinked)[0].connections.length,0);
});
test("composition exploration and comparison stage exact anchors; revision offers no actions",()=>{
  const rows=engineCompositionRecords(candidate), calls=[];
  assert.equal(JSON.stringify(compositionInquiryTarget(candidate,rows[0],false).anchors),
    '[{"kind":"node","id":"e","field":"engine_design"}]');
  assert.equal(JSON.stringify(compositionInquiryTarget(candidate,rows[1],false).anchors),
    '[{"kind":"link","id":"e-f","field":"engine_composition"}]');
  assert.equal(JSON.stringify(compositionInquiryTarget(candidate,rows[2],false).anchors),
    '[{"kind":"phase","id":"p","field":"development"}]');
  const root=new Element("div");
  renderEngineComposition(root,candidate,"applied",null,null,(intent,sha)=>calls.push({intent,sha}));
  all(root).find(e=>e.textContent==="Compare these engines").events.click();
  assert.equal(calls[0].intent.operation,"compare");
  assert.equal(JSON.stringify(calls[0].intent.anchors),'[{"kind":"node","id":"e"},{"kind":"node","id":"f"}]');
  assert.equal(calls[0].sha,"applied");
  assert.equal(compositionInquiryTarget(candidate,rows[0],true),null);
  const review=new Element("div"), changed=JSON.parse(JSON.stringify(candidate));
  changed.nodes[0].engine_design.purpose="Reconsider purpose";
  renderEngineCompositionRevision(review,candidate,changed,"before","pending");
  assert.ok(!all(review).some(e=>e.tag==="button"));
});

test("investigation handoff preserves drafts and rejects stale source without preparing a request",()=>{
  const start=source.indexOf("  function compositionInvestigator(");
  const end=source.indexOf("  function refreshGenreKnowledge(",start);
  assert.ok(start>=0&&end>start);
  const calls=[],remote={canvasId:"a",ready:true,failed:false,timer:null};
  const state={architecture:candidate,architectureRequestSha:"applied",architectureSourceStatus:"ready"};
  let draft="",dirty=false,operations=[{operation:"compare"}];
  const disclosure={hidden:true,open:false};
  const field={scrollIntoView(){},focus(){}};
  const panel={
    getAuthorText:()=>draft,setAuthorText:x=>{draft=x;},
    setBookEvidence:x=>calls.push(["book",x]),setDiscoveryOrigin:x=>calls.push(["origin",x]),
    setOperation:x=>calls.push(["operation",x])
  };
  const cx=vm.createContext({remote,state,creativePanel:panel,
    graphSelectionController:{select:(a,o)=>calls.push(["select",a,o.append]),clear:()=>calls.push(["clear"])},
    window:{AuteurStudioGraphActions:{availableGraphActions:()=>operations}},
    hasUnsavedChanges:()=>dirty,ensureCreativeGraph:()=>{},status:()=>{},
    $:id=>id==="architecture-creative-graph"?disclosure:{querySelector:()=>field}
  });
  vm.runInContext(source.slice(start,end),cx);
  const investigate=cx.compositionInvestigator();
  const target={anchors:[{kind:"node",id:"e"},{kind:"node",id:"f"}],operation:"compare",title:"Two engines"};
  assert.equal(investigate(target,"old"),false);
  remote.canvasId="b";assert.equal(investigate(target,"applied"),false);remote.canvasId="a";
  state.architectureSourceStatus="review_ready";assert.equal(investigate(target,"applied"),false);
  state.architectureSourceStatus="ready";dirty=true;assert.equal(investigate(target,"applied"),false);dirty=false;
  draft="My own question";assert.equal(investigate(target,"applied"),false);
  assert.equal(draft,"My own question");assert.equal(calls.length,0);
  state.creativeSentText=draft;
  assert.equal(investigate(target,"applied"),true);
  assert.equal(draft,"");assert.equal(disclosure.open,true);
  assert.deepEqual(calls.map(c=>c[0]),["book","origin","select","select","operation"]);
  assert.equal(calls[2][2],false);assert.equal(calls[3][2],true);
  assert.equal(calls[4][1],"compare");
  calls.length=0;operations=[];
  assert.equal(investigate(target,"applied"),false);assert.deepEqual(calls,[["clear"]]);
});

test("review exposes changed composed-link endpoints even when the recorded mechanism is unchanged",()=>{
  const before=JSON.parse(JSON.stringify(candidate));
  before.nodes.push({id:"g",title:"Stewardship",category:"engine"});
  const after=JSON.parse(JSON.stringify(before));
  after.links[0].target="g";
  const root=new Element("div");
  renderEngineCompositionRevision(root,before,after,"a","b");
  assert.equal(root.children.length,1);
  assert.ok(texts(root).includes("Encounter → Mystery · Engine relationship"));
  assert.ok(texts(root).includes("Encounter → Stewardship · Engine relationship"));
  assert.ok(!all(root).some(e=>e.tag==="button"));
  const reversed=JSON.parse(JSON.stringify(before));
  [reversed.links[0].source,reversed.links[0].target]=[reversed.links[0].target,reversed.links[0].source];
  const reverseReview=new Element("div");
  renderEngineCompositionRevision(reverseReview,before,reversed,"a","b");
  assert.equal(reverseReview.children.length,1);
  assert.ok(texts(reverseReview).includes("Mystery → Encounter · Engine relationship"));
});

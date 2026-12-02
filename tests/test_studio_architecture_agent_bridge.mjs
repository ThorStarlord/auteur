import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';

const source=readFileSync(new URL('../src/auteur/beginner/browser/studio_architecture_agent_bridge.js',import.meta.url),'utf8');
const SHA='a'.repeat(64);
function setup(overrides={}){
  const window={};runInNewContext(source,{window,fetch:async()=>({ok:true,json:async()=>({status:'ready'})})});
  let canvas='story-one',candidateSha=SHA;
  const calls=[],inquiries=[],revisions=[];
  const bridge=window.AuteurStudioAgentBridge.createArchitectureAgentBridge({
    canvasId:()=>canvas,
    readProjection:()=>({candidate_request_sha256:candidateSha}),
    fetchJson:async(url,payload)=>{calls.push({url,payload});return {status:'awaiting_host_agent',request:payload}},
    onInquiryResult:p=>inquiries.push(p),
    onRevisionProjection:p=>revisions.push(p),
  });
  return {bridge,calls,inquiries,revisions,setCanvas:x=>canvas=x,setSha:x=>candidateSha=x};
}
test('read-only Explain and Explore prepare an inquiry packet, not an architecture revision',async()=>{
  const s=setup();
  await s.bridge.prepareInquiry({operation:'explore',authorText:'What alternatives?',
    anchors:[{kind:'node',id:'engine'}]});
  assert.equal(s.calls.length,1);
  assert.match(s.calls[0].url,/architecture\/inquiry\/prepare$/);
  assert.equal(s.calls[0].payload.operation,'explore');
  assert.equal(s.calls[0].payload.anchors[0].id,'engine');
  assert.equal(s.calls[0].payload.expected_candidate_request_sha256,SHA);
  assert.equal(s.revisions.length,0);
});
test('explicit holistic Revise uses existing prepare route with exact source-bound intent',async()=>{
  const s=setup();
  await s.bridge.prepareRevision({authorText:'Improve wonder holistically',
    anchors:[{kind:'link',id:'cost_link',field:'function'}]});
  assert.equal(s.calls.length,1);
  assert.match(s.calls[0].url,/architecture\/prepare$/);
  const p=s.calls[0].payload;
  assert.equal(p.instruction,'Improve wonder holistically');
  assert.equal(p.graph_intent.author_text,p.instruction);
  assert.equal(p.graph_intent.operation,'revise');
  assert.equal(p.graph_intent.anchors[0].field,'function');
  assert.equal(s.inquiries.length,0);
});
test('inquiry cannot be accidentally used as Revise',async()=>{
  const s=setup();
  await assert.rejects(s.bridge.prepareInquiry({operation:'revise',
    authorText:'A full new architecture',anchors:[{kind:'node',id:'engine'}]}),/not an inquiry/);
  assert.equal(s.calls.length,0);
});
test('unqualified source context, missing author question and too many anchors fail locally',async()=>{
  const s=setup();
  s.setSha(null);
  await assert.rejects(s.bridge.prepareInquiry({operation:'explore',authorText:'Question',
    anchors:[{kind:'node',id:'engine'}]}),/source identity/);
  assert.equal(s.calls.length,0);
});
test('returned signed response is only forwarded to explicit inquiry completion route',async()=>{
  const s=setup();
  await s.bridge.completeInquiry({request_sha256:'b'.repeat(64),text:'{}'});
  assert.match(s.calls[0].url,/architecture\/inquiry\/host-agent-response$/);
  assert.equal(s.calls[0].payload.request_sha256,'b'.repeat(64));
});
test('reset invalidates late responses after canvas switch',async()=>{
  const window={};runInNewContext(source,{window,fetch:async()=>({ok:true,json:async()=>({})})});
  let finish,seen=[];
  const bridge=window.AuteurStudioAgentBridge.createArchitectureAgentBridge({
    canvasId:()=> 'story-one',readProjection:()=>({candidate_request_sha256:SHA}),
    fetchJson:()=>new Promise(resolve=>finish=resolve),
    onInquiryResult:r=>seen.push(r),
  });
  const promise=bridge.prepareInquiry({operation:'challenge',authorText:'What is missing?',
    anchors:[{kind:'node',id:'engine'}]});
  bridge.reset();
  finish({status:'ready'});await promise;
  assert.equal(seen.length,0);
});
test('one selected list entry keeps its index through inquiry and revision packets',async()=>{
  const s=setup(),entry={kind:'genre_contract',id:'craft',field:'trope_functions',index:1};
  await s.bridge.prepareInquiry({operation:'challenge',authorText:'Is this function earning its place?',anchors:[entry]});
  await s.bridge.prepareRevision({authorText:'Change only this function.',anchors:[entry]});
  assert.deepEqual(JSON.parse(JSON.stringify(s.calls[0].payload.anchors)),[entry]);
  assert.deepEqual(JSON.parse(JSON.stringify(s.calls[1].payload.graph_intent.anchors)),[entry]);
});

test('late inquiry response cannot be presented under another applied Architecture on the same canvas',async()=>{
  const window={};runInNewContext(source,{window});
  let sha=SHA, finish;const seen=[];
  const bridge=window.AuteurStudioAgentBridge.createArchitectureAgentBridge({
    canvasId:()=> 'story-one',readProjection:()=>({candidate_request_sha256:sha}),
    fetchJson:()=>new Promise(resolve=>finish=resolve),onInquiryResult:p=>seen.push(p)
  });
  const pending=bridge.prepareInquiry({operation:'explore',authorText:'Test the mechanism.',
    anchors:[{kind:'node',id:'engine',field:'engine_design'}]});
  sha='b'.repeat(64);finish({status:'ready'});await pending;
  assert.equal(seen.length,0);
});


test('whole architecture Explore carries an explicit empty scope only on the read-only route',async()=>{
  const s=setup();
  await s.bridge.prepareInquiry({operation:'explore',anchors:[],authorText:'Compare governing designs'});
  assert.equal(s.calls.length,1);
  assert.equal(s.calls[0].payload.anchors.length,0);
  assert.equal(s.calls[0].payload.expected_candidate_request_sha256,SHA);
  assert.match(s.calls[0].url,/architecture\/inquiry\/prepare$/);
  await assert.rejects(s.bridge.prepareInquiry({operation:'explain',anchors:[],authorText:'Explain'}),/anchors required/);
  await assert.rejects(s.bridge.prepareInquiry({operation:'explore',authorText:'Missing explicit scope'}),/anchors required/);
  await assert.rejects(s.bridge.prepareInquiry({operation:'explore',anchors:[],authorText:'Explore',fromDiscovery:{}}),/focused evidence/);
  await assert.rejects(s.bridge.prepareRevision({anchors:[],authorText:'Revise'}),/anchors required/);
  assert.equal(s.calls.length,1);
});


test('whole design comparison is read-only and preserves explicit source scope',async()=>{
  const s=setup();
  await s.bridge.prepareInquiry({operation:'compare',anchors:[],authorText:'Compare the prior whole designs.'});
  assert.equal(s.calls.length,1);
  assert.equal(s.calls[0].payload.operation,'compare');
  assert.equal(s.calls[0].payload.anchors.length,0);
  assert.equal(s.calls[0].payload.expected_candidate_request_sha256,SHA);
  assert.match(s.calls[0].url,/architecture\/inquiry\/prepare$/);
  assert.equal(s.revisions.length,0);
  await assert.rejects(s.bridge.prepareInquiry({operation:'compare',authorText:'Missing scope'}),/anchors required/);
  await assert.rejects(s.bridge.prepareInquiry({operation:'compare',anchors:[],authorText:'Compare',bookEvidence:{}}),/focused evidence/);
  assert.equal(s.calls.length,1);
});

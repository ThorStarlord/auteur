import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';

const source = readFileSync(
  new URL('../src/auteur/beginner/browser/app.js', import.meta.url), 'utf8'
);

// Run the real browser script with init deferred. Expose only the polling seam
// inside this test VM; production code does not export or own a test API.
const initMarker = '  if (document.readyState === "loading") {';
assert.equal(source.split(initMarker).length, 2, 'browser init marker must be unique');
const instrumented = source.replace(initMarker,
  '  window.__pollTest = { state, shapingPremise, scheduleQuickDraftPoll, showWorkspace, ' +
  'checkQuickDraftResult, renderQuickDraftProjection, loadQuickDraftSession, ' +
  'readDraft, startQuickDraft };\n' + initMarker);

function fixture() {
  const elements = new Map();
  const timeouts = new Map();
  const requests = [];
  let nextTimer = 0;
  function element(id) {
    if (!elements.has(id)) elements.set(id, {
      hidden: true, textContent: '', innerHTML: '', value: '', disabled: false,
      scrollIntoView() {}, children: [], appendChild(node) { this.children.push(node); },
      addEventListener(event, handler) { this[event] = handler; },
    });
    return elements.get(id);
  }
  element('home-surface').hidden = false;
  const document = {
    readyState: 'loading', hidden: false,
    getElementById: element, createElement: () => element(Symbol()),
    addEventListener() {},
  };
  const window = {
    location: { href: 'http://127.0.0.1/beginner.html' },
    history: { pushState() {} },
    setTimeout(callback) {
      const id = ++nextTimer;
      timeouts.set(id, callback);
      return id;
    },
    clearTimeout(id) { timeouts.delete(id); },
  };
  const fetch = (url) => new Promise((resolve, reject) => {
    requests.push({ url, resolve, reject });
  });
  vm.runInNewContext(instrumented, { window, document, fetch, URL });
  const control = window.__pollTest;
  control.state.quickDraftPending = true;
  control.state.quickDraftSessionId = 'session-a';
  function tick() {
    const item = timeouts.entries().next().value;
    assert.ok(item, 'a polling timer should be scheduled');
    timeouts.delete(item[0]);
    item[1]();
  }
  return { control, document, element, requests, timeouts, tick };
}

test('agent readings preserve rival readings and unsaved notes until explicit use', async () => {
  const f = fixture();
  const note = f.element('draft-insight');
  note.value = 'My idea';
  const result = f.element('draft-readings');
  const finding = { passage: '<p>', kind: 'effect', interpretation: 'delight',
    alternative: 'panic', possibility: 'Give away the key', cost: 'Lose access' };
  const response = { ok: true, json: async () => ({ readings: [
    { question: 'Then?', historical: true, findings: [finding] },
    { question: 'Now?', historical: false, findings: [finding] },
  ] }) };
  const check = f.control.readDraft(false);
  f.requests[0].resolve(response);
  await check;
  assert.match(result.children[1].innerHTML, /panic/);
  assert.match(result.children[1].innerHTML, /&lt;p&gt;/);
  assert.equal(note.value, 'My idea');
  assert.equal(result.children[1].children.length, 0);
  result.children[3].children[0].click();
  assert.match(note.value, /^My idea.*Give away the key.*Lose access/s);
  f.control.state.quickDraftDirty = true;
  await f.control.readDraft(true);
  assert.equal(f.requests.length, 1);
});

test('late reading cannot render after editing the source', async () => {
  const f = fixture();
  const prepare = f.control.readDraft(true);
  f.control.state.quickDraftDirty = true;
  f.requests[0].resolve({ ok: true, json: async () => ({request:{request_sha256:'a'.repeat(64)}}) });
  await prepare;
  assert.doesNotMatch(f.element('reading-status').textContent, /request.json/);
});

function readyResponse() {
  return {
    ok: true,
    json: async () => ({
      session_id: 'session-a',
      draft: { status: 'draft_ready', accepted: false },
      draft_text: 'Unaccepted Working prose',
      scaffold: { inputs: { premise: 'Premise', first_scene_intent: 'Opening' } },
    }),
  };
}

function pendingResponse() {
  return {
    ok: true,
    json: async () => ({
      session_id: 'session-a',
      draft: { status: 'awaiting_host_agent', accepted: false,
        backend_request: { file: 'host_agent_request.json', request_sha256: 'a'.repeat(64) } },
      draft_text: null,
      scaffold: { inputs: { premise: 'Premise', first_scene_intent: 'Opening' } },
    }),
  };
}

async function settleMicrotasks() {
  for (let n = 0; n < 8; n += 1) await Promise.resolve();
}

test('in-flight poll cannot render a hidden Quick Draft after workspace navigation', async () => {
  const f = fixture();
  f.control.scheduleQuickDraftPoll();
  f.tick();
  assert.equal(f.requests.length, 1);
  f.control.showWorkspace();
  assert.equal(f.element('home-surface').hidden, true);
  f.requests[0].resolve(readyResponse());
  await settleMicrotasks();
  assert.equal(f.element('quick-draft-result').hidden, true);
  assert.equal(f.control.state.quickDraftPending, false);
  assert.equal(f.timeouts.size, 0);
});

test('initial Quick Draft load cannot render after workspace navigation', async () => {
  const f = fixture();
  f.control.state.quickDraftPending = false;
  const load = f.control.loadQuickDraftSession('session-a');
  assert.equal(f.requests.length, 1);
  f.control.showWorkspace();
  f.requests[0].resolve(readyResponse());
  await load;
  assert.equal(f.element('quick-draft-result').hidden, true);
  assert.equal(f.control.state.quickDraftPending, false);
  assert.equal(f.timeouts.size, 0);
});

test('starting a new Quick Draft invalidates an in-flight initial load', async () => {
  const f = fixture();
  f.control.state.quickDraftPending = false;
  f.element('new-story-premise').value = 'Premise';
  f.element('quick-draft-first-scene').value = 'Opening';
  const load = f.control.loadQuickDraftSession('session-a');
  const started = f.control.startQuickDraft();
  assert.equal(f.requests.length, 2);
  f.requests[0].resolve(readyResponse());
  await load;
  assert.equal(f.element('quick-draft-result').hidden, true);
  f.requests[1].resolve({
    ok: true,
    json: async () => ({
      session_id: 'session-b',
      draft: { status: 'awaiting_host_agent', accepted: false,
        backend_request: { file: 'host_agent_request.json', request_sha256: 'a'.repeat(64) } },
      draft_text: null,
      scaffold: { inputs: { premise: 'Premise', first_scene_intent: 'Opening' } },
    }),
  });
  await started;
  assert.equal(f.control.state.quickDraftSessionId, 'session-b');
  assert.equal(f.element('quick-draft-result').hidden, false);
  assert.equal(f.element('quick-draft-host-controls').hidden, false);
});

test('manual Check for scene confirms when the host-agent response is still pending', async () => {
  const f = fixture();
  const manualCheck = f.control.checkQuickDraftResult();
  assert.equal(f.requests.length, 1);
  f.requests[0].resolve(pendingResponse());
  await manualCheck;
  assert.match(f.element('quick-draft-handoff-status').textContent, /still waiting/i);
  assert.equal(f.control.state.quickDraftPending, true);
});

test('manual Check for scene response cannot render after workspace navigation', async () => {
  const f = fixture();
  const manualCheck = f.control.checkQuickDraftResult();
  assert.equal(f.requests.length, 1);
  f.control.showWorkspace();
  f.requests[0].resolve(pendingResponse());
  await manualCheck;
  assert.equal(f.element('home-surface').hidden, true);
  assert.equal(f.element('quick-draft-result').hidden, true);
});

test('late poll failure cannot overwrite a newer manual Check for scene result', async () => {
  const f = fixture();
  f.control.scheduleQuickDraftPoll();
  f.tick();
  const manualCheck = f.control.checkQuickDraftResult();
  assert.equal(f.requests.length, 2);
  f.requests[1].resolve(readyResponse());
  await manualCheck;
  assert.equal(f.element('quick-draft-editor').value, 'Unaccepted Working prose');
  f.requests[0].reject(new Error('stale network failure'));
  await settleMicrotasks();
  assert.equal(f.element('quick-draft-handoff-status').textContent, '');
  assert.equal(f.timeouts.size, 0);
});

test('hidden-tab responses are ignored and a visible retry can render Working prose', async () => {
  const f = fixture();
  f.control.scheduleQuickDraftPoll();
  f.tick();
  f.document.hidden = true;
  f.requests[0].resolve(readyResponse());
  await settleMicrotasks();
  assert.equal(f.element('quick-draft-result').hidden, true);
  f.document.hidden = false;
  f.control.scheduleQuickDraftPoll();
  f.tick();
  f.requests[1].resolve(readyResponse());
  await settleMicrotasks();
  assert.equal(f.element('quick-draft-editor').value, 'Unaccepted Working prose');
  assert.equal(f.control.state.quickDraftPending, false);
  assert.equal(f.timeouts.size, 0);
});

test('automatic polling stops after twelve pending checks', async () => {
  const f = fixture();
  f.control.scheduleQuickDraftPoll();
  for (let attempt = 0; attempt < 12; attempt += 1) {
    f.tick();
    assert.equal(f.requests.length, attempt + 1);
    f.requests[attempt].resolve(pendingResponse());
    await settleMicrotasks();
  }
  assert.equal(f.timeouts.size, 0);
  assert.match(f.element('quick-draft-handoff-status').textContent, /still waiting/i);
  assert.equal(f.control.state.quickDraftPollAttempts, 12);
});

test('pending controls require a valid bound request, not merely a status label', () => {
  const f = fixture();
  f.control.renderQuickDraftProjection({
    session_id: 'session-a',
    draft: { status: 'awaiting_host_agent', backend_request: {
      file: '../unsafe.env', request_sha256: 'a'.repeat(64),
    } },
    scaffold: { inputs: {} },
  });
  assert.equal(f.element('quick-draft-host-controls').hidden, true);
  assert.equal(f.element('quick-draft-handoff').hidden, true);
  assert.equal(f.control.state.quickDraftPending, false);
  assert.equal(f.timeouts.size, 0);
});

test('pending instructions identify the verified request and start bounded polling', () => {
  const f = fixture();
  f.control.renderQuickDraftProjection({
    session_id: 'session-a',
    draft: { status: 'awaiting_host_agent', backend_request: {
      file: 'host_agent_request.json', request_sha256: 'a'.repeat(64),
    } },
    scaffold: { inputs: {} },
  });
  assert.equal(f.element('quick-draft-host-controls').hidden, false);
  assert.match(f.element('quick-draft-agent-instructions').textContent,
    /\.auteur\/quick_draft\/session-a\/host_agent_request\.json/);
  assert.match(f.element('quick-draft-agent-instructions').textContent, /a{64}/);
  assert.equal(f.timeouts.size, 1);
  assert.equal(f.control.state.quickDraftPending, true);
});

test('author discoveries follow only the draft being shaped', async () => {
  const {control, element} = fixture();
  const draft = await readyResponse().json();
  draft.scaffold.inputs.complete_story = true;
  control.renderQuickDraftProjection(draft);
  element('draft-insight').value = 'The runner moves the destination.';
  control.renderQuickDraftProjection(draft);
  assert.match(control.shapingPremise([]), /Story intent: Opening/);
  assert.match(control.shapingPremise([]), /The runner moves the destination/);
  control.renderQuickDraftProjection({...draft, session_id:'session-b'});
  assert.doesNotMatch(control.shapingPremise([]), /runner/);
});

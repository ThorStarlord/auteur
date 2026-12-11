(function () {
  "use strict";
  var state = { items: [], connections: [], positions: {}, selected: null, selectedDerived: null, derived: null, derivedPositions: {}, view: "architecture", focusGroup: "", panX: 0, panY: 0, zoom: 1, serial: 0, undo: null, focusRestored: false };
  // Local, noncanonical working document: server is the persistence owner.
  var remote = { canvasId: null, revision: 0, ready: false, failed: false, queue: Promise.resolve(), timer: null, savedSnapshot: null };
  state.deleted = {};
  state.architecture = null; state.candidatePositions = {}; state.selectedCandidate = null;
  state.architectureFocus = ""; state.architectureCenter = null;
  state.architectureFacet = "overview"; state.facetSelection = null; state.facetHistory = [];
  // Architecture response a restored explanation selection belongs to (browser-local focus record).
  state.restoredArchitectureSha = null;
  state.selectedPhase = null; state.lastWorkingSelection = null;
  // The one writing task paused by a temporary inspection (presentation only; never prose).
  state.writingOrigin = null; state.pausedSceneMissing = null; state.writingReturnClick = null;
  state.pauseAnnouncement = null;
  state.explanationArrival = null; state.explanationInspectRequested = false;
  state.unfoldingFocus = null; state.unfoldingInspected = null;
  state.unfoldingOffset = 0; state.unfoldingSaving = false;
  state.fullArchitectureDisplay = "focus"; state.fullArchitectureGenre = null;
  state.fullArchitectureEvidence = null;
  var unfoldingController = null, fullArchitectureController = null, mentorDialogueController = null;
  // Experimental Atelier visual study: opt-in by URL only (?atelier, ?atelier=A|B|C). Presentation only.
  var atelierParams = new URLSearchParams(window.location.search);
  var atelierParam = atelierParams.get("atelier");
  var atelierEnabled = atelierParam !== null && !["0", "off", "false"].includes(atelierParam.toLowerCase());
  var atelierController = null, atelierOpenAtLoad = atelierEnabled;
  state.atelierInspector = false;
  if (atelierEnabled) state.fullArchitectureDisplay = "atelier";
  var revisionReviewBridge = null;
  function ensureRevisionReviewBridge() {
    if (!revisionReviewBridge && window.AuteurStudioRevisionBridge) {
      revisionReviewBridge = window.AuteurStudioRevisionBridge.create({
        disclosure: $("architecture-visual-review"),
        root: $("architecture-visual-review-root"),
        getCanvasId: function () { return remote.canvasId; }
      });
    }
    return revisionReviewBridge;
  }
  var graphSelectionController=null, creativePanel=null, creativeAgentBridge=null;
  var creativeFeedbackController=null, lastCreativeReviewSha=null;
  function ensureCreativeGraph() {
    var disclosure=$("architecture-creative-graph");
    if (!disclosure) return;
    disclosure.hidden=!(state.architecture && state.architecture.schema_version===2);
    if (!state.architecture) return;
    if (graphSelectionController) { syncInquiryHistory(); return; }
    if (!window.AuteurStudioGraphActions || !window.AuteurStudioGraphSelection ||
        !window.AuteurStudioAgentBridge || !window.AuteurStudioCreativePanel ||
        !window.AuteurStudioCreativeFeedback) return;
    var actions=window.AuteurStudioGraphActions;
    creativeAgentBridge=window.AuteurStudioAgentBridge.createArchitectureAgentBridge({
      canvasId:function(){return remote.canvasId;},
      readProjection:function(){return {candidate_request_sha256:state.architectureRequestSha};},
      onInquiryResult:function(projection){
        inquiryRefreshGeneration += 1;
        state.atelierInquiryStatus = projection && projection.status || null;
        noteBookInquiry(projection);
        if (atelierController) renderAtelierStudy();
        if (!creativePanel) return;
        if (projection.result) creativePanel.setInquiryResult(projection);
        else creativePanel.setStatus(projection);
        if (creativeFeedbackController && projection.result)
          creativeFeedbackController.onInquiry(projection,state.architectureRequestSha);
      }
    });
    creativePanel=window.AuteurStudioCreativePanel.createCreativePanel({
      root:$("architecture-creative-agent-panel"),
      onAction:function(payload){
        if (payload.operation==="inspect" || payload.operation==="trace") {
          creativePanel.setLocalInspection(actions.projectGraphSelection(state.architecture,payload.anchors));
          return;
        }
        creativePanel.setStatus({status:"preparing"});
        inquiryRefreshGeneration += 1;
        var canvasAtAsk=remote.canvasId, baselineAtAsk=state.architectureRequestSha;
        creativeAgentBridge.prepareInquiry(payload).then(function(){
          if (remote.canvasId !== canvasAtAsk || state.architectureRequestSha !== baselineAtAsk) return;
          state.creativeSentText = payload.authorText;
          status("Request prepared for your coding agent" + (payload.bookEvidence ? ", with Book " + payload.bookEvidence.book_number + "’s element as Book evidence" : "") +
            ". Copy it from the panel; nothing in the Architecture or a Book has changed.");
          state.atelierSentInquiry = {key: anchorsKey(payload.anchors), sha: state.architectureRequestSha};
        }).catch(function(error){
          if (remote.canvasId !== canvasAtAsk || state.architectureRequestSha !== baselineAtAsk) return;
          creativePanel.setStatus({status:"error"});
          status("Graph inquiry not prepared: "+error.message);
          if (/changed since you read it|cannot be read/.test(error.message || "") && atelierController && atelierController.rereadBooks) {
            if (creativePanel.setBookEvidence) creativePanel.setBookEvidence(null);
            atelierController.rereadBooks();
          }
        });
      },
      onRevise:function(payload){
        requestArchitecture(payload.authorText,buildRevisionIntent(payload.anchors,payload.authorText)).then(function(ok){
          if (ok) state.creativeSentText = payload.authorText;
        });
      },
      onUseAlternative:function(payload){
        requestArchitecture(payload.authorText,payload.anchors.length?buildRevisionIntent(payload.anchors,payload.authorText):null,
          payload.selectedAlternative);
      },
      onClear:function(){if(graphSelectionController) graphSelectionController.clear();},
      onComplete:function(payload){
        inquiryRefreshGeneration += 1;
        var canvasAtCompletion=remote.canvasId, baselineAtCompletion=state.architectureRequestSha;
        creativeAgentBridge.completeInquiry(payload).catch(function(error){
          if (remote.canvasId !== canvasAtCompletion || state.architectureRequestSha !== baselineAtCompletion) return;
          creativePanel.setStatus({status:"error"});
          status("Inquiry response rejected: "+error.message);
        });
      }
    });
    graphSelectionController=window.AuteurStudioGraphSelection.createGraphSelectionController({
      getCandidate:function(){return state.architecture;},
      getRequestSha:function(){return state.architectureRequestSha;},
      graphRoot:$("edges"),indexRoot:$("architecture-relationship-index"),
      inspectorRoot:$("architecture-component-actions"),
      onSelect:function(anchors){
        if (!anchors.length){creativePanel.setSelection([],[]);return;}
        try {
          var projection=actions.projectGraphSelection(state.architecture,anchors);
          creativePanel.setSelection(projection.anchors,
            actions.availableGraphActions(state.architecture,anchors));
          disclosure.open=true;
        } catch(error) {status("Graph selection unavailable: "+error.message);}
      }
    });
    creativeFeedbackController=window.AuteurStudioCreativeFeedback.createCreativeFeedbackController({
      getCandidate:function(){return state.architecture;},
      getCanvasId:function(){return remote.canvasId;},
      selectGraphFocus:function(anchor){
        if(graphSelectionController)graphSelectionController.select(anchor);
      },
      openHybridReview:function(anchor){
        if(ensureRevisionReviewBridge() && revisionReviewBridge.focusRevision)
          revisionReviewBridge.focusRevision(anchor);
      },
      renderInquiry:function(){disclosure.open=true;}
    });
    syncInquiryHistory();
  }
  var inquiryLoadedCanvas = null, inquiryLoadedBaseline = null, inquiryRefreshGeneration = 0;
  // Refreshes this source's exchanges when the canvas OR the architecture baseline changes.
  // A stale baseline must never keep offering alternatives that the server will reject.
  // The Book element the latest inquiry was asked with, and where that inquiry stands. Presentation only.
  function noteBookInquiry(projection) {
    var settings = projection && projection.request && projection.request.settings || {};
    var be = (projection && projection.result && projection.result.book_evidence) || null;
    var book = settings.book_evidence ? settings.book_evidence.book_number : be && be.book ? be.book.book_number : null;
    var element = settings.book_evidence ? settings.book_evidence.element_id : be && be.element ? be.element.id : null;
    state.bookInquiry = book ? {canvasId: remote.canvasId, book_number: book, element_id: element,
      status: projection.status, evidence: projection.book_evidence_status || null} : null;
  }
  var answerShownFor = null;
  // force: read the inquiry again on the author's request (an answer may have been submitted meanwhile).
  function syncInquiryHistory(force) {
    var canvasId = remote.canvasId, baseline = state.architectureRequestSha || null;
    if (!creativePanel || !canvasId) return;
    if (!force && inquiryLoadedCanvas === canvasId && inquiryLoadedBaseline === baseline) return;
    var changedBaseline = inquiryLoadedCanvas === canvasId && inquiryLoadedBaseline !== baseline;
    inquiryLoadedCanvas = canvasId; inquiryLoadedBaseline = baseline;
    if (changedBaseline) {
      if (creativePanel.invalidateResult) creativePanel.invalidateResult();
      creativePanel.setStatus({status: "refreshing"});
    }
    state.atelierInquiryStatus = null;
    var refreshToken = ++inquiryRefreshGeneration;
    fetch("/api/beginner/studio/canvases/" + encodeURIComponent(canvasId) + "/architecture/inquiry")
      .then(apiJson).then(function (projection) {
        if (remote.canvasId !== canvasId || state.architectureRequestSha !== baseline ||
            refreshToken !== inquiryRefreshGeneration || !creativePanel) return;
        state.atelierInquiryStatus = projection.status || null;
        noteBookInquiry(projection);
        if (projection.result) creativePanel.setInquiryResult(projection);
        else creativePanel.setStatus(projection);
        // An answer that arrived since the author last looked is brought to them once.
        if (force && projection.result && projection.status === "ready" && answerShownFor !== projection.request_sha256) {
          answerShownFor = projection.request_sha256;
          var disclosure = $("architecture-creative-graph"); disclosure.hidden = false; disclosure.open = true;
          if (creativePanel.focusResult) creativePanel.focusResult();
          status("Your coding agent’s answer arrived; it is in the coding-agent panel. Nothing in the Architecture or a Book has changed.");
        } else if (projection.result) answerShownFor = projection.request_sha256;
        if (atelierController) renderAtelierStudy();
      }).catch(function () {});
  }
  function buildRevisionIntent(anchors, authorText) {
    return {
      version: 1, canvas_id: remote.canvasId, operation: "revise",
      expected_candidate_request_sha256: state.architectureRequestSha,
      anchors: anchors.map(function (a) {
        var ref = {kind: a.kind, id: a.id};
        if (a.field) ref.field = a.field;
        if (a.field && Number.isInteger(a.index)) ref.index = a.index;
        if (a.reference) ref.reference = {field: a.reference.field,
          target_kind: a.reference.target_kind, target_id: a.reference.target_id};
        return ref;
      }),
      author_text: authorText
    };
  }
  state.architectureRequestSha = null; state.architectureReview = null;
  state.architectureSourceStatus = "not_started";
  state.workspace = "architecture"; state.lastRealizationView = "create";
  state.realization = null; state.realizationRequestSha = null;
  state.realizationStale = false;
  state.realizationReview = null; state.realizationPositions = {}; state.selectedRealization = null;
  function showRecoveryAction() {
    $("restore-deleted").hidden = !remote.ready || remote.failed || !Object.keys(state.deleted).length;
  }
  function apiJson(response) {
    return response.json().then(function (body) {
      if (!response.ok) throw new Error(body.error || "HTTP " + response.status);
      return body;
    });
  }
  function snapshot() {
    return { items: JSON.parse(JSON.stringify(state.items)),
      connections: JSON.parse(JSON.stringify(state.connections)),
      positions: JSON.parse(JSON.stringify(state.positions)),
      viewport: { pan_x: state.panX, pan_y: state.panY, zoom: state.zoom } };
  }
  function queueSave(requestedAt) {
    if (!remote.ready || remote.failed) return;
    var payload = snapshot(), command = id("save");
    var since = typeof requestedAt === "number" ? requestedAt : announcement.serial;
    remote.queue = remote.queue.then(function () {
      if (remote.failed) return;
      return fetch("/api/beginner/studio/canvases/" + remote.canvasId + "/commands/replace-working-document", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ expected_revision: remote.revision, command_id: command, payload: payload })
      }).then(apiJson).then(function (doc) {
        remote.revision = doc.revision;
        remote.savedSnapshot = JSON.stringify(payload);
        state.deleted = doc.deleted || {}; showRecoveryAction();
        var saved = "Working canvas saved locally · revision " + remote.revision;
        // The pause saves at once; keep its announcement and add the confirmation instead of replacing it. So does any
        // announcement made after this save's change: the confirmation is added to it, and the announcement is kept.
        if (!remote.failed) {
          if ($("status").textContent === state.pauseAnnouncement) $("status").textContent = state.pauseAnnouncement + " " + saved + ".";
          else if (announcement.serial !== since) $("status").textContent = announcement.text + " · " + saved;
          else $("status").textContent = saved;
        }
        renderWritingReturn();
      });
    }).catch(function (error) {
      remote.failed = true;
      $("retry-save").hidden = false;
      renderWritingReturn();
      status("SAVE FAILED: " + error.message + ". Do not reload; export your work before recovery.");
    });
    return remote.queue;
  }
  function scheduleSave() {
    // The announcement current when the first change of this pending save was made. A save is about that change, so an
    // announcement made while it waits (or while it is written) is not erased by the save's confirmation.
    var at = remote.timer === null ? announcement.serial : remote.timerSerial;
    clearTimeout(remote.timer);
    remote.timerSerial = at;
    remote.timer = setTimeout(function () { remote.timer = null; queueSave(at); }, 300);
  }
  // Presentation-only local preference: story content stays in CanvasStore.
  function focusKey() { return "auteur:studio:focus:" + remote.canvasId; }
  function rememberFocus() {
    if (!remote.ready || !remote.canvasId) return;
    var open = !$("scene-panel").hidden;
    var field = open ? $("scene-text") : $("content");
    try {
      var previous = JSON.parse(window.localStorage.getItem(focusKey()) || "null");
      window.localStorage.setItem(focusKey(), JSON.stringify({
        selected: state.selected || (previous && previous.selected) || null,
        view: state.view, workspace: state.workspace, group: state.focusGroup,
        candidate: state.selectedCandidate, realization: state.selectedRealization, scope: state.architectureFocus,
        neighborhood: state.architectureCenter,
        facet: state.architectureFacet, facetSelection: state.facetSelection,
        // The exact response an explanation selection belongs to, so re-entry never reads it against another.
        source: state.architectureRequestSha || state.restoredArchitectureSha || null,
        unfoldingFocus: state.unfoldingFocus,
        fullDisplay: state.fullArchitectureDisplay, fullGenre: state.fullArchitectureGenre,
        phase: state.selectedPhase, search: $("find-nodes").value,
        editorOpen: open, expanded: open && $("scene-panel").classList.contains("expanded"),
        caret: field.selectionStart || 0, writing: open ? null : state.writingOrigin
      }));
    } catch (error) { status("Your canvas is saved; this browser cannot remember the current focus: " + error.message); }
  }
  function restoreFocus() {
    var saved;
    try { saved = JSON.parse(window.localStorage.getItem(focusKey()) || "null"); }
    catch (error) { status("Previous focus unavailable; working canvas remains safe: " + error.message); return null; }
    if (!saved) return null;
    state.focusGroup = typeof saved.group === "string" ? saved.group : "";
    state.view = ["create", "realization_candidates", "relationships", "all", "architecture", "genre_timeline", "book"].includes(saved.view) ? saved.view : "create";
    state.selectedCandidate = saved.candidate || null;
    state.selectedRealization = saved.realization || null;
    state.workspace = saved.workspace === "architecture" || ["architecture", "genre_timeline"].includes(state.view)
      ? "architecture" : "realization";
    state.architectureFocus = saved.scope || "";
    state.architectureCenter = saved.neighborhood || null;
    var facets = ["overview", "emotions", "genres", "tropes", "structure", "timeline"];
    state.architectureFacet = facets.includes(saved.facet) ? saved.facet :
      (state.view === "genre_timeline" ? "timeline" : "overview");
    state.facetSelection = typeof saved.facetSelection === "string" ? saved.facetSelection : null;
    state.restoredArchitectureSha = typeof saved.source === "string" ? saved.source : null;
    // A selection recorded without its source cannot be checked, so reopen at the overview, never a guess.
    if (state.facetSelection && !state.restoredArchitectureSha &&
        ["genres", "tropes", "structure"].includes(state.architectureFacet)) {
      state.facetSelection = null; state.architectureFacet = "overview";
    }
    state.unfoldingFocus = saved.unfoldingFocus && ["working","candidate"].includes(saved.unfoldingFocus.kind) &&
      typeof saved.unfoldingFocus.id === "string" ? saved.unfoldingFocus : null;
    state.fullArchitectureDisplay = ["focus","full","review"].concat(atelierController ? ["atelier"] : [])
      .includes(saved.fullDisplay) ? saved.fullDisplay : "focus";
    if (atelierOpenAtLoad && atelierController) { state.fullArchitectureDisplay = "atelier"; atelierOpenAtLoad = false; }
    state.fullArchitectureGenre = typeof saved.fullGenre === "string" ? saved.fullGenre : null;
    state.selectedPhase = typeof saved.phase === "string" ? saved.phase : null;
    $("find-nodes").value = typeof saved.search === "string" ? saved.search : "";
    if (state.workspace === "architecture" && state.view !== "book") state.view = state.architectureFacet === "timeline"
      ? "genre_timeline" : "architecture";
    if (state.items.some(function (item) { return item.id === saved.selected; })) state.selected = saved.selected;
    state.lastWorkingSelection = state.selected;
    var paused = !saved.editorOpen && saved.writing, pausedId = paused && typeof paused.sceneId === "string" && paused.sceneId;
    var present = !!pausedId && state.items.some(function (item) { return item.id === pausedId && item.kind === "scene"; });
    // A paused scene removed elsewhere is announced, not silently forgotten; no origin outlives its scene.
    var tombstone = pausedId && !present ? state.deleted[pausedId] : null;
    state.pausedSceneMissing = !pausedId || present ? null
      : tombstone && tombstone.item && tombstone.item.kind === "scene" ? "removed" : "gone";
    state.writingOrigin = present &&
      Number.isInteger(paused.start) && Number.isInteger(paused.end) && paused.start >= 0 && paused.end >= paused.start
      ? { sceneId: paused.sceneId, start: paused.start, end: paused.end,
          direction: paused.direction === "backward" ? "backward" : "forward",
          scrollTop: Math.max(0, Number(paused.scrollTop) || 0), expanded: paused.expanded === true,
          fingerprint: typeof paused.fingerprint === "string" ? paused.fingerprint : null }
      : null;
    if (["create", "relationships", "all"].includes(state.view) && !visibleWorking(selected())) {
      state.view = "create"; state.focusGroup = "";
    }
    $("layer-view").value = state.view;
    return saved;
  }

  function architectureUrl() {
    return "/api/beginner/studio/canvases/" + encodeURIComponent(remote.canvasId) + "/architecture";
  }
  function candidateNode(id) {
    return state.architecture && state.architecture.nodes.find(function (node) { return node.id === id; });
  }
  function candidateVisible(node) {
    if (state.view !== "architecture" || !matches(node)) return false;
    if (state.architectureCenter) {
      var center = state.architectureCenter, origin = candidateNode(center);
      if (!origin) return true;
      return node.id === center || node.parent_id === center || origin.parent_id === node.id ||
        state.architecture.links.some(function (edge) {
          return (edge.source === center && edge.target === node.id) ||
            (edge.target === center && edge.source === node.id);
        });
    }
    return !state.architectureFocus || node.scope === state.architectureFocus || node.scope === "whole_story";
  }
  function updateArchitectureScopes() {
    var picker = $("architecture-scope"), scopes = new Set();
    if (state.architecture) {
      state.architecture.nodes.forEach(function (node) { scopes.add(node.scope || "whole_story"); });
      state.architecture.phases.forEach(function (phase) { scopes.add(phase.scope || "whole_story"); });
    }
    picker.replaceChildren();
    var all = document.createElement("option"); all.value = ""; all.textContent = "Whole architecture"; picker.appendChild(all);
    Array.from(scopes).sort().forEach(function (scope) {
      var opt = document.createElement("option"); opt.value = scope; opt.textContent = scope.replace(/_/g, " ");
      picker.appendChild(opt);
    });
    if (!scopes.has(state.architectureFocus)) state.architectureFocus = "";
    picker.value = state.architectureFocus;
  }
  function layoutColumns(count) {
    return Math.max(3, Math.min(7, Math.ceil(Math.sqrt(count * 1.5))));
  }
  // The consequence analysis of the pending revision: shown only while a revision is pending for review, and loaded once per
  // revision. Its investigations go through the same creative agent bridge as every other inquiry.
  var consequencePanel = null, lastConsequenceReviewSha = null;
  function ensureConsequencePanel() {
    if (consequencePanel) return consequencePanel;
    if (!window.AuteurStudioConsequence || !$("architecture-consequence-root")) return null;
    consequencePanel = window.AuteurStudioConsequence.createConsequencePanel({
      root: $("architecture-consequence-root"),
      live: {status: $("architecture-consequence-status"), alert: $("architecture-consequence-alert")},
      canvasId: function () { return remote.canvasId; },
      onInvestigate: function (alternative, requestSha) {
        ensureCreativeGraph();
        if (!creativeAgentBridge) throw new Error("The creative panel is not ready yet; try again in a moment.");
        // The owner names the anchors an investigation takes: the alternative's questions, and for a version 3 alternative the
        // mechanism records it concerns. A single anchor is explained; two or three are compared.
        var anchors = alternative.investigation_anchors || alternative.questions.map(function (identifier) {
          return {kind: "question", id: identifier};
        });
        return creativeAgentBridge.prepareInquiry({
          anchors: anchors,
          operation: anchors.length >= 2 ? "compare" : "explain",
          authorText: alternative.next_investigation,
          fromConsequence: {requestSha256: requestSha, alternativeId: alternative.id}
        }).then(function () {
          creativePanel.setConsequenceOrigin({title: alternative.title, approach: String(alternative.approach || "").replace(/_/g, " "),
            suggestion: alternative.next_investigation, questions: alternative.questions.slice(),
            mechanisms: (alternative.mechanism_views || []).map(function (view) { return view.label; })});
          status("Investigation of “" + alternative.title + "” prepared for your coding agent. The Architecture is unchanged.");
        });
      }
    });
    return consequencePanel;
  }
  function syncConsequence(projection) {
    var section = $("architecture-consequence");
    var panel = ensureConsequencePanel();
    if (!section || !panel) return;
    var review = projection.review;
    var pending = projection.status === "review_ready" && !!review;
    section.hidden = !pending;
    if (!pending) { resetConsequence(); return; }
    // Standing depends on the proposal and on the Architecture it would replace: either changing re-reads the analysis.
    var key = review.request_sha256 + "|" + projection.candidate_request_sha256;
    if (key === lastConsequenceReviewSha) return;
    lastConsequenceReviewSha = key;
    panel.reset();
    panel.load().catch(function (error) {
      status("Consequence analysis unavailable: " + error.message);
    });
  }
  // A canvas switch or a cleared review leaves no consequence panel behind: its results belong to the canvas they were asked on.
  function resetConsequence() {
    var section = $("architecture-consequence");
    if (section) section.hidden = true;
    lastConsequenceReviewSha = null;
    if (consequencePanel) consequencePanel.reset();
  }
  // The long-horizon synthesis of selected developments. Available whenever a working Architecture exists, reloaded when the
  // Architecture's source changes, and cleared with the canvas. It reads the owner's projection; it never applies anything.
  var synthesisPanel = null, lastSynthesisSourceSha = null;
  function ensureSynthesisPanel() {
    if (synthesisPanel) return synthesisPanel;
    if (!window.AuteurStudioSynthesis || !$("architecture-synthesis-root")) return null;
    synthesisPanel = window.AuteurStudioSynthesis.createSynthesisPanel({
      root: $("architecture-synthesis-root"),
      live: {status: $("architecture-synthesis-status"), alert: $("architecture-synthesis-alert")},
      canvasId: function () { return remote.canvasId; },
      candidate: function () { return state.architecture; }
    });
    return synthesisPanel;
  }
  function syncSynthesis(sourceSha) {
    var section = $("architecture-synthesis");
    var panel = ensureSynthesisPanel();
    if (!section || !panel) return;
    var available = !!(state.architecture && remote.canvasId);
    section.hidden = !available;
    if (!available) { resetSynthesis(); return; }
    var key = remote.canvasId + "|" + sourceSha;
    if (key === lastSynthesisSourceSha) return;
    lastSynthesisSourceSha = key;
    panel.reset();
    panel.load().catch(function (error) {
      status("Synthesis unavailable: " + error.message);
    });
  }
  function resetSynthesis() {
    var section = $("architecture-synthesis");
    if (section) section.hidden = true;
    lastSynthesisSourceSha = null;
    if (synthesisPanel) synthesisPanel.reset();
  }
  // Read-only projection of exact pack guidance. Text-only construction keeps
  // the distinction between current selection and historical captured knowledge.
  var genreKnowledgeEpoch = 0;
  function renderGenreKnowledge(projection) {
    genreKnowledgeEpoch += 1;
    var root = $("architecture-genre-content"), message = $("architecture-genre-status");
    root.replaceChildren();
    message.textContent = "No genre packs selected. Develop from Story Vision as usual.";
    if (!projection) return;
    var live = projection.live, applied = projection.applied, pending = projection.pending;
    if (live && live.status === "invalid") message.textContent = "Selection needs attention: " + live.error;
    else if (live) message.textContent = "Current saved selection: " + live.packs.map(function (p) {
      return p.pack_id + "@" + p.version;
    }).join(", ") + ". Advisory lenses; no genre is accepted.";
    else message.textContent = "No current selection. Captured knowledge remains historical.";
    function add(parent, tag, value) {
      var element = document.createElement(tag);
      element.textContent = value;
      parent.appendChild(element);
      return element;
    }
    function group(label, context, sha) {
      if (!context || context.status !== "ready") return;
      var section = document.createElement("section");
      root.appendChild(section);
      add(section, "h3", label);
      if (sha) add(section, "p", "Request: " + sha);
      context.packs.forEach(function (p) {
        var detail = document.createElement("details");
        section.appendChild(detail);
        var knowledge = p.knowledge;
        add(detail, "summary", knowledge.display_name + " · " + p.version);
        add(detail, "p", knowledge.description);
        add(detail, "p", p.source_ref + " · SHA-256 " + p.content_hash);
        var lists = [
          ["Reader promises", knowledge.audience_promises, function (row) { return row.description; }],
          ["Narrative mechanisms", knowledge.narrative_engines, function (row) {
            return row.name + ": " + row.description + " Tension: " + row.core_conflict;
          }],
          ["Scene possibilities", knowledge.scene_functions, function (row) {
            return row.name + ": " + row.description + " " + row.narrative_impact;
          }],
          ["Artistic risks", knowledge.failure_modes, function (row) {
            return row.name + ": " + row.description + " Try: " + row.revision_direction;
          }],
          ["Creative investigations", knowledge.revision_strategies, function (row) {
            return row.name + ": " + row.description;
          }],
        ];
        lists.forEach(function (entry) {
          if (!entry[1] || !entry[1].length) return;
          add(detail, "h4", entry[0]);
          var list = document.createElement("ul");
          detail.appendChild(list);
          entry[1].forEach(function (row) { add(list, "li", entry[2](row)); });
        });
      });
    }
    if (applied) group("Supplied to the applied working Architecture (not canon)", applied.context, applied.request_sha256);
    if (pending) group("Captured by the outstanding request or review", pending.context, pending.request_sha256);
    if (live && live.status === "ready" && !projection.live_matches_applied && !projection.live_matches_pending) {
      group("Selected now · preview, not supplied to the displayed Architecture", live);
    }
  }

  function renderNodeGenreContributions(parent, node, applied, requestSha) {
    if (!node || !(node.genre_contributions || []).length) return;
    var section = document.createElement("details");
    function add(tag, value) {
      var el = document.createElement(tag);
      el.textContent = value;
      section.appendChild(el);
    }
    add("summary", "Genre contributions · agent-proposed / not accepted");
    node.genre_contributions.forEach(function (row) {
      var context = applied && applied.request_sha256 === requestSha && applied.context;
      var pack = context && context.status === "ready" && (context.packs || []).find(function (p) {
        return p.pack_id === row.pack_id;
      });
      var item = pack && (pack.knowledge[row.section] || []).find(function (i) {
        return i.id === row.item_id;
      });
      add("h4", row.role + " · " + (item ? (item.name || item.id) : row.item_id));
      if (item && item.description) add("p", "Source mechanism: " + item.description);
      add("p", "Proposed application: " + row.application);
      add("p", "Artistic tradeoff: " + row.tradeoff);
      add("p", item ? "Captured source: " + pack.pack_id + "@" + pack.version +
        " / " + row.section + "/" + row.item_id + " · SHA-256 " + pack.content_hash :
        "Captured source unavailable for this Architecture; no live substitution.");
    });
    parent.appendChild(section);
  }

  function renderFullGenreContributions(parent, candidate, applied, requestSha) {
    var nodes = (candidate && candidate.nodes || []).filter(function (node) {
      return (node.genre_contributions || []).length;
    });
    if (!nodes.length) return;
    var section = document.createElement("section");
    section.className = "full-cluster";
    var title = document.createElement("h3");
    title.textContent = "Genre-grounded narrative decisions";
    section.appendChild(title);
    nodes.forEach(function (node) {
      var heading = document.createElement("h4");
      heading.textContent = node.title + " · " + node.category;
      section.appendChild(heading);
      renderNodeGenreContributions(section, node, applied, requestSha);
    });
    parent.appendChild(section);
  }

  function renderGenreContributionRevision(parent, before, after, applied, pending, priorSha, nextSha) {
    var old = new Map((before && before.nodes || []).map(function (n) { return [n.id, n]; }));
    var next = new Map((after && after.nodes || []).map(function (n) { return [n.id, n]; }));
    function rows(node) { return node && node.genre_contributions || []; }
    function signature(node, capture, sha) {
      return JSON.stringify(rows(node).map(function (row) {
        var context = capture && capture.request_sha256 === sha && capture.context;
        var pack = context && (context.packs || []).find(function (p) { return p.pack_id === row.pack_id; });
        return [row, pack ? [pack.version, pack.content_hash] : null];
      }));
    }
    new Set(Array.from(old.keys()).concat(Array.from(next.keys()))).forEach(function (id) {
      var previous = old.get(id), proposed = next.get(id);
      if (signature(previous, applied, priorSha) === signature(proposed, pending, nextSha)) return;
      var li = document.createElement("li");
      li.className = "review-change";
      var heading = document.createElement("p");
      heading.textContent = "Proposed genre attribution change · " + (proposed || previous).title;
      li.appendChild(heading);
      [[previous, applied, priorSha, "Before"], [proposed, pending, nextSha, "After (not applied)"]]
        .forEach(function (entry) {
          var label = document.createElement("p");
          label.textContent = entry[3] + (rows(entry[0]).length ? ":" : ": no recorded contributions");
          li.appendChild(label);
          renderNodeGenreContributions(li, entry[0], entry[1], entry[2]);
        });
      parent.appendChild(li);
    });
  }

  function engineCompositionRecords(candidate) {
    if (!candidate) return [];
    var nodes = candidate.nodes || [], rows = [];
    function name(id) {
      var node = nodes.find(function (n) { return n.id === id; });
      return node ? node.title : id;
    }
    nodes.forEach(function (node) {
      var d = node.engine_design;
      if (!d) return;
      rows.push({kind:"node", id:node.id, title:node.title, refs:[node.id],
        source:"nodes/" + node.id + "/engine_design", value:d,
        lines:[["Proposed role",d.role.replace(/_/g," ")],["Artistic purpose",d.purpose],
          ["Activation",d.activation],["State transformation",d.state_change],
          ["Renewal or closure",d.continuation],["Exhaustion or cost",d.exhaustion_or_cost]]});
    });
    (candidate.links || []).forEach(function (link) {
      var c = link.engine_composition;
      if (!c) return;
      rows.push({kind:"link",id:link.id,title:name(link.source) + " → " + name(link.target),
        refs:[link.source,link.target],source:"links/" + link.id + "/engine_composition",value:c,
        lines:[["Proposed composition",c.kind.replace(/_/g," ")],["Mechanism",c.mechanism],
          ["Artistic tradeoff",c.tradeoff]].concat(c.kind === "productive_independence" ?
          [["Standing","Preserves autonomous value; not a causal dependency."]] : [])});
    });
    (candidate.phases || []).forEach(function (phase) {
      var d = phase.development || [];
      if (!d.length) return;
      var refs = Array.from(new Set(d.flatMap(function (row) { return row.engine_ids; })));
      rows.push({kind:"phase",id:phase.id,title:phase.title,refs:refs,
        source:"phases/" + phase.id + "/development",value:d,
        lines:d.flatMap(function (row) {
          return [[row.dimension + " movement",row.movement],["Associated engines",row.engine_ids.map(name).join(" · ")],
            ["Condition or cost",row.condition_or_cost]];
        })});
    });
    return rows;
  }

  function compositionKindLabel(kind) {
    return {node:"Narrative engine",link:"Engine relationship",phase:"Phase development"}[kind] || kind;
  }

  // Read the existing records; absence is not evidence of a missing artistic mechanism.
  function compositionExperienceRows(candidate) {
    var nodes = candidate.nodes || [], byId = new Map(nodes.map(function (node) { return [node.id,node]; }));
    return nodes.filter(function (node) { return node.category === "reader_experience"; }).map(function (node) {
      var connections = (candidate.links || []).flatMap(function (link) {
        var other = link.source === node.id ? byId.get(link.target) :
          link.target === node.id ? byId.get(link.source) : null;
        return other && other.category === "engine" ? [{engine:other,link:link}] : [];
      });
      return {experience:node,connections:connections};
    });
  }

  function compositionInquiryTarget(candidate, row, compare) {
    if (compare) {
      if (row.kind !== "link" || row.refs.length !== 2 || row.refs[0] === row.refs[1]) return null;
      var anchors = row.refs.map(function (id) {
        var node = (candidate.nodes || []).find(function (entry) { return entry.id === id && entry.category === "engine"; });
        return node ? {kind:"node",id:id} : null;
      });
      return anchors.every(Boolean) ? {anchors:anchors,operation:"compare",title:row.title} : null;
    }
    var fields = {node:"engine_design",link:"engine_composition",phase:"development"};
    return fields[row.kind] ? {anchors:[{kind:row.kind,id:row.id,field:fields[row.kind]}],
      operation:"explore",title:row.title} : null;
  }

  function compositionButton(parent, label, action) {
    var button = document.createElement("button");
    button.type = "button"; button.className = "facet-link";
    button.textContent = label; button.addEventListener("click",action);
    parent.appendChild(button);
  }

  function renderCompositionExperiences(section,candidate,sha,navigate,investigate) {
    var rows = compositionExperienceRows(candidate);
    if (!rows.length) return;
    var h = document.createElement("h4");
    h.textContent = "Reader experience and recorded mechanisms"; section.appendChild(h);
    rows.forEach(function (row) {
      var detail = document.createElement("details"); detail.className = "engine-composition-record";
      var label = document.createElement("summary"); label.textContent = row.experience.title;
      detail.appendChild(label);
      var description = document.createElement("p"); description.textContent = row.experience.summary || "";
      detail.appendChild(description);
      if (!row.connections.length) {
        var missing = document.createElement("p");
        missing.textContent = "No directly recorded engine link. Other relationships or mechanisms may still matter.";
        detail.appendChild(missing);
      }
      row.connections.forEach(function (entry) {
        var line = document.createElement("p");
        var outward = entry.link.source === row.experience.id;
        line.textContent = (outward ? "Outgoing to " : "Incoming from ") + entry.engine.title +
          ": " + entry.link.function;
        detail.appendChild(line);
        if (navigate && sha) compositionButton(detail,"Inspect " + entry.engine.title,function () {
          navigate("node",entry.engine.id,sha);
        });
      });
      if (investigate && sha) compositionButton(detail,"Explore this reader experience",function () {
        investigate({anchors:[{kind:"node",id:row.experience.id}],operation:"explore",title:row.experience.title},sha);
      });
      section.appendChild(detail);
    });
  }

  function renderCompositionRecord(parent, row, candidate, sha, navigate, investigate) {
    var detail = document.createElement("details");
    detail.className = "engine-composition-record";
    function add(tag, value) {
      var el = document.createElement(tag);
      el.textContent = value;
      detail.appendChild(el);
    }
    add("summary", row.title + " · " + compositionKindLabel(row.kind));
    add("p", "Recorded working proposal / not accepted");
    row.lines.forEach(function (line) { add("p", line[0] + ": " + line[1]); });
    var source = document.createElement("details");
    source.className = "engine-composition-source";
    var sourceLabel = document.createElement("summary");
    sourceLabel.textContent = "Source record";
    source.appendChild(sourceLabel);
    var sourceText = document.createElement("p");
    sourceText.textContent = row.source + " · Response " + (sha || "unavailable");
    source.appendChild(sourceText);
    detail.appendChild(source);
    if (navigate && sha) {
      var targets = (candidate.nodes || []).filter(function (node) { return row.refs.includes(node.id); });
      function jump(kind, id, title) {
        var button = document.createElement("button");
        button.type = "button"; button.className = "facet-link";
        button.textContent = "Inspect " + title;
        button.addEventListener("click", function () { navigate(kind, id, sha); });
        detail.appendChild(button);
      }
      targets.forEach(function (node) { jump("node", node.id, node.title); });
      if (row.kind === "phase") jump("phase",row.id,row.title);
    }
    if (investigate && sha) {
      var target = compositionInquiryTarget(candidate,row,false);
      if (target) compositionButton(detail,"Explore alternatives",function () { investigate(target,sha); });
      var comparison = compositionInquiryTarget(candidate,row,true);
      if (comparison) compositionButton(detail,"Compare these engines",function () { investigate(comparison,sha); });
    }
    parent.appendChild(detail);
  }

  function renderEngineComposition(parent, candidate, sha, anchor, navigate, investigate) {
    var rows = engineCompositionRecords(candidate);
    if (anchor && anchor.kind === "node") {
      var direct = new Set();
      (candidate.links || []).forEach(function (link) {
        if (link.source === anchor.id) direct.add(link.target);
        if (link.target === anchor.id) direct.add(link.source);
      });
      rows = rows.filter(function (row) {
        return row.refs.includes(anchor.id) || (row.kind === "node" && direct.has(row.id));
      });
    } else if (anchor && anchor.kind === "phase") {
      rows = rows.filter(function (row) { return row.kind === "phase" && row.id === anchor.id; });
    }
    if (!rows.length) return;
    var section = document.createElement("section");
    section.className = "full-cluster";
    var title = document.createElement("h3");
    title.textContent = "Narrative engine composition";
    section.appendChild(title);
    var note = document.createElement("p");
    note.textContent = "Explicit proposed mechanisms and associations, not proven causal effects or reader outcomes.";
    section.appendChild(note);
    if (!anchor) renderCompositionExperiences(section,candidate,sha,navigate,investigate);
    [["node","Engine anatomy"],["link","Engine relationships"],["phase","Development across phases"]].forEach(function (group) {
      var items = rows.filter(function (row) { return row.kind === group[0]; });
      if (!items.length) return;
      var heading = document.createElement("h4");
      heading.textContent = group[1];
      section.appendChild(heading);
      items.forEach(function (row) { renderCompositionRecord(section,row,candidate,sha,navigate,investigate); });
    });
    parent.appendChild(section);
  }

  function renderEngineCompositionRevision(parent, before, after, priorSha, nextSha) {
    function index(candidate) {
      return new Map(engineCompositionRecords(candidate).map(function (row) {
        return [row.kind + ":" + row.id, row];
      }));
    }
    var old = index(before), next = index(after);
    new Set(Array.from(old.keys()).concat(Array.from(next.keys()))).forEach(function (id) {
      var previous = old.get(id), proposed = next.get(id);
      // The endpoints of a composed link are part of its meaning, even if its mechanism text is unchanged.
      var sameValue = JSON.stringify(previous && previous.value) === JSON.stringify(proposed && proposed.value);
      var sameEndpoints = !previous || !proposed || previous.kind !== "link" ||
        JSON.stringify(previous.refs) === JSON.stringify(proposed.refs);
      if (sameValue && sameEndpoints) return;
      var li = document.createElement("li");
      li.className = "review-change";
      var heading = document.createElement("p");
      heading.textContent = "Proposed engine composition change · " + (proposed || previous).title +
        " · " + compositionKindLabel((proposed || previous).kind);
      li.appendChild(heading);
      [[previous,before,priorSha,"Before"],[proposed,after,nextSha,"After (not applied)"]].forEach(function (entry) {
        var label = document.createElement("p");
        label.textContent = entry[3] + (entry[0] ? ":" : ": no recorded composition");
        li.appendChild(label);
        if (entry[0]) renderCompositionRecord(li,entry[0],entry[1],entry[2],null);
      });
      parent.appendChild(li);
    });
  }

  function inspectCompositionRecord(kind,id,sha) {
    if (!sha || sha !== state.architectureRequestSha || !state.architecture) return;
    if (kind === "node" && !candidateNode(id)) return;
    if (kind === "phase" && !(state.architecture.phases || []).some(function (p) { return p.id === id; })) return;
    state.fullArchitectureDisplay = "focus";
    if (kind === "node") visitFacet("overview",null,id);
    else if (kind === "phase") visitFacet("timeline","phase:" + id,null);
  }

  // This only stages a selection in the existing panel. It does not create a request.
  function compositionInvestigator() {
    var canvasId = remote.canvasId;
    return function (target,sha) {
      if (!remote.ready || remote.failed || remote.canvasId !== canvasId ||
          !sha || sha !== state.architectureRequestSha || state.architectureSourceStatus !== "ready") {
        status("This working Architecture source is no longer ready. Refresh it before exploring."); return false;
      }
      if (hasUnsavedChanges() || remote.timer !== null) {
        status("Save the working canvas and refresh the Architecture before exploring."); return false;
      }
      ensureCreativeGraph();
      if (!graphSelectionController || !creativePanel || !window.AuteurStudioGraphActions) {
        status("The existing creative inquiry panel is unavailable."); return false;
      }
      var draft = creativePanel.getAuthorText ? creativePanel.getAuthorText() : "";
      // A draft is an author's direction, not a reusable suggestion for a different source.
      if (draft.trim() && draft !== state.creativeSentText) {
        status("Your unsent creative question was kept. Finish or clear it before opening a new investigation.");
        var existing = $("architecture-creative-graph");
        existing.hidden = false; existing.open = true;
        var oldField = $("architecture-creative-agent-panel").querySelector("textarea");
        if (oldField) { oldField.scrollIntoView({block:"nearest"}); oldField.focus({preventScroll:true}); }
        return false;
      }
      try {
        var available = window.AuteurStudioGraphActions.availableGraphActions(state.architecture,target.anchors);
        if (!available.some(function (action) { return action.operation === target.operation; }))
          throw new Error("Operation is not offered for these records");
        // Drop unrelated origin/evidence before selection callbacks can retain it.
        if (creativePanel.setBookEvidence) creativePanel.setBookEvidence(null);
        if (creativePanel.setDiscoveryOrigin) creativePanel.setDiscoveryOrigin(null);
        target.anchors.forEach(function (anchor,index) {
          graphSelectionController.select(anchor,{append:index > 0});
        });
        creativePanel.setOperation(target.operation);
      } catch (error) {
        graphSelectionController.clear();
        status("This recorded source cannot be investigated: " + error.message); return false;
      }
      if (draft && draft === state.creativeSentText) creativePanel.setAuthorText("");
      state.creativeSentText = null;
      state.atelierSuggestion = null; state.atelierAsk = null;
      var disclosure = $("architecture-creative-graph");
      disclosure.hidden = false; disclosure.open = true;
      var field = $("architecture-creative-agent-panel").querySelector("textarea");
      if (field) { field.scrollIntoView({block:"nearest"}); field.focus({preventScroll:true}); }
      status("Investigate “" + target.title + "”. Write your question and choose Ask coding agent. No request was prepared.");
      return true;
    };
  }

  function refreshGenreKnowledge(savedText) {
    var canvasId = remote.canvasId, epoch = genreKnowledgeEpoch;
    return fetch(architectureUrl()).then(apiJson).then(function (projection) {
      if (remote.canvasId === canvasId && epoch === genreKnowledgeEpoch &&
          (visionItem() ? visionItem().content : "") === savedText) {
        renderGenreKnowledge(projection.genre_pack_guidance || null);
      }
    }).catch(function (error) {
      if (remote.canvasId === canvasId && epoch === genreKnowledgeEpoch) {
        $("architecture-genre-status").textContent = "Genre knowledge unavailable: " + error.message;
      }
    });
  }

  function applyArchitectureProjection(projection, openGraph) {
    renderGenreKnowledge(projection.genre_pack_guidance || null);
    var previousSource = state.architectureRequestSha || state.restoredArchitectureSha;
    state.restoredArchitectureSha = null;
    if (previousSource && previousSource !== projection.candidate_request_sha256) {
      if (state.facetHistory.length || state.facetSelection) {
        status("Previous semantic source changed; navigation history cleared and the overview shown. " +
          "Working story remains unchanged.");
        // Never present a same-key entry of the new source as the explanation the author was reading.
        if (["genres", "tropes", "structure"].includes(state.architectureFacet)) state.architectureFacet = "overview";
      }
      state.facetHistory = []; state.explanationArrival = null; state.explanationInspectRequested = false;
      state.unfoldingInspected = null; state.unfoldingOffset = 0;
      if (state.unfoldingFocus && state.unfoldingFocus.kind === "candidate") state.unfoldingFocus = null;
      state.facetSelection = null;
    }
    state.architecture = projection.candidate;
    state.architectureGenreGuidance = (projection.genre_pack_guidance || {}).applied || null;
    state.architectureSourceStatus = projection.status;
    if (state.selectedPhase && (!state.architecture ||
        !state.architecture.phases.some(function (p) { return p.id === state.selectedPhase; })))
      state.selectedPhase = null;
    state.architectureReview = projection.review || null;
    if (state.architectureCenter && !candidateNode(state.architectureCenter)) state.architectureCenter = null;
    if (state.selectedCandidate && !candidateNode(state.selectedCandidate)) state.selectedCandidate = null;
    if (state.facetSelection && !architectureFacetEntries(state.architectureFacet).some(function (e) {
      return e.key === state.facetSelection;
    })) state.facetSelection = null;
    state.facetHistory = state.facetHistory.filter(function (old) {
      return (!old.nodeId || candidateNode(old.nodeId)) &&
        (!old.key || architectureFacetEntries(old.facet).some(function (e) { return e.key === old.key; }));
    });
    state.architectureRequestSha = projection.candidate_request_sha256;
    // An editor restored before the Architecture arrived re-reads its proposal context against it.
    var writingScene = !$("scene-panel").hidden && selected();
    if (writingScene) renderSceneProposal(writingScene);
    if (ensureRevisionReviewBridge()) revisionReviewBridge.update(projection, remote.canvasId);
    state.candidatePositions = {};
    if (state.architecture) {
      var categories = ["reader_experience", "aesthetic", "genre", "engine", "trope", "structure", "theme", "thread"];
      state.architecture.nodes.slice().sort(function (a, b) {
        return categories.indexOf(a.category) - categories.indexOf(b.category) ||
          a.title.localeCompare(b.title);
      }).forEach(function (node, i, all) {
        var cols = layoutColumns(all.length);
        state.candidatePositions[node.id] = { x: 40 + (i % cols) * 188, y: 40 + Math.floor(i / cols) * 100 };
      });
    }
    var readerRoot = $("architecture-reader");
    syncArchitectureReader();
    if (state.architecture && window.AuteurStudioArchitectureReader) {
      window.AuteurStudioArchitectureReader.render(
        readerRoot, window.AuteurStudioArchitectureReader.project(state.architecture, {
          governingObjective: state.architecture.governing_objective,
          premiseStatus: state.architecture.premise_status,
          authorEmotionGrounding: state.architecture.author_emotion_grounding,
        }));
    }
    var handoffArrived = !!projection.request && $("architecture-handoff").hidden;
    $("architecture-handoff").hidden = !projection.request;
    if (handoffArrived && pageArchitectureRequest) openAtelierDesk("Request for your coding agent", {quiet: true});
    $("architecture-request").value = projection.request ? JSON.stringify(projection.request, null, 2) : "";
    // The owner's own bridge commands, with the message the author gives the coding agent. Studio runs nothing.
    $("architecture-agent-message").value = projection.handoff && projection.handoff.message ? projection.handoff.message : "";
    // A revision asked for from the page's own agent controls opens the desk where the author can read it. Any other
    // revision (a Book's own work, for example) does not take the screen: the atlas's working line says it is ready.
    var reviewArrived = !!state.architectureReview && $("architecture-review").hidden;
    $("architecture-review").hidden = !state.architectureReview;
    if (reviewArrived && pageArchitectureRequest) { pageArchitectureRequest = false; openAtelierDesk("Revision review", {quiet: true}); }
    $("architecture-diff").replaceChildren();
    if (state.architectureReview) {
      var review = state.architectureReview;
      $("architecture-review-summary").textContent = review.candidate.summary;
      var appendReviewLine = function (line, className) {
        var li = document.createElement("li");
        li.textContent = line;
        if (className) li.className = className;
        $("architecture-diff").appendChild(li);
      };
      if (review.requested_change) {
        appendReviewLine("Requested change: " + review.requested_change, "review-requested-change");
      }
      var chosen = review.selected_creative_alternative;
      if (chosen && chosen.from_discovery) {
        appendReviewLine("Developed from a discovered possibility: “" + chosen.from_discovery.title + "”. Discovery proposed it; " +
          "you chose to investigate it and then the alternative above. It is advisory until you apply this revision.", "review-discovery-origin");
      }
      if (chosen && chosen.from_consequence) {
        appendReviewLine("Developed from an alternative that a consequence analysis of this proposal set out: “" + chosen.from_consequence.title +
          "” (" + String(chosen.from_consequence.approach || "alternative").replace(/_/g, " ") + "). The analysis is advisory; you chose to investigate it. " +
          "It is advisory until you apply this revision.", "review-consequence-origin");
      }
      if (chosen && chosen.book_evidence) {
        var be = chosen.book_evidence, bk = be.book || {}, elm = be.element || {};
        var now = be.status_now || be.status_at_revision;
        appendReviewLine("Developed from alternative " + chosen.hypothesis_id + " (“" + chosen.title + "”) of an inquiry asked with Book " +
          bk.book_number + "’s " + (elm.collection || "element").replace(/_/g, " ") + " " + elm.id + ", a working Book proposal, not Architecture fact. " +
          (now === "current" ? "That element is still the Book’s current record." :
            "That element has changed or cannot be read since: its evidence here is historical."), "review-book-evidence");
      }
      if (review.proposed_rationale) {
        appendReviewLine(review.proposed_rationale.status === "provided"
          ? "Revised architecture summary (not causal rationale): " + review.proposed_rationale.text
          : "Revised architecture summary: not provided (none invented).", "review-rationale");
      }
      if (Array.isArray(review.changed_components) && review.changed_components.length) {
        review.changed_components.forEach(function (component) {
          appendReviewLine(component.kind.replace(/_/g, " ") + " - " + component.title +
            ": " + component.before + " -> " + component.after, "review-change");
        });
      } else {
        ["nodes", "links", "phases", "emotion_targets", "complex_emotions",
          "genre_contracts", "genre_interactions"].forEach(function (kind) {
          ["added", "removed", "changed"].forEach(function (verb) {
            var ids = (review.changes[kind] || {})[verb] || [];
            if (!ids.length) return;
            appendReviewLine(kind + " " + verb + ": " + ids.join(", "));
          });
        });
        if (review.changes.summary_changed) {
          appendReviewLine("Governing summary changed");
        }
      }
      renderGenreContributionRevision($("architecture-diff"), state.architecture, review.candidate,
        state.architectureGenreGuidance, (projection.genre_pack_guidance || {}).pending,
        state.architectureRequestSha, review.request_sha256);
      renderEngineCompositionRevision($("architecture-diff"), state.architecture, review.candidate,
        state.architectureRequestSha, review.request_sha256);
      // Open questions: a question-only revision is still a revision, so each change to a question is said here, before
      // Apply, and not only in the comparison that is folded away. Identity is kept across a rewording; a removal is not an answer.
      var questionChanges = review.question_changes;
      if (questionChanges) {
        var questionWords = {
          introduced: "Open question introduced: “", moved: "Open question moved, same wording: “",
          reworded: "Open question reworded, identity kept: “", moved_and_reworded: "Open question moved and reworded, identity kept: “"
        };
        (questionChanges.questions || []).forEach(function (row) {
          if (!questionWords[row.status]) return;
          var line = questionWords[row.status] + row.text + "”";
          if (row.previous_text && row.previous_text !== row.text) line += " (earlier: “" + row.previous_text + "”)";
          appendReviewLine(line, "review-question-change");
        });
        (questionChanges.removed || []).forEach(function (row) {
          appendReviewLine("Open question no longer open: “" + row.previous_text + "”. Removing it is not an answer.", "review-question-change");
        });
      }
      // A revision made from a comparison states what the inquiry concerned and which of those questions it changes.
      var questionScope = review.question_scope;
      var countWords = {1: "one", 2: "two", 3: "three"};
      if (questionScope && (questionScope.considered || []).length > 1) {
        var considered = questionScope.considered;
        var changedIds = questionScope.changed_ids || [];
        var changed = considered.filter(function (item) { return changedIds.indexOf(item.id) !== -1; });
        appendReviewLine("This inquiry concerned " + (countWords[considered.length] || considered.length) + " open questions. " +
          (changed.length
            ? "This revision changes " + (countWords[changed.length] || changed.length) + " of them" +
              (changed.length < considered.length ? "; the others are unchanged." : ".")
            : "This revision changes none of them."), "review-question-scope");
      }
      // A change to a question the inquiry did not concern is named as such, never folded into the scope above.
      if (questionScope && (questionScope.changed_outside_ids || []).length) {
        var outside = questionScope.changed_outside_ids.length;
        appendReviewLine("This revision also changes " + (countWords[outside] || outside) + " open " +
          (outside === 1 ? "question" : "questions") + " the inquiry did not concern. Those changes are listed above.",
          "review-question-scope");
      }
      if (review.preserved) {
        var authorTargets = review.preserved.author_declared_emotion_targets || [];
        if (authorTargets.length) {
          appendReviewLine("Unchanged author-declared emotion fields: " +
            authorTargets.map(function (target) {
              return target.id + " (" + target.emotion + ", " + target.role + ")";
            }).join("; "), "review-preserved");
        }
        var authorChanges = review.preserved.author_declared_emotion_changes || [];
        if (authorChanges.length) {
          appendReviewLine("Author-origin emotion claims to review: " +
            authorChanges.map(function (change) {
              return change.id + " (" + change.status.replace(/_/g, " ") + ")";
            }).join("; "), "review-author-claims");
        }
        var constraints = review.preserved.accepted_constraints || [];
        if (constraints.length) {
          appendReviewLine("Accepted constraints to check (not verified): " + constraints.join("; "),
            "review-preserved");
        }
      }
    }
    $("architecture-status").textContent = projection.status === "review_ready"
      ? "A revised proposal is ready for review. Current working architecture is unchanged."
      : projection.status === "awaiting_host_agent"
      ? "Awaiting the active coding agent. Prior working proposal remains available if present."
      : projection.status === "guidance_changed"
      ? "Narrative design guidance changed; review or regenerate. Your Story Vision is unchanged."
      : projection.status === "stale"
      ? "Working architecture is outdated: " + changedSourcesText(projection.changed_sources) +
        " changed since it was developed. Regenerate or revise before developing concrete story material."
      : projection.status === "ready" && projection.downstream_changed
      ? "Agent proposal ready · working, not accepted story. Your scenes or copied story material changed since " +
        "it was developed; that does not make it outdated. Revise it if your writing changes the story's direction."
      : projection.status === "ready" ? "Agent proposal ready · working, not accepted story."
      : "Describe a vision and ask the coding agent to develop the architecture.";
    updateArchitectureScopes();
    if (openGraph && state.architecture) {
      state.view = "architecture"; $("layer-view").value = state.view;
      state.selectedCandidate = null;
    }
    render(); rememberFocus();
    ensureCreativeGraph();
    if (graphSelectionController) graphSelectionController.onCandidateChange();
    syncConsequence(projection);
    syncSynthesis(projection.candidate_request_sha256);
    if (creativeFeedbackController && projection.status==="review_ready" &&
        projection.review && projection.review.request_sha256!==lastCreativeReviewSha) {
      lastCreativeReviewSha=projection.review.request_sha256;
      creativeFeedbackController.onReviewReady(projection);
    } else if (projection.status!=="review_ready") lastCreativeReviewSha=null;
  }
  function loadArchitecture() {
    var canvasId = remote.canvasId;
    return fetch(architectureUrl()).then(apiJson).then(function (projection) {
      if (remote.canvasId === canvasId) applyArchitectureProjection(projection, false);
    }).catch(function (error) {
      $("architecture-status").textContent = "Architecture unavailable: " + error.message;
    });
  }
  function checkArchitectureResult() {
    var canvasId = remote.canvasId;
    return fetch(architectureUrl()).then(apiJson).then(function (projection) {
      if (remote.canvasId !== canvasId) return;
      var ready = !!projection.candidate;
      applyArchitectureProjection(projection, ready);
      if (ready) fit();
      syncInquiryHistory(true);
      if (atelierController && atelierController.rereadBooks) atelierController.rereadBooks();
    }).catch(function (error) {
      $("architecture-status").textContent = "Architecture unavailable: " + error.message;
    });
  }
  function requestArchitecture(instruction, graphIntent, selectedAlternative) {
    if (!remote.ready || remote.failed) { status("Save the working canvas before requesting architecture."); return; }
    if (!$("scene-panel").hidden) captureScene();
    if (remote.timer !== null) { clearTimeout(remote.timer); remote.timer = null; queueSave(); }
    else if (hasUnsavedChanges()) queueSave();
    $("architecture-status").textContent = "Saving creative intent and preparing exact coding-agent request...";
    return Promise.resolve(remote.queue).then(function () {
      if (remote.failed) throw new Error("The working canvas did not save; no agent request was created.");
      return fetch(architectureUrl() + "/prepare", {
        method: "POST", headers: {"Content-Type": "application/json"},
        body: JSON.stringify(Object.assign({instruction:instruction||""},
          graphIntent ? {graph_intent:graphIntent} : {},
          selectedAlternative ? {selected_alternative:{
            inquiry_request_sha256:selectedAlternative.inquiryRequestSha256,
            hypothesis_id:selectedAlternative.hypothesisId}} : {}))
      }).then(apiJson);
    }).then(function (projection) {
      state.architectureRequestIntent = {key: graphIntent ? anchorsKey(graphIntent.anchors) : null,
        revision: !!(instruction || graphIntent), sha: state.architectureRequestSha};
      applyArchitectureProjection(projection, false);
      $("architecture-handoff").open = true;
      status("Host-agent request prepared. Ask your active coding agent to fulfill it; no provider was called automatically.");
      return true;
    }).catch(function (error) {
      $("architecture-status").textContent = "Cannot request architecture: " + error.message;
      return false;
    });
  }

  function applyReviewedArchitecture() {
    if (!remote.ready || remote.failed || !state.architectureReview) return;
    var canvasId = remote.canvasId, sha = state.architectureReview.request_sha256;
    var fromSha = state.architectureRequestSha, requestedChange = state.architectureReview.requested_change || null;
    if (!$("scene-panel").hidden) captureScene();
    if (remote.timer !== null) { clearTimeout(remote.timer); remote.timer = null; queueSave(); }
    else if (hasUnsavedChanges()) queueSave();
    Promise.resolve(remote.queue).then(function () {
      if (remote.failed) throw new Error("Working canvas has unsaved changes.");
      return fetch("/api/beginner/studio/canvases/" + encodeURIComponent(canvasId) + "/architecture/apply", {
        method:"POST", headers:{"Content-Type":"application/json"},
        body:JSON.stringify({request_sha256:sha})
      }).then(apiJson);
    }).then(function (projection) {
      if (remote.canvasId !== canvasId) return;
      // The Atelier compares the applied revision with the version it replaces (presentation only).
      state.atelierRevisionContext = {fromSha: fromSha, toSha: projection.candidate_request_sha256,
        requestedChange: requestedChange};
      applyArchitectureProjection(projection, true);
      // Back to the atlas the author was reading: the applied revision is marked there, not down here.
      if (atelierController && state.fullArchitectureDisplay === "atelier" && !$("studio-atelier").hidden)
        window.setTimeout(function () { atelierController.returnFocus(); }, 0);
      status("Reviewed revision applied to working architecture only. Accepted story remains unchanged." +
        (atelierController && state.fullArchitectureDisplay === "atelier" ? " The atlas marks what changed." : ""));
    }).catch(function (error) {
      $("architecture-status").textContent = "Working revision not applied: " + error.message;
      atelierDeskNote("Working revision not applied: " + error.message);
    });
  }
  function submitArchitecture() {
    var payload;
    try { payload = JSON.parse($("architecture-response").value); }
    catch (error) { $("architecture-status").textContent = "Response must be valid HostAgentResponse JSON."; atelierDeskNote("Response must be valid HostAgentResponse JSON."); return; }
    fetch(architectureUrl() + "/host-agent-response", {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify(payload)
    }).then(apiJson).then(function (projection) {
      $("architecture-response").value = "";
      $("architecture-handoff").open = false;
      applyArchitectureProjection(projection, true);
      status("Source-bound candidate architecture loaded; no story meaning accepted.");
    }).catch(function (error) {
      $("architecture-status").textContent = "Response rejected: " + error.message;
      atelierDeskNote("Response rejected: " + error.message);
    });
  }
  function chooseCandidate(id) {
    if (!$("scene-panel").hidden) { captureScene(); concealScene(); scheduleSave(); }
    state.selected = null; state.selectedDerived = null; state.selectedCandidate = id;
    state.facetSelection = null;
    state.unfoldingFocus = {kind:"candidate",id:id};
    state.unfoldingInspected = null; state.unfoldingOffset = 0;
    renderFacetList(); renderInspector();
    Array.prototype.forEach.call(document.querySelectorAll(".node"), function (button) {
      button.setAttribute("aria-pressed", String(button.dataset.itemId === id));
    });
    drawEdges(); renderUnfolding(); rememberFocus();
    if (graphSelectionController && state.architecture)
      graphSelectionController.select({kind:"node",id:id});
  }

  function focusRelatedArchitecture() {
    if (!candidateNode(state.selectedCandidate)) return;
    state.architectureCenter = state.selectedCandidate;
    state.architectureFocus = ""; $("architecture-scope").value = "";
    render(); fit(); rememberFocus();
    status("Showing the selected narrative idea and directly related proposals. Use Show whole graph to return.");
  }
  function showWholeArchitecture() {
    state.architectureCenter = null; state.architectureFocus = "";
    $("architecture-scope").value = "";
    render(); fit(); rememberFocus();
  }
  function realizationUrl() {
    return "/api/beginner/studio/canvases/" + encodeURIComponent(remote.canvasId) + "/realization";
  }
  // Names the governing dependency that changed; a legacy request records only "working_story".
  function changedSourcesText(changed) {
    var names = (changed || []).map(function (name) {
      if (name === "story_vision") return "your Story Vision";
      if (name === "accepted_identity") return "your accepted story identity";
      if (name === "working_sources") return "your working ideas that guide it";
      if (name === "architecture") return "the working architecture";
      if (name.indexOf("scene:") === 0) {
        var scene = state.items.find(function (item) { return item.id === name.slice(6); });
        return scene ? "the scene “" + scene.title + "” it was built from" : "a scene it was built from (now deleted)";
      }
      return "your Story Vision or working material";
    });
    return names.length ? names.join(", ") : "your Story Vision or working material";
  }
  function realizationElement(id) {
    return state.realization && state.realization.elements.find(function (element) { return element.id === id; });
  }
  function realizationVisible(element) {
    return state.view === "realization_candidates" && matches({
      title: element.title, content: element.description, group: element.scope
    });
  }
  function applyRealizationProjection(projection, openGraph) {
    state.realization = projection.candidate;
    state.realizationStale = projection.status === "stale";
    state.realizationReview = projection.review || null;
    state.realizationRequestSha = projection.candidate_request_sha256;
    state.realizationArchitectureSha = projection.candidate_architecture_request_sha256 || null;
    state.realizationPositions = {};
    if (state.realization) state.realization.elements.forEach(function (element, i, all) {
      var cols = layoutColumns(all.length);
      state.realizationPositions[element.id] = {x: 40 + i % cols * 188, y: 40 + Math.floor(i / cols) * 100};
    });
    $("realization-handoff").hidden = !projection.request;
    $("realization-request").value = projection.request ? JSON.stringify(projection.request, null, 2) : "";
    // The owner's realization bridge commands, with the message the author gives the coding agent. Studio runs nothing.
    $("realization-agent-message").value = projection.handoff && projection.handoff.message ? projection.handoff.message : "";
    $("realization-review").hidden = !state.realizationReview;
    var currentGoal = projection.candidate_creative_goal;
    $("realization-current-goal").hidden = typeof currentGoal !== "string";
    $("realization-current-goal").textContent = typeof currentGoal === "string"
      ? "Current creative aim: " + currentGoal : "";
    var hasReviewGoal = !!state.realizationReview &&
      Object.prototype.hasOwnProperty.call(state.realizationReview, "creative_goal");
    $("realization-review-goal").hidden = !hasReviewGoal;
    $("realization-review-goal").textContent = hasReviewGoal
      ? state.realizationReview.creative_goal === null
        ? "Proposed creative aim: released."
        : "Proposed creative aim: " + state.realizationReview.creative_goal
      : "";
    $("realization-diff").replaceChildren();
    if (state.realizationReview) {
      ["elements", "links", "architecture_feedback"].forEach(function (kind) {
        ["added", "removed", "changed"].forEach(function (action) {
          var ids = state.realizationReview.changes[kind][action];
          if (!ids.length) return;
          var li = document.createElement("li"); li.textContent = kind + " " + action + ": " + ids.join(", ");
          $("realization-diff").appendChild(li);
        });
      });
    }
    $("realization-status").textContent = projection.status === "review_ready"
      ? "Review the revised working realization before applying."
      : projection.status === "awaiting_host_agent"
      ? "Awaiting the coding agent. No concrete story material has been accepted."
      : projection.status === "stale"
      ? "This concrete proposal is stale: " + changedSourcesText(projection.changed_sources) + " changed since it was developed."
      : projection.status === "ready"
      ? "Working concrete story proposal ready. Not accepted."
      : "Develop concrete characters, locations, plots or events from the architecture.";
    if (openGraph && state.realization) {
      state.workspace = "realization"; state.view = "realization_candidates";
      state.lastRealizationView = "realization_candidates";
      state.selectedRealization = null; $("layer-view").value = state.view;
    }
    render(); rememberFocus();
  }
  function checkRealizationResult() {
    var canvasId = remote.canvasId;
    return fetch(realizationUrl()).then(apiJson).then(function (projection) {
      if (remote.canvasId !== canvasId) return;
      var ready = !!projection.candidate;
      applyRealizationProjection(projection, ready);
      if (ready) fit();
    }).catch(function (error) {
      $("realization-status").textContent = "Cannot load Story Realization: " + error.message;
    });
  }
  function loadRealization() {
    var canvasId = remote.canvasId;
    return fetch(realizationUrl()).then(apiJson).then(function (projection) {
      if (remote.canvasId === canvasId) applyRealizationProjection(projection, false);
    }).catch(function (error) {
      $("realization-status").textContent = "Cannot load Story Realization: " + error.message;
    });
  }
  function realizationPreparePayload(focus, instruction, goal, release) {
    var payload = {focus_ids: focus, instruction: instruction || ""};
    if (instruction && release) {
      if (goal !== "") throw new Error("Choose a new creative aim or release the current aim, not both.");
      payload.creative_goal = "";
    } else if (goal !== "") {
      payload.creative_goal = goal;
    }
    return payload;
  }
  function requestRealization(instruction) {
    if (!remote.ready || remote.failed) { status("Save your working canvas before generating."); return; }
    if (!$("scene-panel").hidden) captureScene();
    if (remote.timer !== null) { clearTimeout(remote.timer); remote.timer = null; queueSave(); }
    else if (hasUnsavedChanges()) queueSave();
    var focus = candidateNode(state.selectedCandidate) ? [state.selectedCandidate] : [];
    var canvasId = remote.canvasId;
    var goal = $("realization-creative-goal").value, release = $("realization-clear-goal").checked;
    var payload;
    try { payload = realizationPreparePayload(focus, instruction, goal, release); }
    catch (error) { $("realization-status").textContent = error.message; return; }
    $("realization-status").textContent = "Preparing exact, source-bound realization request...";
    Promise.resolve(remote.queue).then(function () {
      if (remote.canvasId !== canvasId) throw new Error("The active canvas changed.");
      if (remote.failed) throw new Error("Working changes were not saved.");
      return fetch("/api/beginner/studio/canvases/" + encodeURIComponent(canvasId) + "/realization/prepare", {
        method: "POST", headers: {"Content-Type": "application/json"},
        body: JSON.stringify(payload)
      }).then(apiJson);
    }).then(function (projection) {
      if (remote.canvasId !== canvasId) return;
      if ($("realization-creative-goal").value === goal && $("realization-clear-goal").checked === release) {
        $("realization-creative-goal").value = "";
        $("realization-clear-goal").checked = false;
      }
      applyRealizationProjection(projection, false);
      $("realization-handoff").open = true;
    }).catch(function (error) {
      if (remote.canvasId !== canvasId) return;
      $("realization-status").textContent = "Cannot request concrete story material: " + error.message;
    });
  }
  function submitRealization() {
    var payload;
    try { payload = JSON.parse($("realization-response").value); }
    catch (error) { $("realization-status").textContent = "Paste valid HostAgentResponse JSON."; return; }
    var canvasId = remote.canvasId;
    fetch(realizationUrl() + "/host-agent-response", {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify(payload)
    }).then(apiJson).then(function (projection) {
      if (remote.canvasId !== canvasId) return;
      $("realization-response").value = "";
      $("realization-handoff").open = false;
      applyRealizationProjection(projection, projection.status === "ready");
      status("Concrete story proposal validated. Existing accepted fiction unchanged.");
    }).catch(function (error) {
      $("realization-status").textContent = "Realization response rejected: " + error.message;
    });
  }
  function applyRealizationReview() {
    if (!state.realizationReview || !remote.ready || remote.failed) return;
    var sha = state.realizationReview.request_sha256, canvasId = remote.canvasId;
    if (!$("scene-panel").hidden) captureScene();
    if (remote.timer !== null) { clearTimeout(remote.timer); remote.timer = null; queueSave(); }
    else if (hasUnsavedChanges()) queueSave();
    Promise.resolve(remote.queue).then(function () {
      if (remote.failed || remote.canvasId !== canvasId) throw new Error("Working canvas did not save safely.");
      return fetch("/api/beginner/studio/canvases/" + encodeURIComponent(canvasId) + "/realization/apply", {
        method: "POST", headers: {"Content-Type": "application/json"},
        body: JSON.stringify({request_sha256: sha})
      }).then(apiJson);
    }).then(function (projection) {
      if (remote.canvasId === canvasId) applyRealizationProjection(projection, true);
    }).catch(function (error) {
      $("realization-status").textContent = "Working revision blocked: " + error.message;
    });
  }
  function copyCandidate() {
    var original = candidateNode(state.selectedCandidate);
    if (!original || !remote.ready || remote.failed) return;
    if (state.items.length >= 200) { status("Working canvas item limit reached; use a focused proposal."); return; }
    var copy = { id: id("item"), title: original.title, kind: "note",
      group: "Architecture", content: original.summary + "\n\nOrigin: working agent proposal " +
      (state.architectureRequestSha || "unknown") + " / " + original.id + ". Not accepted." };
    state.items.push(copy); state.positions[copy.id] = availablePosition();
    state.selected = copy.id; state.selectedCandidate = null;
    state.workspace = "realization"; state.lastRealizationView = "create";
    state.view = "create"; $("layer-view").value = "create";
    render(); rememberFocus(); queueSave();
    status("Copied as editable working note. Original agent proposal remains available.");
  }
  function loadRemote(doc) {
    renderGenreKnowledge(null);
    resetConsequence();
    resetSynthesis();
    state.architecture = null; state.architectureReview = null; state.architectureCenter = null;
    state.architectureGenreGuidance = null;
    state.architectureSourceStatus = "not_started";
    state.selectedPhase = null;
    state.candidatePositions = {}; state.selectedCandidate = null;
    state.realization = null; state.realizationReview = null; state.realizationStale = false;
    state.realizationPositions = {}; state.selectedRealization = null; state.writingOrigin = null;
    $("realization-creative-goal").value = "";
    $("realization-clear-goal").checked = false;
    $("realization-current-goal").hidden = true;
    $("realization-current-goal").textContent = "";
    $("realization-review-goal").hidden = true;
    $("realization-review-goal").textContent = "";
    state.pausedSceneMissing = null;
    state.items = doc.items; state.connections = doc.connections; state.positions = doc.positions;
    state.view = "architecture"; state.workspace = "architecture"; state.focusGroup = "";
    state.selected = state.items.length ? state.items[0].id : null;
    state.panX = doc.viewport.pan_x; state.panY = doc.viewport.pan_y; state.zoom = doc.viewport.zoom;
    $("zoom").value = String(Math.round(state.zoom * 100));
    remote.revision = doc.revision; remote.ready = true;
    state.deleted = doc.deleted || {}; showRecoveryAction();
    remote.savedSnapshot = JSON.stringify(snapshot());
    var focus = restoreFocus();
    state.focusRestored = !!focus;
    if (!focus) $("layer-view").value = state.view;
    state.lastWorkingSelection = state.selected;
    if (visionItem() && visionItem().content.trim()) $("vision-disclosure").open = false;
    render();
    if (focus && focus.editorOpen && selected() && selected().kind === "scene") {
      displayScene(focus.caret, focus.expanded);
    }
    loadArchitecture();
    loadRealization();
    var missing = {
      removed: ". The scene you paused was removed; Restore removed idea can bring it back, then reopen it.",
      gone: ". The scene you paused is no longer on this canvas; nothing else was changed."
    }[state.pausedSceneMissing] || "";
    status("Working canvas loaded · saved locally · revision " + remote.revision + missing);
  }
  function hasUnsavedChanges() {
    return remote.ready &&
      (remote.failed || remote.savedSnapshot !== JSON.stringify(snapshot()) ||
       !!(unfoldingController && unfoldingController.hasUnsavedWorkingDrafts()));
  }
  function leaveForLegacy(href) {
    if (!$("scene-panel").hidden) captureScene();
    rememberFocus();
    if (!remote.ready) {
      status("Canvas is not loaded. Cannot safely leave for the previous interface yet.");
      return;
    }
    if (remote.failed) {
      status("Save failed. Export your working canvas before leaving.");
      return;
    }
    if (remote.timer !== null) {
      clearTimeout(remote.timer); remote.timer = null;
      queueSave();
    } else if (hasUnsavedChanges()) {
      queueSave();
    }
    status("Preserving working notes before switching interfaces...");
    Promise.resolve(remote.queue).then(function () {
      if (hasUnsavedChanges()) {
        throw new Error("Some working edits remain unsaved. Export your notes before leaving.");
      }
      window.location.assign(href);
    }).catch(function (error) {
      status("Could not switch interfaces safely: " + error.message);
    });
  }
  function canvasUrl(canvasId) {
    var params = new URLSearchParams(window.location.search);
    params.set("canvas", canvasId);
    return "/studio.html?" + params.toString();
  }
  function listCanvasChoices() {
    return fetch("/api/beginner/studio/canvases").then(apiJson).then(function (body) {
      var canvases = body.canvases || [], picker = $("canvas-picker");
      picker.replaceChildren();
      canvases.forEach(function (entry) {
        var option = document.createElement("option");
        option.value = entry.canvas_id;
        option.textContent = entry.title + (entry.state === "ready" ? " · " + entry.item_count + " items" : " · needs recovery");
        option.disabled = entry.state !== "ready";
        picker.appendChild(option);
      });
      picker.disabled = !canvases.some(function (entry) { return entry.state === "ready"; });
      if (remote.canvasId) picker.value = remote.canvasId;
      return canvases;
    });
  }
  function activateCanvas(canvasId) {
    // An incompletely loaded page (reported by studio.html) must never open, and so never save, a canvas.
    if (window.AuteurStudioIncompleteLoad && window.AuteurStudioIncompleteLoad.length) return Promise.resolve();
    if (revisionReviewBridge) revisionReviewBridge.update(null, null);
    if (graphSelectionController) graphSelectionController.clear();
    if (creativePanel) creativePanel.reset();
    if (creativeAgentBridge) creativeAgentBridge.reset();
    resetConsequence();
    resetSynthesis();
    lastCreativeReviewSha=null;
    state.atelierAsk = null; state.atelierInquiryStatus = null; state.atelierRevisionContext = null;
    state.atelierSentInquiry = null; state.architectureRequestIntent = null; state.creativeSentText = null;
    state.atelierSuggestion = null;
    remote.canvasId = canvasId;
    window.history.replaceState({}, "", canvasUrl(canvasId));
    return fetch("/api/beginner/studio/canvases", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ canvas_id: canvasId })
    }).then(apiJson).then(function (doc) {
      loadRemote(doc);
      return listCanvasChoices();
    }).catch(function (error) {
      remote.failed = true; $("retry-save").hidden = false;
      status("Cannot open working canvas: " + error.message + ". Do not overwrite earlier work.");
    });
  }
  function navigateCanvas(canvasId) {
    if (!/^[a-z0-9][a-z0-9_-]{0,79}$/.test(canvasId)) {
      status("Invalid working canvas identifier."); return;
    }
    if (!remote.ready) { window.location.assign(canvasUrl(canvasId)); return; }
    if (remote.failed) { status("Unsaved changes remain. Export a backup before switching canvases."); return; }
    if (!mentorEditorClean()) {
      $("canvas-picker").value = remote.canvasId;
      status("Save your edited working idea before switching canvases."); return;
    }
    // A pending edit must finish before navigation replaces this document.
    if (remote.timer !== null) {
      clearTimeout(remote.timer); remote.timer = null; queueSave();
    }
    $("canvas-picker").disabled = true;
    Promise.resolve(remote.queue).then(function () {
      if (remote.failed) throw new Error("Working changes were not saved. Export a backup before leaving.");
      if (hasUnsavedChanges())
        throw new Error("Working edits or drafts remain unsaved. Save them before switching canvases.");
      window.location.assign(canvasUrl(canvasId));
    }).catch(function (error) {
      $("canvas-picker").disabled = false;
      $("canvas-picker").value = remote.canvasId;
      status("Cannot switch canvases safely: " + error.message);
    });
  }
  function openRemote() {
    var canvas = new URLSearchParams(window.location.search).get("canvas");
    if (canvas) {
      if (!/^[a-z0-9][a-z0-9_-]{0,79}$/.test(canvas)) {
        remote.failed = true;
        status("Invalid canvas link. Return to Studio Home or use New canvas."); return;
      }
      activateCanvas(canvas).then(function () { restoreBookOrientation(true); }); return;
    }
    // Bare /studio.html reopens recent work instead of silently making a new
    // empty canvas every time the author returns from Home.
    listCanvasChoices().then(function (canvases) {
      var recent = canvases.find(function (entry) { return entry.state === "ready"; });
      if (recent) activateCanvas(recent.canvas_id).then(function () { restoreBookOrientation(true); });
      else if (canvases.length) {
        remote.failed = true;
        status("Saved canvases need recovery. No new canvas was silently created. Choose New canvas to start fresh.");
      } else activateCanvas(id("canvas")).then(function () { restoreBookOrientation(false); });
    }).catch(function (error) {
      remote.failed = true;
      status("Cannot check existing canvases: " + error.message + ". No new canvas was created.");
    });
  }
  function restoreBookOrientation(preserveSavedFocus) {
    fetch("/api/beginner/book/progress").then(apiJson).then(function (book) {
      if (!(book.discovered_chapters || book.accepted_chapters || book.planned_chapters)) return;
      if (preserveSavedFocus && state.focusRestored && state.view !== "book") return;
      loadBook();
    }).catch(function () { /* New or unavailable Book keeps the graph-first canvas. */ });
  }
  function restoreDeleted() {
    if (!remote.ready || remote.failed) return;
    // Flush a pending debounced edit so the recovery snapshot cannot discard it.
    if (remote.timer !== null) {
      clearTimeout(remote.timer); remote.timer = null; queueSave();
    }
    // Wait for all earlier saves before reading the current recovery journal.
    remote.queue.then(function () {
      if (remote.failed) throw new Error("Earlier save failed. Export your notes before attempting recovery.");
      return fetch("/api/beginner/studio/canvases/" + remote.canvasId).then(apiJson);
    }).then(function (doc) {
      if (doc.revision !== remote.revision) {
        remote.failed = true; $("retry-save").hidden = false; showRecoveryAction(); renderWritingReturn();
        throw new Error("Another tab changed this canvas. Export current notes; recovery cannot overwrite the new version.");
      }
      var deletedIds = Object.keys(doc.deleted || {});
      if (!deletedIds.length) { state.deleted = {}; showRecoveryAction(); return; }
      var itemId = deletedIds[deletedIds.length - 1], tombstone = doc.deleted[itemId];
      if (state.items.some(function (item) { return item.id === itemId; })) {
        throw new Error("Working item already exists. No recovery performed.");
      }
      var origin = tombstone.item.proposal_origin;
      var twin = origin && state.items.find(function (item) {
        var o = item.proposal_origin;
        return o && o.request_sha === origin.request_sha && o.source_ref === origin.source_ref &&
          o.focus_id === origin.focus_id;
      });
      if (twin) {
        throw new Error("“" + twin.title + "” is already a working copy of the same proposal. No recovery performed.");
      }
      state.items.push(tombstone.item);
      state.positions[itemId] = tombstone.position;
      (tombstone.connections || []).forEach(function (edge) {
        var sourceExists = state.items.some(function (item) { return item.id === edge.source; });
        var targetExists = state.items.some(function (item) { return item.id === edge.target; });
        if (sourceExists && targetExists && !state.connections.some(function (existing) { return existing.id === edge.id; })) {
          state.connections.push(edge);
        }
      });
      state.selected = itemId; state.selectedDerived = null;
      state.view = "create"; $("layer-view").value = "create";
      render(); queueSave();
      status("Removed working idea restored. Saving recovery locally.");
    }).catch(function (error) { status("Recovery unavailable: " + error.message); });
  }
  function retrySave() {
    if (!remote.ready) { window.location.reload(); return; }
    fetch("/api/beginner/studio/canvases/" + remote.canvasId).then(apiJson).then(function (doc) {
      if (doc.revision !== remote.revision) throw new Error("Another tab changed this canvas. Export your notes; do not overwrite newer content.");
      remote.failed = false; $("retry-save").hidden = true; queueSave();
    }).catch(function (error) { status("Cannot retry safely: " + error.message); });
  }
  var svgNS = "http://www.w3.org/2000/svg";
  function $(id) { return document.getElementById(id); }
  // The status line holds one announcement at a time. Each one is numbered, so a canvas save that completes after a later
  // announcement adds its confirmation to that announcement instead of replacing it (see queueSave).
  var announcement = { text: "", serial: 0 };
  function status(message) { announcement.text = message; announcement.serial += 1; $("status").textContent = message; }
  function id(prefix) { state.serial += 1; return prefix + "-" + Date.now().toString(36) + "-" + state.serial; }
  function selected() { return state.items.find(function (item) { return item.id === state.selected; }); }
  function matches(item) {
    var query = $("find-nodes").value.trim().toLowerCase();
    return !query || ((item.title || "") + " " + (item.content || item.detail || "") + " " + (item.group || "")).toLowerCase().includes(query);
  }
  function visibleWorking(item) {
    var related = state.view === "relationships" && (item.kind === "character" ||
      state.connections.some(function (edge) { return edge.source === item.id || edge.target === item.id; }));
    return (state.view === "create" || state.view === "all" || related) &&
      (!state.focusGroup || item.group === state.focusGroup) && matches(item);
  }
  function renderGroups() {
    var picker = $("group-filter"), groups = Array.from(new Set(state.items.map(function (item) {
      return item.group || "";
    }).filter(Boolean))).sort();
    if (state.focusGroup && !groups.includes(state.focusGroup)) state.focusGroup = "";
    picker.replaceChildren();
    var all = document.createElement("option"); all.value = ""; all.textContent = "All groups"; picker.appendChild(all);
    groups.forEach(function (group) {
      var option = document.createElement("option"); option.value = group; option.textContent = group;
      picker.appendChild(option);
    });
    picker.value = state.focusGroup;
  }
  function renderOutline() {
    var list = $("outline-list"); list.replaceChildren();
    var displayed = state.items.filter(visibleWorking).map(function (item) { return { item: item, derived: false }; });
    if (state.derived) state.derived.nodes.filter(function (item) { return visibleDerived(item) && matches(item); })
      .forEach(function (item) { displayed.push({ item: item, derived: true }); });
    if (state.architecture) state.architecture.nodes.filter(candidateVisible).forEach(function (item) {
      displayed.push({ item: item, candidate: true });
    });
    if (state.realization) state.realization.elements.filter(realizationVisible).forEach(function (item) {
      displayed.push({item: {id:item.id,title:item.title,group:item.scope}, realization:true});
    });
    displayed.sort(function (a, b) {
      return ((a.item.group || "") + a.item.title).localeCompare((b.item.group || "") + b.item.title);
    });
    if (!displayed.length) {
      var empty = document.createElement("li"); empty.textContent = "No visible matches"; list.appendChild(empty); return;
    }
    displayed.forEach(function (row) {
      var li = document.createElement("li"), button = document.createElement("button");
      button.type = "button"; button.textContent = (row.item.group ? row.item.group + " / " : "") + row.item.title;
      button.addEventListener("click", function () {
        if (row.derived) chooseDerived(row.item.id);
        else if (row.candidate) chooseCandidate(row.item.id);
        else if (row.realization) chooseRealization(row.item.id);
        else choose(row.item.id);
        var pos = row.derived ? state.derivedPositions[row.item.id] :
          row.candidate ? state.candidatePositions[row.item.id] :
          row.realization ? state.realizationPositions[row.item.id] : state.positions[row.item.id];
        if (pos) {
          state.panX = Math.max(-1400, Math.min(700, $("viewport").clientWidth / 2 - (pos.x + 80) * state.zoom));
          state.panY = Math.max(-1040, Math.min(700, $("viewport").clientHeight / 2 - (pos.y + 32) * state.zoom));
          transform(); scheduleSave();
        }
      });
      li.appendChild(button); list.appendChild(li);
    });
  }
  function fit() {
    var points = state.items.filter(visibleWorking).map(function (item) { return state.positions[item.id]; });
    if (state.derived) state.derived.nodes.filter(function (item) { return visibleDerived(item) && matches(item); })
      .forEach(function (item) { if (state.derivedPositions[item.id]) points.push(state.derivedPositions[item.id]); });
    if (state.architecture) state.architecture.nodes.filter(candidateVisible).forEach(function (item) {
      if (state.candidatePositions[item.id]) points.push(state.candidatePositions[item.id]);
    });
    if (state.realization) state.realization.elements.filter(realizationVisible).forEach(function (item) {
      if (state.realizationPositions[item.id]) points.push(state.realizationPositions[item.id]);
    });
    if (!points.length) { state.zoom = 1; state.panX = 0; state.panY = 0; }
    else {
      var minX = Math.min.apply(null, points.map(function (p) { return p.x; }));
      var minY = Math.min.apply(null, points.map(function (p) { return p.y; }));
      var maxX = Math.max.apply(null, points.map(function (p) { return p.x + 165; }));
      var maxY = Math.max.apply(null, points.map(function (p) { return p.y + 75; }));
      var viewport = $("viewport");
      state.zoom = Math.max(.5, Math.min(1.5, (viewport.clientWidth - 48) / (maxX - minX),
        (viewport.clientHeight - 48) / (maxY - minY)));
      state.panX = Math.max(-5000, Math.min(5000, Math.round(viewport.clientWidth / 2 - (minX + maxX) / 2 * state.zoom)));
      state.panY = Math.max(-5000, Math.min(5000, Math.round(viewport.clientHeight / 2 - (minY + maxY) / 2 * state.zoom)));
    }
    $("zoom").value = String(Math.round(state.zoom * 100));
    transform(); scheduleSave();
  }
  function gridPosition(index) {
    return { x: 45 + (index % 8) * 175, y: 30 + (Math.floor(index / 8) % 14) * 75 };
  }
  function availablePosition() {
    var occupied = new Set(Object.values(state.positions).map(function (p) { return p.x + ":" + p.y; }));
    for (var n = 0; n < 112; n++) {
      var p = gridPosition(n);
      if (!occupied.has(p.x + ":" + p.y)) return p;
    }
    return gridPosition(state.items.length % 112);
  }
  function arrangeVisible() {
    if (remote.failed || !remote.ready) { status("Cannot arrange while the canvas is unavailable."); return; }
    if (!$("scene-panel").hidden) captureScene();
    var items = state.items.filter(visibleWorking).sort(function (a, b) {
      return ((a.group || "") + "/" + a.title).localeCompare((b.group || "") + "/" + b.title);
    });
    if (!items.length) { status("No working items in this view to arrange."); return; }
    var moving = new Set(items.map(function (item) { return item.id; }));
    var occupied = new Set(Object.keys(state.positions).filter(function (id) { return !moving.has(id); })
      .map(function (id) { var p = state.positions[id]; return p.x + ":" + p.y; }));
    var free = [];
    for (var n = 0; n < 112; n++) {
      var p = gridPosition(n);
      if (!occupied.has(p.x + ":" + p.y)) free.push(p);
    }
    if (items.length > free.length) { status("Not enough free layout cells; focus a smaller group."); return; }
    items.forEach(function (item, i) { state.positions[item.id] = free[i]; });
    render(); fit();
    status("Working items arranged by group. Arrangement changes layout only.");
  }
  function transform() { $("world").style.transform = "translate(" + state.panX + "px," + state.panY + "px) scale(" + state.zoom + ")"; }
  // A stable, author-editable working item; never a fabricated StoryIdentity premise.
  function visionItem() { return state.items.find(function (item) { return item.id === "story-vision"; }); }
  function showVision() {
    var item = visionItem();
    if (document.activeElement !== $("vision-text")) $("vision-text").value = item ? item.content : "";
    $("vision-status").textContent = item ? "Working vision saved with canvas" : "Start with any creative intent. A premise is optional.";
    var preview = item && item.content.trim() ? item.content.trim().replace(/\s+/g, " ") :
      "Optional: emotional promises, genres, tropes or a premise";
    $("vision-preview").textContent = "· " + preview;
    $("vision-preview").title = preview;
  }
  function updateVision() {
    if (!remote.ready || remote.failed) { status("Vision cannot be saved while the canvas is unavailable."); return; }
    var text = $("vision-text").value;
    var item = visionItem();
    if (!item && !text.trim()) return;
    if (!item) {
      if (state.items.length >= 200) { status("This canvas reached its working-item limit."); return; }
      item = { id: "story-vision", kind: "note", title: "Story Vision", group: "Story Vision", content: text };
      state.items.push(item);
      state.positions[item.id] = availablePosition();
      if (!state.selected) state.selected = item.id;
      render();
    } else {
      item.content = text;
      if (state.selected === item.id) $("content").value = text;
    }
    scheduleSave();
    $("vision-status").textContent = "Saving working vision locally...";
  }
  function newItem(kind) {
    if (!remote.ready || remote.failed) { status("Cannot edit while local canvas is unavailable. Export your notes if needed."); return; }
    if (state.items.length >= 200) { status("The working canvas has reached its 200-item safety bound."); return; }
    pauseWriting();
    var pos = availablePosition();
    var item = { id: id("item"), kind: kind, title: kind === "note" ? "New idea" : "New " + kind,
      content: "", group: state.focusGroup };
    state.items.push(item);
    state.positions[item.id] = pos;
    state.selected = item.id; state.selectedDerived = null;
    state.workspace = "realization"; state.lastRealizationView = "create";
    state.view = "create"; $("layer-view").value = "create";
    render();
    $("title").focus();
    rememberFocus();
    queueSave(); status(remote.failed ? "SAVE FAILED: export your working notes." : "Working item created. Saving locally...");
  }
  function changedRelationVisible(edge) {
    var chapter = $("relationship-chapter").value;
    if (!chapter || !edge.id.startsWith("relation:")) return true;
    var ids = state.derived && state.derived.relationship_changes && state.derived.relationship_changes[chapter];
    return Array.isArray(ids) && ids.includes(edge.id.slice("relation:".length));
  }
  function updateRelationChapters(graph) {
    var select = $("relationship-chapter"); select.replaceChildren();
    var all = document.createElement("option"); all.value = ""; all.textContent = "All declared relations"; select.appendChild(all);
    Object.keys(graph.relationship_changes || {}).sort().forEach(function (key) {
      var opt = document.createElement("option"); opt.value = key;
      opt.textContent = "Changed in " + key.replace("_", " "); select.appendChild(opt);
    });
    select.disabled = select.options.length <= 1;
  }
  function visibleDerived(node) {
    return state.view === "all" || (state.view === "relationships" && node.kind === "character") ||
      (state.view === "lenses" && node.kind === "lens") ||
      (state.view === "impact" && node.kind === "artifact") ||
      (state.view === "book" && node.kind === "chapter");
  }
  function loadEvidence() {
    var workspace = $("evidence-workspace").value.trim();
    var params = new URLSearchParams(window.location.search);
    if (workspace) params.set("workspace", workspace);
    else params.delete("workspace");
    window.history.replaceState({}, "", window.location.pathname + "?" + params.toString());
    status("Loading source-bound story evidence...");
    fetch("/api/beginner/studio/graph" + (workspace ? "?workspace=" + encodeURIComponent(workspace) : ""))
      .then(apiJson).then(function (graph) {
        state.derived = graph; state.derivedPositions = {}; state.selectedDerived = null;
        updateRelationChapters(graph);
        graph.nodes.forEach(function (node, i) {
          var baseX = node.kind === "lens" ? 520 : 380;
          var index = graph.nodes.slice(0, i).filter(function (n) { return n.kind === node.kind; }).length;
          state.derivedPositions[node.id] = { x: baseX + (index % 3) * 188, y: 90 + Math.floor(index / 3) * 115 };
        });
        pauseWriting();
        state.selected = null;
        state.view = graph.nodes.some(function (n) { return n.kind === "character"; }) ? "relationships" : "lenses";
        $("layer-view").value = state.view;
        render();
        status(graph.warnings.length ? graph.warnings.join(" ") :
          "Read-only story evidence loaded. Select a node to see meaning and source.");
      }).catch(function (error) {
        status("Story evidence unavailable: " + error.message + ". Working notes are unchanged.");
      });
  }
  function fillBookList(id, notices, emptyText) {
    var host = $(id); host.replaceChildren();
    if (!notices || !notices.length) {
      var empty = document.createElement("li"); empty.textContent = emptyText; host.appendChild(empty); return;
    }
    notices.forEach(function (notice) {
      var line = document.createElement("li");
      line.textContent = (notice.chapter_index ? "Chapter " + notice.chapter_index + " · " : "") + notice.summary;
      host.appendChild(line);
    });
  }
  function loadBook() {
    status("Reading accepted Book orientation...");
    fetch("/api/beginner/book/progress").then(apiJson).then(function (book) {
      if (!state.derived) state.derived = { nodes: [], edges: [], warnings: [] };
      state.derived.nodes = state.derived.nodes.filter(function (node) { return node.kind !== "chapter"; });
      state.derived.edges = state.derived.edges.filter(function (edge) { return !edge.id.startsWith("chapter-order:"); });
      Object.keys(state.derivedPositions).forEach(function (id) { if (id.startsWith("book:chapter:")) delete state.derivedPositions[id]; });
      var total = Math.max(book.current_chapter || 1, book.planned_chapters || 0, book.accepted_chapters || 0);
      var visible = Math.min(total, 24);
      for (var i = 1; i <= visible; i++) {
        var id = "book:chapter:" + i;
        var current = i === book.current_chapter;
        var acceptedRef = (book.accepted_chapter_refs || []).find(function (ref) {
          return new RegExp("^chapters/0*" + i + "/final\\.md$").test(ref);
        });
        var chapterRef = acceptedRef || "chapters/" + String(i).padStart(2, "0") + "/";
        var chapterState = current ? book.current_chapter_state : (acceptedRef ? "Kept" : "Working");
        state.derived.nodes.push({ id: id, kind: "chapter", title: "Chapter " + i,
          detail: current ? book.orientation_reason : "Chapter-order orientation only; inspect accepted history before making changes.",
          authority: "DERIVED / NOT CANON", source_ref: chapterRef,
          status: chapterState + (current ? " · current" : ""),
          impact_role: current ? "source" : "affected" });
        state.derivedPositions[id] = { x: 115 + ((i - 1) % 4) * 195, y: 90 + Math.floor((i - 1) / 4) * 120 };
        if (i > 1) state.derived.edges.push({ id: "chapter-order:" + (i - 1) + ":" + i,
          source: "book:chapter:" + (i - 1), target: id, label: "chapter order",
          authority: "DERIVED / NOT CANON", source_ref: "book progress" });
      }
      $("book-heading").textContent = "Chapter " + book.current_chapter + " · " + book.current_chapter_state;
      $("book-open-chapter").hidden = true;
      $("book-next-action").textContent = "Next: " + (book.next_story_action || "Continue writing");
      fillBookList("book-recent", book.recent_changes, "Nothing established yet.");
      fillBookList("book-pending", book.pending_updates, "No pending updates.");
      fillBookList("book-attention", book.needs_attention, "Nothing needs attention.");
      $("book-orientation").hidden = false;
      pauseWriting();
      state.workspace = "realization";
      state.view = "book"; state.selected = null; state.selectedDerived = null;
      $("layer-view").value = "book";
      render();
      status(total > visible ? "Book view shows the first " + visible + " chapters; later chapters are not displayed yet." :
        "Book orientation loaded from current project state. It is read-only.");
    }).catch(function (error) { status("Book orientation unavailable: " + error.message); });
  }
  function previewImpact() {
    var artifact = $("impact-artifact").value.trim();
    if (!artifact) { status("Choose an existing provenance artifact id."); return; }
    status("Reading registered downstream dependency paths...");
    fetch("/api/beginner/studio/impact?artifact=" + encodeURIComponent(artifact))
      .then(apiJson).then(function (preview) {
        if (!state.derived) state.derived = { nodes: [], edges: [], warnings: [] };
        // An impact preview is a *separate read-only graph view*, not working notes.
        state.derived.nodes = state.derived.nodes.filter(function (n) { return n.kind !== "artifact"; });
        state.derived.edges = state.derived.edges.filter(function (e) { return !e.id.startsWith("impact:"); });
        Object.keys(state.derivedPositions).forEach(function (id) { if (id.startsWith("artifact:")) delete state.derivedPositions[id]; });
        var all = [{ artifact_id: preview.source.artifact_id, artifact_type: preview.source.artifact_type,
          accepted: preview.source.accepted, authority: preview.source.authority,
          source_ref: preview.source.file_path, explanation: preview.warning }].concat(preview.affected);
        all.forEach(function (entry, i) {
          var nodeId = "artifact:" + entry.artifact_id;
          state.derived.nodes.push({
            id: nodeId, kind: "artifact", title: entry.artifact_id,
            detail: entry.explanation || "Registered provenance source; possible downstream dependencies.",
            status: entry.accepted ? "accepted source" : "registered source",
            authority: entry.authority || "PROVENANCE",
            source_ref: entry.source_ref || entry.artifact_id,
            impact_role: i === 0 ? "source" : "affected"
          });
          state.derivedPositions[nodeId] = { x: 260 + (i % 3) * 196, y: 80 + Math.floor(i / 3) * 120 };
        });
        var seen = new Set();
        preview.affected.forEach(function (entry) {
          entry.hops.forEach(function (hop) {
            var edgeId = "impact:" + hop.source + ":" + hop.target;
            if (seen.has(edgeId)) return; seen.add(edgeId);
            state.derived.edges.push({ id: edgeId, source: "artifact:" + hop.source,
              target: "artifact:" + hop.target, label: hop.kind,
              source_ref: "provenance", authority: "HYPOTHETICAL / READ ONLY" });
          });
        });
        pauseWriting();
        state.view = "impact"; $("layer-view").value = "impact"; state.selected = null; state.selectedDerived = null;
        render();
        status("Hypothetical dependency paths only. Nothing has been revised or accepted.");
      }).catch(function (error) { status("Impact preview unavailable: " + error.message); });
  }
  function chooseDerived(nodeId) {
    pauseWriting();
    state.selected = null; state.selectedDerived = nodeId; state.selectedCandidate = null;
    var chapterButton = $("book-open-chapter");
    var selectedNode = state.derived && state.derived.nodes.find(function (node) { return node.id === nodeId; });
    chapterButton.hidden = !(state.view === "book" && selectedNode && selectedNode.kind === "chapter");
    if (!chapterButton.hidden) chapterButton.textContent = "Open " + selectedNode.title + " · " + selectedNode.status.split(" · ")[0];
    Array.prototype.forEach.call(document.querySelectorAll(".node"), function (button) {
      button.setAttribute("aria-pressed", String(button.dataset.itemId === nodeId));
    });
    renderInspector();
    rememberFocus();
  }
  function genreInteractionCurveGeometry(from, to, canonicalFrom, canonicalTo, offset) {
    // Candidate positions are top-left corners; architecture links use +82/+34 centers.
    var sourceCenter = { x: from.x + 82, y: from.y + 34 };
    var targetCenter = { x: to.x + 82, y: to.y + 34 };
    var dx = canonicalTo.x - canonicalFrom.x, dy = canonicalTo.y - canonicalFrom.y;
    var length = Math.sqrt(dx * dx + dy * dy) || 1;
    var control = { x: (sourceCenter.x + targetCenter.x) / 2 - dy / length * offset,
      y: (sourceCenter.y + targetCenter.y) / 2 + dx / length * offset };
    function boundaryPoint(point, other) {
      var vx = other.x - point.x, vy = other.y - point.y;
      var scale = 1 / Math.max(Math.abs(vx) / 82, Math.abs(vy) / 34, 0.0001);
      return { x: point.x + vx * scale, y: point.y + vy * scale };
    }
    return { start: boundaryPoint(sourceCenter, targetCenter),
      control: control, end: boundaryPoint(targetCenter, sourceCenter) };
  }
  function architectureLinkGeometry(from, to, sourceSize, targetSize, offset) {
    var sourceCenter = { x: from.x + sourceSize.width / 2, y: from.y + sourceSize.height / 2 };
    var targetCenter = { x: to.x + targetSize.width / 2, y: to.y + targetSize.height / 2 };
    var dx = targetCenter.x - sourceCenter.x, dy = targetCenter.y - sourceCenter.y;
    var length = Math.sqrt(dx * dx + dy * dy) || 1;
    var control = { x: (sourceCenter.x + targetCenter.x) / 2 - dy / length * offset,
      y: (sourceCenter.y + targetCenter.y) / 2 + dx / length * offset };
    function boundaryPoint(point, toward, size) {
      var vx = toward.x - point.x, vy = toward.y - point.y;
      var scale = 1 / Math.max(Math.abs(vx) / (size.width / 2),
        Math.abs(vy) / (size.height / 2), 0.0001);
      return { x: point.x + vx * scale, y: point.y + vy * scale };
    }
    return { start: boundaryPoint(sourceCenter, control, sourceSize), control: control,
      end: boundaryPoint(targetCenter, control, targetSize) };
  }
  function architectureNodeSize(nodeId) {
    var nodes = document.querySelectorAll("#nodes .node.candidate");
    var node = Array.prototype.find.call(nodes, function (button) {
      return button.dataset.itemId === nodeId;
    });
    if (!node) return null;
    var width = node.offsetWidth, height = node.offsetHeight;
    if (!Number.isFinite(width) || !Number.isFinite(height) || width <= 0 || height <= 0) return null;
    return { width: width, height: height };
  }

  function drawEdges() {
    var svg = $("edges");
    svg.replaceChildren();
    state.connections.forEach(function (edge) {
      if (!["create", "all", "relationships"].includes(state.view)) return;
      var from = state.positions[edge.source], to = state.positions[edge.target];
      if (!from || !to || !visibleWorking(state.items.find(function (i) { return i.id === edge.source; }) || {}) ||
          !visibleWorking(state.items.find(function (i) { return i.id === edge.target; }) || {})) return;
      var line = document.createElementNS(svgNS, "line");
      line.setAttribute("x1", String(from.x + 82)); line.setAttribute("y1", String(from.y + 33));
      line.setAttribute("x2", String(to.x + 82)); line.setAttribute("y2", String(to.y + 33));
      line.setAttribute("stroke", "#879b91"); line.setAttribute("stroke-width", "2");
      if (!edge.label) line.setAttribute("stroke-dasharray", "5 4");
      svg.appendChild(line);
      if (edge.label) {
        var text = document.createElementNS(svgNS, "text");
        text.setAttribute("x", String((from.x + to.x) / 2 + 82));
        text.setAttribute("y", String((from.y + to.y) / 2 + 23));
        text.setAttribute("text-anchor", "middle"); text.setAttribute("fill", "#45594f");
        text.setAttribute("font-size", "12"); text.textContent = edge.label;
        svg.appendChild(text);
      }
    });
    if (state.architecture && state.view === "architecture") {
      if (state.architecture.links.length) {
        var linkDefs = document.createElementNS(svgNS, "defs");
        var linkArrow = document.createElementNS(svgNS, "marker");
        linkArrow.setAttribute("id", "architecture-link-arrow");
        linkArrow.setAttribute("markerWidth", "10"); linkArrow.setAttribute("markerHeight", "10");
        linkArrow.setAttribute("refX", "9"); linkArrow.setAttribute("refY", "5");
        linkArrow.setAttribute("orient", "auto"); linkArrow.setAttribute("markerUnits", "userSpaceOnUse");
        var linkArrowHead = document.createElementNS(svgNS, "path");
        linkArrowHead.setAttribute("d", "M 0 0 L 10 5 L 0 10 z");
        linkArrowHead.setAttribute("fill", "#684b86");
        linkArrow.appendChild(linkArrowHead); linkDefs.appendChild(linkArrow); svg.appendChild(linkDefs);
      }
      state.architecture.links.forEach(function (edge) {
        var fromNode = candidateNode(edge.source), toNode = candidateNode(edge.target);
        if (!fromNode || !toNode || !candidateVisible(fromNode) || !candidateVisible(toNode)) return;
        var from = state.candidatePositions[edge.source], to = state.candidatePositions[edge.target];
        if (!from || !to) return;
        // #edges and #nodes share #world. Layout sizes and candidatePositions are
        // therefore local SVG coordinates; the shared pan/zoom transform applies once.
        var fromSize = architectureNodeSize(edge.source), toSize = architectureNodeSize(edge.target);
        if (!fromSize || !toSize) return;
        var reciprocal = state.architecture.links.some(function (other) {
          return other.source === edge.target && other.target === edge.source;
        });
        var curve = architectureLinkGeometry(from, to, fromSize, toSize, reciprocal ? 14 : 0);
        var path = document.createElementNS(svgNS, "path");
        path.setAttribute("d", "M " + curve.start.x + " " + curve.start.y +
          " Q " + curve.control.x + " " + curve.control.y + " " + curve.end.x + " " + curve.end.y);
        path.setAttribute("fill", "none");
        path.setAttribute("stroke", "#684b86"); path.setAttribute("stroke-width", "2.5");
        path.setAttribute("stroke-dasharray", "6 4");
        path.setAttribute("marker-end", "url(#architecture-link-arrow)");
        path.setAttribute("data-architecture-link-id", edge.id);
        var highlighted = edge.source === state.selectedCandidate || edge.target === state.selectedCandidate;
        path.setAttribute("opacity", state.selectedCandidate && !highlighted ? ".22" : ".9");
        var title = document.createElementNS(svgNS, "title");
        title.textContent = (edge.function || "Related") + ": " + fromNode.title + " → " + toNode.title;
        path.appendChild(title); svg.appendChild(path);
        if (window.AuteurStudioGraphSelection) {
          var linkHit=path.cloneNode(false);
          linkHit.removeAttribute("marker-end");linkHit.setAttribute("stroke","transparent");
          linkHit.setAttribute("stroke-width","22");linkHit.setAttribute("pointer-events","stroke");
          linkHit.setAttribute("aria-hidden","true");svg.appendChild(linkHit);
        }
        if (highlighted && edge.function) {
          var verb = document.createElementNS(svgNS, "text");
          verb.setAttribute("x", String(curve.control.x));
          verb.setAttribute("y", String(curve.control.y - 8));
          verb.setAttribute("text-anchor", "middle"); verb.setAttribute("fill", "#584773");
          verb.setAttribute("font-size", "12"); verb.textContent = edge.function.slice(0, 46);
          svg.appendChild(verb);
        }
      });
    }
    if (state.architecture && state.view === "architecture") {
      var genreInteractions = state.architecture.genre_interactions || [];
      if (genreInteractions.length) {
        var defs = document.createElementNS(svgNS, "defs");
        var arrow = document.createElementNS(svgNS, "marker");
        arrow.setAttribute("id", "architecture-genre-arrow");
        arrow.setAttribute("markerWidth", "8"); arrow.setAttribute("markerHeight", "8");
        arrow.setAttribute("refX", "7"); arrow.setAttribute("refY", "4");
        arrow.setAttribute("orient", "auto"); arrow.setAttribute("markerUnits", "userSpaceOnUse");
        var arrowHead = document.createElementNS(svgNS, "path");
        arrowHead.setAttribute("d", "M 0 0 L 8 4 L 0 8 z"); arrowHead.setAttribute("fill", "#75487b");
        arrow.appendChild(arrowHead); defs.appendChild(arrow); svg.appendChild(defs);
      }
      genreInteractions.forEach(function (edge) {
        var a = candidateNode(edge.source_genre_id), b = candidateNode(edge.target_genre_id);
        if (!a || !b || !candidateVisible(a) || !candidateVisible(b)) return;
        var from = state.candidatePositions[a.id], to = state.candidatePositions[b.id];
        if (!from || !to) return;
        var pair = genreInteractions.filter(function (other) {
          return (other.source_genre_id === edge.source_genre_id && other.target_genre_id === edge.target_genre_id) ||
            (other.source_genre_id === edge.target_genre_id && other.target_genre_id === edge.source_genre_id);
        });
        var pairIndex = pair.findIndex(function (other) { return other.id === edge.id; });
        var canonicalFrom = edge.source_genre_id < edge.target_genre_id ? from : to;
        var canonicalTo = edge.source_genre_id < edge.target_genre_id ? to : from;
        var offset = (pairIndex - (pair.length - 1) / 2) * 20;
        var curve = genreInteractionCurveGeometry(from, to, canonicalFrom, canonicalTo, offset);
        var path = document.createElementNS(svgNS, "path");
        path.setAttribute("d", "M " + curve.start.x + " " + curve.start.y + " Q " + curve.control.x + " " + curve.control.y + " " + curve.end.x + " " + curve.end.y);
        path.setAttribute("fill", "none");
        path.setAttribute("stroke", "#855a8b"); path.setAttribute("stroke-width", "3");
        path.setAttribute("stroke-dasharray", "3 6");
        path.setAttribute("marker-end", "url(#architecture-genre-arrow)");
        path.setAttribute("data-genre-interaction-id", edge.id);
        var highlighted = edge.source_genre_id === state.selectedCandidate ||
          edge.target_genre_id === state.selectedCandidate;
        path.setAttribute("opacity", state.selectedCandidate && !highlighted ? ".2" : ".9");
        var label = document.createElementNS(svgNS, "title");
        label.textContent = edge.kind.replace(/_/g, " ") + ": " + a.title + " → " + b.title + ". " + edge.mechanism;
        path.appendChild(label); svg.appendChild(path);
        if (window.AuteurStudioGraphSelection) {
          var genreHit=path.cloneNode(false);
          genreHit.removeAttribute("marker-end");genreHit.setAttribute("stroke","transparent");
          genreHit.setAttribute("stroke-width","22");genreHit.setAttribute("pointer-events","stroke");
          genreHit.setAttribute("aria-hidden","true");svg.appendChild(genreHit);
        }
        if (highlighted) {
          var text = document.createElementNS(svgNS, "text");
          text.setAttribute("x", String(curve.control.x));
          text.setAttribute("y", String(curve.control.y - 8));
          text.setAttribute("text-anchor", "middle"); text.setAttribute("fill", "#75487b");
          text.setAttribute("font-size", "12"); text.textContent = edge.kind.replace(/_/g, " ");
          svg.appendChild(text);
        }
      });
    }
    if (state.realization && state.view === "realization_candidates") {
      state.realization.links.forEach(function (edge) {
        var a = realizationElement(edge.source), b = realizationElement(edge.target);
        if (!a || !b || !realizationVisible(a) || !realizationVisible(b)) return;
        var from = state.realizationPositions[a.id], to = state.realizationPositions[b.id];
        var line = document.createElementNS(svgNS, "line");
        line.setAttribute("x1", String(from.x+82)); line.setAttribute("y1", String(from.y+34));
        line.setAttribute("x2", String(to.x+82)); line.setAttribute("y2", String(to.y+34));
        line.setAttribute("stroke", "#4f897e"); line.setAttribute("stroke-width", "2");
        svg.appendChild(line);
      });
    }
    if (state.derived) state.derived.edges.forEach(function (edge) {
      var from = state.derivedPositions[edge.source], to = state.derivedPositions[edge.target];
      var fromNode = state.derived.nodes.find(function (n) { return n.id === edge.source; });
      var toNode = state.derived.nodes.find(function (n) { return n.id === edge.target; });
      if (!from || !to || !fromNode || !toNode || !visibleDerived(fromNode) || !visibleDerived(toNode) || !matches(fromNode) || !matches(toNode) || !changedRelationVisible(edge)) return;
      var line = document.createElementNS(svgNS, "line");
      line.setAttribute("x1", String(from.x + 82)); line.setAttribute("y1", String(from.y + 33));
      line.setAttribute("x2", String(to.x + 82)); line.setAttribute("y2", String(to.y + 33));
      line.setAttribute("stroke", "#8d9ab9"); line.setAttribute("stroke-width", "2");
      svg.appendChild(line);
    });
  }
  function renderWorkingContentPreview(item) {
    var scene = item.kind === "scene";
    $("write").hidden = !scene;
    $("scene-preview").hidden = !scene;
    var preview = scene ? String(item.content || "").trim() : "";
    $("scene-preview-text").textContent = preview
      ? (preview.length > 280 ? preview.slice(0, 280).trimEnd() + "…" : preview)
      : "No prose yet. Write this scene to start drafting.";
    $("working-content-label").textContent = scene
      ? "Working scene prose (same text as the writing editor)" : "Working note";
    $("save").textContent = scene ? "Save working prose" : "Save working note";
  }
  function renderInspector() {
    renderWritingReturn();
    var source = state.workspace === "realization" && state.derived &&
      state.derived.nodes.find(function (n) { return n.id === state.selectedDerived; });
    if (source && (!visibleDerived(source) || !matches(source))) source = null;
    var proposal = state.workspace === "architecture" && state.view === "architecture"
      ? candidateNode(state.selectedCandidate) : null;
    if (proposal && !candidateVisible(proposal)) proposal = null;
    var concrete = state.workspace === "realization" && state.view === "realization_candidates"
      ? realizationElement(state.selectedRealization) : null;
    if (concrete && !realizationVisible(concrete)) concrete = null;
    var facetEntry = state.workspace === "architecture" ? currentFacetEntry() : null;
    var phase = state.workspace === "architecture" && state.view === "genre_timeline" && state.architecture
      ? state.architecture.phases.find(function (p) { return p.id === state.selectedPhase; }) : null;
    $("source-detail").hidden = !source && !proposal && !concrete && !facetEntry && !phase;
    $("realization-copy").hidden = !concrete;
    $("realization-inspect").hidden = !concrete;
    $("realization-feedback").hidden = !concrete || state.realizationStale || !(state.realization.architecture_feedback || []).some(function (e) {
      return concrete.architecture_refs.includes(e.architecture_node_id);
    });
    $("candidate-copy").hidden = !proposal;
    $("candidate-focus").hidden = !proposal;
    $("architecture-realization-continuation").hidden = !proposal;
    $("genre-contract-detail").replaceChildren();
    $("genre-contract-detail").hidden = true;
    $("book-orientation").hidden = state.workspace !== "realization" || state.view !== "book";
    if (phase) { renderPhaseInspector(phase); return; }
    if (facetEntry) { renderFacetInspector(facetEntry); return; }
    if (concrete) {
      $("inspector-empty").hidden = true; $("inspector-fields").hidden = true;
      $("genre-contract-detail").hidden = true;
      $("source-title").textContent = concrete.title;
      $("source-state").textContent = concrete.kind + " · STORY REALIZATION PROPOSAL / NOT ACCEPTED";
      $("source-description").textContent = concrete.description;
      $("source-ref").textContent = "Architecture references: " + concrete.architecture_refs.map(function (id) {
        var node = candidateNode(id); return node ? node.title : id;
      }).join(" · ") + " | Response " + (state.realizationRequestSha || "unavailable");
      var links = $("source-links"); links.replaceChildren();
      state.realization.links.filter(function (edge) {
        return edge.source === concrete.id || edge.target === concrete.id;
      }).forEach(function (edge) {
        var other = realizationElement(edge.source === concrete.id ? edge.target : edge.source);
        if (!other) return;
        var p = document.createElement("p"); p.textContent = edge.function + " → " + other.title; links.appendChild(p);
      });
      (state.realization.architecture_feedback || []).filter(function (feedback) {
        return concrete.architecture_refs.includes(feedback.architecture_node_id);
      }).forEach(function (feedback) {
        var p = document.createElement("p");
        p.textContent = "Potential architecture refinement: " + feedback.observation +
          " → " + feedback.proposed_change; links.appendChild(p);
      });
      return;
    }
    if (proposal) {
      $("inspector-empty").hidden = true; $("inspector-fields").hidden = true;
      $("source-title").textContent = proposal.title;
      $("source-state").textContent = proposal.category + " · AGENT CANDIDATE / NOT ACCEPTED";
      $("source-description").textContent = proposal.summary;
      $("source-ref").textContent = "Working scope: " + proposal.scope +
        " · Agent response " + (state.architectureRequestSha || "unavailable");
      var related = $("source-links"); related.replaceChildren();
      renderNodeGenreContributions(related, proposal, state.architectureGenreGuidance, state.architectureRequestSha);
      renderEngineComposition(related,state.architecture,state.architectureRequestSha,
        {kind:"node",id:proposal.id},inspectCompositionRecord,compositionInvestigator());
      state.architecture.links.filter(function (edge) {
        return edge.source === proposal.id || edge.target === proposal.id;
      }).forEach(function (edge) {
        var other = candidateNode(edge.source === proposal.id ? edge.target : edge.source);
        if (!other) return;
        var button = document.createElement("button"); button.type = "button"; button.className = "facet-link";
        button.textContent = edge.source === proposal.id
          ? "Outgoing to " + other.title + ": " + (edge.function || "Related")
          : "Incoming from " + other.title + ": " + (edge.function || "Related");
        button.addEventListener("click", function () { visitFacet("overview", null, other.id); });
        related.appendChild(button);
      });
      var contract = (state.architecture.genre_contracts || []).find(function (genre) {
        return genre.genre_node_id === proposal.id;
      });
      if (contract) {
        var detail = $("genre-contract-detail"); detail.hidden = false;
        function section(title, content) {
          if (!content) return;
          var h = document.createElement("h4"); h.textContent = title; detail.appendChild(h);
          var p = document.createElement("p"); p.textContent = content; detail.appendChild(p);
        }
        function jump(label, facet, key, nodeId) {
          var button = document.createElement("button"); button.type = "button";
          button.className = "facet-link"; button.textContent = label;
          button.addEventListener("click", function () { visitFacet(facet, key, nodeId); });
          detail.appendChild(button);
        }
        section("Role", contract.role);
        contract.emotion_target_ids.forEach(function (id) {
          var target = (state.architecture.emotion_targets || []).find(function (e) { return e.id === id; });
          if (target) {
            section("Basic emotion · " + target.emotion,
              target.intended_effect + " (" + target.role + ", " + target.provenance + "). " +
              "Narrative condition: " + target.eliciting_condition +
              ". Aesthetic strategy: " + target.aesthetic_strategy);
            jump("Explore emotion: " + target.emotion, "emotions", "emotion:" + id, null);
          }
        });
        contract.complex_emotion_ids.forEach(function (id) {
          var emotion = (state.architecture.complex_emotions || []).find(function (e) { return e.id === id; });
          if (emotion) {
            section("Complex emotion · " + emotion.title,
              emotion.basic_emotions.join(" + ") + ": " + emotion.context);
            jump("Explore composition: " + emotion.title, "emotions", "complex:" + id, null);
          }
        });
        section("Trope functions", contract.trope_functions.join(" · "));
        contract.trope_functions.forEach(function (trope, index) {
          jump("Explore trope function: " + trope, "tropes",
            "trope:" + proposal.id + ":" + index, null);
        });
        section("Narrative engine", contract.narrative_engine);
        if (contract.narrative_engine) jump("Explore narrative engine", "structure",
          "structure:" + proposal.id + ":0", null);
        section("Structural pattern", contract.structural_pattern);
        if (contract.structural_pattern) jump("Explore structural pattern", "structure",
          "structure:" + proposal.id + ":1", null);
        section("Aesthetic strategies", contract.aesthetic_strategies.join(" · "));
        section("Payoff expectations", contract.payoff_expectations.join(" · "));
        (state.architecture.genre_interactions || []).filter(function (link) {
          return link.source_genre_id === proposal.id || link.target_genre_id === proposal.id;
        }).forEach(function (link) {
          var other = candidateNode(link.source_genre_id === proposal.id ? link.target_genre_id : link.source_genre_id);
          section("Genre interaction · " + link.kind.replace(/_/g, " "),
            (other ? other.title : "Other genre") + ": " + link.mechanism +
            (link.risk ? " Risk: " + link.risk : ""));
          if (other) {
            var button = document.createElement("button"); button.type = "button";
            button.className = "facet-link"; button.textContent = "Inspect interacting genre: " + other.title;
            button.addEventListener("click", function () { visitFacet("genres", null, other.id); });
            related.appendChild(button);
          }
        });
      }
      return;
    }
    if (source) {
      $("inspector-empty").hidden = true; $("inspector-fields").hidden = true;
      $("source-title").textContent = source.title;
      $("source-state").textContent = source.status + " · " + source.authority;
      $("source-description").textContent = source.detail || "No further detail established";
      $("source-ref").textContent = "Source: " + source.source_ref;
      var links = $("source-links"); links.replaceChildren();
      state.derived.edges.filter(function (e) { return (e.source === source.id || e.target === source.id) && changedRelationVisible(e); }).forEach(function (edge) {
        var otherId = edge.source === source.id ? edge.target : edge.source;
        var other = state.derived.nodes.find(function (n) { return n.id === otherId; });
        if (!other) return;
        var text = document.createElement("p"); text.textContent = (edge.label || "Related") + " → " + other.title;
        links.appendChild(text);
      });
      return;
    }
    var item = state.workspace === "realization" ? selected() : null;
    if (item && !visibleWorking(item)) item = null;
    $("inspector-empty").hidden = !!item || state.view === "book";
    $("inspector-fields").hidden = !item;
    $("inspector-empty").textContent = state.workspace === "architecture"
      ? (state.view === "genre_timeline" ? "Explore a phase in the timeline." :
        "Choose a visible architecture component to inspect its meaning and relationships.")
      : "Choose a visible working or source item to inspect it.";
    if (!item) return;
    $("title").value = item.title; $("group").value = item.group || ""; $("kind").value = item.kind; $("content").value = item.content;
    renderWorkingContentPreview(item);
    var target = $("target"); target.replaceChildren();
    state.items.filter(function (entry) { return entry.id !== item.id; }).forEach(function (entry) {
      var opt = document.createElement("option"); opt.value = entry.id; opt.textContent = entry.title; target.appendChild(opt);
    });
    $("connect").disabled = !target.options.length;
    var list = $("connections"); list.replaceChildren();
    state.connections.filter(function (edge) { return edge.source === item.id || edge.target === item.id; }).forEach(function (edge) {
      var otherId = edge.source === item.id ? edge.target : edge.source;
      var other = state.items.find(function (entry) { return entry.id === otherId; });
      var row = document.createElement("div"); row.className = "connection";
      var summary = document.createElement("span"); summary.textContent = (edge.label || "Associated with") + " · " + (other ? other.title : "Unknown");
      var remove = document.createElement("button"); remove.type = "button"; remove.textContent = "Unlink";
      remove.setAttribute("aria-label", "Remove connection with " + (other ? other.title : "unknown"));
      remove.addEventListener("click", function () { state.connections = state.connections.filter(function (e) { return e.id !== edge.id; }); render(); queueSave(); });
      row.append(summary, remove); list.appendChild(row);
    });
  }
  // Selecting another item while writing is a temporary inspection: it pauses the
  // writing task (offering Return to Writing) and never swaps the editor's scene.
  function choose(itemId) {
    var writing = !$("scene-panel").hidden;
    if (writing && itemId === state.selected) { $("scene-text").focus(); return; }
    if (writing) pauseWriting();
    state.selected = itemId; state.selectedDerived = null; state.selectedCandidate = null;
    Array.prototype.forEach.call(document.querySelectorAll(".node"), function (node) {
      node.setAttribute("aria-pressed", String(node.dataset.itemId === itemId));
    });
    renderInspector();
    rememberFocus();
    if (writing && selected()) announcePause("Inspecting “" + selected().title + "”");
  }

  function copyRealization() {
    var source = realizationElement(state.selectedRealization);
    if (!source || !remote.ready || remote.failed) return;
    var sameOrigin = function (entry) {
      var o = entry.proposal_origin;
      return o && o.source_kind === "realization_element" &&
        o.request_sha === state.realizationRequestSha && o.focus_id === source.id;
    };
    var existing = state.items.find(sameOrigin);
    if (existing) {
      state.view = "create"; state.lastRealizationView = "create"; $("layer-view").value = state.view;
      state.selectedRealization = null; state.selected = existing.id; render(); rememberFocus();
      status("Already copied as “" + existing.title + "”. Showing your working copy; nothing duplicated."); return;
    }
    if (!state.realizationRequestSha || !state.realizationArchitectureSha) {
      status("This proposal's source identity is unavailable. Nothing was copied."); return;
    }
    if (state.items.length >= 200) { status("Working canvas item limit reached."); return; }
    var kind = source.kind === "location" ? "place" :
      ["character", "scene"].includes(source.kind) ? source.kind : "note";
    // Provenance is structured, never written into the author's text. A scene's
    // manuscript starts empty: the proposal stays editable generation intent, and
    // Quick Draft still requires an author-reviewed premise and a separate request.
    var item = {id:id("item"), kind:kind, title:source.title, group:"Story Realization",
      content: kind === "scene" ? "" : source.description,
      proposal_origin: {request_sha: state.realizationRequestSha,
        source_ref: "realization/elements/" + source.id, source_kind: "realization_element",
        focus_id: source.id, architecture_request_sha: state.realizationArchitectureSha,
        architecture_refs: source.architecture_refs.slice(0, 12),
        stale_at_adoption: !!state.realizationStale}};
    if (kind === "scene") item.scene_intent = source.description;
    state.items.push(item); state.positions[item.id] = availablePosition();
    state.selected = item.id; state.selectedRealization = null;
    state.view = "create"; state.lastRealizationView = "create";
    $("layer-view").value = state.view;
    render(); queueSave(); rememberFocus();
    var copyStatus = kind === "scene"
      ? "Copied a proposed scene with editable intent and an empty manuscript. Review its source, choose a premise and explicitly request Quick Draft; nothing accepted."
      : "Copied to editable working ideas without accepting any story facts.";
    if (state.realizationStale) {
      copyStatus += " Source is STALE relative to current creative materials; check it before relying on the copied idea.";
    }
    status(copyStatus);
  }
  function inspectRealizationPurpose() {
    var element = realizationElement(state.selectedRealization);
    if (!element) return;
    var node = element.architecture_refs.map(candidateNode).find(Boolean);
    if (!node) { status("Referenced architecture is unavailable or stale."); return; }
    switchWorkspace("architecture"); state.selectedCandidate = node.id;
    state.architectureCenter = null; state.architectureFocus = "";
    $("architecture-scope").value = ""; render(); rememberFocus();
    status("Inspecting the abstract narrative purpose of this concrete proposal.");
  }
  function proposeArchitectureFromRealization() {
    var element = realizationElement(state.selectedRealization);
    if (!element || !state.realization) return;
    if (state.realizationStale) {
      status("Concrete proposal is stale. Regenerate it against the current architecture first."); return;
    }
    var feedback = (state.realization.architecture_feedback || []).find(function (f) {
      return element.architecture_refs.includes(f.architecture_node_id);
    });
    if (!feedback) { status("No specific architecture refinement proposed for this element."); return; }
    switchWorkspace("architecture"); state.selectedCandidate = feedback.architecture_node_id;
    var instruction = "Review this NONCANONICAL finding from Story Realization as a potential " +
      "abstract architecture change. Do not instantiate story details: " +
      feedback.observation + " | Suggested change: " + feedback.proposed_change;
    $("architecture-instruction").value = instruction.slice(0,4000);
    requestArchitecture($("architecture-instruction").value);
  }
  function chooseRealization(id) {
    pauseWriting();
    state.selectedRealization = id; state.selected = null; state.selectedDerived = null;
    renderInspector(); rememberFocus();
  }
  function switchWorkspace(next) {
    if (next === state.workspace) return;
    var pausing = next === "architecture" && !$("scene-panel").hidden;
    if (next === "architecture") {
      // Investigating Architecture pauses the writing task; Return to Writing resumes it.
      pauseWriting();
      if (state.workspace === "realization") {
        state.lastRealizationView = state.view;
        if (state.selected) state.lastWorkingSelection = state.selected;
      }
      state.view = state.architectureFacet === "timeline" ? "genre_timeline" : "architecture";
    } else {
      state.view = state.lastRealizationView || "create";
      if (!state.selected && state.items.some(function (item) {
        return item.id === state.lastWorkingSelection;
      })) state.selected = state.lastWorkingSelection;
    }
    state.workspace = next;
    $("layer-view").value = state.view;
    render(); rememberFocus();
    if (pausing) announcePause("Exploring Narrative Architecture");
  }

  // Read-only, source-scoped projections. No new trope/structure identity is created.
  function explanationActive() {
    return state.workspace === "architecture" && ["genres", "tropes", "structure"].includes(state.architectureFacet);
  }
  function architectureFacetEntries(facet) {
    var a = state.architecture;
    if (!a) return [];
    var entries = [], contracts = a.genre_contracts || [];
    function genreName(id) {
      var n = candidateNode(id); return n ? n.title : id;
    }
    function add(entry) { entries.push(entry); }
    if (facet === "overview") {
      add({key:"summary", title:"Working architecture", kind:"Overview",
        detail:a.summary || "No overarching summary provided.", origin:"Architecture proposal summary"});
    }
    if (facet === "emotions") {
      (a.emotion_targets || []).forEach(function (t) {
        add({key:"emotion:" + t.id, title:t.emotion, kind:"Basic emotion · " + t.role,
          detail:t.intended_effect + " · Eliciting condition: " + t.eliciting_condition +
            " · Aesthetic strategy: " + t.aesthetic_strategy,
          origin:"emotion_targets/" + t.id + " (" + t.provenance + ")", targetId:t.id});
      });
      (a.complex_emotions || []).forEach(function (e) {
        add({key:"complex:" + e.id, title:e.title, kind:"Complex emotional composition",
          detail:e.basic_emotions.join(" + ") + " · " + e.context +
            " · Narrative approximation, not an emotion equation.",
          origin:"complex_emotions/" + e.id});
      });
      (a.nodes || []).filter(function (n) { return n.category === "reader_experience"; }).forEach(function (n) {
        add({key:"emotion-node:" + n.id, title:n.title, kind:"Reader experience (graph node)",
          detail:n.summary, origin:"nodes/" + n.id, nodeId:n.id});
      });
    }
    if (facet === "genres") {
      contracts.forEach(function (c) {
        add({key:"genre:" + c.genre_node_id, title:genreName(c.genre_node_id),
          kind:"Genre contract · " + c.role,
          detail:"Narrative engine: " + c.narrative_engine + " · Structural pattern: " + c.structural_pattern,
          origin:"genre_contracts/" + c.genre_node_id, nodeId:c.genre_node_id});
      });
      (a.nodes || []).filter(function (n) { return n.category === "genre" &&
        !contracts.some(function (c) { return c.genre_node_id === n.id; }); }).forEach(function (n) {
        add({key:"genre-node:" + n.id, title:n.title, kind:"Proposed genre node",
          detail:n.summary, origin:"nodes/" + n.id, nodeId:n.id});
      });
    }
    if (facet === "tropes") {
      (a.nodes || []).filter(function (n) { return n.category === "trope"; }).forEach(function (n) {
        add({key:"trope-node:" + n.id, title:n.title, kind:"Proposed trope node",
          detail:n.summary, origin:"nodes/" + n.id, nodeId:n.id});
      });
      contracts.forEach(function (c) {
        (c.trope_functions || []).forEach(function (t, i) {
          add({key:"trope:" + c.genre_node_id + ":" + i, title:t,
            kind:"Trope function · " + genreName(c.genre_node_id),
            detail:t, origin:"genre_contracts/" + c.genre_node_id + "/trope_functions/" + i,
            ownerGenreId:c.genre_node_id});
        });
      });
      (a.phases || []).forEach(function (p) {
        (p.genre_activations || []).forEach(function (active) {
          (active.trope_functions || []).forEach(function (t, i) {
            add({key:"phase-trope:" + p.id + ":" + active.genre_node_id + ":" + i,
              title:t, kind:"Phase trope · " + p.title, detail:t,
              origin:"phases/" + p.id + "/genre_activations/" + active.genre_node_id + "/trope_functions/" + i,
              ownerGenreId:active.genre_node_id, phaseId:p.id});
          });
        });
      });
    }
    if (facet === "structure") {
      (a.nodes || []).filter(function (n) { return ["structure", "engine"].includes(n.category); })
        .forEach(function (n) {
          add({key:"structure-node:" + n.id, title:n.title, kind:"Proposed structural node",
            detail:n.summary, origin:"nodes/" + n.id, nodeId:n.id});
        });
      contracts.forEach(function (c) {
        [["Narrative engine", c.narrative_engine], ["Structural pattern", c.structural_pattern]]
          .forEach(function (part, i) {
            if (!part[1]) return;
            add({key:"structure:" + c.genre_node_id + ":" + i,
              title:part[1], kind:part[0] + " · " + genreName(c.genre_node_id),
              detail:part[1], origin:"genre_contracts/" + c.genre_node_id + "/" +
                (i === 0 ? "narrative_engine" : "structural_pattern"), ownerGenreId:c.genre_node_id});
          });
      });
      (a.phases || []).forEach(function (p) {
        (p.genre_activations || []).forEach(function (active) {
          if (!active.structural_function) return;
          add({key:"phase-structure:" + p.id + ":" + active.genre_node_id,
            title:active.structural_function, kind:"Phase structure · " + p.title,
            detail:active.structural_function,
            origin:"phases/" + p.id + "/genre_activations/" + active.genre_node_id + "/structural_function",
            ownerGenreId:active.genre_node_id, phaseId:p.id});
        });
      });
    }
    if (facet === "timeline") {
      (a.phases || []).slice().sort(function (x, y) { return x.order - y.order; })
        .forEach(function (p) {
          add({key:"phase:" + p.id, title:p.title, kind:"Working phase",
            detail:p.narrative_function, origin:"phases/" + p.id, phaseId:p.id});
        });
    }
    return entries;
  }
  function currentFacetEntry() {
    return architectureFacetEntries(state.architectureFacet).find(function (e) {
      return e.key === state.facetSelection;
    }) || null;
  }
  function renderFacetList() {
    var panel = $("architecture-facet-panel");
    panel.hidden = state.workspace !== "architecture";
    Array.prototype.forEach.call(document.querySelectorAll("[data-architecture-facet]"), function (button) {
      button.setAttribute("aria-pressed", String(button.dataset.architectureFacet === state.architectureFacet));
    });
    $("architecture-facet-back").hidden = state.workspace === "architecture" || !state.facetHistory.length;
    var list = $("architecture-facet-list"); list.replaceChildren();
    var entries = architectureFacetEntries(state.architectureFacet);
    $("architecture-facet-hint").textContent = state.architectureFacet === "overview"
      ? "The graph is the primary map. Select nodes for their proposed meaning and links."
      : state.architectureFacet === "timeline" ? "Select an interval for its local role."
      : "Source-scoped entries; selecting a field never accepts story canon.";
    if (!entries.length) {
      var empty = document.createElement("p"); empty.className = "muted";
      empty.textContent = "No " + state.architectureFacet + " proposed yet."; list.appendChild(empty); return;
    }
    entries.forEach(function (entry) {
      var b = document.createElement("button"); b.type = "button"; b.className = "facet-entry";
      b.setAttribute("aria-pressed", String(entry.key === state.facetSelection ||
        (!!entry.nodeId && entry.nodeId === state.selectedCandidate)));
      var name = document.createElement("strong"); name.textContent = entry.title;
      var kind = document.createElement("small"); kind.textContent = entry.kind;
      b.append(name, kind);
      b.addEventListener("click", function () {
        if (explanationActive()) {
          state.facetSelection = entry.key; state.selectedCandidate = null;
          state.explanationArrival = null; state.explanationInspectRequested = false;
          render(); rememberFocus(); return;
        }
        if (state.architectureFacet === "timeline" && entry.phaseId) state.selectedPhase = entry.phaseId;
        if (entry.nodeId) {
          state.facetSelection = null;
          state.architectureCenter = null; state.architectureFocus = ""; $("architecture-scope").value = "";
          chooseCandidate(entry.nodeId); render();
        } else {
          state.facetSelection = entry.key; state.selectedCandidate = null;
          renderFacetList(); renderTimeline(); renderInspector(); rememberFocus();
        }
      });
      list.appendChild(b);
    });
  }
  function visitFacet(facet, key, nodeId, semanticLink) {
    state.facetHistory.push({facet:state.architectureFacet, key:state.facetSelection,
      nodeId:state.selectedCandidate, search:$("find-nodes").value,
      scope:state.architectureFocus, center:state.architectureCenter, phase:state.selectedPhase,
      arrival:state.explanationArrival, inspected:state.explanationInspectRequested,
      returnLinkId:semanticLink ? semanticLink.id : null});
    state.explanationArrival = null; state.explanationInspectRequested = false;
    if (semanticLink) {
      var projector = window.AuteurStudioExplanations;
      var sourceProjection = projector.project(state.architecture,state.architectureRequestSha,null);
      var source = projector.resolve(sourceProjection,semanticLink.fromFacet,semanticLink.fromKey,state.architectureRequestSha);
      var destination = projector.resolve(sourceProjection,semanticLink.targetFacet,semanticLink.targetKey,state.architectureRequestSha);
      if (source && destination) state.explanationArrival = {from:source.title,to:destination.title,
        verb:semanticLink.relationVerb,sourceRef:semanticLink.sourceRef,status:semanticLink.supportStatus};
    }
    if (state.facetHistory.length > 12) state.facetHistory.shift();
    state.architectureFacet = facet; state.facetSelection = key || null;
    if (facet === "timeline" && key && key.startsWith("phase:")) state.selectedPhase = key.slice(6);
    state.selectedCandidate = nodeId || null; state.architectureCenter = null;
    state.architectureFocus = ""; $("architecture-scope").value = "";
    if (nodeId && candidateNode(nodeId) && !matches(candidateNode(nodeId))) $("find-nodes").value = "";
    state.view = facet === "timeline" ? "genre_timeline" : "architecture";
    $("layer-view").value = state.view; render(); rememberFocus();
  }
  function renderFacetInspector(entry) {
    $("source-detail").hidden = false; $("inspector-empty").hidden = true; $("inspector-fields").hidden = true;
    $("source-title").textContent = entry.title;
    $("source-state").textContent = entry.kind + " · SOURCE-LINKED PROPOSAL / NOT ACCEPTED";
    $("source-description").textContent = entry.detail;
    $("source-ref").textContent = entry.origin + " · Response " +
      (state.architectureRequestSha || "unavailable") + " · locally scoped";
    var links = $("source-links"); links.replaceChildren();
    if (entry.nodeId) {
      renderNodeGenreContributions(links, candidateNode(entry.nodeId),
        state.architectureGenreGuidance, state.architectureRequestSha);
      renderEngineComposition(links,state.architecture,state.architectureRequestSha,
        {kind:"node",id:entry.nodeId},inspectCompositionRecord,compositionInvestigator());
    }
    function action(label, onClick) {
      var b = document.createElement("button"); b.type = "button"; b.className = "facet-link";
      b.textContent = label; b.addEventListener("click", onClick); links.appendChild(b);
    }
    if (entry.ownerGenreId) {
      var genre = candidateNode(entry.ownerGenreId);
      action("Inspect owning genre: " + (genre ? genre.title : entry.ownerGenreId), function () {
        visitFacet("genres", null, entry.ownerGenreId);
      });
      var contract = (state.architecture.genre_contracts || []).find(function (c) {
        return c.genre_node_id === entry.ownerGenreId;
      });
      if (contract && contract.emotion_target_ids.length) {
        var note = document.createElement("p");
        note.textContent = "Genre-level emotional targets (not a claim that this individual trope or phrase evokes them):";
        links.appendChild(note);
        contract.emotion_target_ids.forEach(function (id) {
          var emotion = (state.architecture.emotion_targets || []).find(function (t) { return t.id === id; });
          if (emotion) action("Genre target: " + emotion.emotion, function () {
            visitFacet("emotions", "emotion:" + id, null);
          });
        });
      }
    }
    if (entry.targetId) {
      (state.architecture.genre_contracts || []).filter(function (c) {
        return (c.emotion_target_ids || []).includes(entry.targetId);
      }).forEach(function (c) {
        var node = candidateNode(c.genre_node_id);
        action("Targeted by genre: " + (node ? node.title : c.genre_node_id), function () {
          visitFacet("genres", null, c.genre_node_id);
        });
      });
      // Phases name basic emotions, not targets: say exactly that.
      var target = (state.architecture.emotion_targets || []).find(function (t) { return t.id === entry.targetId; });
      var naming = (state.architecture.phases || []).slice().sort(function (x, y) { return x.order - y.order; })
        .filter(function (p) {
          return target && (p.genre_activations || []).some(function (active) {
            return (active.basic_emotions || []).includes(target.emotion);
          });
        });
      if (naming.length) {
        var phaseNote = document.createElement("p");
        phaseNote.textContent = "Phases whose genre activations name the basic emotion " + target.emotion +
          " (not a claim about this target specifically):";
        links.appendChild(phaseNote);
      }
      naming.forEach(function (p) {
          action("Phase naming " + target.emotion + ": " + p.title, function () {
            visitFacet("timeline", "phase:" + p.id, null);
          });
        });
    }
    if (entry.key && entry.key.indexOf("emotion-node:") === 0 && window.AuteurStudioExplanations) {
      var projector = window.AuteurStudioExplanations;
      var packet = projector.project(state.architecture, state.architectureRequestSha, null);
      projector.linksFor(packet, {facet:"emotions", key:entry.key}).forEach(function (l) {
        var other = projector.resolve(packet, l.targetFacet, l.targetKey, state.architectureRequestSha);
        if (other) action(other.title + " · " + l.relationVerb, function () {
          visitFacet(l.targetFacet, l.targetKey, other.nodeId || null, l);
        });
      });
    }
    if (entry.phaseId) {
      action("View temporal context", function () { visitFacet("timeline", "phase:" + entry.phaseId, null); });
    }
  }
  function renderEmotionalOverview() {
    var host = $("emotional-targets"); host.replaceChildren();
    if (!state.architecture) return;
    (state.architecture.emotion_targets || []).forEach(function (target) {
      var p = document.createElement("p");
      p.textContent = target.emotion.toUpperCase() + " (" + target.role + ", " + target.provenance +
        "): " + target.intended_effect + " | Elicited by: " + target.eliciting_condition +
        " | Aesthetic strategy: " + target.aesthetic_strategy;
      host.appendChild(p);
    });
    (state.architecture.complex_emotions || []).forEach(function (emotion) {
      var p = document.createElement("p");
      p.textContent = emotion.title + " (" + emotion.basic_emotions.join(" + ") + "): " +
        emotion.context + " · Narrative approximation, not an emotion equation.";
      host.appendChild(p);
    });
  }
  function renderPhaseInspector(phase) {
    $("source-detail").hidden = false; $("inspector-empty").hidden = true; $("inspector-fields").hidden = true;
    $("source-title").textContent = phase.title;
    $("source-state").textContent = "Temporal function · AGENT PROPOSAL / NOT ACCEPTED";
    $("source-description").textContent = phase.narrative_function || "No local narrative function specified.";
    $("source-ref").textContent = "phases/" + phase.id + " · Response " +
      (state.architectureRequestSha || "unavailable") + " · No fixed chapter length implied";
    var links = $("source-links"); links.replaceChildren();
    renderEngineComposition(links,state.architecture,state.architectureRequestSha,
      {kind:"phase",id:phase.id},inspectCompositionRecord,compositionInvestigator());
    function detail(label, value) {
      if (!value) return;
      var p = document.createElement("p"); p.textContent = label + ": " + value; links.appendChild(p);
    }
    function jump(label, facet, key, id) {
      var b = document.createElement("button"); b.type = "button"; b.className = "facet-link";
      b.textContent = label; b.addEventListener("click", function () { visitFacet(facet, key, id); });
      links.appendChild(b);
    }
    detail("Scope", phase.scope);
    detail("Reader experience", phase.reader_experience);
    detail("Aesthetic strategy", phase.aesthetic);
    detail("Transition", phase.transition);
    detail("Local genre roles", (phase.genres || []).map(function (g) {
      return g.genre + " (" + g.role.replace(/_/g, " ") + ")";
    }).join(" · "));
    var phaseNames = {};
    (state.architecture.phases || []).forEach(function (p) { phaseNames[p.id] = p.title; });
    detail("Parallel with", (phase.parallel_with || []).map(function (id) { return phaseNames[id] || id; }).join(" · "));
    var activeIds = (phase.genre_activations || []).map(function (a) { return a.genre_node_id; });
    (phase.genre_activations || []).forEach(function (a) {
      var node = candidateNode(a.genre_node_id);
      var name = node ? node.title : a.genre_node_id;
      detail("Genre activation · " + name, (a.basic_emotions || []).join(" + ") +
        " · Structural function: " + a.structural_function);
      jump("Inspect genre contract: " + name, "genres", null, a.genre_node_id);
      (a.trope_functions || []).forEach(function (t, i) {
        jump("Inspect phase trope function: " + t, "tropes",
          "phase-trope:" + phase.id + ":" + a.genre_node_id + ":" + i, null);
      });
      if (a.structural_function) jump("Inspect phase structural function", "structure",
        "phase-structure:" + phase.id + ":" + a.genre_node_id, null);
    });
    (state.architecture.genre_interactions || []).filter(function (edge) {
      return activeIds.includes(edge.source_genre_id) && activeIds.includes(edge.target_genre_id);
    }).forEach(function (edge) {
      detail("Genre interaction · " + edge.kind.replace(/_/g, " "), edge.mechanism +
        (edge.risk ? " · Risk: " + edge.risk : ""));
    });
  }
  function renderTimeline() {
    var host = $("timeline-phases"); host.replaceChildren();
    if (!state.architecture || !state.architecture.phases.length) {
      var empty = document.createElement("li"); empty.textContent = "No working narrative phases proposed yet.";
      host.appendChild(empty); return;
    }
    var names = {};
    state.architecture.phases.forEach(function (p) { names[p.id] = p.title; });
    state.architecture.phases.slice().sort(function (a, b) { return a.order - b.order || a.id.localeCompare(b.id); })
      .filter(function (phase) { return !state.architectureFocus || phase.scope === state.architectureFocus ||
        phase.scope === "whole_story"; })
      .forEach(function (phase) {
        var li = document.createElement("li"); li.className = "timeline-phase";
        li.setAttribute("aria-current", phase.id === state.selectedPhase ? "step" : "false");
        var pick = document.createElement("button"); pick.type = "button"; pick.className = "timeline-select";
        pick.textContent = phase.title; pick.setAttribute("aria-pressed", String(phase.id === state.selectedPhase));
        pick.addEventListener("click", function () {
          state.selectedPhase = phase.id; state.facetSelection = "phase:" + phase.id;
          renderTimeline(); renderFacetList(); renderInspector(); rememberFocus();
        });
        li.appendChild(pick);
        var roles = (phase.genres || []).map(function (g) {
          var genreNode = candidateNode(g.genre);
          return (genreNode ? genreNode.title : g.genre) + " · " + g.role.replace(/_/g, " ");
        });
        var activations = phase.genre_activations || [];
        var emotions = [];
        activations.forEach(function (a) {
          (a.basic_emotions || []).forEach(function (e) { if (!emotions.includes(e)) emotions.push(e); });
        });
        var firstTrope = activations.map(function (a) { return (a.trope_functions || [])[0]; }).find(Boolean);
        var firstFunction = activations.map(function (a) { return a.structural_function; }).find(Boolean);
        function line(kind, value) {
          if (!value) return;
          var p = document.createElement("p"); p.className = "timeline-" + kind;
          p.textContent = value; li.appendChild(p);
        }
        line("roles", roles.join(" · "));
        line("emotions", emotions.join(" · "));
        line("purpose", "Purpose: " + (phase.narrative_function || firstFunction || "open"));
        if (firstTrope) line("trope", "Trope: " + firstTrope);
        if (phase.parallel_with && phase.parallel_with.length)
          line("parallel", "Parallel: " + phase.parallel_with.map(function (id) {
            return names[id] || id;
          }).join(" · "));
        host.appendChild(li);
      });
  }
  function restoreFacetHistory(index) {
    var old = state.facetHistory[index]; if (!old) return;
    state.facetHistory = state.facetHistory.slice(0,index);
    state.architectureFacet = old.facet; state.facetSelection = old.key;
    state.selectedCandidate = old.nodeId;
    state.architectureFocus = old.scope || ""; $("architecture-scope").value = state.architectureFocus;
    state.architectureCenter = old.center || null; state.selectedPhase = old.phase || null;
    $("find-nodes").value = old.search || "";
    state.explanationArrival = old.arrival || null;
    state.explanationInspectRequested = !!old.inspected;
    state.view = state.architectureFacet === "timeline" ? "genre_timeline" : "architecture";
    $("layer-view").value = state.view; render(); rememberFocus();
    if (old.returnLinkId) {
      var links = document.querySelectorAll("[data-semantic-link]");
      Array.prototype.forEach.call(links,function(button) {
        if (button.getAttribute("data-semantic-link") === old.returnLinkId) button.focus();
      });
    }
  }
  function renderStudioExplanation() {
    var host = $("studio-explanatory-hero"), trail = $("studio-semantic-trail");
    var arrival = $("studio-semantic-arrival");
    var active = explanationActive();
    host.hidden = !active;
    trail.hidden = state.workspace !== "architecture" || !state.facetHistory.length;
    arrival.hidden = state.workspace !== "architecture" || !state.explanationArrival;
    $("inspector").hidden = active && !state.explanationInspectRequested;
    document.querySelector(".studio").classList.toggle("studio-explanation-full", active && !state.explanationInspectRequested);
    if (state.workspace !== "architecture") return;
    host.replaceChildren(); trail.replaceChildren(); arrival.replaceChildren();
    var projector = window.AuteurStudioExplanations, views = window.AuteurStudioExplanationViews;
    if (!state.architecture || !projector || !views) {
      var noData = document.createElement("p"); noData.className = "muted";
      noData.textContent = "Develop a working architecture proposal to explore its narrative meaning.";
      host.appendChild(noData); return;
    }
    var projection = projector.project(state.architecture,state.architectureRequestSha,null);
    var facet = state.architectureFacet, list = projection[facet] || [];
    var key = state.facetSelection && projector.resolve(projection,facet,state.facetSelection,state.architectureRequestSha)
      ? state.facetSelection : (list.length ? list[0].key : null);
    if (state.facetSelection && state.facetSelection !== key) {
      status("The selected explanation source is unavailable. Showing a valid working proposal.");
      state.facetSelection = null; state.explanationArrival = null;
      state.explanationInspectRequested = false;
    }
    function onNavigate(link) {
      if (link.requestSha !== state.architectureRequestSha ||
          !projector.resolve(projection,link.targetFacet,link.targetKey,state.architectureRequestSha) ||
          !projector.linksFor(projection,{facet:facet,key:key}).some(function(l) { return l.id === link.id; })) {
        status("Semantic source changed or is unavailable. Refresh the working architecture.");
        return;
      }
      visitFacet(link.targetFacet,link.targetKey,null,link);
    }
    function onInspect(entry) {
      if (!entry || !projector.resolve(projection,facet,entry.key,state.architectureRequestSha)) return;
      state.facetSelection = entry.key; state.explanationInspectRequested = true;
      $("inspector").hidden = false;
      document.querySelector(".studio").classList.remove("studio-explanation-full");
      renderInspector(); rememberFocus();
      $("inspector").scrollIntoView({block:"nearest"});
    }
    var presenter = {genres:views.renderGenre,tropes:views.renderTrope,structure:views.renderStructure}[facet];
    if (presenter) presenter(host,projection,key,onNavigate,onInspect);
    var len = state.facetHistory.length, show = state.facetHistory.slice(-3);
    if (len) {
      var back = document.createElement("button"); back.type = "button";
      back.textContent = "← Previous context"; back.addEventListener("click",function(){restoreFacetHistory(state.facetHistory.length-1);});
      trail.appendChild(back);
      if (len > 3) {
        var earlier = document.createElement("details"), summary = document.createElement("summary");
        summary.textContent = "Earlier ("+(len-3)+")"; earlier.appendChild(summary);
        state.facetHistory.slice(0,-3).forEach(function(old,i) {
          var b = document.createElement("button"); b.type = "button";
          b.textContent = old.facet + (old.key ? " · "+old.key : "");
          b.addEventListener("click",function(){restoreFacetHistory(i);});earlier.appendChild(b);
        });trail.appendChild(earlier);
      }
      show.forEach(function(old,i) {
        var b = document.createElement("button"); b.type = "button";
        var oldProjectionEntry = projector.resolve(projection,old.facet,old.key,state.architectureRequestSha);
        b.textContent = oldProjectionEntry ? oldProjectionEntry.title : old.facet;
        b.addEventListener("click",function(){restoreFacetHistory(len-show.length+i);});trail.appendChild(b);
      });
    }
    if (state.explanationArrival) {
      var context = document.createElement("p");
      context.textContent = "From “"+state.explanationArrival.from+"” → "+state.explanationArrival.verb+
        " → “"+state.explanationArrival.to+"” · Source-backed proposal, not accepted story.";
      var source = document.createElement("small"); source.className = "muted";
      source.textContent = "Source: "+state.explanationArrival.sourceRef;
      arrival.append(context,source);
    }
  }
  function renderUnfolding() {
    if (unfoldingController) unfoldingController.render();
    if (mentorDialogueController) mentorDialogueController.render();
  }
  function renderFullArchitectureStudio() {
    if (!fullArchitectureController) return;
    var full = fullArchitectureController.render();
    if (!full) return;
    if (state.fullArchitectureDisplay === "full") {
      renderFullGenreContributions($("studio-full-architecture"), state.architecture,
        state.architectureGenreGuidance, state.architectureRequestSha);
      renderEngineComposition($("studio-full-architecture"),state.architecture,state.architectureRequestSha,
        null,inspectCompositionRecord,compositionInvestigator());
    }
    ["viewport","studio-explanatory-hero","studio-semantic-trail","studio-semantic-arrival",
     "unfolding-start","unfolding-local","inspector","genre-timeline"].forEach(function(id){
       $(id).hidden = true;
    });
  }
  function createUnfoldingAnchor() {
    return unfoldingController && unfoldingController.create();
  }
  function adoptUnfolding(ghost) {
    return unfoldingController && unfoldingController.adopt(ghost);
  }
  // The readable overview belongs to the Architecture Overview only: other perspectives
  // and Story Realization start their own surface at the top of the work area.
  function syncArchitectureReader() {
    $("architecture-reader").hidden = !state.architecture || state.workspace !== "architecture" ||
      state.architectureFacet !== "overview" || state.view === "book";
  }
  function render() {
    var designing = state.workspace === "architecture";
    syncArchitectureReader();
    $("architecture-context").hidden = !designing;
    $("architecture-work-area").classList.toggle("is-architecture", designing);
    $("architecture-legend").hidden = !designing || state.view !== "architecture";
    var context = state.architecture && state.architecture.summary ? state.architecture.summary :
      "Explore the provisional architecture; select a node to inspect its connections.";
    $("architecture-context-summary").textContent = context;
    $("architecture-context-summary").title = context;
    $("working-group-control").hidden = designing;
    $("inspector").setAttribute("aria-label", designing ? "Architecture component inspector" : "Story item inspector");
    $("viewport").setAttribute("aria-label", designing ? "Interactive proposed narrative architecture graph" :
      "Story canvas. Use Add controls to create notes; arrow keys move focused nodes.");
    ["add-note", "add-character", "add-scene", "connect-shortcut", "write-shortcut"].forEach(function (id) {
      $(id).hidden = designing;
    });
    $("architecture-tools").hidden = !designing;
    $("realization-tools").hidden = designing;
    $("realization-focus-label").textContent = candidateNode(state.selectedCandidate)
      ? "Architecture focus: " + candidateNode(state.selectedCandidate).title
      : "Architecture focus: whole story";
    $("emotional-design").hidden = !designing || !state.architecture ||
      !(state.architecture.emotion_targets || []).length;
    ["workspace-architecture", "workspace-realization"].forEach(function (id) {
      $(id).setAttribute("aria-pressed", String(id === "workspace-" + state.workspace));
    });
    Array.prototype.forEach.call($("layer-view").options, function (opt) {
      opt.hidden = designing ? !["architecture", "genre_timeline"].includes(opt.value)
        : ["architecture", "genre_timeline"].includes(opt.value);
    });
    renderEmotionalOverview();
    renderFacetList();
    $("architecture-clear-focus").hidden = state.view !== "architecture" || !state.architectureCenter;
    $("viewport").hidden = state.view === "genre_timeline" || explanationActive();
    $("genre-timeline").hidden = state.view !== "genre_timeline";
    renderTimeline();
    renderGroups();
    $("canvas-legend").textContent = state.view === "realization_candidates"
      ? "Working concrete story proposals link back to Narrative Architecture; none is accepted fiction."
      : state.view === "relationships"
      ? "Working associations are distinct from accepted, read-only relationship evidence."
      : state.view === "architecture" ? "Agent-generated structure is a proposal, not accepted story meaning. Copy an element to edit working notes."
      : state.view === "genre_timeline" ? "Genre prominence and emotional phases are provisional; no chapter lengths or accepted contracts are implied."
      : state.view === "create" ? "Working ideas and connections are not accepted story facts."
      : "Source-backed elements are read-only; canvas layout never changes story authority.";
    var host = $("nodes"); host.replaceChildren();
    var awaitingArchitecture = state.view === "architecture" &&
      (!state.architecture || !state.architecture.nodes.length);
    $("empty-state").hidden = state.view === "book" || (state.view === "architecture" ?
      (state.architectureFacet === "overview" || !awaitingArchitecture) :
      state.items.length > 0 || (state.view === "realization_candidates" && !!state.realization));
    $("empty-state").querySelector("h1").textContent = designing
      ? "Explore your narrative architecture" : "What story do you want to tell?";
    $("empty-state").querySelector("p").textContent = designing
      ? "Describe an optional Story Vision above, then ask the coding agent to develop a provisional architecture graph."
      : "Start anywhere. Create an idea, character or scene. Nothing becomes accepted story material here.";
    $("start").textContent = designing ? "Develop architecture" : "Add your first idea";
    state.items.forEach(function (item) {
      if (!visibleWorking(item)) return;
      var pos = state.positions[item.id];
      var node = document.createElement("button"); node.type = "button"; node.className = "node";
      node.dataset.itemId = item.id; node.dataset.kind = item.kind;
      node.style.left = pos.x + "px"; node.style.top = pos.y + "px";
      node.setAttribute("aria-pressed", String(item.id === state.selected));
      node.setAttribute("aria-label", item.kind + ": " + item.title + ". Arrow keys move this item.");
      var title = document.createElement("span"); title.className = "label"; title.textContent = item.title;
      var type = document.createElement("span"); type.className = "type"; type.textContent = item.kind + " · Working";
      node.append(title, type);
      node.addEventListener("click", function () { choose(item.id); });
      node.addEventListener("keydown", function (event) {
        var arrows = { ArrowLeft: [-12, 0], ArrowRight: [12, 0], ArrowUp: [0, -12], ArrowDown: [0, 12] };
        if (!arrows[event.key]) return;
        event.preventDefault(); var delta = arrows[event.key];
        pos.x = Math.max(0, Math.min(1400, pos.x + delta[0]));
        pos.y = Math.max(0, Math.min(1040, pos.y + delta[1]));
        node.style.left = pos.x + "px"; node.style.top = pos.y + "px"; drawEdges(); scheduleSave();
      });
      node.addEventListener("pointerdown", function (event) {
        if (event.button !== 0) return;
        var originX = event.clientX, originY = event.clientY, startX = pos.x, startY = pos.y;
        node.setPointerCapture(event.pointerId);
        function move(e) {
          pos.x = Math.max(0, Math.min(1400, startX + (e.clientX - originX) / state.zoom));
          pos.y = Math.max(0, Math.min(1040, startY + (e.clientY - originY) / state.zoom));
          node.style.left = pos.x + "px"; node.style.top = pos.y + "px"; drawEdges();
        }
        function finish() { node.removeEventListener("pointermove", move); node.removeEventListener("pointerup", finish); node.removeEventListener("pointercancel", finish); scheduleSave(); }
        node.addEventListener("pointermove", move); node.addEventListener("pointerup", finish); node.addEventListener("pointercancel", finish);
      });
      host.appendChild(node);
    });
        if (state.derived) state.derived.nodes.filter(function (n) { return visibleDerived(n) && matches(n); }).forEach(function (item) {
      var pos = state.derivedPositions[item.id]; if (!pos) return;
      var node = document.createElement("button"); node.type = "button";
      node.className = "node derived"; node.dataset.itemId = item.id; node.dataset.kind = item.kind;
      if (item.impact_role) node.dataset.impact = item.impact_role;
      node.style.left = pos.x + "px"; node.style.top = pos.y + "px";
      node.setAttribute("aria-pressed", String(item.id === state.selectedDerived));
      node.setAttribute("aria-label", "Read only " + item.kind + ": " + item.title + ". " + item.status);
      var title = document.createElement("span"); title.className = "label"; title.textContent = item.title;
      var type = document.createElement("span"); type.className = "type"; type.textContent = item.status + " · Read-only";
      node.append(title, type); node.addEventListener("click", function () { chooseDerived(item.id); });
      host.appendChild(node);
    });
    if (state.realization && state.view === "realization_candidates") {
      state.realization.elements.filter(realizationVisible).forEach(function (item) {
        var pos = state.realizationPositions[item.id];
        var button = document.createElement("button"); button.type = "button";
        button.className = "node realization"; button.dataset.itemId = item.id;
        button.style.left = pos.x + "px"; button.style.top = pos.y + "px";
        button.setAttribute("aria-pressed", String(item.id === state.selectedRealization));
        button.setAttribute("aria-label", "Working story realization: " + item.kind + " " + item.title);
        var label = document.createElement("span"); label.className = "label"; label.textContent = item.title;
        var type = document.createElement("span"); type.className = "type";
        type.textContent = item.kind + " · Proposed";
        button.append(label, type);
        button.addEventListener("click", function () { chooseRealization(item.id); });
        host.appendChild(button);
      });
    }
    if (state.architecture && state.view === "architecture") {
      state.architecture.nodes.filter(candidateVisible).forEach(function (item) {
        var pos = state.candidatePositions[item.id]; if (!pos) return;
        var button = document.createElement("button"); button.type = "button";
        button.className = "node candidate"; button.dataset.itemId = item.id;
        button.dataset.kind = item.category;
        var focusKinds = {emotions:["reader_experience"], genres:["genre"], tropes:["trope"],
          structure:["engine", "structure"]}[state.architectureFacet];
        if (focusKinds && state.architecture.nodes.some(function (n) { return focusKinds.includes(n.category); }) &&
            !focusKinds.includes(item.category) && item.id !== state.selectedCandidate)
          button.classList.add("facet-context");
        button.style.left = pos.x + "px"; button.style.top = pos.y + "px";
        button.setAttribute("aria-pressed", String(item.id === state.selectedCandidate));
        button.setAttribute("aria-label", "Working architecture proposal: " + item.category + ", " + item.title);
        var label = document.createElement("span"); label.className = "label"; label.textContent = item.title;
        var type = document.createElement("span"); type.className = "type"; type.textContent = item.category + " · Proposed";
        button.append(label, type); button.addEventListener("click", function () { chooseCandidate(item.id); });
        host.appendChild(button);
      });
    }
    if (state.workspace === "architecture" && state.view === "architecture" &&
        state.architectureFacet === "overview") {
      state.items.filter(function(item){return !!item.architecture_role;}).forEach(function(item){
        var pos = state.positions[item.id]; if (!pos) return;
        var button = document.createElement("button"); button.type = "button";
        button.className = "node unfolding-working"; button.dataset.itemId = item.id;
        button.style.left = pos.x + "px"; button.style.top = pos.y + "px";
        button.setAttribute("aria-pressed", String(state.unfoldingFocus &&
          state.unfoldingFocus.kind === "working" && state.unfoldingFocus.id === item.id));
        button.setAttribute("aria-label", "Working architecture idea: " + item.title);
        var label = document.createElement("span"); label.className = "label"; label.textContent = item.title;
        var kind = document.createElement("span"); kind.className = "type";
        kind.textContent = item.architecture_role + " · Working, not canon";
        button.append(label,kind);
        button.addEventListener("click", function(){
          state.unfoldingFocus = {kind:"working",id:item.id};
          state.unfoldingInspected = null; state.unfoldingOffset = 0;
          renderUnfolding(); rememberFocus();
        });
        host.appendChild(button);
      });
    }
    drawEdges(); renderStudioExplanation(); renderUnfolding();
    renderInspector(); renderOutline(); showVision(); transform();
    renderFullArchitectureStudio();
    renderAtelierStudy();
  }
  // The Atelier study replaces only the graph surface of the Architecture Overview, and only when opted in.
  function renderAtelierStudy() {
    if (!atelierController) return;
    try { renderAtelierStudyNow(); } finally { syncAtelierReturn(); }
  }
  function renderAtelierStudyNow() {
    var chosen = state.fullArchitectureDisplay === "atelier";
    $("studio-mode-atelier").setAttribute("aria-pressed", String(chosen));
    var eligible = chosen && state.workspace === "architecture" && state.view === "architecture" &&
      state.architectureFacet === "overview";
    placeAtelierFirst(eligible);
    if (!eligible && atelierController && atelierController.deskOpen()) atelierController.setDesk(false);
    placeAtelierDesk(eligible);
    // The Studio's agent panel and review read as the Atelier's desk while the Atelier is the chosen view.
    document.querySelector(".studio").classList.toggle("studio-atelier-desk", eligible);
    if (!eligible) { atelierController.hide(); return; }
    $("viewport").hidden = true;
    $("inspector").hidden = !state.atelierInspector;
    document.querySelector(".studio").classList.toggle("studio-explanation-full", !state.atelierInspector);
    atelierController.show();
  }
  // While the Atelier is the chosen view, the atlas is the Architecture's first surface: the depth
  // switcher and the study open directly beneath the workflow switch, and the Architecture summary,
  // Story Vision, agent tools and written overview follow below it. Every other view keeps the
  // ordinary layout.
  // The hand-off, the coding-agent panel and the revision review are the Atelier's desk: they move into it while the
  // Atelier is the chosen view, and back to their Studio places otherwise. Moving keeps their state and listeners.
  // Set by the page's own agent controls: their results open the Atelier's desk quietly when they arrive.
  var pageArchitectureRequest = false;
  var atelierDeskParts = ["architecture-creative-graph", "architecture-review", "architecture-handoff"], atelierDeskHomes = null;
  function placeAtelierDesk(on) {
    if (!atelierDeskHomes) atelierDeskHomes = atelierDeskParts.map(function (id) {
      var node = $(id); return {node: node, parent: node && node.parentNode, next: node && node.nextSibling};
    });
    var host = on && atelierController ? atelierController.deskHost : null;
    atelierDeskHomes.forEach(function (h) {
      if (!h.node || !h.parent) return;
      if (host) { if (h.node.parentNode !== host) host.append(h.node); }
      else if (h.node.parentNode !== h.parent) h.parent.insertBefore(h.node, h.next && h.next.parentNode === h.parent ? h.next : null);
    });
  }
  // Opens the desk on the Atelier's own stage, without moving the page: the author's place in the atlas is kept.
  function openAtelierDesk(label, opts) {
    if (!atelierController || $("studio-atelier").hidden) return false;
    placeAtelierDesk(true);
    var title = label || (state.atelierAsk ? "Asking about “" + state.atelierAsk.title + "”" : "Coding-agent desk");
    atelierController.setDesk(true, title, opts);
    return true;
  }
  function atelierDeskNote(text) { if (atelierController) atelierController.setDeskNote(text); }
  var atelierHome = null;
  function placeAtelierFirst(on) {
    var slot = $("studio-atelier-slot"), modesNav = $("studio-full-modes"), study = $("studio-atelier");
    if (!slot) return;
    if (!atelierHome) atelierHome = {modes: [modesNav.parentNode, modesNav.nextSibling], study: [study.parentNode, study.nextSibling]};
    if (on === (modesNav.parentNode === slot)) return;
    var active = document.activeElement, keep = active && (modesNav.contains(active) || study.contains(active));
    if (on) { slot.append(modesNav, study); }
    else { atelierHome.modes[0].insertBefore(modesNav, atelierHome.modes[1]); atelierHome.study[0].insertBefore(study, atelierHome.study[1]); }
    slot.hidden = !on;
    document.querySelector(".studio").classList.toggle("studio-atelier-first", on);
    if (keep && document.activeElement !== active) active.focus({preventScroll: true});
    // On a phone the switch is one scrolling row; keep the chosen view's button in sight.
    if (on && modesNav.scrollWidth > modesNav.clientWidth) modesNav.scrollLeft = Math.max(0, $("studio-mode-atelier").offsetLeft - modesNav.offsetLeft - 8);
    // A switch made from further down the page brings the chosen view into sight.
    var anchor = on ? slot : modesNav, top = anchor.getBoundingClientRect().top;
    if (window.scrollY > 0 && (top < 0 || top > window.innerHeight * 0.6)) anchor.scrollIntoView({block: "start"});
  }
  // Keep the inspector and the working-document model in sync before focus changes.
  // This is working author material only; it cannot accept story canon.
  function captureInspectorFields() {
    var item = selected(); if (!item || !remote.ready) return;
    item.title = $("title").value.trim() || "Untitled";
    item.kind = $("kind").value;
    item.content = $("content").value;
    item.group = $("group").value.trim();
    if (item.id === "story-vision") $("vision-text").value = item.content;
    renderWorkingContentPreview(item);
    Array.prototype.forEach.call(document.querySelectorAll(".node"), function (node) {
      if (node.dataset.itemId !== item.id) return;
      var label = node.querySelector(".label");
      if (label) label.textContent = item.title;
      node.dataset.kind = item.kind;
      node.setAttribute("aria-label", item.kind + ": " + item.title + ". Arrow keys move this item.");
    });
    scheduleSave();
    status(remote.failed ? "SAVE FAILED: export your working notes before leaving." :
      "Working note changed. Saving locally...");
  }
  function saveCurrent() {
    var item = selected(); if (!item) return;
    item.title = $("title").value.trim() || "Untitled";
    item.kind = $("kind").value; item.content = $("content").value; item.group = $("group").value.trim();
    render(); queueSave(); status(remote.failed ? "SAVE FAILED: export your working notes before reopening." : "Working item updated. Saving locally...");
  }
  function connect() {
    var item = selected(), target = $("target").value; if (!item || !target || target === item.id) return;
    var exists = state.connections.some(function (e) { return e.source === item.id && e.target === target && e.label === $("relation").value.trim(); });
    if (!exists) state.connections.push({ id: id("edge"), source: item.id, target: target, label: $("relation").value.trim() });
    $("relation").value = ""; render(); queueSave(); status("Working association created. It does not alter accepted relationships.");
  }
  function captureScene() {
    var item = selected(); if (!item || item.kind !== "scene") return;
    item.content = $("scene-text").value;
    item.scene_premise = $("scene-premise").value;
    item.scene_intent = $("scene-intent").value;
    item.scene_reader_experience = $("scene-reader-experience").value;
  }
  function renderQuickDraftHandoff(projection) {
    var draft = projection.draft || {};
    var request = draft.backend_request || {};
    var sessionId = projection.session_id;
    var pending = draft.status === "awaiting_host_agent" &&
      request.file === "host_agent_request.json" &&
      typeof sessionId === "string" && /^[a-zA-Z0-9_-]{1,120}$/.test(sessionId) &&
      typeof request.request_sha256 === "string" &&
      /^[a-f0-9]{64}$/.test(request.request_sha256);
    $("quick-draft-handoff").hidden = !pending;
    $("quick-draft-handoff-file").textContent =
      pending ? ".auteur/quick_draft/" + sessionId + "/host_agent_request.json" : "";
    $("quick-draft-handoff-sha").textContent = pending ? request.request_sha256 : "";
  }
  function draftStatus(projection) {
    var draft = projection.draft || {};
    var stateName = draft.status || "unknown";
    renderQuickDraftHandoff(projection);
    $("refresh-draft").hidden = false;
    $("generation-status").textContent =
      stateName === "awaiting_host_agent" ? "Request staged for the active coding agent. Check again after it fulfills the request." :
      stateName === "generating" ? "Generation is in progress." :
      stateName === "generation_failed" ? "Generation failed: " + (draft.error || "unknown error") :
      "Quick Draft status: " + stateName;
    var original = projection.scaffold && projection.scaffold.inputs;
    if (original && selected() && selected().kind === "scene" &&
        ($("scene-premise").value.trim() !== String(original.premise || "").trim() ||
         $("scene-intent").value.trim() !== String(original.first_scene_intent || "").trim() ||
         $("scene-reader-experience").value.trim() !== String(original.reader_experience || "").trim())) {
      $("generation-status").textContent +=
        " This linked Quick Draft was requested with earlier scene inputs. Request another draft for your current edits.";
    }
    if (projection.literary_source_unavailable) {
      $("generation-status").textContent += " The original literary source could not be checked. Review this draft as historical.";
    } else if (projection.historical_sources && projection.historical_sources.length) {
      $("generation-status").textContent += " This draft uses earlier " + projection.historical_sources.join(" and ") +
        ". Keep it for comparison or request a new draft with current context.";
    }
    if (projection.draft_text) {
      $("generation-result").hidden = false;
      $("generated-prose").value = projection.draft_text;
      $("open-quick-draft").href = "/beginner.html?quick_draft=" + encodeURIComponent(projection.session_id);
    } else {
      $("generation-result").hidden = true;
      $("generated-prose").value = "";
    }
  }
  function refreshDraft() {
    var item = selected();
    if (!item || !item.quick_draft_session_id) return;
    var sessionId = item.quick_draft_session_id;
    fetch("/api/beginner/quick-draft/" + encodeURIComponent(sessionId))
      .then(apiJson).then(function (projection) {
        if (selected() && selected().id === item.id &&
            item.quick_draft_session_id === sessionId &&
            projection.session_id === sessionId) draftStatus(projection);
      })
      .catch(function (error) {
        if (selected() && selected().id === item.id &&
            item.quick_draft_session_id === sessionId)
          $("generation-status").textContent = "Could not check Quick Draft: " + error.message;
      });
  }
  function generateScene() {
    var item = selected();
    if (!item || item.kind !== "scene" || remote.failed || !remote.ready) return;
    captureScene();
    $("scene-generation").open = true;
    var premise = item.scene_premise.trim(), intent = item.scene_intent.trim();
    var readerExperience = item.scene_reader_experience.trim();
    var story = $("draft-story").checked, includeContext = $("draft-context").checked;
    var canvasId = remote.canvasId;
    if (!premise || !intent) {
      $("generation-status").textContent = "Enter both a working story premise and a scene intent before generation.";
      return;
    }
    $("generate-scene").disabled = true;
    $("generation-status").textContent = "Preserving scene intent before staging host-agent request...";
    Promise.resolve(queueSave()).then(function () {
      if (remote.failed) throw new Error("The working canvas was not saved.");
      var payload = { premise: premise, first_scene: intent };
      if (story) payload.complete_story = true;
      if (includeContext) {
        if (canvasId !== remote.canvasId || item !== selected()) throw new Error("Reopen the selected scene.");
        payload.scene_source = {canvas_id: canvasId, item_id: item.id, revision: remote.revision};
      }
      if (readerExperience) payload.reader_experience = readerExperience;
      return fetch("/api/beginner/quick-draft", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      }).then(apiJson);
    }).then(function (projection) {
      if (!state.items.includes(item)) return;
      item.quick_draft_session_id = projection.session_id;
      queueSave();
      if (selected() && selected().id === item.id) draftStatus(projection);
      status("Host-agent Quick Draft session linked to " + item.title + ". No story acceptance.");
    }).catch(function (error) {
      if (selected() && selected().id === item.id)
        $("generation-status").textContent = "Quick Draft request failed: " + error.message;
      status("Quick Draft request failed: " + error.message);
    }).finally(function () { $("generate-scene").disabled = false; });
  }
  function useGenerated() {
    var item = selected();
    if (!item || item.kind !== "scene" || !remote.ready || remote.failed) {
      $("generation-status").textContent = "Working canvas is unavailable; cannot copy generated prose.";
      return;
    }
    var prose = $("generated-prose").value;
    if (!prose) return;
    if (prose.length > 20000) {
      $("generation-status").textContent =
        "Generated candidate exceeds the 20,000-character scene limit. Review it in guided Quick Draft instead.";
      return;
    }
    var existing = $("scene-text").value;
    if (existing.trim() && existing !== prose &&
        !window.confirm("Replace your existing working scene prose with this generated candidate? Copy the current scene elsewhere first if you want to keep both versions.")) {
      $("generation-status").textContent =
        "Existing working prose kept. The generated candidate is still available.";
      return;
    }
    item.content = prose; $("scene-text").value = prose;
    queueSave(); status("Working candidate copied into scene. Nothing accepted.");
  }
  function concealScene() {
    $("scene-panel").hidden = true;
    $("scene-panel").classList.remove("expanded");
    document.body.classList.remove("scene-docked");
  }
  function displayScene(caret, expanded) {
    var item = selected(); if (!item || item.kind !== "scene") return;
    // Opening any scene is the active writing task, so no paused origin remains.
    state.writingOrigin = null;
    $("scene-heading").textContent = item.title;
    renderSceneConnections(item);
    renderSceneWorkingContext(item);
    renderSceneProposal(item, true);
    $("scene-text").value = item.content;
    $("scene-premise").value = item.scene_premise || "";
    $("scene-intent").value = item.scene_intent || "";
    $("draft-story").checked = $("draft-context").checked = false;
    $("scene-reader-experience").value = item.scene_reader_experience || "";
    $("generation-result").hidden = true;
    $("scene-generation").open = !!item.quick_draft_session_id;
    $("quick-draft-handoff").hidden = true;
    $("quick-draft-handoff-file").textContent = "";
    $("quick-draft-handoff-sha").textContent = "";
    $("generation-status").textContent = item.quick_draft_session_id
      ? "A prior Quick Draft request is linked to this scene."
      : "Working prose can be written here without requesting generation.";
    $("refresh-draft").hidden = !item.quick_draft_session_id;
    $("scene-panel").hidden = false;
    renderWritingReturn();
    document.body.classList.add("scene-docked");
    $("scene-panel").classList.toggle("expanded", !!expanded);
    $("expand-scene").textContent = expanded ? "Split view" : "Focus writing";
    $("expand-scene").setAttribute("aria-pressed", String(!!expanded));
    $("scene-text").focus();
    if (Number.isInteger(caret)) {
      var n = Math.max(0, Math.min(caret, $("scene-text").value.length));
      $("scene-text").setSelectionRange(n, n);
    }
    rememberFocus();
    if (item.quick_draft_session_id) refreshDraft();
  }
  function sceneOpen() {
    var item = selected(); if (!item || item.kind !== "scene") return;
    if (!$("scene-panel").hidden) { $("scene-text").focus(); return; }
    if (writingOriginScene() === item) { returnToWriting(); return; }
    saveCurrent(); displayScene();
  }
  function sceneSave() {
    var item = selected(); if (!item || item.kind !== "scene") return;
    captureScene(); $("content").value = item.content;
    concealScene(); render(); queueSave(); rememberFocus();
    status("Working prose updated. This editor does not submit generation or acceptance.");
  }
  // Return to Writing: a paused writing task is presentation-only orientation. The scene
  // text is captured into the working document before pausing; the origin never holds prose
  // or story authority, and only the one interrupted task is kept (no nested history).
  function pauseWriting() {
    if ($("scene-panel").hidden) return;
    var item = selected(), field = $("scene-text");
    if (item && item.kind === "scene") {
      // A pause is a navigation boundary: save now, not when a re-armed typing debounce next fires.
      captureScene(); clearTimeout(remote.timer); remote.timer = null; queueSave();
      state.writingOrigin = { sceneId: item.id, start: field.selectionStart || 0,
        end: field.selectionEnd || 0, direction: field.selectionDirection === "backward" ? "backward" : "forward",
        scrollTop: field.scrollTop || 0, expanded: $("scene-panel").classList.contains("expanded"),
        fingerprint: textFingerprint(item.content) };
    }
    concealScene();
  }
  // Identifies whether the prose changed while paused, without storing any of it.
  function textFingerprint(text) {
    var hash = 5381;
    for (var i = 0; i < text.length; i += 1) hash = ((hash * 33) ^ text.charCodeAt(i)) >>> 0;
    return text.length + ":" + hash.toString(36);
  }
  function writingOriginScene() {
    var origin = state.writingOrigin;
    return origin && state.items.find(function (item) { return item.id === origin.sceneId && item.kind === "scene"; });
  }
  // One return offer beside the workspace tabs, so it stays reachable in every Realization and
  // Architecture view (Architecture explanations hide the inspector).
  function renderWritingReturn() {
    var scene = writingOriginScene();
    $("writing-return").hidden = !scene || !$("scene-panel").hidden;
    $("writing-return-title").textContent = scene ? "“" + scene.title + "”" : "";
    // Never claim the text is kept once a save has failed: it then exists only in this page.
    $("writing-return").classList.toggle("unsaved", remote.failed);
    $("writing-return-hint").textContent = remote.failed
      ? "Not saved: the latest changes to this scene exist only in this page. Export before leaving."
      : "Inspecting items or exploring the architecture keeps your text and place in this scene.";
  }
  function announcePause(activity) {
    var scene = writingOriginScene();
    if (!scene) return;
    state.pauseAnnouncement = remote.failed ? null
      : activity + ". Return to Writing resumes “" + scene.title + "” where you left off.";
    status(state.pauseAnnouncement ||
      "SAVE FAILED: “" + scene.title + "” is not saved; its text stays in this page. Export it before leaving.");
  }
  function exploreArchitecture() {
    switchWorkspace("architecture");
    var facet = document.querySelector('[data-architecture-facet][aria-pressed="true"]');
    (facet && facet.offsetParent ? facet : $("workspace-architecture")).focus();
  }
  function revealWorking(item) {
    if (visibleWorking(item)) return "";
    state.view = "create"; state.lastRealizationView = "create"; state.focusGroup = "";
    $("layer-view").value = "create"; $("find-nodes").value = "";
    return " Showing all working ideas so “" + item.title + "” is visible.";
  }
  function returnToWriting(event) {
    var origin = state.writingOrigin, scene = writingOriginScene();
    if (!scene) {
      state.writingOrigin = null; renderWritingReturn(); rememberFocus();
      status("The scene you were writing is no longer on this canvas. Nothing else was changed.");
      return;
    }
    // Leaving Architecture keeps its own exploration trail for a later visit.
    switchWorkspace("realization");
    var revealed = revealWorking(scene);
    // Architecture's own selection (and any Realization focus taken from it) stays as the author left it.
    state.selected = scene.id; state.selectedDerived = null; state.selectedRealization = null;
    render();
    var unchanged = origin.fingerprint === textFingerprint(scene.content);
    displayScene(unchanged ? origin.start : scene.content.length, origin.expanded);
    state.writingReturnClick = event && event.detail ? { x: event.clientX, y: event.clientY, at: performance.now() } : null;
    var field = $("scene-text");
    if (unchanged) {
      field.setSelectionRange(origin.start, origin.end, origin.direction);
      field.scrollTop = origin.scrollTop;
    }
    rememberFocus();
    var where = unchanged ? " where you left off." : ". The text changed while you were away, so the cursor is at the end.";
    status((remote.failed
      ? "Returned to “" + scene.title + "”. SAVE FAILED: your text is still here; export it before leaving."
      : "Returned to writing “" + scene.title + "”" + where) + revealed);
  }
  // A copied proposal's exact source, read once per Realization request; relationships stay
  // suggestions until the author keeps one. Identity is the origin, never a title.
  state.proposalSources = {};
  function proposalSource(sha, retry) {
    var known = state.proposalSources[sha];
    if (!known || (retry && known.status === "error")) {
      state.proposalSources[sha] = {status: "loading"};
      fetch("/api/beginner/studio/canvases/" + remote.canvasId + "/realization/requests/" + sha)
        .then(function (response) {
          if (response.status === 404) return {status: "unavailable"};
          return apiJson(response).then(function (body) { return {status: "available", source: body}; });
        })
        .catch(function () { return {status: "error"}; })
        .then(function (result) {
          state.proposalSources[sha] = result;
          var open = selected();
          if (!$("scene-panel").hidden && open && open.proposal_origin && open.proposal_origin.request_sha === sha) {
            renderSceneProposal(open);
          }
        });
    }
    return state.proposalSources[sha];
  }
  function proposalCopy(sha, elementId) {
    return state.items.find(function (item) {
      var o = item.proposal_origin;
      return o && o.source_kind === "realization_element" && o.request_sha === sha && o.focus_id === elementId;
    });
  }
  function keptOnCanvas(a, b, label) {
    return state.connections.some(function (edge) {
      return edge.label === label &&
        ((edge.source === a && edge.target === b) || (edge.source === b && edge.target === a));
    });
  }
  // Bounded, collision-resistant connection id from the exact source link (pattern ^[a-z0-9][a-z0-9_-]*$).
  function keptConnectionId(sha, linkId) {
    var hash = 2166136261;
    for (var i = 0; i < linkId.length; i++) { hash ^= linkId.charCodeAt(i); hash = Math.imul(hash, 16777619) >>> 0; }
    return "kept-" + sha.slice(0, 12) + "-" + hash.toString(16) + "-" + linkId.slice(0, 48);
  }
  function keepSuggestedRelationship(scene, link, partner, sha) {
    if (!remote.ready || remote.failed) {
      status("This working canvas cannot save right now, so nothing was kept. Export your work before recovery."); return;
    }
    if (keptOnCanvas(scene.id, partner.id, link.function)) return;
    var mine = scene.proposal_origin.focus_id === link.source;
    state.connections.push({id: keptConnectionId(sha, link.id),
      source: mine ? scene.id : partner.id, target: mine ? partner.id : scene.id, label: link.function});
    render(); queueSave(); renderSceneConnections(scene); renderSceneProposal(scene);
    var keptNote = document.querySelector('#scene-suggested-relationships [data-kept="' + link.id + '"]');
    if (keptNote) keptNote.focus();
    status("Kept “" + link.function + "” with “" + partner.title + "” as your working connection. Not accepted story.");
  }
  function openArchitectureRef(nodeId) {
    if (!candidateNode(nodeId)) { status("That Architecture node is no longer in the current working architecture."); return; }
    switchWorkspace("architecture");
    var projector = window.AuteurStudioExplanations, packet = projector &&
      projector.project(state.architecture, state.architectureRequestSha, null);
    var entry = null, facet = null;
    ["genres", "tropes", "structure"].some(function (name) {
      entry = packet && (packet[name] || []).find(function (e) { return e.nodeId === nodeId; });
      facet = name; return !!entry;
    });
    if (entry) { visitFacet(facet, entry.key, nodeId); return; }
    // No explanation view for this kind of node: inspect it in the graph, still recorded in the trail.
    visitFacet(state.architectureFacet === "timeline" ? "structure" : state.architectureFacet, null, nodeId);
  }
  function renderSceneProposal(scene, retry) {
    var origin = scene.proposal_origin, panel = $("scene-proposal");
    panel.hidden = !(origin && origin.source_kind === "realization_element");
    if (panel.hidden) return;
    var notices = [], refs = $("scene-architecture-refs"), suggestions = $("scene-suggested-relationships");
    refs.replaceChildren(); suggestions.replaceChildren();
    // Persistent, owned by this scene's panel: later save confirmations in the status line never replace it.
    if (origin.stale_at_adoption) notices.push("Copied while its proposal was stale: check it before relying on the copied idea.");
    var revised = state.architectureRequestSha && origin.architecture_request_sha !== state.architectureRequestSha;
    if (!state.architecture) notices.push("No working architecture is available to explain its references.");
    else if (revised) notices.push("The Architecture was revised since this proposal was made; references open the current version, which may differ.");
    origin.architecture_refs.forEach(function (nodeId) {
      var node = state.architecture && candidateNode(nodeId), li = document.createElement("li");
      if (!node) {
        li.className = "muted"; li.textContent = nodeId + " (not in the current working architecture)";
        refs.appendChild(li); return;
      }
      var button = document.createElement("button"); button.type = "button"; button.className = "scene-connection";
      button.textContent = node.title + (revised ? " (current version)" : "");
      button.addEventListener("click", function () { openArchitectureRef(nodeId); });
      li.appendChild(button); refs.appendChild(li);
    });
    var source = proposalSource(origin.request_sha, retry);
    if (source.status === "unavailable") notices.push("The original proposal is unavailable, so its suggested relationships cannot be shown.");
    if (source.status === "error") notices.push("Its suggested relationships could not be loaded. Reopen the scene to try again.");
    (source.status === "available" ? source.source.links : []).forEach(function (link) {
      if (link.source !== origin.focus_id && link.target !== origin.focus_id) return;
      var otherId = link.source === origin.focus_id ? link.target : link.source;
      var other = source.source.elements.find(function (e) { return e.id === otherId; });
      var partner = proposalCopy(origin.request_sha, otherId);
      var li = document.createElement("li"), text = document.createElement("span");
      text.className = "scene-suggestion";
      text.textContent = "Suggested: " + link.function + " · " + (partner ? partner.title : (other ? other.title : otherId)) +
        (partner ? "" : " (still only a proposal)");
      li.appendChild(text);
      if (partner && keptOnCanvas(scene.id, partner.id, link.function)) {
        var kept = document.createElement("span"); kept.className = "muted"; kept.textContent = "Connected on your canvas";
        kept.dataset.kept = link.id; kept.tabIndex = -1;
        li.appendChild(kept);
      } else if (partner) {
        var keep = document.createElement("button"); keep.type = "button"; keep.textContent = "Keep as working connection";
        keep.setAttribute("aria-label", "Keep as working connection: “" + link.function + "” with " + partner.title);
        keep.addEventListener("click", function () { keepSuggestedRelationship(scene, link, partner, origin.request_sha); });
        li.appendChild(keep);
      }
      suggestions.appendChild(li);
    });
    if (source.status === "available" && !suggestions.children.length) {
      var none = document.createElement("li"); none.className = "muted"; none.textContent = "None for this proposal.";
      suggestions.appendChild(none);
    }
    $("scene-proposal-notice").textContent = notices.join(" ");
  }
  function renderSceneWorkingContext(scene) {
    var panel = $("scene-working-context"), list = $("scene-working-context-list");
    panel.open = false; list.replaceChildren();
    var seen = new Set();
    state.connections.forEach(function (edge) {
      if (edge.source !== scene.id && edge.target !== scene.id) return;
      var otherId = edge.source === scene.id ? edge.target : edge.source;
      if (seen.has(otherId)) return;
      var other = state.items.find(function (item) { return item.id === otherId; });
      if (!other || other.kind === "scene" || !String(other.content || "").trim()) return;
      seen.add(otherId);
      var entry = document.createElement("article"), heading = document.createElement("h3"), text = document.createElement("p");
      heading.textContent = other.title + " (" + other.kind + ")";
      entry.appendChild(heading);
      var attribution = [];
      if (other.source_authority === "operator_placeholder") attribution.push("Operator-supplied placeholder");
      if (other.proposal_origin) attribution.push("Copied from a proposal");
      if (other.intention_status) attribution.push(other.intention_status + " intention");
      if (attribution.length) {
        var provenance = document.createElement("p"); provenance.className = "muted";
        provenance.textContent = attribution.join("; "); entry.appendChild(provenance);
      }
      text.className = "scene-context-text"; text.textContent = other.content;
      entry.appendChild(text); list.appendChild(entry);
    });
    panel.hidden = !list.children.length;
  }
  function renderSceneConnections(scene) {
    var list = $("scene-connection-list"); list.replaceChildren();
    state.connections.forEach(function (edge) {
      if (edge.source !== scene.id && edge.target !== scene.id) return;
      var otherId = edge.source === scene.id ? edge.target : edge.source;
      var other = state.items.find(function (entry) { return entry.id === otherId; });
      if (!other) return;
      var entry = document.createElement("li"), button = document.createElement("button");
      button.type = "button"; button.className = "scene-connection"; button.dataset.kind = other.kind;
      var verb = document.createElement("span"); verb.className = "visually-hidden"; verb.textContent = "Inspect ";
      var name = document.createElement("span"); name.className = "scene-connection-title"; name.textContent = other.title;
      button.append(verb, name);
      if (edge.label) {
        var why = document.createElement("span"); why.className = "scene-connection-why"; why.textContent = edge.label;
        button.append(" ", why);
      }
      button.addEventListener("click", function () {
        var revealed = revealWorking(other);
        choose(other.id); render();
        if (revealed && !remote.failed) status($("status").textContent + revealed);
        var back = $("return-to-writing");
        if (!$("writing-return").hidden) { back.focus(); back.scrollIntoView({ block: "nearest" }); }
      });
      entry.appendChild(button); list.appendChild(entry);
    });
    $("scene-connections").hidden = !list.children.length;
  }
  function exportCanvas() {
    var data = { schema_version: 1, items: state.items, connections: state.connections, positions: state.positions,
      viewport: { pan_x: state.panX, pan_y: state.panY, zoom: state.zoom } };
    var objectUrl = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }));
    var link = document.createElement("a"); link.href = objectUrl; link.download = "auteur-working-canvas.json";
    document.body.appendChild(link); link.click(); link.remove();
    setTimeout(function () { URL.revokeObjectURL(objectUrl); }, 1000);
    status("Export requested. Retain the JSON file to recover this prototype canvas.");
  }
  function validCanvas(data) {
    if (!data || data.schema_version !== 1 || !Array.isArray(data.items) || !Array.isArray(data.connections) || !data.positions || typeof data.positions !== "object" || data.items.length > 200 || data.connections.length > 500) throw new Error("Unsupported canvas file");
    var seen = new Set();
    data.items.forEach(function (item) {
      if (!item || typeof item.id !== "string" || !/^[a-z0-9_-]{1,80}$/.test(item.id) || seen.has(item.id) ||
          typeof item.title !== "string" || item.title.length > 120 || typeof item.content !== "string" || item.content.length > 20000 ||
          !["note", "character", "scene", "place", "question"].includes(item.kind) ||
          (item.group != null && (typeof item.group !== "string" || item.group.length > 80)) ||
          ["scene_premise", "scene_intent"].some(function (field) {
            return item[field] != null && (typeof item[field] !== "string" || item[field].length > 4000);
          }) || (item.quick_draft_session_id != null &&
            (typeof item.quick_draft_session_id !== "string" || item.quick_draft_session_id.length > 120))
      ) throw new Error("Invalid canvas item");
      seen.add(item.id);
      var pos = data.positions[item.id];
      if (!pos || !Number.isFinite(pos.x) || !Number.isFinite(pos.y) || pos.x < 0 || pos.x > 1400 || pos.y < 0 || pos.y > 1040) throw new Error("Invalid canvas layout");
    });
    var ids = new Set();
    if (data.viewport && (!Number.isFinite(data.viewport.pan_x) || !Number.isFinite(data.viewport.pan_y) ||
        !Number.isFinite(data.viewport.zoom) || Math.abs(data.viewport.pan_x) > 5000 || Math.abs(data.viewport.pan_y) > 5000 ||
        data.viewport.zoom < 0.5 || data.viewport.zoom > 1.5)) throw new Error("Invalid viewport");
    data.connections.forEach(function (edge) {
      if (!edge || typeof edge.id !== "string" || !/^[a-z0-9_-]{1,80}$/.test(edge.id) || ids.has(edge.id) ||
          !seen.has(edge.source) || !seen.has(edge.target) || edge.source === edge.target ||
          typeof edge.label !== "string" || edge.label.length > 120) throw new Error("Invalid connection");
      ids.add(edge.id);
    });
  }
  function importCanvas(event) {
    var file = event.target.files[0]; event.target.value = ""; if (!file) return;
    if (!remote.ready || remote.failed) { status("Canvas is not safely available yet. Import is disabled to prevent losing your file."); return; }
    if (file.size > 1024 * 1024) { status("Import rejected: file exceeds 1 MB."); return; }
    file.text().then(function (raw) {
      var data = JSON.parse(raw); validCanvas(data);
      if (state.items.length && !window.confirm("Importing replaces the " + state.items.length +
          " item(s) on this canvas. Export this canvas first if you need them. Replace them?")) {
        status("Import cancelled; your current canvas is unchanged."); return;
      }
      if (!$("scene-panel").hidden) { captureScene(); concealScene(); queueSave(); }
      state.items = data.items; state.connections = data.connections; state.positions = data.positions;
      state.selected = data.items.length ? data.items[0].id : null; state.serial += 1;
      if (data.viewport && Number.isFinite(data.viewport.zoom)) { state.panX = data.viewport.pan_x; state.panY = data.viewport.pan_y; state.zoom = data.viewport.zoom; }
      else { state.panX = 0; state.panY = 0; state.zoom = 1; }
      render(); queueSave(); status(remote.failed ? "SAVE FAILED: export your working notes." : "Working canvas imported. Saving locally...");
    }).catch(function (error) { status("Import rejected: " + error.message); });
  }
  function removeCurrent() {
    var item = selected(); if (!item || !window.confirm("Remove this working item? You can undo during this session.")) return;
    if (!$("scene-panel").hidden) { captureScene(); concealScene(); }
    state.undo = { item: item, pos: state.positions[item.id], links: state.connections.filter(function (e) { return e.source === item.id || e.target === item.id; }) };
    state.items = state.items.filter(function (entry) { return entry.id !== item.id; });
    state.connections = state.connections.filter(function (e) { return e.source !== item.id && e.target !== item.id; });
    delete state.positions[item.id]; state.selected = null; render();
    queueSave(); status("Working item removed. Press Ctrl+Z to undo; saving locally.");
  }
  document.addEventListener("keydown", function (event) {
    if (event.ctrlKey && event.key.toLowerCase() === "z" && state.undo && !["INPUT", "TEXTAREA"].includes(document.activeElement.tagName)) {
      event.preventDefault(); var old = state.undo; state.undo = null;
      state.items.push(old.item); state.positions[old.item.id] = old.pos;
      state.connections.push.apply(state.connections, old.links); state.selected = old.item.id; render(); queueSave();
    }
  });
  window.addEventListener("beforeunload", function (event) {
    if (!hasUnsavedChanges()) return;
    event.preventDefault();
    event.returnValue = "";
  });
  ["legacy-home", "open-quick-draft"].forEach(function (id) {
    $(id).addEventListener("click", function (event) {
      event.preventDefault();
      leaveForLegacy(this.href);
    });
  });
  $("new-canvas").addEventListener("click", function () { navigateCanvas(id("canvas")); });
  $("canvas-picker").addEventListener("change", function () {
    if (this.value && this.value !== remote.canvasId) navigateCanvas(this.value);
  });
  $("add-note").addEventListener("click", function () { newItem("note"); });
  $("add-character").addEventListener("click", function () { newItem("character"); });
  $("add-scene").addEventListener("click", function () { newItem("scene"); });
  unfoldingController = window.AuteurStudioUnfoldingController.create({
    state: function(){return state;}, remote: function(){return remote;},
    position: availablePosition, newItemId: function(){return id("item");},
    flush: function(){
      if (remote.timer !== null) {clearTimeout(remote.timer);remote.timer = null;return queueSave();}
      return hasUnsavedChanges() ? queueSave() : remote.queue;
    },
    post: function(action,command) {
      return fetch("/api/beginner/studio/canvases/" + encodeURIComponent(remote.canvasId) +
        "/commands/" + action, {
        method: "POST", headers: {"Content-Type":"application/json"},
        body:JSON.stringify({expected_revision:remote.revision,command_id:command.commandId,
          payload:command.payload})
      }).then(apiJson);
    },
    applySaved: function(doc){
      state.items=doc.items;state.connections=doc.connections;state.positions=doc.positions;
      remote.revision=doc.revision;remote.savedSnapshot=JSON.stringify(snapshot());
      state.deleted=doc.deleted||{};showRecoveryAction();render();rememberFocus();
    },
    prepare: function(instruction){
      $("architecture-instruction").value=instruction;
      requestArchitecture(instruction);
    },
    prepareMentor: function(projection,purpose){
      return mentorDialogueController && mentorDialogueController.open(projection,purpose);
    },
    resumeMentor: function(projection){
      return mentorDialogueController && mentorDialogueController.resume(projection);
    },
    status: status, remember: rememberFocus
  });
  function mentorEditorClean(){
    return !unfoldingController || !unfoldingController.hasUnsavedWorkingDrafts();
  }
  mentorDialogueController = window.AuteurStudioMentorDialogueController.create({
    state:function(){return state;},remote:function(){return remote;},
    canNavigate:mentorEditorClean,
    flush:function(){
      if(remote.timer!==null){clearTimeout(remote.timer);remote.timer=null;return queueSave();}
      return hasUnsavedChanges()?queueSave():remote.queue;
    },
    fetch:function(url,config){return fetch(url,config);},
    apiJson:apiJson,status:status,
    saveWorking:function(payload){
      if(!mentorEditorClean()){
        status('Save your unsaved working-idea edits before keeping mentor advice.');
        return Promise.resolve(false);
      }
      return unfoldingController.keepMentorIdea(payload);
    }
  });
  fullArchitectureController = window.AuteurStudioFullArchitectureController.create({
    getState: function(){return state;}, getRemote: function(){return remote;},
    root: $("studio-full-architecture"), reviewRoot: $("studio-review-architecture"),
    nav: $("studio-full-modes"), focusButton: $("studio-mode-focus"),
    fullButton: $("studio-mode-full"),
    onMode: function(mode){
      if (!["focus","full","review"].includes(mode)) return;
      var item = state.unfoldingFocus && state.items.find(function(i){return i.id===state.unfoldingFocus.id;});
      var edit = $("unfolding-author-edit");
      if (mode!=="focus" && item && !edit.hidden) {
        var titleField = $("unfolding-edit-title"), bodyField = $("unfolding-edit-content");
        if ((titleField && titleField.value!==item.title) ||
            (bodyField && bodyField.value!==item.content)) {
          status("Save your unsaved working-idea edits before opening Full Architecture.");
          return;
        }
      }
      state.fullArchitectureDisplay=mode;render();rememberFocus();
    },
    onGenre: function(id){state.fullArchitectureGenre=id;renderFullArchitectureStudio();rememberFocus();},
    onFocus: function(ref){
      if (!state.items.some(function(i){return i.id===ref;})) {
        status("Author focus source is unavailable; no title-based rebinding.");return;
      }
      state.unfoldingFocus={kind:"working",id:ref};
      state.unfoldingInspected=null;state.unfoldingOffset=0;
      state.architectureFacet="overview";state.view="architecture";
      state.fullArchitectureDisplay="focus";render();rememberFocus();
    }
  });
  if (atelierEnabled && window.AuteurStudioAtelier) {
    try {
      atelierController = window.AuteurStudioAtelier.create({
        root: $("studio-atelier"),
        getCandidate: function(){ return state.architecture; },
        getRequestSha: function(){ return state.architectureRequestSha; },
        getSourceStatus: function(){ return state.architectureSourceStatus; },
        treatment: atelierParam.toUpperCase(),
        initial: {focus: atelierParams.get("focus"), depth: Number(atelierParams.get("depth")) || 1,
          // Story-structure comparison inside the study (&narrative); off unless asked for.
          narrative: atelierParams.has("narrative") && atelierParams.get("narrative") !== "0"},
        // Inspecting and explaining reuse the Studio's own source-bound surfaces.
        onInspect: function(concept){
          if (!candidateNode(concept.nodeId)) { status("That architecture source is no longer recorded."); return; }
          chooseCandidate(concept.nodeId); state.atelierInspector = true; render(); rememberFocus();
          $("inspector").scrollIntoView({block:"nearest"});
        },
        inspectorOpen: function(){ return state.atelierInspector; },
        onCloseInspector: function(){ state.atelierInspector = false; render(); },
        onExplain: function(concept){
          visitFacet(concept.facet, concept.key, concept.nodeId || null);
          status("Opened the full explanation. Return to the Overview to continue the Atelier study where you left it.");
        },
        // The selected concept's own recorded source goes to the existing coding-agent inquiry and
        // revision panel. Nothing is asked or changed until the author writes and sends a request.
        onDevelop: function(request){ developFromAtelier(request); },
        developOperations: function(anchor){
          try { return window.AuteurStudioGraphActions.availableGraphActions(state.architecture, [anchor])
            .map(function (a) { return a.operation; }); } catch (_) { return []; }
        },
        getWorkingState: atelierWorkingState,
        onShowWorking: showAtelierWorking,
        getRevisionContext: function(){ return state.atelierRevisionContext || null; },
        // The Book element the latest inquiry was asked with, on this canvas, and where it stands.
        getBookInquiry: function(){ var b = state.bookInquiry; return b && b.canvasId === remote.canvasId ? b : null; },
        showInquiry: function(){ ensureCreativeGraph(); var d = $("architecture-creative-graph"); if (!d) return;
          d.hidden = false; d.open = true; syncAtelierReturn(); openAtelierDesk();
          var f = $("architecture-creative-agent-panel").querySelector("textarea");
          if (f) { f.scrollIntoView({block: "nearest"}); f.focus({preventScroll: true}); } },
        // Read-only Book and Series plans for this canvas and project, each from its own owner.
        getSeriesContext: function(){
          if (!remote.canvasId) return Promise.reject(new Error("no working canvas is open"));
          return fetch("/api/beginner/studio/canvases/" + encodeURIComponent(remote.canvasId) + "/series-context",
            {cache: "no-store"}).then(apiJson);
        },
        // Completed Book continuation is explicit and routed through the Series import/proposal/acceptance owners.
        seriesLifecycle: {
          readDirection: function(bookNumber){
            if (!remote.canvasId) return Promise.reject(new Error("no working canvas is open"));
            return fetch("/api/beginner/studio/canvases/" + encodeURIComponent(remote.canvasId) + "/series/books/" +
              encodeURIComponent(bookNumber) + "/direction", {cache:"no-store"}).then(apiJson);
          },
          prepareDirection: function(bookNumber){
            if (!remote.canvasId) return Promise.reject(new Error("no working canvas is open"));
            return fetch("/api/beginner/studio/canvases/" + encodeURIComponent(remote.canvasId) + "/series/books/" +
              encodeURIComponent(bookNumber) + "/direction/prepare", {method:"POST", headers:{"Content-Type":"application/json"},
              body:JSON.stringify({})}).then(apiJson);
          },
          completeDirection: function(bookNumber, response){
            if (!remote.canvasId) return Promise.reject(new Error("no working canvas is open"));
            return fetch("/api/beginner/studio/canvases/" + encodeURIComponent(remote.canvasId) + "/series/books/" +
              encodeURIComponent(bookNumber) + "/direction/host-agent-response", {method:"POST", headers:{"Content-Type":"application/json"},
              body:JSON.stringify({response:response})}).then(apiJson);
          },
          acceptDirection: function(bookNumber, proposalId, rationale){
            if (!remote.canvasId) return Promise.reject(new Error("no working canvas is open"));
            return fetch("/api/beginner/studio/canvases/" + encodeURIComponent(remote.canvasId) + "/series/books/" +
              encodeURIComponent(bookNumber) + "/direction/accept", {method:"POST", headers:{"Content-Type":"application/json"},
              body:JSON.stringify({proposal_id:proposalId, rationale:rationale||null})}).then(apiJson);
          },
          readPlanning: function(bookNumber){
            if (!remote.canvasId) return Promise.reject(new Error("no working canvas is open"));
            return fetch("/api/beginner/studio/canvases/" + encodeURIComponent(remote.canvasId) + "/series/books/" +
              encodeURIComponent(bookNumber) + "/planning", {cache:"no-store"}).then(apiJson);
          },
          enterPlanning: function(bookNumber, intent, relevanceTokens){
            if (!remote.canvasId) return Promise.reject(new Error("no working canvas is open"));
            return fetch("/api/beginner/studio/canvases/" + encodeURIComponent(remote.canvasId) + "/series/books/" +
              encodeURIComponent(bookNumber) + "/planning", {method:"POST", headers:{"Content-Type":"application/json"},
              body:JSON.stringify({intent:intent, relevance_tokens:relevanceTokens||[]})}).then(apiJson);
          },
          importBookSource: function(bookNumber, bookProject){
            if (!remote.canvasId) return Promise.reject(new Error("no working canvas is open"));
            return fetch("/api/beginner/studio/canvases/" + encodeURIComponent(remote.canvasId) + "/series/books/" +
              encodeURIComponent(bookNumber) + "/source", {method:"POST", headers:{"Content-Type":"application/json"},
              body:JSON.stringify({book_project:bookProject||null})}).then(apiJson);
          },
          proposeOutcome: function(bookNumber, outcome){
            if (!remote.canvasId) return Promise.reject(new Error("no working canvas is open"));
            return fetch("/api/beginner/studio/canvases/" + encodeURIComponent(remote.canvasId) + "/series/books/" +
              encodeURIComponent(bookNumber) + "/outcome", {method:"POST", headers:{"Content-Type":"application/json"},
              body:JSON.stringify(outcome)}).then(apiJson);
          },
          acceptOutcome: function(candidateId){
            if (!remote.canvasId) return Promise.reject(new Error("no working canvas is open"));
            return fetch("/api/beginner/studio/canvases/" + encodeURIComponent(remote.canvasId) + "/series/outcomes/" +
              encodeURIComponent(candidateId) + "/accept", {method:"POST", headers:{"Content-Type":"application/json"},
              body:JSON.stringify({})}).then(apiJson);
          }
        },
        // The working Architecture's open questions as its owner records them (read-only, from the same canvas).
        getArchitectureQuestions: function(){
          if (!remote.canvasId) return Promise.reject(new Error("no working canvas is open"));
          return fetch("/api/beginner/studio/canvases/" + encodeURIComponent(remote.canvasId) + "/architecture-questions",
            {cache: "no-store"}).then(apiJson);
        },
        // Opportunity discovery: explicit, advisory, and written only through the discovery owner.
        getDiscoveries: function(){
          if (!remote.canvasId) return Promise.reject(new Error("no working canvas is open"));
          return fetch("/api/beginner/studio/canvases/" + encodeURIComponent(remote.canvasId) + "/architecture/discovery",
            {cache: "no-store"}).then(apiJson);
        },
        prepareDiscovery: function(goal, bookNumber){
          if (!remote.canvasId) return Promise.reject(new Error("no working canvas is open"));
          var payload={goal:goal||null};
          if(bookNumber!=null)payload.book_number=bookNumber;
          return fetch("/api/beginner/studio/canvases/" + encodeURIComponent(remote.canvasId) + "/architecture/discovery/prepare",
            {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(payload)}).then(apiJson);
        },
        completeDiscovery: function(response){
          if (!remote.canvasId) return Promise.reject(new Error("no working canvas is open"));
          return fetch("/api/beginner/studio/canvases/" + encodeURIComponent(remote.canvasId) + "/architecture/discovery/host-agent-response",
            {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(response)}).then(apiJson);
        },
        decideDiscovery: function(requestSha, possibilityId, decision, reason){
          if (!remote.canvasId) return Promise.reject(new Error("no working canvas is open"));
          return fetch("/api/beginner/studio/canvases/" + encodeURIComponent(remote.canvasId) + "/architecture/discovery/decision",
            {method: "POST", headers: {"Content-Type": "application/json"},
             body: JSON.stringify({request_sha256: requestSha, possibility_id: possibilityId, decision: decision, reason: reason || null})}).then(apiJson);
        },
        getCanvasId: function(){ return remote.canvasId; },
        // One working Book's revision lifecycle, run by its own owner. Every result names the canvas it
        // came from, so a late answer is never shown in another canvas. Only prepare, a pasted response and
        // apply write, and each only through the Working Book owner.
        books: atelierBookCalls(),
        // Creative unfolding stays a separate, author-governed workflow.
        onUnfold: function(concept){
          if (!candidateNode(concept.nodeId)) return;
          state.fullArchitectureDisplay = "focus"; state.atelierInspector = false;
          chooseCandidate(concept.nodeId); render(); rememberFocus();
          status("Focused Unfolding opened for “" + concept.title + "”. Suggestions stay provisional until you adopt one.");
        }
      });
    } catch (error) { atelierController = null; status("Atelier study unavailable: " + error.message); }
  }
  function atelierBookCalls() {
    function url(n, tail) {
      return "/api/beginner/studio/canvases/" + encodeURIComponent(remote.canvasId) + "/books/" + n + (tail || "");
    }
    function tagged(canvasId, call) {
      return call.then(function (data) { return {canvasId: canvasId, data: data}; },
        function (error) { error.canvasId = canvasId; throw error; });
    }
    function post(n, action, body) {
      var canvasId = remote.canvasId;
      return tagged(canvasId, fetch(url(n, "/" + action), {method: "POST", headers: {"Content-Type": "application/json"},
        body: JSON.stringify(body)}).then(apiJson));
    }
    function postAfterCanvasSave(n, action, body) {
      var canvasId = remote.canvasId;
      if (!remote.ready || remote.failed) return Promise.reject(new Error("Save the working canvas before preparing a Book request."));
      if (!(action === "develop" || action === "prepare")) return Promise.reject(new Error("unsupported Book action"));
      if (!$("scene-panel").hidden) captureScene();
      if (remote.timer !== null) { clearTimeout(remote.timer); remote.timer = null; queueSave(); }
      else if (hasUnsavedChanges()) queueSave();
      return tagged(canvasId, Promise.resolve(remote.queue).then(function () {
        if (remote.failed) throw new Error("The working canvas did not save; no Book request was prepared.");
        if (remote.canvasId !== canvasId) throw new Error("The working canvas changed; no Book request was prepared.");
        return fetch(url(n, "/" + action), {method: "POST", headers: {"Content-Type": "application/json"},
          body: JSON.stringify(body)}).then(apiJson);
      }));
    }
    return {
      read: function (n) {
        if (!remote.canvasId) return Promise.reject(new Error("no working canvas is open"));
        return tagged(remote.canvasId, fetch(url(n), {cache: "no-store"}).then(apiJson));
      },
      scope: function (n, targets) {
        return tagged(remote.canvasId, fetch(url(n, "/scope?targets=" + encodeURIComponent(targets.join(","))),
          {cache: "no-store"}).then(apiJson));
      },
      // The Book's source and the Story Vision are canvas items: save them first, as an Architecture request does.
      prepare: function (n, body) {
        return postAfterCanvasSave(n, "prepare", body);
      },
      develop: function (n, body) { return postAfterCanvasSave(n, "develop", body); },
      complete: function (n, response) { return post(n, "host-agent-response", response); },
      apply: function (n, sha) { return post(n, "apply", {request_sha256: sha}); }
    };
  }
  /* Atelier → Studio creative workflow → Atelier. The atlas keeps its place throughout; the return
     control appears beside the coding-agent panel and the review only when the request came from it. */
  function developFromAtelier(request) {
    ensureCreativeGraph();
    if (!graphSelectionController || !creativePanel) {
      status("The coding-agent panel is unavailable for this Architecture."); return;
    }
    // One question, or a comparison of two or three: the first anchor replaces the selection, the others are appended.
    var anchors = request.anchors && request.anchors.length ? request.anchors : [request.anchor];
    try { anchors.forEach(function (anchor, index) { graphSelectionController.select(anchor, {append: index > 0}); }); }
    catch (error) {
      // A part-made selection is cleared, so no earlier anchor is left behind for a later ask.
      try { graphSelectionController.clear(); } catch (_) { /* nothing selected yet */ }
      status("That source is no longer recorded in the working Architecture: " + error.message); return;
    }
    // Book evidence comes only with a request that brings it; any other hand-off leaves none behind.
    if (creativePanel.setBookEvidence) creativePanel.setBookEvidence(request.bookEvidence || null);
    // A possibility taken from discovery travels with the investigation; it is never rebound to other questions.
    if (creativePanel.setDiscoveryOrigin) creativePanel.setDiscoveryOrigin(request.fromDiscovery || null);
    var operation = request.operation;
    try { creativePanel.setOperation(operation); }
    catch (_) { status("“" + operation + "” is not offered for this kind of source; nothing was prepared."); return; }
    // A question already sent belongs to its own request; an unsent draft is the author's and stays.
    var draft = creativePanel.getAuthorText ? creativePanel.getAuthorText() : "";
    if (draft && draft === state.creativeSentText) { creativePanel.setAuthorText(""); draft = ""; }
    // A suggested question (a hypothesis to investigate) fills an empty field only; it is never sent for the author.
    var suggestion = typeof request.draft === "string" && request.draft ? request.draft : "";
    // An earlier suggestion the author left untouched is not their draft; it names another source.
    if (draft && draft === state.atelierSuggestion) { creativePanel.setAuthorText(""); draft = ""; }
    var keptDraft = !!(suggestion && draft);
    state.atelierSuggestion = suggestion && !draft ? suggestion : null;
    if (suggestion && !draft && creativePanel.setAuthorText) creativePanel.setAuthorText(suggestion);
    state.atelierAsk = {conceptId: request.conceptId, title: request.title, subject: request.subject,
      operation: operation, requestSha: state.architectureRequestSha, key: anchorsKey(anchors), anchorCount: anchors.length};
    var disclosure = $("architecture-creative-graph");
    disclosure.hidden = false; disclosure.open = true;
    syncAtelierReturn();
    // The disclosure's top holds the way back; the question field is in view below it. With Book evidence the
    // evidence and the question are what the author needs to see, so they come first on any screen.
    var evidenceBox = request.bookEvidence && $("architecture-creative-agent-panel").querySelector(".creative-book-evidence");
    openAtelierDesk(anchors.length > 1 ? "Your comparison of " + anchors.length + " open questions" :
      "Your question about “" + request.title + "”");
    (evidenceBox || disclosure).scrollIntoView({block: "nearest"});
    var field = $("architecture-creative-agent-panel").querySelector("textarea");
    if (field) field.focus({preventScroll: true});
    if (field && suggestion && !keptDraft) field.dispatchEvent(new Event("input", {bubbles: true}));
    status((anchors.length > 1 ? "Anchored on " + anchors.length + " open questions, compared as recorded" :
      "Anchored on “" + request.title + "” (" + request.subject.charAt(0).toLowerCase() + request.subject.slice(1) + ")") +
      (request.bookEvidence ? ", with Book " + request.bookEvidence.book_number + "’s element as Book evidence" : "") + ". " +
      (keptDraft ? "Your unsent draft was kept, so the suggested question was not added. " :
        request.bookEvidence ? "Your question is in the field to edit. “Ask coding agent” prepares a request you copy to your agent; nothing runs. " :
        suggestion ? "A suggested question is in the field for you to edit; nothing is sent until you send it. " :
        "Write your question or the change you want; ") + "The atlas keeps your place.");
    renderAtelierStudy();
  }
  function anchorsKey(anchors) {
    return JSON.stringify((anchors || []).map(function (a) {
      return [a.kind, a.id, a.field || null, Number.isInteger(a.index) ? a.index : null,
        a.reference ? [a.reference.field, a.reference.target_kind, a.reference.target_id] : null];
    }));
  }
  function atelierAbout(sent) {
    var ask = state.atelierAsk;
    return ask && sent && sent.key && sent.key === ask.key && sent.sha === state.architectureRequestSha
      ? (ask.anchorCount > 1 ? " about these " + ask.anchorCount + " open questions" : " about “" + ask.title + "”") : "";
  }
  function atelierWorkingState() {
    var st = state.architectureSourceStatus;
    var sent = state.architectureRequestIntent;
    if (state.architectureReview) return {kind: "review",
      text: "A proposed revision" + atelierAbout(sent) + " is ready for your review. The working Architecture is unchanged until you apply it.",
      action: "Review the proposed revision"};
    if (st === "awaiting_host_agent") return {kind: "awaiting",
      text: (sent && sent.revision ? "A revision request" + atelierAbout(sent) : "A request to your coding agent") +
        " is waiting for your coding agent. Nothing has changed.",
      action: "Show the request"};
    var inquiry = state.atelierInquiryStatus;
    if (inquiry === "awaiting_host_agent") return {kind: "inquiry",
      text: "A question" + atelierAbout(state.atelierSentInquiry) + " is waiting for your coding agent.",
      action: "Show the question"};
    if (inquiry === "ready") return {kind: "answer",
      text: "Your coding agent answered a question" + atelierAbout(state.atelierSentInquiry) +
        ". Its answer is an interpretation, not a change to the Architecture.",
      action: "Read the answer"};
    return null;
  }
  function showAtelierWorking(kind) {
    var target = kind === "review" ? $("architecture-review") :
      kind === "awaiting" ? $("architecture-handoff") : $("architecture-creative-agent-panel");
    if (kind === "awaiting") $("architecture-handoff").open = true;
    if (kind === "inquiry" || kind === "answer") { $("architecture-creative-graph").open = true; }
    syncAtelierReturn();
    if (target && !target.hidden) {
      var title = kind === "review" ? "Revision review" : kind === "awaiting" ? "Request for your coding agent" :
        kind === "answer" ? "Your coding agent’s answer" : "Your question to the coding agent";
      openAtelierDesk(title, {moveFocus: true, reveal: target});
    }
  }
  function syncAtelierReturn() {
    var on = !!(atelierController && state.atelierAsk && !$("studio-atelier").hidden);
    ["architecture-creative-graph", "architecture-review"].forEach(function (id) {
      var host = $(id); if (!host) return;
      var button = host.querySelector(".atelier-return");
      if (!button) {
        button = document.createElement("button"); button.type = "button"; button.className = "atelier-return";
        button.addEventListener("click", function () { if (atelierController) atelierController.returnFocus(); });
        // Directly after the section's own heading (a summary or strong), never inside a nested disclosure.
        var after = host.querySelector(":scope > summary") || host.querySelector(":scope > strong");
        if (after) after.after(button); else host.prepend(button);
      }
      button.hidden = !on;
      button.textContent = on ? "↑ Back to the atlas · " + state.atelierAsk.title : "";
    });
  }
  // Without a working study the Studio keeps its ordinary default.
  if (!atelierController && state.fullArchitectureDisplay === "atelier") state.fullArchitectureDisplay = "focus";
  $("studio-mode-atelier").hidden = !atelierController;
  $("studio-mode-atelier").addEventListener("click", function(){
    var edit=$("unfolding-author-edit"),item=state.unfoldingFocus&&state.items.find(function(i){return i.id===state.unfoldingFocus.id;});
    if(item&&!edit.hidden && (($("unfolding-edit-title")&&$("unfolding-edit-title").value!==item.title) ||
      ($("unfolding-edit-content")&&$("unfolding-edit-content").value!==item.content))) {
      status("Save working edits before opening the Atelier study.");return;
    }
    state.fullArchitectureDisplay = "atelier"; state.atelierInspector = false; render(); rememberFocus();
  });
  $("studio-load-genre-evidence").addEventListener("click",function(){
    // Deliberately explicit, read-only request: no paid model call or story edit.
    var canvasId=remote.canvasId,sha=state.architectureRequestSha;
    if (!remote.ready || !canvasId || !sha) {
      status("Develop an architecture proposal before inspecting available genre knowledge.");return;
    }
    var button=$("studio-load-genre-evidence");
    button.disabled=true;
    fetch("/api/beginner/studio/canvases/" + encodeURIComponent(canvasId) +
      "/architecture/full-evidence").then(apiJson).then(function(packet){
      if (canvasId!==remote.canvasId || sha!==state.architectureRequestSha ||
          packet.canvas_id!==canvasId || packet.candidate_request_sha256!==sha ||
          packet.source_status!=="ready") {
        status("Genre source response was stale or unavailable; working canvas unchanged.");return;
      }
      state.fullArchitectureEvidence={canvasId:canvasId,requestSha:sha,
        legacyEvidence:Array.isArray(packet.legacyEvidence)?packet.legacyEvidence:[]};
      render();
      status("Read-only genre sources loaded: "+state.fullArchitectureEvidence.legacyEvidence.length+
        " authored legacy contract(s). Unavailable versioned Genre Packs remain unknown.");
    }).catch(function(error){
      status("Could not read genre evidence: "+error.message+". Working canvas unchanged.");
    }).finally(function(){button.disabled=false;});
  });
  $("studio-mode-focus").addEventListener("click",function(){fullArchitectureController && fullArchitectureController.render();state.fullArchitectureDisplay="focus";state.atelierInspector=false;render();rememberFocus();});
  $("studio-mode-full").addEventListener("click",function(){
    var edit=$("unfolding-author-edit"),item=state.unfoldingFocus&&state.items.find(function(i){return i.id===state.unfoldingFocus.id;});
    if(item&&!edit.hidden && (($("unfolding-edit-title")&&$("unfolding-edit-title").value!==item.title) ||
      ($("unfolding-edit-content")&&$("unfolding-edit-content").value!==item.content))) {
      status("Save working edits before opening Full Architecture.");return;
    }
    state.fullArchitectureDisplay="full";render();rememberFocus();
  });
  $("unfolding-create").addEventListener("click",createUnfoldingAnchor);
  $("unfolding-more").addEventListener("click",function(){unfoldingController.more();});
  $("start").addEventListener("click", function () {
    if (state.workspace === "architecture") requestArchitecture("");
    else newItem("note");
  });
  $("vision-text").addEventListener("input", updateVision);
  $("vision-save").addEventListener("click", function () {
    var savedText = $("vision-text").value, canvasId = remote.canvasId;
    updateVision();
    if (remote.timer !== null) { clearTimeout(remote.timer); remote.timer = null; queueSave(); }
    // Do not collapse unsaved text if persistence failed or new edits arrived.
    Promise.resolve(remote.queue).then(function () {
      var currentVision = visionItem();
      if (!remote.ready || remote.failed || remote.canvasId !== canvasId ||
          (currentVision ? currentVision.content : "") !== savedText) return;
      refreshGenreKnowledge(savedText);
      if (!currentVision || !currentVision.content.trim()) return;
      showVision();
      $("vision-disclosure").open = false;
    });
  });
  $("vision-write").addEventListener("click", function () {
    switchWorkspace("realization"); $("write-shortcut").click();
  });
  $("workspace-architecture").addEventListener("click", function () { switchWorkspace("architecture"); });
  $("workspace-realization").addEventListener("click", function () { switchWorkspace("realization"); });
  $("architecture-realization-continue").addEventListener("click", function () {
    if (!candidateNode(state.selectedCandidate)) return;
    switchWorkspace("realization");
  });
  Array.prototype.forEach.call(document.querySelectorAll("[data-architecture-facet]"), function (button) {
    button.addEventListener("click", function () {
      state.facetHistory = []; state.facetSelection = null; state.selectedCandidate = null;
      state.explanationArrival = null; state.explanationInspectRequested = false;
      state.architectureFacet = button.dataset.architectureFacet;
      state.view = state.architectureFacet === "timeline" ? "genre_timeline" : "architecture";
      $("layer-view").value = state.view; render(); rememberFocus();
    });
  });
  $("architecture-facet-back").addEventListener("click", function () { restoreFacetHistory(state.facetHistory.length-1); });
  $("architecture-develop").addEventListener("click", function () { pageArchitectureRequest = true; requestArchitecture(""); });
  $("architecture-refresh").addEventListener("click", function () { pageArchitectureRequest = true; checkArchitectureResult(); });
  $("architecture-revise").addEventListener("click", function () {
    var intent = $("architecture-instruction").value.trim();
    if (!intent) { $("architecture-status").textContent = "Describe the desired revision first."; return; }
    pageArchitectureRequest = true;
    requestArchitecture(intent);
  });
  $("architecture-complete").addEventListener("click", function () { pageArchitectureRequest = true; submitArchitecture(); });
  $("architecture-copy-message").addEventListener("click", function () {
    var message = $("architecture-agent-message");
    function selectIt() { message.focus(); message.select(); status("The message is selected; copy it with your keyboard."); }
    try {
      navigator.clipboard.writeText(message.value).then(function () { status("Message copied. Give it to your coding agent."); }, selectIt);
    } catch (error) { selectIt(); }
  });
  $("realization-develop").addEventListener("click", function () { requestRealization(""); });
  $("realization-refresh").addEventListener("click", checkRealizationResult);
  $("realization-copy-message").addEventListener("click", function () {
    var message = $("realization-agent-message");
    function selectIt() { message.focus(); message.select(); status("The message is selected; copy it with your keyboard."); }
    try {
      navigator.clipboard.writeText(message.value).then(function () { status("Message copied. Give it to your coding agent."); }, selectIt);
    } catch (error) { selectIt(); }
  });
  $("realization-revise").addEventListener("click", function () {
    var instruction = $("realization-instruction").value.trim();
    if (!instruction) { $("realization-status").textContent = "Describe the desired change first."; return; }
    requestRealization(instruction);
  });
  $("realization-complete").addEventListener("click", submitRealization);
  $("realization-apply").addEventListener("click", applyRealizationReview);
  $("realization-copy").addEventListener("click", copyRealization);
  $("realization-inspect").addEventListener("click", inspectRealizationPurpose);
  $("realization-feedback").addEventListener("click", proposeArchitectureFromRealization);
  $("architecture-apply").addEventListener("click", applyReviewedArchitecture);
  $("candidate-copy").addEventListener("click", copyCandidate);
  $("candidate-focus").addEventListener("click", focusRelatedArchitecture);
  $("architecture-clear-focus").addEventListener("click", showWholeArchitecture);
  $("architecture-scope").addEventListener("change", function () {
    state.architectureFocus = this.value; state.architectureCenter = null;
    if (candidateNode(state.selectedCandidate) && !candidateVisible(candidateNode(state.selectedCandidate)))
      state.selectedCandidate = null;
    render(); rememberFocus();
  });
  $("fit").addEventListener("click", fit);
  $("connect-shortcut").addEventListener("click", function () {
    if (!selected()) { status("Select a working idea to connect first."); return; }
    if (!$("scene-panel").hidden) sceneSave();
    $("target").focus();
    if ($("connect").disabled) status("Create another working item before connecting ideas.");
  });
  $("write-shortcut").addEventListener("click", function () {
    if (!remote.ready || remote.failed) { status("Working canvas is unavailable; cannot open a new scene."); return; }
    if (!$("scene-panel").hidden) { $("scene-text").focus(); return; }
    if (!selected() || selected().kind !== "scene") newItem("scene");
    sceneOpen();
  });
  $("arrange-group").addEventListener("click", arrangeVisible);
  $("group-filter").addEventListener("change", function () {
    pauseWriting();
    state.focusGroup = this.value;
    if (selected() && !visibleWorking(selected())) state.selected = null;
    render(); rememberFocus();
  });
  $("find-nodes").addEventListener("input", render);
  $("show-evidence").addEventListener("click", loadEvidence);
  $("relationship-chapter").addEventListener("change", function () { render(); status(this.value ? "Showing relationships with recorded changes in " + this.value + ". Current relation values are not historical snapshots." : "Showing all declared relationships."); });
  $("show-book").addEventListener("click", loadBook);
  $("book-open-chapter").addEventListener("click", function () {
    var node = state.derived && state.derived.nodes.find(function (entry) { return entry.id === state.selectedDerived; });
    var match = node && node.kind === "chapter" && /^book:chapter:([1-9][0-9]*)$/.exec(node.id);
    if (!match) return;
    window.location.assign("/beginner.html?chapter=" + encodeURIComponent(match[1]));
  });
  $("preview-impact").addEventListener("click", previewImpact);
  $("layer-view").addEventListener("change", function () {
    state.view = this.value;
    state.workspace = ["architecture", "genre_timeline"].includes(state.view) ? "architecture" : "realization";
    if (state.workspace === "realization") state.lastRealizationView = state.view;
    else { state.architectureFacet = state.view === "genre_timeline" ? "timeline" : "overview"; state.facetSelection = null; }
    if (this.value === "book" && !$("book-heading").textContent.startsWith("Chapter")) loadBook();
    else render();
    rememberFocus();
  });
  $("zoom").addEventListener("input", function () { state.zoom = Number(this.value) / 100; transform(); scheduleSave(); });
  $("save").addEventListener("click", saveCurrent);
  ["title", "kind", "content", "group"].forEach(function (id) {
    $(id).addEventListener("input", captureInspectorFields);
    $(id).addEventListener("change", captureInspectorFields);
  });
  $("connect").addEventListener("click", connect);
  $("write").addEventListener("click", sceneOpen);
  $("close-scene").addEventListener("click", sceneSave);
  $("return-to-writing").addEventListener("click", returnToWriting);
  // A double-clicked Return to Writing must not hand its second click to the editor that replaced it,
  // where it would blur the restored prose or press an editor button such as Return to canvas. Only that
  // continuation is absorbed: a multi-click at the same spot within the platform double-click interval.
  ["mousedown", "click"].forEach(function (type) {
    $("scene-panel").addEventListener(type, function (event) {
      var origin = state.writingReturnClick;
      if (origin && event.detail > 1 && performance.now() - origin.at < 600 &&
          Math.abs(event.clientX - origin.x) < 6 && Math.abs(event.clientY - origin.y) < 6) {
        event.preventDefault(); event.stopPropagation();
      }
    }, true);
  });
  $("scene-explore-architecture").addEventListener("click", exploreArchitecture);
  $("expand-scene").addEventListener("click", function () {
    var expanded = !$("scene-panel").classList.contains("expanded");
    $("scene-panel").classList.toggle("expanded", expanded);
    $("expand-scene").textContent = expanded ? "Split view" : "Focus writing";
    $("expand-scene").setAttribute("aria-pressed", String(expanded));
    rememberFocus();
  });
  ["scene-premise", "scene-intent", "scene-reader-experience"].forEach(function (field) {
    $(field).addEventListener("input", function () {
      var item = selected();
      if (item && item.kind === "scene" && item.quick_draft_session_id) {
        $("generation-status").textContent =
          "These scene inputs may differ from your linked Quick Draft. Check its original request or explicitly request a new draft.";
      }
    });
  });
  $("use-vision-as-premise").addEventListener("click", function () {
    var item = selected(), vision = visionItem();
    if (!item || item.kind !== "scene") return;
    var authored = vision && vision.content;
    if (!authored || !authored.trim()) {
      $("generation-status").textContent = "No saved Story Vision to copy. Write a premise yourself."; return;
    }
    if (authored.length > 4000) {
      $("generation-status").textContent = "Story Vision is longer than the 4,000-character premise field. Choose the relevant passage manually."; return;
    }
    if ($("scene-premise").value.trim()) {
      $("generation-status").textContent = "This scene already has a premise. Clear it before copying Story Vision; your edits were preserved."; return;
    }
    $("scene-premise").value = authored;
    captureScene(); scheduleSave(); rememberFocus();
    $("generation-status").textContent = "Copied your Story Vision verbatim into an editable premise. Check that it really describes your story before requesting Quick Draft.";
  });
  $("use-scene-as-intent").addEventListener("click", function () {
    var item = selected();
    if (!item || item.kind !== "scene" || !$("scene-text").value.trim()) {
      $("generation-status").textContent = "Write some scene notes first, then use them as editable intent."; return;
    }
    var notes = $("scene-text").value.trim();
    // Source annotations copied with a Realization proposal are not scene intent.
    // Never silently strip authored text or send provenance to Quick Draft.
    if (item.group === "Story Realization" &&
        /\nOrigin: working realization (?:[a-f0-9]{64}|unknown)\/[a-z][a-z0-9_-]*\. Not accepted story\.$/.test(notes)) {
      $("generation-status").textContent = "Working notes contain a provenance footer. Edit the clean scene intent above, or remove the footer before copying all notes.";
      return;
    }
    if (notes.length > 4000) {
      $("generation-status").textContent = "Scene notes are longer than the 4,000-character intent field. Select the relevant passage manually."; return;
    }
    $("scene-intent").value = notes;
    captureScene(); scheduleSave(); rememberFocus();
    $("generation-status").textContent = "Copied working scene notes as editable generation intent. Review before requesting.";
  });
  $("save-scene").addEventListener("click", sceneSave);
  $("generate-scene").addEventListener("click", generateScene);
  $("refresh-draft").addEventListener("click", refreshDraft);
  $("use-generated").addEventListener("click", useGenerated);
  ["scene-premise", "scene-intent", "scene-reader-experience", "scene-text"].forEach(function (id) {
    $(id).addEventListener("input", function () { captureScene(); scheduleSave(); rememberFocus(); });
  });
  ["scene-text", "content"].forEach(function (id) {
    $(id).addEventListener("keyup", rememberFocus);
    $(id).addEventListener("click", rememberFocus);
  });
  $("download").addEventListener("click", exportCanvas);
  $("import").addEventListener("change", importCanvas);
  $("remove").addEventListener("click", removeCurrent);
  $("retry-save").addEventListener("click", retrySave);
  $("restore-deleted").addEventListener("click", restoreDeleted);
  $("viewport").addEventListener("keydown", function (event) {
    if (event.target !== this) return;
    var moves = { ArrowLeft: [50, 0], ArrowRight: [-50, 0], ArrowUp: [0, 50], ArrowDown: [0, -50] };
    if (!moves[event.key]) return;
    event.preventDefault(); state.panX += moves[event.key][0]; state.panY += moves[event.key][1];
    transform(); scheduleSave();
  });
  $("viewport").addEventListener("pointerdown", function (event) {
    if (event.target !== this && event.target !== $("nodes") && event.target !== $("world")) return;
    if (event.button !== 0) return;
    var startX = event.clientX, startY = event.clientY, baseX = state.panX, baseY = state.panY;
    this.setPointerCapture(event.pointerId);
    function move(e) { state.panX = baseX + e.clientX - startX; state.panY = baseY + e.clientY - startY; transform(); }
    function finish() { $("viewport").removeEventListener("pointermove", move); $("viewport").removeEventListener("pointerup", finish); $("viewport").removeEventListener("pointercancel", finish); scheduleSave(); }
    this.addEventListener("pointermove", move); this.addEventListener("pointerup", finish); this.addEventListener("pointercancel", finish);
  });
  $("layer-view").value = state.view;
  render();
  var workspaceId = new URLSearchParams(window.location.search).get("workspace") || "";
  $("evidence-workspace").value = workspaceId;
  if (workspaceId) {
    var returnLink = $("studio-workspace-return");
    returnLink.href = "/index.html?workspace=" + encodeURIComponent(workspaceId);
    returnLink.textContent = "Return to this Auteur workspace";
  } else {
    var canvasId = new URLSearchParams(window.location.search).get("canvas") || "";
    if (canvasId) {
      var visionLink = $("studio-workspace-return");
      visionLink.href = "/index.html?studio_canvas=" + encodeURIComponent(canvasId);
      visionLink.textContent = "Continue this Story Vision in Auteur";
    }
  }
  openRemote();
}());

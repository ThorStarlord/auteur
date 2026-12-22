/* Beginner Workspace browser (Task 7): presentation-only client.
 *
 * Talks only to the Task 6 local JSON API:
 * - GET  /api/beginner/workspaces/<workspace_id>          (projection read)
 * - POST /api/beginner/workspaces/<workspace_id>/commands/select   (autosave)
 * - POST /api/beginner/workspaces/<workspace_id>/commands/continue (advance)
 *
 * Holds no narrative rules: every question, option, recommendation, warning,
 * and piece of evidence is rendered verbatim from the server projection.
 * Selecting an option autosaves and keeps the current card visible. The
 * step-by-step path still advances through explicit Continue actions, while
 * the default Beginner path may bundle reversible planning steps behind one
 * clearly labelled author action.
 */

(function () {
  "use strict";

  var state = {
    workspaceId: null,
    studioCanvasId: null,
    studioCanvasSnapshot: null,
    studioArchitectureSnapshot: null,
    sessionVersion: 0,
    currentCardId: null,
    commandCounter: 0,
    pendingSelect: false,
    inspectorOpen: false,
    activeLensId: null,
    currentProjection: null,
    structureCustomize: false,
    continuationCustomize: false,
    quickDraftSessionId: null,
    quickDraftPremise: "",
    quickDraftFirstScene: "",
    quickDraftReaderExperience: "",
    quickDraftDiscoveries: [],
    quickDraftDiscoveriesVisible: false,
    quickDraftDirty: false,
    quickDraftPending: false,
    quickDraftPollTimer: null,
    quickDraftPollAttempts: 0,
    quickDraftPollGeneration: 0,
    chapterAgentHandoff: null,
    sourceDiscoveryHandoff: null,
    sourceOutlineHandoff: null,
    sceneRealization: null,
    sceneRealizationRequest: null,
  };

  function $(id) {
    return document.getElementById(id);
  }

  function stageLabel(stage) {
    return stage === "discover" ? "Direction" :
      (stage === "story_identity" ? "Story core" : "Story shape");
  }

  function milestoneLabel(milestoneId) {
    return milestoneId === "story_direction" ? "Direction" :
      (milestoneId === "story_identity" ? "Story core" : "Story shape");
  }

  function escapeHtml(value) {
    return String(value == null ? "" : value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function nextCommandId(kind) {
    state.commandCounter += 1;
    return kind + "-" + Date.now().toString(36) + "-" + state.commandCounter;
  }

  function apiUrl(path) {
    return path;
  }

  function readJson(response) {
    return response.json().then(function (body) {
      if (!response.ok) {
        var message = body && body.error ? body.error : "Request failed (" + response.status + ")";
        throw new Error(message);
      }
      return body;
    });
  }

  function setStatus(message) {
    $("status-line").textContent = message;
  }

  function setSaveFeedback(message) {
    $("save-feedback").textContent = message;
  }

  function showHome() {
    clearQuickDraftPoll();
    state.quickDraftPending = false;
    $("home-surface").hidden = false;
    $("app-shell").hidden = true;
    $("nav-toggle").hidden = true;
    $("home-button").hidden = true;
    $("studio-button").hidden = true;
    $("workspace-meta").textContent = "";
    state.currentProjection = null;
    state.activeLensId = null;
    state.sceneRealization = null;
    state.sceneRealizationRequest = null;
    state.structureCustomize = false;
    state.continuationCustomize = false;
    if (!currentQuickDraftFromQuery()) {
      $("quick-draft-result").hidden = true;
      state.quickDraftSessionId = null;
      state.quickDraftDiscoveries = [];
      state.quickDraftDiscoveriesVisible = false;
      state.quickDraftDirty = false;
    }
  }

  function showWorkspace() {
    clearQuickDraftPoll();
    state.quickDraftPending = false;
    $("home-surface").hidden = true;
    $("app-shell").hidden = false;
    $("nav-toggle").hidden = false;
    $("home-button").hidden = false;
    updateStudioButton();
  }

  function updateStudioButton() {
    var studioButton = $("studio-button");
    if (!state.workspaceId) {
      studioButton.hidden = true;
      return;
    }
    var canvasId = state.studioCanvasId || state.workspaceId;
    studioButton.href = "/studio.html?canvas=" + encodeURIComponent(canvasId) +
      "&workspace=" + encodeURIComponent(state.workspaceId);
    studioButton.hidden = false;
  }

  function updateWorkspaceUrl(workspaceId, studioCanvasId) {
    var url = new URL(window.location.href);
    url.searchParams.delete("studio_canvas");
    if (workspaceId) {
      url.searchParams.set("workspace", workspaceId);
      url.searchParams.delete("quick_draft");
      if (studioCanvasId && studioCanvasId !== workspaceId) {
        url.searchParams.set("studio_canvas", studioCanvasId);
      }
    } else {
      url.searchParams.delete("workspace");
    }
    window.history.pushState({}, "", url.pathname + url.search);
  }

  function updateQuickDraftUrl(sessionId) {
    var url = new URL(window.location.href);
    url.searchParams.delete("workspace");
    if (sessionId) url.searchParams.set("quick_draft", sessionId);
    else url.searchParams.delete("quick_draft");
    window.history.pushState({}, "", url.pathname + url.search);
  }

  function openWorkspace(workspaceId, updateUrl, sourceCanvasId) {
    if (!workspaceId) return;
    if (sourceCanvasId) {
      state.studioCanvasId = sourceCanvasId;
    } else if (state.studioCanvasId && state.studioCanvasId !== workspaceId) {
      state.studioCanvasId = null;
    }
    state.workspaceId = workspaceId;
    state.chapterAgentHandoff = null;
    state.sourceDiscoveryHandoff = null;
    state.sourceOutlineHandoff = null;
    state.sceneRealization = null;
    state.sceneRealizationRequest = null;
    state.activeLensId = null;
    state.structureCustomize = false;
    state.continuationCustomize = false;
    $("workspace-id").value = workspaceId;
    if (updateUrl !== false) updateWorkspaceUrl(workspaceId, state.studioCanvasId);
    return loadProjection();
  }

  function renderRecentStories(payload) {
    var container = $("recent-stories-list");
    var workspaces = (payload && payload.workspaces) || [];
    if (!workspaces.length) {
      container.innerHTML = '<p class="muted">No stories yet. Start with an idea above.</p>';
      return;
    }
    container.innerHTML = workspaces.map(function (item) {
      var milestones = (item.accepted_milestones || []).length;
      return '<article class="recent-story-card">' +
        '<div><h3>' + escapeHtml(item.title) + '</h3>' +
        '<p>' + escapeHtml(item.premise_preview) + '</p>' +
        '<p class="hint">' + escapeHtml(String(milestones)) + ' accepted milestone(s)</p></div>' +
        '<button type="button" data-open-workspace="' + escapeHtml(item.workspace_id) + '">Continue →</button>' +
        '</article>';
    }).join("");
    Array.prototype.forEach.call(container.querySelectorAll("[data-open-workspace]"), function (button) {
      button.addEventListener("click", function () {
        openWorkspace(button.getAttribute("data-open-workspace"));
      });
    });
  }

  function loadRecentStories() {
    $("home-status").textContent = "Loading your stories…";
    return fetch("/api/beginner/workspaces", { headers: { Accept: "application/json" } })
      .then(readJson)
      .then(function (payload) {
        renderRecentStories(payload);
        $("home-status").textContent = "";
        return payload;
      })
      .catch(function (error) {
        $("home-status").textContent = "Could not load recent stories: " + error.message;
        return null;
      });
  }

  function renderQuickDraftDiscoveries(items) {
    var container = $("quick-draft-discoveries");
    var discoveries = items || [];
    state.quickDraftDiscoveries = discoveries;
    if (!discoveries.length) {
      container.innerHTML = '<p class="muted">No obvious new elements yet. Keep writing.</p>';
      return;
    }
    container.innerHTML =
      '<h4>What should Auteur remember when you shape the story?</h4>' +
      discoveries.map(function (item, index) {
        return '<article class="discovery-chip"><strong>' +
          escapeHtml(item.label || "New story element") +
          '</strong><p>' + escapeHtml(item.value || "") + "</p>" +
          '<label><input type="checkbox" data-remember-discovery="' + String(index) +
          '"> Carry this idea into story shaping</label></article>';
      }).join("") +
      '<p class="hint">Nothing is selected automatically. These are working observations, not accepted story facts.</p>';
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
  function clearQuickDraftPoll() {
    // A completed GET may resolve after navigation; invalidate it as well as timers.
    state.quickDraftPollGeneration += 1;
    if (state.quickDraftPollTimer !== null) {
      window.clearTimeout(state.quickDraftPollTimer);
      state.quickDraftPollTimer = null;
    }
  }

  function quickDraftHostInstructions(sessionId) {
    var path = $("quick-draft-handoff-file").textContent;
    var sha = $("quick-draft-handoff-sha").textContent;
    if (!state.quickDraftPending ||
        path !== ".auteur/quick_draft/" + sessionId + "/host_agent_request.json" ||
        !/^[a-f0-9]{64}$/.test(sha)) return "";
    return "In the currently open Auteur project, complete the existing host-agent " +
      "Quick Draft request at " + path + ".\n" +
      "Expected request SHA-256 identifier: " + sha + ".\n\n" +
      "1. Read the staged request using auteur.host_agent.load_host_agent_request. " +
      "Verify its request_sha256 matches the identifier above; do not create a new session.\n" +
      "2. Use the current coding-agent model to write one scene following the exact " +
      "request's system and user instructions. Do not switch to a paid provider.\n" +
      "3. Build the bound response with auteur.host_agent.build_host_agent_response " +
      "and complete via auteur.quick_draft.complete_quick_draft_host_agent_response " +
      "for session '" + sessionId + "'.\n" +
      "4. Leave the story provisional/Working; do not accept canon.\n" +
      "Return to the browser and choose 'Check for scene'.";
  }

  function scheduleQuickDraftPoll() {
    if (!state.quickDraftPending || !state.quickDraftSessionId ||
        state.quickDraftPollTimer !== null || state.quickDraftPollAttempts >= 12 ||
        document.hidden || $("home-surface").hidden) return;
    var sessionId = state.quickDraftSessionId;
    var generation = state.quickDraftPollGeneration;
    state.quickDraftPollTimer = window.setTimeout(function () {
      state.quickDraftPollTimer = null;
      if (generation !== state.quickDraftPollGeneration ||
          !state.quickDraftPending || state.quickDraftSessionId !== sessionId ||
          $("home-surface").hidden || document.hidden) return;
      state.quickDraftPollAttempts += 1;
      fetch("/api/beginner/quick-draft/" + encodeURIComponent(sessionId), {
        headers: { Accept: "application/json" }
      }).then(readJson).then(function (projection) {
        if (generation !== state.quickDraftPollGeneration ||
            !state.quickDraftPending || state.quickDraftSessionId !== sessionId ||
            $("home-surface").hidden || document.hidden) return;
        if (projection.session_id !== sessionId) {
          $("quick-draft-handoff-status").textContent =
            "Could not check this scene: response belongs to another session.";
          return;
        }
        if ((projection.draft || {}).status === "awaiting_host_agent") {
          if (state.quickDraftPollAttempts >= 12) {
            $("quick-draft-handoff-status").textContent =
              "Still waiting. Ask your coding agent to finish, then choose 'Check for scene'.";
          } else {
            scheduleQuickDraftPoll();
          }
        } else {
          $("home-status").textContent = "";
          renderQuickDraftProjection(projection);
        }
      }).catch(function (error) {
        if (generation !== state.quickDraftPollGeneration ||
            !state.quickDraftPending || state.quickDraftSessionId !== sessionId ||
            $("home-surface").hidden || document.hidden) return;
        $("quick-draft-handoff-status").textContent =
          "Could not check the scene: " + error.message + ". Try 'Check for scene' again.";
        scheduleQuickDraftPoll();
      });
    }, 5000);
  }

  function copyQuickDraftHandoff() {
    if (!state.quickDraftPending || !state.quickDraftSessionId) return;
    var instructions = quickDraftHostInstructions(state.quickDraftSessionId);
    if (!instructions) return;
    if (!navigator.clipboard || !navigator.clipboard.writeText) {
      $("quick-draft-handoff-status").textContent =
        "Clipboard unavailable. Select and copy the instructions shown above.";
      return;
    }
    return navigator.clipboard.writeText(instructions).then(function () {
      $("quick-draft-handoff-status").textContent =
        "Instructions copied. Give them to the coding agent working in this project.";
    }).catch(function () {
      $("quick-draft-handoff-status").textContent =
        "Clipboard unavailable. Select and copy the instructions shown above.";
    });
  }

  function checkQuickDraftResult() {
    if (!state.quickDraftPending || !state.quickDraftSessionId) return Promise.resolve(null);
    clearQuickDraftPoll();
    state.quickDraftPollAttempts = 0;
    var sessionId = state.quickDraftSessionId;
    var generation = state.quickDraftPollGeneration;
    $("quick-draft-handoff-status").textContent = "Checking for your working scene…";
    return loadQuickDraftSession(sessionId, generation).then(function (projection) {
      if (generation !== state.quickDraftPollGeneration ||
          !state.quickDraftPending || state.quickDraftSessionId !== sessionId ||
          $("home-surface").hidden || document.hidden) return projection;
      if (!projection) {
        $("quick-draft-handoff-status").textContent =
          "Could not check the scene. Try again.";
      } else if ((projection.draft || {}).status === "awaiting_host_agent") {
        $("quick-draft-handoff-status").textContent =
          "Still waiting. Ask your coding agent to finish, then choose 'Check for scene'.";
        scheduleQuickDraftPoll();
      }
      return projection;
    });
  }

  function renderQuickDraftProjection(projection) {
    if (!projection) return;
    if (state.quickDraftSessionId !== projection.session_id) {
      clearQuickDraftPoll();
      state.quickDraftPollAttempts = 0;
    }
    if (state.insightSession !== projection.session_id) $("draft-insight").value = "";
    if (state.insightSession !== projection.session_id) $("reading-question").value = "";
    resetReadings();
    state.insightSession = projection.session_id;
    state.quickDraftSessionId = projection.session_id;
    var inputs = (projection.scaffold || {}).inputs || {};
    state.completeStory = inputs.complete_story === true;
    state.quickDraftPremise = inputs.premise || state.quickDraftPremise;
    state.quickDraftFirstScene = inputs.first_scene_intent || state.quickDraftFirstScene;
    state.quickDraftReaderExperience = Object.prototype.hasOwnProperty.call(inputs, "reader_experience")
      ? inputs.reader_experience || ""
      : state.quickDraftReaderExperience;
    if (state.quickDraftPremise) $("new-story-premise").value = state.quickDraftPremise;
    if (state.quickDraftFirstScene) $("quick-draft-first-scene").value = state.quickDraftFirstScene;
    $("quick-draft-reader-experience").value = state.quickDraftReaderExperience;
    state.quickDraftDirty = false;
    $("quick-draft-result").hidden = false;
    $("quick-draft-editor").value = projection.draft_text || "";
    var draft = projection.draft || {};
    renderQuickDraftHandoff(projection);
    state.quickDraftPending = draft.status === "awaiting_host_agent" &&
      !$("quick-draft-handoff").hidden;
    $("quick-draft-host-controls").hidden = !state.quickDraftPending;
    if (state.quickDraftPending) {
      $("quick-draft-agent-instructions").textContent =
        quickDraftHostInstructions(state.quickDraftSessionId);
      scheduleQuickDraftPoll();
    } else {
      clearQuickDraftPoll();
      $("quick-draft-handoff-status").textContent = "";
    }
    var pending = draft.status === "awaiting_host_agent" || draft.status === "generating";
    $("quick-draft-editor").disabled = pending;
    $("quick-draft-save").disabled = pending;
    $("reading-panel").hidden = pending;
    $("quick-draft-discover").disabled = pending;
    $("quick-draft-shape").disabled = pending;
    var elapsed = typeof draft.elapsed_seconds === "number"
      ? " · " + draft.elapsed_seconds.toFixed(1) + "s to first draft"
      : "";
    if (pending) {
      $("quick-draft-meta").textContent =
        "Waiting for the active coding agent to return the working scene…";
    } else if (draft.status === "generation_failed") {
      $("quick-draft-meta").textContent =
        "Draft generation failed: " + String(draft.error || "unknown generation error");
    } else {
      $("quick-draft-meta").textContent =
        "Working scene" + elapsed + " · " + String(draft.edit_count || 0) + " edit(s)";
    }
    if (state.quickDraftDiscoveriesVisible) {
      renderQuickDraftDiscoveries(projection.discoveries || []);
    } else {
      $("quick-draft-discoveries").innerHTML =
        '<p class="muted">When you are ready, choose “What did we discover?” to see possible story material from the draft.</p>';
    }
    $("quick-draft-result").scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function startQuickDraft() {
    var premise = $("new-story-premise").value.trim();
    var firstScene = $("quick-draft-first-scene").value.trim();
    var readerExperience = $("quick-draft-reader-experience").value.trim();
    if (!premise) {
      $("home-status").textContent = "Add a story idea first.";
      return;
    }
    if (!firstScene) {
      $("home-status").textContent = "Tell Auteur what you want to happen in the first scene.";
      $("quick-draft-first-scene").focus();
      return;
    }
    clearQuickDraftPoll();
    state.quickDraftDiscoveriesVisible = false;
    state.quickDraftDiscoveries = [];
    state.quickDraftPremise = premise;
    state.quickDraftFirstScene = firstScene;
    state.quickDraftReaderExperience = readerExperience;
    $("home-status").textContent = "Writing your first scene…";
    return fetch("/api/beginner/quick-draft", {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({
        premise: premise,
        first_scene: firstScene,
        reader_experience: readerExperience,
      }),
    })
      .then(readJson)
      .then(function (projection) {
        $("home-status").textContent = "";
        updateQuickDraftUrl(projection.session_id);
        renderQuickDraftProjection(projection);
        return projection;
      })
      .catch(function (error) {
        $("home-status").textContent = "Quick Draft could not start: " + error.message;
        return null;
      });
  }

  function loadQuickDraftSession(sessionId, expectedGeneration) {
    if (!sessionId) return Promise.resolve(null);
    var hasExpectedGeneration = expectedGeneration !== undefined;
    var generation = hasExpectedGeneration ? expectedGeneration : state.quickDraftPollGeneration;
    $("home-status").textContent = "Loading your working scene…";
    return fetch(
      "/api/beginner/quick-draft/" + encodeURIComponent(sessionId),
      { headers: { Accept: "application/json" } }
    )
      .then(readJson)
      .then(function (projection) {
        if (generation !== state.quickDraftPollGeneration) return null;
        if (hasExpectedGeneration &&
            (state.quickDraftSessionId !== sessionId || !state.quickDraftPending ||
             $("home-surface").hidden || document.hidden)) return null;
        if (projection.session_id !== sessionId) {
          throw new Error("Response belongs to another Quick Draft session");
        }
        state.quickDraftDiscoveriesVisible = false;
        $("home-status").textContent = "";
        renderQuickDraftProjection(projection);
        return projection;
      })
      .catch(function (error) {
        if (generation !== state.quickDraftPollGeneration) return null;
        $("home-status").textContent = "Could not reopen Quick Draft: " + error.message;
        return null;
      });
  }

  function saveQuickDraft() {
    if (!state.quickDraftSessionId) return Promise.resolve(null);
    var prose = $("quick-draft-editor").value;
    $("home-status").textContent = "Saving your scene…";
    return fetch(
      "/api/beginner/quick-draft/" + encodeURIComponent(state.quickDraftSessionId) + "/save",
      {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify({ draft_text: prose }),
      }
    )
      .then(readJson)
      .then(function (projection) {
        state.quickDraftDiscoveriesVisible = false;
        state.quickDraftDiscoveries = [];
        $("home-status").textContent = "Saved.";
        renderQuickDraftProjection(projection);
        return projection;
      })
      .catch(function (error) {
        $("home-status").textContent = "Could not save Quick Draft: " + error.message;
        return null;
      });
  }

  function resetReadings() {
    state.readingToken = null;
    $("draft-readings").innerHTML = "";
    $("reading-status").textContent = "";
  }

  async function readDraft(prepare) {
    resetReadings();
    var session = state.quickDraftSessionId;
    var status = $("reading-status");
    if (!session || state.quickDraftDirty) {
      status.textContent = "Save your changes before exploring the draft.";
      return;
    }
    var token = state.readingToken = {};
    function current() {
      return state.readingToken === token && session === state.quickDraftSessionId && !state.quickDraftDirty;
    }
    try {
      var url = "/api/beginner/quick-draft/" + encodeURIComponent(session) + "/readings";
      var data = await fetch(url, prepare ? {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: $("reading-question").value.trim() || "What does this prose make possible now?" }),
      } : {}).then(readJson);
      if (!current()) return;
      if (prepare) {
        var sha = data.request.request_sha256;
        status.textContent = "Ask your agent to read .auteur/quick_draft/" + session + "/readings/" +
          sha + "/request.json and save a bound response as reading.json using auteur.host_agent.build_host_agent_response. " +
          "From the project folder run python -m auteur.beginner.literary_discovery --project . --session " +
          session + " complete-file --request " + sha + " --candidate reading.json then check results.";
        return;
      }
      status.textContent = data.readings.length ? "Working interpretations. Add a possibility to your editable note or propose your own." :
        "No completed readings yet.";
      if (data.unavailable) status.textContent += " Unavailable readings: " + data.unavailable + ".";
      var list = $("draft-readings");
      data.readings.forEach(function (reading) {
        var heading = document.createElement("h3");
        heading.textContent = (reading.historical ? "Historical source - " : "") + (reading.question || "Reading");
        list.appendChild(heading);
        if (!reading.findings.length) {
          var empty = document.createElement("p");
          empty.textContent = "No finding grounded in this passage.";
          list.appendChild(empty);
        }
        reading.findings.forEach(function (item) {
          var entry = document.createElement("article");
          entry.innerHTML = "<blockquote>" + escapeHtml(item.passage) + "</blockquote><p>" +
            escapeHtml(item.kind) + ": " + escapeHtml(item.interpretation) + "</p><p>Another reading: " +
            escapeHtml(item.alternative) + "</p><p>Possibility: " + escapeHtml(item.possibility) +
            "</p><p>Tradeoff: " + escapeHtml(item.cost) + "</p>";
          list.appendChild(entry);
          if (reading.historical) return;
          var use = document.createElement("button");
          use.type = "button";
          use.textContent = "Add possibility to my note";
          use.addEventListener("click", function () {
            if (!current()) return;
            var note = $("draft-insight");
            var next = (note.value ? note.value + "\n" : "") + item.possibility + " Tradeoff: " + item.cost;
            if (next.length > note.maxLength) {
              status.textContent = "This would exceed the note limit. Try putting it in your own words.";
              return;
            }
            note.value = next;
            use.disabled = true;
          });
          entry.appendChild(use);
        });
      });
    } catch (error) {
      if (current()) status.textContent = "Could not access the reading: " + error.message;
    }
  }

  function discoverQuickDraftElements() {
    if (!state.quickDraftSessionId) return Promise.resolve(null);
    return fetch(
      "/api/beginner/quick-draft/" + encodeURIComponent(state.quickDraftSessionId) + "/discoveries",
      { headers: { Accept: "application/json" } }
    )
      .then(readJson)
      .then(function (projection) {
        state.quickDraftDiscoveriesVisible = true;
        renderQuickDraftDiscoveries(projection.discoveries || []);
        return projection;
      })
      .catch(function (error) {
        $("quick-draft-discoveries").innerHTML =
          '<p class="blocking-inline">Could not inspect this draft: ' + escapeHtml(error.message) + "</p>";
        return null;
      });
  }

  function selectedQuickDraftDiscoveries() {
    var selected = [];
    Array.prototype.forEach.call(
      $("quick-draft-discoveries").querySelectorAll("[data-remember-discovery]:checked"),
      function (input) {
        var index = Number(input.getAttribute("data-remember-discovery"));
        if (Number.isInteger(index) && state.quickDraftDiscoveries[index]) {
          selected.push(state.quickDraftDiscoveries[index]);
        }
      }
    );
    return selected;
  }

  function shapingPremise(selected) {
    var parts = [state.quickDraftPremise];
    if (state.quickDraftFirstScene) {
      parts.push((state.completeStory ? "Story intent: " : "First scene I want: ") + state.quickDraftFirstScene);
    }
    if (state.quickDraftReaderExperience) {
      parts.push("Desired reader experience: " + state.quickDraftReaderExperience);
    }
    var insight = $("draft-insight").value.trim();
    if (insight && state.insightSession === state.quickDraftSessionId) {
      parts.push("My working discovery from the draft (may revise my earlier aim): " + insight);
    }
    if (selected.length) {
      parts.push(
        "Ideas I discovered while drafting and explicitly want to carry forward:\n- " +
        selected.map(function (item) { return item.value; }).join("\n- ")
      );
    }
    return parts.filter(Boolean).join("\n\n");
  }

  function createStoryFromPremise(premise, extra) {
    if (!premise) return Promise.resolve(null);
    $("home-status").textContent = "Creating your story…";
    var payload = {
      command_id: nextCommandId("create"),
      premise: premise
    };
    if (state.studioCanvasId) {
      payload.workspace_id = state.studioCanvasId;
      payload.project_id = state.studioCanvasId;
    }
    Object.keys(extra || {}).forEach(function (key) {
      payload[key] = extra[key];
    });
    return fetch("/api/beginner/workspaces", {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify(payload),
    })
      .then(readJson)
      .then(function (projection) {
        state.workspaceId = projection.workspace.workspace_id;
        updateWorkspaceUrl(state.workspaceId);
        showWorkspace();
        render(projection);
        loadPostDraftReview();
        loadBookProgress();
        $("home-status").textContent = "";
        return projection;
      })
      .catch(function (error) {
        $("home-status").textContent = "Could not create story: " + error.message;
        return null;
      });
  }

  function shapeQuickDraftStory() {
    if (!state.quickDraftSessionId) return Promise.resolve(null);
    function continueAfterDiscovery(projection) {
      if (!projection) return null;
      if (!(projection.discoveries || []).length) {
        return createStoryFromPremise(
          shapingPremise([]),
          {
            quick_draft_session_id: state.quickDraftSessionId,
            quick_draft_discoveries: [],
          }
        );
      }
      $("home-status").textContent =
        "Choose anything you want Auteur to remember, then choose “Shape this story” again.";
      return null;
    }
    if (state.quickDraftDirty) {
      return saveQuickDraft().then(function (saved) {
        if (!saved) return null;
        return discoverQuickDraftElements().then(continueAfterDiscovery);
      });
    }
    if (!state.quickDraftDiscoveriesVisible) {
      return discoverQuickDraftElements().then(continueAfterDiscovery);
    }
    var selected = selectedQuickDraftDiscoveries();
    return createStoryFromPremise(
      shapingPremise(selected),
      {
        quick_draft_session_id: state.quickDraftSessionId,
        quick_draft_discoveries: selected,
      }
    );
  }

  function createStoryFromHome() {
    var premise = $("new-story-premise").value.trim();
    if (!state.studioCanvasId || !state.studioCanvasSnapshot) {
      return createStoryFromPremise(premise, {});
    }
    var selected = Array.prototype.slice.call(
      document.querySelectorAll("input[name='studio-source-item']:checked")
    ).map(function (input) { return input.value; });
    var studioSource = {
      canvas_id: state.studioCanvasId,
      expected_revision: state.studioCanvasSnapshot.revision,
      item_ids: selected,
      scope: $("formalization-scope").value,
    };
    if (
      state.studioArchitectureSnapshot &&
      $("carry-studio-architecture") &&
      $("carry-studio-architecture").checked
    ) {
      studioSource.architecture_request_sha256 =
        state.studioArchitectureSnapshot.candidate_request_sha256;
    }
    return createStoryFromPremise(premise, {
      guidance_genre: "generic",
      studio_source: studioSource,
    });
  }

  function loadProjection() {
    if (!state.workspaceId) {
      return Promise.resolve(null);
    }
    setStatus("Loading workspace " + state.workspaceId + "…");
    return fetch(apiUrl("/api/beginner/workspaces/" + encodeURIComponent(state.workspaceId)), {
      headers: { Accept: "application/json" },
    })
      .then(readJson)
      .then(function (projection) {
        showWorkspace();
        render(projection);
        loadPostDraftReview();
        loadBookProgress();
        setStatus("");
        return projection;
      })
      .catch(function (error) {
        var message = "Could not load workspace: " + error.message;
        setStatus(message);
        if (!$("home-surface").hidden) {
          $("home-status").textContent = message;
        } else {
          showHome();
          $("home-status").textContent = message;
        }
        return null;
      });
  }

  function sendSelect(option) {
    if (!state.workspaceId || !state.currentCardId || state.pendingSelect) {
      return;
    }
    state.pendingSelect = true;
    setSaveFeedback("Saving…");
    var cardId = state.currentCardId;
    var payload = {
      workspace_id: state.workspaceId,
      expected_session_version: state.sessionVersion,
      command_id: nextCommandId("select"),
      payload: { card_id: cardId, option: option },
    };
    fetch(
      apiUrl(
        "/api/beginner/workspaces/" + encodeURIComponent(state.workspaceId) + "/commands/select"
      ),
      {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify(payload),
      }
    )
      .then(readJson)
      .then(function (projection) {
        // Autosave keeps the current card visible: re-render the returned
        // projection, which still focuses the same decision card.
        render(projection);
        var kept =
          projection &&
          projection.decision_card &&
          projection.decision_card.card_id === cardId;
        setSaveFeedback(kept ? "Saved (version " + state.sessionVersion + ")." : "Saved (version " + state.sessionVersion + ").");
      })
      .catch(function (error) {
        setSaveFeedback("Save failed: " + error.message);
      })
      .finally(function () {
        state.pendingSelect = false;
      });
  }

  function sendContinue() {
    if (!state.workspaceId || !state.currentCardId) {
      return;
    }
    var cardId = state.currentCardId;
    setSaveFeedback("");
    setStatus("Continuing…");
    var payload = {
      workspace_id: state.workspaceId,
      expected_session_version: state.sessionVersion,
      command_id: nextCommandId("continue"),
      payload: { card_id: cardId },
    };
    fetch(
      apiUrl(
        "/api/beginner/workspaces/" + encodeURIComponent(state.workspaceId) + "/commands/continue"
      ),
      {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify(payload),
      }
    )
      .then(readJson)
      .then(function (projection) {
        // Explicit Continue is the only path that advances the card.
        render(projection);
        setStatus("");
      })
      .catch(function (error) {
        setStatus("Continue failed: " + error.message);
      });
  }

  function rememberProjection(projection) {
    if (!projection) return;
    state.currentProjection = projection;
    if (typeof projection.session_version === "number") {
      state.sessionVersion = projection.session_version;
    } else if (projection.workspace && typeof projection.workspace.session_version === "number") {
      state.sessionVersion = projection.workspace.session_version;
    }
    $("workspace-meta").textContent =
      "Workspace " + state.workspaceId + " · version " + state.sessionVersion;
  }

  function sendAction(slug, payload, label, options) {
    if (!state.workspaceId) return Promise.resolve(null);
    var settings = options || {};
    setStatus(label + "…");
    return fetch(
      "/api/beginner/workspaces/" + encodeURIComponent(state.workspaceId) + "/commands/" + slug,
      {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify({
          workspace_id: state.workspaceId,
          expected_session_version: state.sessionVersion,
          command_id: nextCommandId(slug),
          payload: payload || {},
        }),
      }
    )
      .then(readJson)
      .then(function (projection) {
        if (settings.render === false) {
          rememberProjection(projection);
        } else {
          render(projection);
        }
        if (!settings.keepStatus) setStatus("");
        return projection;
      })
      .catch(function (error) {
        setStatus(label + " failed: " + error.message);
        return null;
      });
  }

  function useStoryDirection(directionId) {
    if (!directionId) return Promise.resolve(null);
    return sendAction(
      "select-direction",
      { direction_id: directionId },
      "Choosing this direction",
      { render: false, keepStatus: true }
    ).then(function (projection) {
      if (!projection) return null;
      return sendAction("accept-direction", {}, "Using this direction");
    });
  }

  function structureNavigatorEntry(projection) {
    return (projection.navigator || []).filter(function (entry) {
      return entry.stage === "story_structure";
    })[0] || null;
  }

  function useRecommendedStoryShape() {
    var guard = 0;
    state.structureCustomize = false;
    setStatus("Applying Auteur's recommended story shape…");

    function advance(projection) {
      if (!projection || guard >= 12) return Promise.resolve(projection);
      guard += 1;

      var accepted = (projection.canonical_refs || []).some(function (ref) {
        return ref.milestone_id === "whole_story_structure";
      });
      if (accepted) return Promise.resolve(projection);

      var card = projection.decision_card;
      if (card && card.stage === "story_structure") {
        var recommendation = card.recommendation || (card.options || [])[0];
        if (!recommendation) return Promise.resolve(projection);
        return sendAction(
          "select",
          { card_id: card.card_id, option: recommendation },
          "Applying recommended story shape",
          { render: false, keepStatus: true }
        ).then(function (selected) {
          if (!selected) return null;
          var entry = structureNavigatorEntry(selected);
          if (entry && entry.review_available) {
            return sendAction(
              "open-review",
              { stage: "story_structure" },
              "Checking recommended story shape",
              { render: false, keepStatus: true }
            ).then(showRecommendedShapeForReview);
          }
          return sendAction(
            "continue",
            { card_id: card.card_id },
            "Applying recommended story shape",
            { render: false, keepStatus: true }
          ).then(advance);
        });
      }

      var actions = projection.available_actions || [];
      if (actions.indexOf("open-review:story_structure") >= 0) {
        return sendAction(
          "open-review",
          { stage: "story_structure" },
          "Checking recommended story shape",
          { render: false, keepStatus: true }
        ).then(advance);
      }
      if (actions.indexOf("accept-structure") >= 0) {
        return showRecommendedShapeForReview(projection);
      }
      return Promise.resolve(projection);
    }

    // The recommended choices are applied but never accepted silently: the
    // author sees the whole shape in Review and accepts it explicitly.
    function showRecommendedShapeForReview(reviewed) {
      if (!reviewed) return null;
      render(reviewed);
      setStatus("Recommended story shape applied. Review every choice below, then choose \"Use this story shape\" to accept it.");
      var review = $("review-body");
      if (review && review.scrollIntoView) review.scrollIntoView({ block: "start" });
      return reviewed;
    }

    return advance(state.currentProjection).then(function (projection) {
      setStatus("");
      return projection;
    });
  }

  function prepareChapterLaunch() {
    var sequence = [
      "propose-outline",
      "accept-outline",
      "propose-chapter-plan",
      "accept-chapter-plan",
      "propose-scene-plans",
      "accept-scene-plans",
      "prepare-draft-handoff",
    ];
    var guard = 0;
    state.continuationCustomize = false;
    setStatus("Planning Chapter 1…");

    function advance(projection) {
      if (!projection || guard >= 10) return Promise.resolve(projection);
      guard += 1;
      var actions = projection.available_actions || [];
      if (actions.indexOf("draft-chapter-1") >= 0) {
        return Promise.resolve(projection);
      }
      var next = sequence.filter(function (action) {
        return actions.indexOf(action) >= 0;
      })[0];
      if (!next) return Promise.resolve(projection);
      var finalPlanningStep = next === "prepare-draft-handoff";
      return sendAction(
        next,
        {},
        "Planning Chapter 1",
        finalPlanningStep ? {} : { render: false, keepStatus: true }
      ).then(advance);
    }

    return advance(state.currentProjection).then(function (projection) {
      setStatus("");
      return projection;
    });
  }

  function draftAndShowChapterOne() {
    return sendAction("draft-chapter-1", {}, "Drafting Chapter 1").then(function (projection) {
      if (!projection) return null;
      return openChapterReview(1).then(function (review) {
        var panel = $("post-draft-review");
        if (panel) panel.scrollIntoView({ behavior: "smooth", block: "start" });
        return review;
      });
    });
  }

  function chapterAgentInstructions(handoff) {
    if (!handoff || !state.workspaceId) return "";
    return "In the currently open Auteur project, complete the staged Chapter 1 host-agent request.\n" +
      "Request file: " + handoff.request_path + "\n" +
      "Expected request SHA-256: " + handoff.request_sha256 + "\n\n" +
      "1. Load the exact request with auteur.host_agent.load_host_agent_request and verify its SHA-256.\n" +
      "2. Write the Chapter using the request's system and user instructions. Keep it Working; do not accept story facts or edit final.md.\n" +
      "3. Build a response with auteur.host_agent.build_host_agent_response and save it with write_host_agent_response to " + handoff.response_path + ". Record the actual backend, runtime, and model; use UNAVAILABLE when a value is unknown.\n" +
      "4. Complete through the existing Chapter owner in this project:\n\n" +
      "python -m auteur.beginner.chapter_generation --project . --chapter 1 --workspace-id " +
      JSON.stringify(state.workspaceId) + " --expected-session-version " + handoff.expected_session_version +
      " complete --command-id " + JSON.stringify(handoff.command_id) +
      " --response-file " + JSON.stringify(handoff.response_path) + "\n\n" +
      "When the command succeeds, return to Auteur and choose 'Check for Chapter'.";
  }

  function prepareChapterAgentDraft() {
    if (!state.workspaceId || state.chapterAgentHandoff) return Promise.resolve(null);
    var workspaceId = state.workspaceId;
    var commandId = nextCommandId("chapter-agent-draft");
    var expectedSessionVersion = state.sessionVersion;
    setStatus("Preparing a Chapter request for your coding agent…");
    return fetch(
      "/api/beginner/workspaces/" + encodeURIComponent(workspaceId) + "/chapter-generation/prepare",
      {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify({
          expected_session_version: expectedSessionVersion,
          command_id: commandId,
        }),
      }
    )
      .then(readJson)
      .then(function (handoff) {
        if (state.workspaceId !== workspaceId) return null;
        state.chapterAgentHandoff = Object.assign({}, handoff, {
          expected_session_version: expectedSessionVersion,
          workspace_id: workspaceId,
        });
        if (state.currentProjection) render(state.currentProjection);
        setStatus("");
        return handoff;
      })
      .catch(function (error) {
        setStatus("Could not prepare the Chapter request: " + error.message);
        return null;
      });
  }

  function copyChapterAgentHandoff() {
    var instructions = chapterAgentInstructions(state.chapterAgentHandoff);
    if (!instructions) return;
    if (!navigator.clipboard || !navigator.clipboard.writeText) {
      setStatus("Clipboard unavailable. Select and copy the coding-agent instructions shown above.");
      return;
    }
    navigator.clipboard.writeText(instructions).then(function () {
      setStatus("Instructions copied. Give them to the coding agent working in this project.");
    }).catch(function () {
      setStatus("Clipboard unavailable. Select and copy the coding-agent instructions shown above.");
    });
  }

  function checkChapterAgentDraft() {
    if (!state.workspaceId) return Promise.resolve(null);
    setStatus("Checking for the Chapter draft…");
    return loadProjection().then(function (projection) {
      if (!projection) return null;
      if (((projection.continuation || {}).draft_status) === "drafted") {
        state.chapterAgentHandoff = null;
        render(projection);
        setStatus("");
        return openChapterReview(1);
      }
      setStatus("The Chapter is still waiting for your coding agent.");
      return projection;
    });
  }

  function sourceDiscoveryInstructions(handoff) {
    if (!handoff || !state.workspaceId) return "";
    return "Read the exact source-grounded Story Discovery request in the currently open Auteur project.\n" +
      "Request file: " + handoff.request_path + "\n" +
      "Expected request SHA-256: " + handoff.request_sha256 + "\n\n" +
      "Use auteur.host_agent.load_host_agent_request and verify request_sha256. Interpret the selected manuscript and author intention as directed, preserving the distinction between established meaning, supported interpretation, uncertainty, and proposed development. Return exactly one response made with auteur.host_agent.build_host_agent_response(request, output_json). Do not select or accept Story Identity. Save the complete response envelope as JSON and paste it into Auteur below.";
  }

  function prepareSourceDiscovery() {
    if (!state.workspaceId || state.sourceDiscoveryHandoff) return Promise.resolve(null);
    var workspaceId = state.workspaceId;
    var expectedSessionVersion = state.sessionVersion;
    var commandId = nextCommandId("source-discovery");
    setStatus("Preparing a source-reading request for your coding agent…");
    return fetch("/api/beginner/workspaces/" + encodeURIComponent(workspaceId) + "/discovery/host-agent/prepare", {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({ expected_session_version: expectedSessionVersion, command_id: commandId }),
    }).then(readJson).then(function (handoff) {
      if (state.workspaceId !== workspaceId) return null;
      state.sourceDiscoveryHandoff = Object.assign({}, handoff, { workspace_id: workspaceId });
      render(state.currentProjection);
      setStatus("");
      return handoff;
    }).catch(function (error) {
      setStatus("Could not prepare source Discovery: " + error.message);
      return null;
    });
  }

  function completeSourceDiscovery() {
    var handoff = state.sourceDiscoveryHandoff;
    var input = $("source-discovery-response");
    if (!handoff || !input || !state.workspaceId) return Promise.resolve(null);
    var response;
    try { response = JSON.parse(input.value); }
    catch (error) { setStatus("Paste the complete JSON response envelope from your coding agent."); return Promise.resolve(null); }
    setStatus("Checking the exact source reading and saving it for your review…");
    return fetch("/api/beginner/workspaces/" + encodeURIComponent(state.workspaceId) + "/discovery/host-agent/complete", {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({
        expected_session_version: handoff.expected_session_version,
        command_id: nextCommandId("complete-source-discovery"),
        response: response,
      }),
    }).then(readJson).then(function (projection) {
      state.sourceDiscoveryHandoff = null;
      render(projection);
      setStatus("Source reading saved as a working proposal. Review it before choosing an Identity direction.");
      return projection;
    }).catch(function (error) {
      setStatus("Source reading was not applied: " + error.message + ". The response remains available for review.");
      return null;
    });
  }

  function sourceOutlineInstructions(handoff) {
    if (!handoff || !state.workspaceId) return "";
    return "Read the exact source-derived Outline request in the currently open Auteur project.\n" +
      "Request file: " + handoff.request_path + "\n" +
      "Expected request SHA-256: " + handoff.request_sha256 + "\n\n" +
      "Use auteur.host_agent.load_host_agent_request and verify request_sha256. Develop a working whole-Book Chapter organization from the exact selected source, accepted Story Identity and Structure, and author intention. Treat these as newly proposed Chapters, not divisions already present in the source. Cite exact selected-source evidence for each Chapter, explain interpretation separately from new development, preserve independent character purposes, and include alternatives or tradeoffs when useful. Return output matching HostAgentOutlineOutput, then build the full envelope with auteur.host_agent.build_host_agent_response(request, output_json). Do not accept Structure, Chapters, or canon. Paste the complete response envelope below.";
  }

  function prepareSourceOutline() {
    if (!state.workspaceId || state.sourceOutlineHandoff) return Promise.resolve(null);
    var workspaceId = state.workspaceId;
    var expectedSessionVersion = state.sessionVersion;
    setStatus("Preparing a source-grounded Outline request for your coding agent…");
    return fetch("/api/beginner/workspaces/" + encodeURIComponent(workspaceId) + "/outline/host-agent/prepare", {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({
        expected_session_version: expectedSessionVersion,
        command_id: nextCommandId("source-outline"),
      }),
    }).then(readJson).then(function (handoff) {
      if (state.workspaceId !== workspaceId) return null;
      state.sourceOutlineHandoff = Object.assign({}, handoff, { workspace_id: workspaceId });
      render(state.currentProjection);
      setStatus("");
      return handoff;
    }).catch(function (error) {
      setStatus("Could not prepare the source-derived Outline: " + error.message);
      return null;
    });
  }

  function completeSourceOutline() {
    var handoff = state.sourceOutlineHandoff;
    var input = $("source-outline-response");
    if (!handoff || !input || !state.workspaceId) return Promise.resolve(null);
    var response;
    try { response = JSON.parse(input.value); }
    catch (error) { setStatus("Paste the complete JSON response envelope from your coding agent."); return Promise.resolve(null); }
    setStatus("Checking source evidence and saving the Outline for your review…");
    return fetch("/api/beginner/workspaces/" + encodeURIComponent(state.workspaceId) + "/outline/host-agent/complete", {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({
        expected_session_version: handoff.expected_session_version,
        command_id: nextCommandId("complete-source-outline"),
        response: response,
      }),
    }).then(readJson).then(function (projection) {
      state.sourceOutlineHandoff = null;
      render(projection);
      setStatus("Working Outline saved. Review its source interpretation, alternatives, and proposed Chapter roles before continuing.");
      return projection;
    }).catch(function (error) {
      setStatus("The Outline was not applied: " + error.message + ". The response remains available for review.");
      return null;
    });
  }

  function detailsRow(summary, bodyHtml) {
    return (
      "<details><summary>" +
      escapeHtml(summary) +
      "</summary><div class=\"details-body\">" +
      bodyHtml +
      "</div></details>"
    );
  }

  function listHtml(items) {
    if (!items || items.length === 0) {
      return "<p class=\"muted\">None recorded.</p>";
    }
    return (
      "<ul>" +
      items.map(function (item) { return "<li>" + escapeHtml(item) + "</li>"; }).join("") +
      "</ul>"
    );
  }

  function scenePlanEditorHtml(scene, index) {
    var fields = [
      ["scene_id", "Scene reference", scene.scene_id],
      ["pov", "Point of view", scene.pov],
      ["location", "Location", scene.location || ""],
      ["purpose", "What happens in this Scene?", scene.purpose],
      ["key_events", "Important events (one per line)", (scene.key_events || []).join("\n")],
      ["entry_state", "What is true when it begins?", scene.entry_state],
      ["immediate_goal", "Immediate desire", scene.immediate_goal],
      ["conflict", "Pressure or obstacle", scene.conflict],
      ["important_change", "What changes by its end?", scene.important_change],
      ["ending_state", "What is true when it ends?", scene.ending_state],
      ["continuity_constraints", "Continuity to preserve (one per line)", (scene.continuity_constraints || []).join("\n")]
    ];
    return '<fieldset class="source-scene-plan" data-scene-plan-index="' + index + '">' +
      '<legend>Working Scene ' + (index + 1) + '</legend>' +
      fields.map(function (field) {
        var input = field[0] === "scene_id" || field[0] === "pov" || field[0] === "location"
          ? '<input data-scene-field="' + field[0] + '" value="' + escapeHtml(field[2] || "") + '">'
          : '<textarea data-scene-field="' + field[0] + '">' + escapeHtml(field[2] || "") + '</textarea>';
        return '<label>' + escapeHtml(field[1]) + input + '</label>';
      }).join("") +
      '<textarea hidden data-scene-source>' + escapeHtml(JSON.stringify(scene.source_cartographer_scene || null)) + '</textarea>' +
      '<button type="button" data-remove-scene-plan>Remove this Scene</button>' +
      '</fieldset>';
  }

  function emptyScenePlan(sceneNumber, outline) {
    return {
      scene_id: "scene-01-" + String(sceneNumber).padStart(2, "0"),
      purpose: "",
      pov: "",
      location: null,
      key_events: [],
      entry_state: "",
      immediate_goal: "",
      conflict: "",
      important_change: "",
      ending_state: "",
      continuity_constraints: (outline.structure_constraints || []).slice(),
      source_cartographer_scene: null
    };
  }

  function storyLensLayoutKey() {
    return "auteur.beginner.story-lenses.v1:" + (state.workspaceId || "unknown");
  }

  function defaultStoryLensOrder(lenses) {
    return (lenses || []).map(function (lens) { return lens.lens_id; });
  }

  function loadStoryLensOrder(lenses) {
    var fallback = defaultStoryLensOrder(lenses);
    try {
      var raw = window.localStorage.getItem(storyLensLayoutKey());
      if (!raw) return fallback;
      var parsed = JSON.parse(raw);
      if (!parsed || parsed.schema_version !== 1 || !Array.isArray(parsed.order)) {
        return fallback;
      }
      var valid = {};
      fallback.forEach(function (id) { valid[id] = true; });
      var seen = {};
      var order = parsed.order.filter(function (id) {
        if (!valid[id] || seen[id]) return false;
        seen[id] = true;
        return true;
      });
      fallback.forEach(function (id) {
        if (!seen[id]) order.push(id);
      });
      return order;
    } catch (error) {
      return fallback;
    }
  }

  function saveStoryLensOrder(order) {
    try {
      window.localStorage.setItem(
        storyLensLayoutKey(),
        JSON.stringify({ schema_version: 1, order: order })
      );
    } catch (error) {
      // Layout preference failure is non-punitive and never affects story state.
    }
  }

  function orderedStoryLenses(lenses) {
    var source = lenses || [];
    var byId = {};
    source.forEach(function (lens) { byId[lens.lens_id] = lens; });
    return loadStoryLensOrder(source).map(function (id) { return byId[id]; }).filter(Boolean);
  }

  function storyLensById(orientation, lensId) {
    if (!orientation || !lensId) return null;
    return (orientation.story_lenses || []).filter(function (lens) {
      return lens.lens_id === lensId;
    })[0] || null;
  }

  function storyLensStateLabel(value) {
    var labels = {
      inferred: "Inferred",
      author_confirmed: "Author-confirmed",
      author_modified: "Author-modified",
      unestablished: "Not established",
      stale: "Needs review",
    };
    return labels[value] || value || "Working";
  }

  function setActiveStoryLens(lensId) {
    state.activeLensId = lensId;
    state.inspectorOpen = true;
    if (state.currentProjection) renderInspector(state.currentProjection);
    syncInspector();
  }

  function moveStoryLens(lensId, delta) {
    if (!state.currentProjection || !state.currentProjection.story_orientation) return;
    var lenses = state.currentProjection.story_orientation.story_lenses || [];
    var order = loadStoryLensOrder(lenses);
    var index = order.indexOf(lensId);
    var target = index + delta;
    if (index < 0 || target < 0 || target >= order.length) return;
    var swap = order[target];
    order[target] = order[index];
    order[index] = swap;
    saveStoryLensOrder(order);
    renderArchitectureSurface(state.currentProjection);
  }

  function storyLensItemHtml(item) {
    var evidence = (item.evidence || []).map(function (entry) {
      return entry.excerpt || entry.label;
    });
    var alternatives = (item.alternatives || []).map(function (entry) {
      return entry.label + " — " + entry.rationale;
    });
    var controls = [];
    if (item.activation === "suppressed") {
      controls.push('<button data-lens-command="restore-architecture-component" data-component-id="' +
        escapeHtml(item.component_id) + '">Restore</button>');
    } else {
      controls.push('<button data-lens-command="confirm-architecture-component" data-component-id="' +
        escapeHtml(item.component_id) + '">Keep / confirm</button>');
      controls.push('<button data-lens-command="suppress-architecture-component" data-component-id="' +
        escapeHtml(item.component_id) + '">Reduce / remove</button>');
      controls.push('<button data-lens-command="rename-architecture-component" data-component-id="' +
        escapeHtml(item.component_id) + '">Rename</button>');
    }
    (item.alternatives || []).forEach(function (alternative) {
      controls.push('<button data-lens-command="choose-architecture-alternative" data-component-id="' +
        escapeHtml(item.component_id) + '" data-alternative="' + escapeHtml(alternative.label) +
        '">Use ' + escapeHtml(alternative.label) + "</button>");
    });
    return '<article class="story-lens-item"><h3>' + escapeHtml(item.label) + "</h3>" +
      '<p class="lens-meta">' + escapeHtml(item.role) + " · " + escapeHtml(item.certainty) +
      " · " + escapeHtml(storyLensStateLabel(item.review_state === "unreviewed" ? "inferred" :
        (item.review_state === "author_confirmed" ? "author_confirmed" : "author_modified"))) + "</p>" +
      "<p>" + escapeHtml(item.rationale) + "</p>" +
      (evidence.length ? detailsRow("Evidence", listHtml(evidence)) : "") +
      (alternatives.length ? detailsRow("Alternatives", listHtml(alternatives)) : "") +
      (controls.length ? '<div class="surface-actions">' + controls.join("") + "</div>" : "") +
      "</article>";
  }

  function renderStoryLensInspector(projection, lens) {
    var body = $("inspector-body");
    $("inspector-title").textContent = lens.title;
    var parts = [
      '<p class="lens-eyebrow">' + escapeHtml(lens.eyebrow) + "</p>",
      '<p><strong>' + escapeHtml(lens.summary) + "</strong></p>",
      "<p>" + escapeHtml(lens.detail) + "</p>",
      '<p class="inspector-authority">' + escapeHtml(storyLensStateLabel(lens.state)) +
        " · " + escapeHtml(lens.authority_status) + "</p>",
    ];
    if (lens.items && lens.items.length) {
      parts.push(lens.items.map(storyLensItemHtml).join(""));
    } else if (lens.refinement_mode === "through_sources") {
      parts.push('<p class="muted">This lens is synthesized from other Story Lenses. Refine its source lenses rather than editing a parallel copy.</p>');
    }
    var orientation = projection.story_orientation || {};
    var related = (lens.related_lens_ids || []).map(function (id) {
      return storyLensById(orientation, id);
    }).filter(Boolean);
    if (related.length) {
      parts.push('<div class="related-lenses"><h3>Related Story Lenses</h3>' +
        related.map(function (item) {
          return '<button data-related-lens="' + escapeHtml(item.lens_id) + '">' +
            escapeHtml(item.title) + "</button>";
        }).join("") + "</div>");
    }
    body.innerHTML = parts.join("");

    Array.prototype.forEach.call(body.querySelectorAll("[data-lens-command]"), function (button) {
      button.addEventListener("click", function () {
        var command = button.getAttribute("data-lens-command");
        var payload = {
          component_id: button.getAttribute("data-component-id"),
          rationale: "Author refinement from the Story Lens inspector.",
        };
        if (command === "rename-architecture-component") {
          var label = window.prompt("New label");
          if (!label) return;
          payload.label = label;
        }
        if (command === "choose-architecture-alternative") {
          payload.alternative_label = button.getAttribute("data-alternative");
        }
        sendAction(command, payload, button.textContent.trim());
      });
    });
    Array.prototype.forEach.call(body.querySelectorAll("[data-related-lens]"), function (button) {
      button.addEventListener("click", function () {
        setActiveStoryLens(button.getAttribute("data-related-lens"));
      });
    });
  }

  function renderStoryLensCards(projection) {
    var orientation = projection.story_orientation;
    var container = $("architecture-facets");
    if (!orientation) {
      container.innerHTML = '<p class="muted">No story interpretation is available.</p>';
      return;
    }
    var lenses = orderedStoryLenses(orientation.story_lenses || []);
    var ids = lenses.map(function (lens) { return lens.lens_id; });
    if (state.activeLensId && ids.indexOf(state.activeLensId) < 0) {
      state.activeLensId = null;
    }
    container.innerHTML = lenses.map(function (lens, index) {
      var heroClass = lens.lens_id === "story_engine" ? " story-lens-card--anchor" : "";
      var controls =
        '<button data-story-lens-open="' + escapeHtml(lens.lens_id) + '">Open details</button>' +
        '<button data-story-lens-move="-1" data-lens-id="' + escapeHtml(lens.lens_id) +
          '"' + (index === 0 ? " disabled" : "") + ' aria-label="Move ' + escapeHtml(lens.title) + ' left">←</button>' +
        '<button data-story-lens-move="1" data-lens-id="' + escapeHtml(lens.lens_id) +
          '"' + (index === lenses.length - 1 ? " disabled" : "") + ' aria-label="Move ' + escapeHtml(lens.title) + ' right">→</button>';
      return '<article class="story-lens-card' + heroClass + '" data-lens-card="' +
        escapeHtml(lens.lens_id) + '">' +
        '<p class="lens-eyebrow">' + escapeHtml(lens.eyebrow) + "</p>" +
        "<h3>" + escapeHtml(lens.title) + "</h3>" +
        '<span class="lens-state lens-state--' + escapeHtml(lens.state) + '">' +
          escapeHtml(storyLensStateLabel(lens.state)) + "</span>" +
        '<p class="lens-summary">' + escapeHtml(lens.summary) + "</p>" +
        '<div class="story-lens-card-actions">' + controls + "</div></article>";
    }).join("");
    if (orientation.availability_note) {
      container.innerHTML += '<p class="story-lens-availability hint">' +
        escapeHtml(orientation.availability_note) + "</p>";
    }
    Array.prototype.forEach.call(container.querySelectorAll("[data-story-lens-open]"), function (button) {
      button.addEventListener("click", function () {
        setActiveStoryLens(button.getAttribute("data-story-lens-open"));
      });
    });
    Array.prototype.forEach.call(container.querySelectorAll("[data-story-lens-move]"), function (button) {
      button.addEventListener("click", function () {
        moveStoryLens(
          button.getAttribute("data-lens-id"),
          Number(button.getAttribute("data-story-lens-move"))
        );
      });
    });
  }

  function inspectorLabel(key) {
    return key.replace(/_/g, " ").replace(/\b\w/g, function (letter) { return letter.toUpperCase(); });
  }

  function inspectorValue(value) {
    if (Array.isArray(value)) {
      return listHtml(value.map(function (item) {
        if (item && typeof item === "object") {
          return Object.keys(item).map(function (key) {
            return inspectorLabel(key) + ": " + item[key];
          }).join(" · ");
        }
        return item;
      }));
    }
    return "<p>" + escapeHtml(value) + "</p>";
  }

  function contextRows(context) {
    var labels = [
      ["reader_experience", "Reader experience"],
      ["emotional_promise", "Emotional promise"],
      ["narrative_promise", "Narrative promise"],
      ["genre_conventions", "Genre conventions"],
      ["patterns", "Relevant patterns"],
      ["craft_principle", "Craft principle"],
      ["common_failure_mode", "Common failure mode"],
    ];
    return labels.map(function (entry) {
      var value = context[entry[0]];
      if (!value || (Array.isArray(value) && value.length === 0)) return "";
      return "<p><strong>" + entry[1] + ":</strong> " +
        (Array.isArray(value) ? escapeHtml(value.join("; ")) : escapeHtml(value)) + "</p>";
    }).join("");
  }

  function consequenceGroups(items) {
    var grouped = {};
    (items || []).forEach(function (item) {
      var area = item.semantic_area;
      if (!grouped[area]) grouped[area] = [];
      grouped[area].push(item);
    });
    return Object.keys(grouped).map(function (area) {
      var content = grouped[area].map(function (item) {
        var parts = ["<p>" + escapeHtml(item.summary) + "</p>"];
        [["implications", "Implications"], ["what_becomes_easier", "This makes easier"],
          ["what_becomes_harder", "This makes harder"], ["risks", "Watch for"],
          ["compensating_requirements", "Compensate by"]].forEach(function (entry) {
            if (item[entry[0]] && item[entry[0]].length) {
              parts.push("<p><strong>" + entry[1] + ":</strong></p>" + listHtml(item[entry[0]]));
            }
          });
        return parts.join("");
      }).join("");
      var labels = { Identity: "Story Identity", Structure: "Structure", Realization: "Realization", Expression: "Expression" };
      return detailsRow(labels[area] || area, content);
    }).join("");
  }

  function compositionExplanation(orientation) {
    var composition = orientation && orientation.composition;
    if (!composition) return "";
    function labels(values) {
      return values && values.length ? escapeHtml(values.join("; ")) : '<span class="muted">Not yet established.</span>';
    }
    return (
      '<section class="composition-explanation" aria-labelledby="composition-explanation-heading">' +
      '<h3 id="composition-explanation-heading">How these parts work together</h3>' +
      '<p>' + escapeHtml(composition.synthesis || "") + '</p>' +
      '<dl class="composition-grid">' +
      '<div><dt>Main story machinery</dt><dd>' + labels(composition.main_story_machinery) + '</dd></div>' +
      '<div><dt>Genre / story traditions</dt><dd>' + labels(composition.genre_traditions) + '</dd></div>' +
      '<div><dt>Aesthetic framing</dt><dd>' + labels(composition.aesthetic_framing) + '</dd></div>' +
      '<div><dt>Common tropes</dt><dd>' + labels(composition.trope_families) + '</dd></div>' +
      '<div><dt>Relationship / thematic dynamics</dt><dd>' + labels(composition.relationship_dynamics) + '</dd></div>' +
      '<div><dt>Narrative structure</dt><dd>' + escapeHtml(composition.structure_status || "Not yet established.") + '</dd></div>' +
      '</dl></section>'
    );
  }

  function comparisonRows(comparisons) {
    return (comparisons || []).map(function (comparison) {
      var expectedTropes = comparison.expected_tropes || comparison.genre_conventions || [];
      var narrativeStructure = comparison.narrative_structure || comparison.narrative_promise || "";
      return detailsRow(
        comparison.label,
        "<p><strong>How these parts work together:</strong> " +
          escapeHtml(comparison.relationship_explanation || "") +
        "</p><p><strong>Reader experience:</strong> " + escapeHtml(comparison.reader_experience) +
        "</p><p><strong>Aesthetic framing:</strong> " + escapeHtml(comparison.aesthetic_framing || "Not yet established.") +
        "</p><p><strong>Common tropes:</strong> " + escapeHtml(expectedTropes.join("; ")) +
        "</p><p><strong>Narrative structure:</strong> " + escapeHtml(narrativeStructure) +
        "</p>" + listHtml(comparison.tradeoffs || [])
      );
    }).join("");
  }

  function renderInspector(projection) {
    var orientation = projection.story_orientation;
    var activeLens = storyLensById(orientation, state.activeLensId);
    if (projection.primary_surface === "architecture" && activeLens) {
      renderStoryLensInspector(projection, activeLens);
      return;
    }
    $("inspector-title").textContent = projection.primary_surface === "architecture"
      ? "Story Architecture Overview"
      : "Explore guidance";
    var inspector = projection.guidance_inspector;
    var body = $("inspector-body");
    var parts = [];
    if (orientation && orientation.composition) {
      parts.push(compositionExplanation(orientation));
    }
    if (!inspector) {
      parts.push('<p class="muted">Choose a Story Lens for detailed evidence and refinement.</p>');
      body.innerHTML = parts.join("");
      return;
    }
    parts.push(detailsRow("Why does Auteur recommend this?", "<p>" + escapeHtml(inspector.recommendation_rationale) + "</p>"));
    parts.push(detailsRow("Story experience & craft context", contextRows(inspector.context_guidance || {})));
    parts.push(detailsRow("What this choice changes", consequenceGroups(inspector["narrative_" + "consequences"])));
    parts.push(detailsRow("Compare options", comparisonRows(inspector.option_comparisons)));
    parts.push(detailsRow("Evidence & provenance", listHtml(inspector.evidence)));
    parts.push('<p class="inspector-authority">' + escapeHtml(inspector.authority_status) + " · Guidance " + escapeHtml(inspector.freshness) + "</p>");
    body.innerHTML = parts.join("");
  }

  function renderTutor(card) {
    // Tutor detail moved to the right-side Inspector; the center remains focused.
    // Legacy card fields (narrative_principle, downstream_consequences, evidence)
    // remain part of the compatibility response; detail is now projected into
    // guidance_inspector rather than assembled in this client.
    $("card-why-now").textContent = "Why now: " + (card.why_this_matters || "");
    $("card-recommendation").textContent = "Auteur suggests: " + (card.recommendation || "") + " · Why?";
  }

  function syncInspector() {
    var panel = $("guidance-inspector");
    var button = $("open-inspector");
    panel.classList.toggle("is-open", state.inspectorOpen);
    panel.setAttribute("aria-hidden", state.inspectorOpen ? "false" : "true");
    button.setAttribute("aria-expanded", state.inspectorOpen ? "true" : "false");
  }

  function renderWarningsInline(projection, card) {
    var html = [];
    var warnings = [];
    // Ordinary option comparison belongs in the Inspector. The center only
    // receives active issues from the combined projection/tension state.
    warnings.forEach(function (warning) {
      html.push('<p class="guidance-note" role="note">' + escapeHtml(warning) + "</p>");
    });
    (projection.tensions || []).filter(function (tension) {
      return !card || tension.card_id === card.card_id;
    }).forEach(function (tension) {
      if (tension.blocking && !tension.acknowledged) {
        html.push(
          '<p class="blocking-inline" role="alert">Blocking: ' +
            escapeHtml(tension.detail || tension.tension_id) +
            "</p>"
        );
      } else {
        // Authorial (non-blocking) tension is visually softer: muted aside,
        // never an alert, never gating.
        html.push(
          '<p class="tension-authorial">Authorial tension: ' +
            escapeHtml(tension.detail || tension.tension_id) +
            "</p>"
        );
      }
    });
    var staleStages = (projection.navigator || [])
      .filter(function (entry) { return entry.stale; })
      .map(function (entry) { return stageLabel(entry.stage); });
    if (staleStages.length > 0) {
      html.push(
        '<p class="stale-inline" role="note">Stale assumptions in: ' +
          escapeHtml(staleStages.join(", ")) +
          ". Reassess guidance before accepting.</p>"
      );
    }
    $("card-warnings").innerHTML = html.join("");
  }

  function renderNavigator(projection) {
    var list = $("navigator-list");
    var entries = projection.navigator || [];
    var acceptedIds = (projection.canonical_refs || []).map(function (ref) { return ref.milestone_id; });
    var rows = [
      '<li class="navigator-entry ' + (projection.primary_surface === "architecture" ? "is-current" : "") + '">' +
      '<span class="nav-stage">What Auteur sees</span><span class="nav-lifecycle">' +
      (projection.story_orientation && projection.story_orientation.analysis_stale ? "Needs review" : "Working interpretation") +
      "</span></li>"
    ];
    entries.forEach(function (entry) {
      var milestoneId = entry.stage === "discover" ? "story_direction" :
        (entry.stage === "story_identity" ? "story_identity" : "whole_story_structure");
      var classes = ["navigator-entry", "lifecycle-" + entry.lifecycle];
      var expectedSurface = entry.stage === "discover" ? "discovery" :
        (entry.stage === "story_identity" ? "story_identity" : "structure");
      if (projection.primary_surface === expectedSurface || entry.current_card_id) classes.push("is-current");
      if (acceptedIds.indexOf(milestoneId) >= 0) classes.push("is-accepted");
      if (entry.stale) classes.push("is-stale");
      var lifecycleLabel = acceptedIds.indexOf(milestoneId) >= 0 ? "Accepted" :
        (entry.review_available ? "Ready for review" :
          (entry.availability !== "available" ? "Later" :
            (entry.lifecycle === "blocked" ? "Needs attention" : "In progress")));
      var progress = entry.total_cards > 0
        ? '<span class="nav-progress">' + escapeHtml(String(entry.answered_cards)) + "/" +
          escapeHtml(String(entry.total_cards)) + " answered</span>"
        : "";
      rows.push('<li class="' + classes.join(" ") + '">' +
        '<span class="nav-stage">' + escapeHtml(stageLabel(entry.stage)) + "</span>" +
        progress + '<span class="nav-lifecycle">' + escapeHtml(lifecycleLabel) + "</span></li>");
    });
    list.innerHTML = rows.join("");
  }

  function renderStoryMap(projection) {
    var orientation = projection.story_orientation;
    var refs = projection.canonical_refs || [];
    var revision = projection.revision || {};
    var html = [];
    if (orientation) {
      html.push("<h4>Current story shape</h4><p>" + escapeHtml(orientation.summary) + "</p>");
      (orientation.story_map_facets || []).forEach(function (facet) {
        var items = (facet.components || []).map(function (component) {
          var evidence = (component.evidence || []).map(function (item) {
            return item.excerpt || item.label;
          });
          var ambiguity = (component.alternatives || []).map(function (item) {
            return "Alternative: " + item.label + " — " + item.rationale;
          });
          return "<li><strong>" + escapeHtml(component.label) + "</strong>" +
            (component.rationale ? "<p>" + escapeHtml(component.rationale) + "</p>" : "") +
            listHtml(evidence.concat(ambiguity)) + "</li>";
        }).join("");
        html.push("<h4>" + escapeHtml(facet.label) + "</h4><ul>" + items + "</ul>");
      });
      if (orientation.lens_diagnostics) {
        var diagnostics = orientation.lens_diagnostics;
        var lensTitles = {};
        (orientation.story_lenses || []).forEach(function (lens) {
          lensTitles[lens.lens_id] = lens.title;
        });
        var unresolved = (diagnostics.unestablished_lens_ids || []).map(function (id) {
          return lensTitles[id] || id;
        });
        var needsAttention = (diagnostics.needs_attention_lens_ids || []).map(function (id) {
          return lensTitles[id] || id;
        });
        html.push(detailsRow(
          "Interpretation diagnostics",
          "<p><strong>Analysis source:</strong> " + escapeHtml(diagnostics.source_mode) + "</p>" +
          "<p><strong>Freshness:</strong> " + escapeHtml(diagnostics.stale ? "needs review" : "current") + "</p>" +
          "<p><strong>Active / suppressed components:</strong> " +
            escapeHtml(String(diagnostics.active_component_count)) + " / " +
            escapeHtml(String(diagnostics.suppressed_component_count)) + "</p>" +
          "<p><strong>Author adjustments:</strong> " +
            escapeHtml(String(diagnostics.author_adjustment_count)) + "</p>" +
          "<p><strong>Unestablished lenses:</strong></p>" + listHtml(unresolved) +
          "<p><strong>Needs attention:</strong></p>" + listHtml(needsAttention)
        ));
      }
    }
    html.push("<h4>Accepted milestones</h4>");
    html.push(refs.length ? "<ul>" + refs.map(function (ref) {
      return "<li>" + escapeHtml(milestoneLabel(ref.milestone_id)) + "</li>";
    }).join("") + "</ul>" : '<p class="muted">None accepted yet.</p>');
    html.push("<h4>Revision</h4>");
    html.push(revision.active_revision_id
      ? "<p>Exploring a revision workspace.</p>"
      : '<p class="muted">No active revision.</p>');
    $("story-map-body").innerHTML = html.join("");
  }

  function renderArchitectureSurface(projection) {
    var surface = $("architecture-surface");
    var orientation = projection.story_orientation;
    surface.hidden = projection.primary_surface !== "architecture";
    if (surface.hidden || !orientation) return;
    $("architecture-heading").textContent = orientation.heading || "Here is what Auteur sees";
    $("architecture-summary").textContent = orientation.summary || "";
    renderStoryLensCards(projection);
  }

  function literarySourceReadingHtml(sourceReading) {
    if (!sourceReading) return "";
    var groups = [
      ["Explicitly established", sourceReading.explicit_meanings || []],
      ["Supported interpretation", sourceReading.supported_interpretations || []],
      ["Uncertain inference", sourceReading.uncertain_inferences || []],
      ["Possible new development", sourceReading.proposed_developments || []]
    ];
    return '<section class="literary-source-reading"><h3>Reading the selected manuscript</h3>' +
      '<p>Working interpretation from source snapshot ' + escapeHtml(sourceReading.source_manifest_sha256.slice(0, 12)) +
      '. Review these readings before choosing an Identity direction; none are accepted story facts.</p>' +
      groups.map(function (group) {
        if (!group[1].length) return "";
        return '<h4>' + escapeHtml(group[0]) + '</h4><ul>' + group[1].map(function (claim) {
          return '<li>' + escapeHtml(claim.statement) + '<blockquote>' + escapeHtml(claim.evidence) +
            '</blockquote><small>Source: ' + escapeHtml((claim.source_item_ids || []).join(", ")) + '</small></li>';
        }).join("") + '</ul>';
      }).join("") + '</section>';
  }

  function renderDiscoverySurface(projection) {
    var surface = $("discovery-surface");
    var discovery = projection.discovery;
    surface.hidden = projection.primary_surface !== "discovery";
    if (surface.hidden) return;
    if (!discovery) {
      $("discovery-rationale").textContent = "Auteur is still preparing possible directions.";
      $("discovery-directions").innerHTML = "";
      return;
    }
    $("discovery-rationale").textContent = discovery.rationale || "";
    if (discovery.status === "unavailable") {
      $("discovery-directions").innerHTML =
        (discovery.literary_source_manifest_sha256
          ? '<p class="blocking-inline">A source-grounded Identity proposal is unavailable for this manuscript snapshot. Its source remains preserved; no unrelated directions were substituted.</p>' +
            literarySourceReadingHtml(discovery.literary_source_reading) +
            '<button type="button" class="continue-button" id="prepare-source-discovery">Ask your coding agent to read this source</button>'
          : '<p class="blocking-inline">Rich direction search is unavailable. The simpler curated choices are still available below.</p>');
      if (discovery.literary_source_manifest_sha256 && state.sourceDiscoveryHandoff) {
        var handoff = state.sourceDiscoveryHandoff;
        $("discovery-directions").innerHTML +=
          '<section class="source-discovery-handoff" aria-label="Pending source-reading request">' +
          '<p>Request file: <code>' + escapeHtml(handoff.request_path) + '</code></p>' +
          '<p>Request SHA-256: <code>' + escapeHtml(handoff.request_sha256) + '</code></p>' +
          '<pre>' + escapeHtml(sourceDiscoveryInstructions(handoff)) + '</pre>' +
          '<label for="source-discovery-response">Paste the complete JSON response envelope</label>' +
          '<textarea id="source-discovery-response" rows="8" spellcheck="false"></textarea>' +
          '<button type="button" class="continue-button" id="complete-source-discovery">Review source reading</button>' +
          '</section>';
        $("complete-source-discovery").addEventListener("click", completeSourceDiscovery);
      }
      var prepareButton = $("prepare-source-discovery");
      if (prepareButton) prepareButton.addEventListener("click", prepareSourceDiscovery);
      return;
    }
    var readingHtml = literarySourceReadingHtml(discovery.literary_source_reading);
    $("discovery-directions").innerHTML = readingHtml + (discovery.directions || []).map(function (direction) {
      var badge = direction.recommended ? "<strong>Recommended</strong> · " : "";
      return '<article class="direction-card"><h3>' + badge + escapeHtml(direction.title) +
        "</h3><p>" + escapeHtml(direction.summary) + "</p>" +
        listHtml(direction.tradeoffs || []) +
        '<button class="continue-button" data-direction-id="' + escapeHtml(direction.direction_id) +
        '">Use this direction</button></article>';
    }).join("");
    Array.prototype.forEach.call($("discovery-directions").querySelectorAll("button[data-direction-id]"), function (button) {
      button.addEventListener("click", function () {
        useStoryDirection(button.getAttribute("data-direction-id"));
      });
    });
  }

  function identityMappingValue(identity, destination) {
    var parts = destination.split(".");
    var value = identity;
    for (var i = 0; i < parts.length; i += 1) {
      if (!value || typeof value !== "object") return undefined;
      value = value[parts[i]];
    }
    return value;
  }

  function identityMappingLabel(destination, value) {
    if (destination === "story_type.genre" && value === "other") return "Other / left open";
    return String(value).replace(/_/g, " ");
  }

  function identityMappingReviewHtml(selectedCandidate, preview) {
    if (!selectedCandidate || !preview || !preview.candidate_identity) return "";
    var labels = {
      "story_type.genre": "Genre",
      "story_type.length_class": "Story length",
      "target_experience.primary": "Main reader experience",
    };
    var differences = (preview.mapping_records || []).filter(function (record) {
      if (record.disposition !== "MAPS_TO_CANON" || !labels[record.destination_field]) return false;
      var selectedValue = identityMappingValue(selectedCandidate, record.destination_field);
      var composedValue = identityMappingValue(preview.candidate_identity, record.destination_field);
      return selectedValue !== undefined && selectedValue !== null && selectedValue !== composedValue;
    });
    if (!differences.length) return "";
    return '<section class="identity-mapping-review" aria-label="Review changes to your chosen direction">' +
      "<h3>Review a changed choice</h3>" +
      "<p>Auteur's working composition changes a value from the direction you chose. Review the two values before deciding whether to keep the composition.</p>" +
      differences.map(function (record) {
        var destination = record.destination_field;
        var selectedValue = identityMappingValue(selectedCandidate, destination);
        var composedValue = identityMappingValue(preview.candidate_identity, destination);
        return '<article class="identity-mapping-difference"><h4>' + escapeHtml(labels[destination]) + "</h4>" +
          '<p><strong>Your chosen direction:</strong> ' + escapeHtml(identityMappingLabel(destination, selectedValue)) + "</p>" +
          '<p><strong>Current composition:</strong> ' + escapeHtml(identityMappingLabel(destination, composedValue)) + "</p>" +
          '<button type="button" class="review-action" data-preserve-identity-mapping="' +
          escapeHtml(record.mapping_id) + '" data-preserve-identity-value="' +
          escapeHtml(String(selectedValue)) + '" data-preserve-identity-label="' +
          escapeHtml(labels[destination]) + '" data-testid="preserve-identity-mapping">Keep the chosen direction value</button></article>';
      }).join("") +
      '<p class="hint">This revises the working Identity proposal. The final acceptance decision remains separate.</p>' +
      "</section>";
  }

  var BOOK_LENGTH_OPTIONS = [
    { value: "short_story", label: "Short story (about 1 chapter / 5,000 words)" },
    { value: "novella", label: "Novella (about 8 chapters / 35,000 words)" },
    { value: "novel", label: "Novel (about 25 chapters / 90,000 words)" },
    { value: "epic_novel", label: "Epic novel (about 45 chapters / 150,000 words)" },
  ];

  function chosenBookLength(projection) {
    var composition = projection.working_composition;
    var dimension = composition && (composition.dimensions || []).find(function (item) {
      return item.category === "BOOK_LENGTH" && item.status !== "SUPERSEDED" && item.status !== "REJECTED";
    });
    if (dimension) return String(dimension.label || "").trim().toLowerCase().replace(/[ -]+/g, "_");
    var consequences = projection.identity_consequences;
    return consequences && consequences.length_chosen ? String(consequences.length_class) : "";
  }

  function identityLengthChosen(projection) {
    return !!chosenBookLength(projection);
  }

  function humanValue(value) {
    return String(value == null ? "" : value).replace(/_/g, " ");
  }

  // Everything accepting the Identity commits the Book to, including values
  // Auteur would otherwise derive silently (ending, length, arcs, placeholders).
  function identityConsequencesHtml(projection) {
    var c = projection.identity_consequences;
    if (!c) return "";
    var rows = [];
    var mode = String(c.mode || "");
    rows.push("<li><strong>Genre:</strong> " + escapeHtml(humanValue(c.genre)) + "</li>");
    rows.push("<li><strong>Story mode:</strong> " + escapeHtml(
      mode === "other" ? "not chosen (Auteur will not assume one)" : humanValue(mode)) + "</li>");
    if (c.ending_tone) {
      rows.push("<li><strong>Ending tone the Blueprint will require:</strong> " + escapeHtml(humanValue(c.ending_tone)) + "</li>");
    }
    var length = chosenBookLength(projection);
    rows.push("<li><strong>Book length:</strong> " + (length
      ? escapeHtml(humanValue(length))
      : '<span class="blocking-inline">not chosen yet' +
        (c.estimated_chapters ? " (the default would be " + escapeHtml(String(c.estimated_chapters)) + " chapters)" : "") +
        "</span>") + "</li>");
    var characters = (c.characters || []).map(function (character) {
      return escapeHtml(character.name) + " (" + escapeHtml(humanValue(character.role)) +
        (character.arc ? ", " + escapeHtml(humanValue(character.arc)) + " arc" : "") + ")";
    });
    if (characters.length) rows.push("<li><strong>Characters:</strong> " + characters.join("; ") + "</li>");
    var derived = (c.derived_roles || []).map(function (role) {
      return escapeHtml(role.name) + " — " + escapeHtml(humanValue(role.role)) +
        (role.arc ? ", " + escapeHtml(humanValue(role.arc)) + " arc" : "") +
        (role.placeholder ? " <em>(placeholder Auteur invents; not in your story)</em>" : "");
    });
    if (derived.length) rows.push("<li><strong>Roles the Blueprint will derive:</strong> " + derived.join("; ") + "</li>");
    var html = '<section class="identity-consequences" aria-label="What accepting this commits to">' +
      "<h4>What accepting this commits your Book to</h4><ul>" + rows.join("") + "</ul>";
    if ((c.hard_constraints || []).length) {
      html += "<h5>Must hold (requirements)</h5>" + listHtml(c.hard_constraints);
    }
    if ((c.not_this || []).length) {
      html += '<h5>Not this (exclusions: the story must avoid these)</h5><ul class="not-this-list">' +
        c.not_this.map(function (item) { return "<li>Avoid: " + escapeHtml(item) + "</li>"; }).join("") + "</ul>";
    }
    if (!length) {
      html += '<div class="book-length-control"><label for="identity-book-length">Confirm Book length before accepting</label>' +
        '<select id="identity-book-length"><option value="" selected disabled>Choose a single-Book length</option>' +
        BOOK_LENGTH_OPTIONS.map(function (option) {
          return '<option value="' + option.value + '">' + escapeHtml(option.label) + "</option>";
        }).join("") + '</select><button id="identity-set-book-length" type="button">Confirm Book length</button>' +
        '<p class="hint">Accepting the Story Identity locks the Book length, so choose it first.</p></div>';
    }
    return html + "</section>";
  }

  function renderIdentitySurface(projection) {
    var surface = $("identity-surface");
    var candidate = projection.identity_candidate;
    surface.hidden = projection.primary_surface !== "story_identity";
    if (surface.hidden) return;
    if (!candidate) {
      $("identity-candidate").innerHTML = '<p class="muted">Auteur is still assembling the story core.</p>';
      return;
    }
    var preview = projection.mapping_preview || {};
    var advanced = [
      ["What Auteur will carry forward", preview.becomes_canonical || []],
      ["Useful context kept for later", preview.remains_downstream_guidance || []],
      ["Source details preserved", preview.preserved_as_provenance || []],
      ["Still unresolved", preview.unresolved_not_representable || []],
    ];
    $("identity-candidate").innerHTML =
      "<h3>" + escapeHtml(candidate.title) + "</h3>" +
      '<p class="story-core-answer">' + escapeHtml(candidate.core_answer) + "</p>" +
      literarySourceReadingHtml(candidate.literary_source_reading) +
      detailsRow(
        "Advanced: what Auteur records",
        advanced.map(function (group) {
          return "<h4>" + escapeHtml(group[0]) + "</h4>" + listHtml(group[1]);
        }).join("")
      ) +
      identityMappingReviewHtml(candidate, preview) +
      identityConsequencesHtml(projection) +
      '<button id="accept-story-identity" class="continue-button"' +
      (identityLengthChosen(projection) ? "" : " disabled") + '>Yes, keep going</button>';
    Array.prototype.forEach.call(
      $("identity-candidate").querySelectorAll("button[data-preserve-identity-mapping]"),
      function (button) {
        button.addEventListener("click", function () {
          var label = button.getAttribute("data-preserve-identity-label");
          sendAction(
            "override-mapping",
            {
              mapping_id: button.getAttribute("data-preserve-identity-mapping"),
              replacement_value: button.getAttribute("data-preserve-identity-value"),
              rationale: "Kept the selected Story Direction " + label + " value after reviewing the composition.",
            },
            "Keeping the chosen direction " + label.toLowerCase()
          );
        });
      }
    );
    var identityLengthButton = $("identity-set-book-length");
    if (identityLengthButton) identityLengthButton.addEventListener("click", function () {
      var selectedLength = $("identity-book-length").value;
      if (!selectedLength) return;
      sendAction("add-dimension", {
        category: "BOOK_LENGTH",
        label: selectedLength,
        rationale: "The author explicitly confirmed this Book length before accepting the Story Identity.",
      }, "Set Book length");
    });
    $("accept-story-identity").addEventListener("click", function () {
      sendAction("accept-identity", {}, "Keeping this story core");
    });
  }

  function renderPrimarySurface(projection) {
    renderArchitectureSurface(projection);
    renderDiscoverySurface(projection);
    renderIdentitySurface(projection);
    var structural = projection.primary_surface === "structure" || projection.primary_surface === "complete";
    $("decision-card").hidden = !structural;
    renderSourceOrganization(projection);
  }

  function renderSourceOrganization(projection) {
    var panel = $("source-organization-panel");
    var proposal = projection.source_organization;
    var notice = projection.source_organization_notice;
    var visible = Boolean(notice) || (proposal && (projection.primary_surface === "structure" || projection.primary_surface === "complete"));
    panel.hidden = !visible;
    if (!visible) return;
    if (notice) {
      panel.innerHTML = '<h2>Source reference unavailable</h2><p role="status">' + escapeHtml(notice) + "</p>";
      return;
    }
    panel.innerHTML =
      '<h2>Source division alignment</h2>' +
      '<p>' + escapeHtml(proposal.title) + ' already has these five divisions. This is a working one-to-one alignment with Chapter slots; it does not infer chapter purposes, create Scene boundaries, or accept native Structure.</p>' +
      '<ol>' + (proposal.chapters || []).map(function (chapter) {
        return '<li><strong>Chapter ' + escapeHtml(String(chapter.chapter_index)) + ':</strong> ' +
          escapeHtml(chapter.source_heading) + ' <small>Source ' + escapeHtml(chapter.source_item_id) +
          ' #' + escapeHtml(chapter.source_heading.split(".")[0]) + ' · section ' +
          escapeHtml(chapter.source_section_sha256.slice(0, 12)) + '</small></li>';
      }).join("") + '</ol>' +
      '<p class="hint">Source snapshot ' + escapeHtml(proposal.source_manifest_sha256.slice(0, 12)) +
      ' · ' + escapeHtml(proposal.authority_status) + ' · No Scenes proposed.</p>';
  }

  function renderDecisionCard(projection) {
    var card = projection.decision_card;
    if (projection.primary_surface !== "structure" && projection.primary_surface !== "complete") {
      return;
    }
    var question = $("card-question");
    var optionsBox = $("card-options");
    var acceptedIds = (projection.canonical_refs || []).map(function (ref) { return ref.milestone_id; });
    var foundationAccepted = !((projection.revision || {}).active_revision_id) &&
      acceptedIds.indexOf("whole_story_structure") >= 0;
    if (foundationAccepted) {
      state.currentCardId = null;
      $("decision-card").classList.add("is-complete");
      state.structureCustomize = false;
      question.textContent = "✓ Story foundation ready";
      optionsBox.innerHTML =
        '<p class="completion-state">Your direction, story core, and story shape are set.</p>' +
        '<p class="phase-complete-next"><strong>Next:</strong> let Auteur prepare Chapter 1.</p>';
      $("card-why-now").textContent = "";
      $("card-recommendation").textContent = "";
      $("card-consequence").textContent = "";
      $("card-warnings").innerHTML = "";
      $("save-feedback").textContent = "Accepted story foundation.";
      $("continue-button").disabled = true;
      $("continue-button").hidden = true;
      $("continue-button").textContent = "Story foundation ready";
      $("continue-button").dataset.reviewStage = "";
      return;
    }
    $("decision-card").classList.remove("is-complete");
    $("continue-button").hidden = false;

    var structureEntry = structureNavigatorEntry(projection);
    var freshRecommendedShape =
      card &&
      card.stage === "story_structure" &&
      structureEntry &&
      structureEntry.answered_cards === 0 &&
      !(projection.revision || {}).active_revision_id &&
      !state.structureCustomize;
    if (freshRecommendedShape) {
      state.currentCardId = null;
      question.textContent = "Recommended story shape";
      $("card-position").textContent = "Auteur can offer a recommended story shape";
      optionsBox.innerHTML =
        '<div class="recommended-shape">' +
        '<p><strong>Start with Auteur\'s recommended pacing, reversal, and resolution.</strong></p>' +
        '<p>You can customize each craft decision instead if you already know what you want.</p>' +
        '<div class="surface-actions">' +
        '<button id="use-recommended-story-shape" type="button" class="continue-button">Use recommended story shape</button>' +
        '<button id="customize-story-shape" type="button">Customize story shape</button>' +
        "</div></div>";
      $("card-why-now").textContent =
        "This keeps the beginner path moving while preserving the full craft controls on demand.";
      $("card-recommendation").textContent = "";
      $("card-consequence").textContent =
        "You can revise the story shape later; this chooses Auteur's current recommendations as the starting point.";
      $("card-warnings").innerHTML = "";
      $("save-feedback").textContent = "";
      $("continue-button").hidden = true;
      $("continue-button").dataset.reviewStage = "";
      $("use-recommended-story-shape").addEventListener("click", useRecommendedStoryShape);
      $("customize-story-shape").addEventListener("click", function () {
        state.structureCustomize = true;
        renderDecisionCard(projection);
      });
      return;
    }

    if (!card) {
      state.currentCardId = null;
      question.textContent = "No decision card available.";
      optionsBox.innerHTML = "";
      $("card-why-now").textContent = "";
      $("card-recommendation").textContent = "";
      $("card-consequence").textContent = "";
      $("continue-button").disabled = true;
      return;
    }
    state.currentCardId = card.card_id;
    var workspace = projection.decision_workspace;
    question.textContent = card.question;
    $("card-position").textContent = workspace && workspace.current_focus ? workspace.current_focus.position : "";
    var selected = card.selected_option;
    optionsBox.innerHTML = (card.options || [])
      .map(function (option) {
        var checked = option === selected ? " checked" : "";
        return (
          '<label class="option-row"><input type="radio" name="decision-option" value="' +
          escapeHtml(option) +
          '"' +
          checked +
          " /> <span>" +
          escapeHtml(option) +
          "</span></label>"
        );
      })
      .join("");
    Array.prototype.forEach.call(
      optionsBox.querySelectorAll('input[name="decision-option"]'),
      function (input) {
        input.addEventListener("change", function () {
          // Autosave on select; the card stays put until Continue.
          sendSelect(input.value);
        });
      }
    );
    renderTutor(card);
    renderInspector(projection);
    $("card-consequence").textContent = workspace && workspace.immediate_consequence
      ? "What this choice changes: " + workspace.immediate_consequence
      : "";
    renderWarningsInline(projection, card);
    var currentEntry = (projection.navigator || []).filter(function (entry) {
      return entry.current_card_id === card.card_id;
    })[0];
    var finalCard = currentEntry && currentEntry.review_available;
    $("continue-button").disabled = !selected;
    $("continue-button").textContent = finalCard
      ? "Review " + (card.stage === "discover" ? "Discovery" :
        (card.stage === "story_identity" ? "Story Identity" : "Structure")) + " →"
      : "Continue →";
    $("continue-button").dataset.reviewStage = finalCard ? card.stage : "";
  }

  function renderReviews(projection) {
    var body = $("review-body");
    var reviews = projection.reviews || {};
    var acceptedIds = (projection.canonical_refs || []).map(function (ref) { return ref.milestone_id; });
    if (!((projection.revision || {}).active_revision_id) && acceptedIds.indexOf("whole_story_structure") >= 0) {
      body.innerHTML =
        '<div class="completion-summary phase-complete-banner" role="status">' +
        '<strong>Story foundation ready.</strong> Your direction, story core, and story shape are set.' +
        '<span>Next: prepare Chapter 1.</span></div>';
      return;
    }
    var stages = Object.keys(reviews).filter(function (stage) {
      return reviews[stage].review_available || reviews[stage].opened;
    });
    if (stages.length === 0) {
      body.innerHTML = "<p class=\"muted\">Answer every card in a stage to open its review.</p>";
      return;
    }
    body.innerHTML = stages
      .map(function (stage) {
        var review = reviews[stage];
        var inner = [];
        inner.push("<h3>" + escapeHtml(stageLabel(stage)) + "</h3>");
        if (review.synthesis) {
          inner.push('<p class="synthesis">' + escapeHtml(review.synthesis) + "</p>");
        }
        if (review.blockers && review.blockers.length > 0) {
          inner.push(
            '<p class="blocking-inline" role="alert">Blocked: ' +
              escapeHtml(review.blockers.join("; ")) +
              "</p>"
          );
        }
        var actions = projection.available_actions || [];
        var openAction = "open-review:" + stage;
        var acceptAction = stage === "discover" ? "accept-direction" :
          (stage === "story_identity" ? "accept-identity" : "accept-structure");
        if (actions.indexOf(openAction) >= 0) {
          var openClass = projection.primary_action && projection.primary_action.action_id === openAction
            ? "review-action primary-action"
            : "review-action";
          inner.push('<button class="' + openClass + '" data-command="open-review" data-stage="' + escapeHtml(stage) + '">Review ' + escapeHtml(stageLabel(stage)) + " →</button>");
        }
        if (actions.indexOf(acceptAction) >= 0) {
          var acceptLabel = stage === "discover" ? "Use this direction" :
            (stage === "story_identity" ? "Keep this story core" : "Use this story shape");
          var acceptClass = projection.primary_action && projection.primary_action.action_id === acceptAction
            ? "review-action primary-action"
            : "review-action";
          inner.push('<button class="' + acceptClass + '" data-command="' + acceptAction + '">' + acceptLabel + "</button>");
        }
        var revisionOpenAction = "open-revision:" + stage;
        var revisedAcceptAction = stage === "discover" ? "accept-revised-direction" :
          (stage === "story_identity" ? "accept-revised-identity" : "accept-revised-structure");
        if (actions.indexOf(revisionOpenAction) >= 0) {
          inner.push('<button class="review-action" data-command="open-revision" data-stage="' + escapeHtml(stage) + '">Open revision</button>');
        }
        if (actions.indexOf("cancel-revision") >= 0) {
          inner.push('<button class="review-action" data-command="cancel-revision">Cancel revision</button>');
        }
        if (actions.indexOf(revisedAcceptAction) >= 0) {
          var revisedLabel = stage === "discover" ? "Accept Revised Story Direction" :
            (stage === "story_identity" ? "Accept Revised Story Identity" : "Accept Revised Whole-Story Structure");
          var revisedClass = projection.primary_action && projection.primary_action.action_id === revisedAcceptAction
            ? "review-action primary-action"
            : "review-action";
          inner.push('<button class="' + revisedClass + '" data-command="' + revisedAcceptAction + '">' + revisedLabel + "</button>");
        }
        (review.card_summaries || []).forEach(function (summary) {
          var alignment = summary.guidance_alignment ||
            (summary.selected_option == null ? "unanswered" : "differs_from_guidance");
          var alignmentLabel = alignment === "unanswered" ? "unanswered" :
            (alignment === "follows_guidance" ? "follows guidance" : "differs from guidance");
          inner.push(
            detailsRow(
              (summary.label || "Card") + " — " + alignmentLabel,
              "<p>" +
                escapeHtml(summary.question || "") +
                "</p><p>Selected: " +
                escapeHtml(summary.selected_option == null ? "—" : summary.selected_option) +
                "</p>" +
                listHtml(summary.evidence)
            )
          );
        });
        return '<div class="review-stage">' + inner.join("") + "</div>";
      })
      .join("");
    Array.prototype.forEach.call(body.querySelectorAll("button[data-command]"), function (button) {
      button.addEventListener("click", function () {
        var command = button.getAttribute("data-command");
        var stage = button.getAttribute("data-stage");
        var payload = stage ? { stage: stage } : {};
        var dimensionId = button.getAttribute("data-dimension-id");
        if (dimensionId) {
          payload.dimension_id = dimensionId;
        }
        if (command === "add-dimension") {
          payload.category = button.getAttribute("data-category") || "RELATIONSHIP_THEMATIC";
          payload.label = button.getAttribute("data-label") || "Author-defined lens";
          payload.rationale = button.getAttribute("data-rationale") || "The author wants this lens to shape the story.";
        }
        if (command === "open-revision") {
          payload.revision_id = "browser-revision-" + Date.now().toString(36);
        }
        if (command.indexOf("accept-revised-") === 0 && projection.revision && projection.revision.active_revision_id) {
          payload.revision_id = projection.revision.active_revision_id;
        }
        sendAction(command, payload, button.textContent.trim());
      });
    });
  }

  function compositionDispositionLabel(disposition) {
    var labels = {
      MAPS_TO_CANON: "Will become part of the accepted story",
      CONTRIBUTES_TO_CANON: "May shape the accepted story",
      GUIDANCE_CONTEXT: "Will remain supporting context",
      PROVENANCE_ONLY: "Will remain source history",
      REQUIRES_AUTHOR_DECISION: "Needs author decision",
      NOT_REPRESENTABLE_BY_CURRENT_DOMAIN: "Not represented by current domain",
      NOT_RELEVANT_TO_THIS_MILESTONE: "Not relevant to this milestone",
    };
    return labels[disposition] || "Working proposal";
  }

  function architectureRoleLabel(role) {
    return role === "primary" ? "Primary" : (role === "supporting" ? "Supporting" : "Background");
  }

  function renderWorkingComposition(projection) {
    var body = $("composition-body");
    var bookLengthPanel = $("book-length-panel");
    var bookLengthBody = $("book-length-body");
    var orientation = projection.story_orientation;
    if (!orientation) {
      body.innerHTML = '<p class="muted">No story interpretation is available.</p>';
      bookLengthPanel.hidden = true;
      bookLengthBody.innerHTML = "";
      return;
    }
    var components = [];
    (orientation.story_map_facets || []).forEach(function (facet) {
      (facet.components || []).forEach(function (component) {
        components.push({ facet: facet, component: component });
      });
    });
    var parts = components.map(function (entry) {
      var component = entry.component;
      var controls = component.activation === "suppressed"
        ? '<button data-arch-command="restore-architecture-component" data-component-id="' + escapeHtml(component.component_id) + '">Restore</button>'
        : '<button data-arch-command="confirm-architecture-component" data-component-id="' + escapeHtml(component.component_id) + '">Confirm / keep</button>' +
          '<button data-arch-command="suppress-architecture-component" data-component-id="' + escapeHtml(component.component_id) + '">Reduce / remove</button>';
      controls += '<button data-arch-command="rename-architecture-component" data-component-id="' + escapeHtml(component.component_id) + '">Rename</button>';
      controls += '<button data-role="primary" data-component-id="' + escapeHtml(component.component_id) + '">Make primary</button>' +
        '<button data-role="supporting" data-component-id="' + escapeHtml(component.component_id) + '">Supporting</button>' +
        '<button data-role="flavor" data-component-id="' + escapeHtml(component.component_id) + '">Background</button>';
      (component.alternatives || []).forEach(function (alternative) {
        controls += '<button data-alternative="' + escapeHtml(alternative.label) + '" data-component-id="' +
          escapeHtml(component.component_id) + '">Choose ' + escapeHtml(alternative.label) + "</button>";
      });
      return '<article class="refinement-component"><h3>' + escapeHtml(component.label) + "</h3><p>" +
        escapeHtml(entry.facet.label) + " · " + escapeHtml(architectureRoleLabel(component.role)) +
        " · " + escapeHtml(component.certainty) + "</p><div class=\"surface-actions\">" + controls + "</div></article>";
    });
    parts.push('<div class="add-component"><h3>Add missing component</h3>' +
      '<label>Story aspect <select id="new-component-facet">' +
      '<option value="narrative_engine">Main story engine</option>' +
      '<option value="genre_constellation">Genre / story tradition</option>' +
      '<option value="aesthetic_framing">Emotional & aesthetic framing</option>' +
      '<option value="relationship_dynamic">Relationship & thematic dynamic</option>' +
      '<option value="setting_world">World & setting logic</option>' +
      '</select></label><label>Label <input id="new-component-label"></label>' +
      '<button id="add-architecture-component">Add missing component</button></div>');
    var composition = projection.working_composition;
    bookLengthPanel.hidden = !composition;
    if (composition) {
      var bookLengthOptions = [
        { value: "short_story", label: "Short story (about 1 chapter / 5,000 words)" },
        { value: "novella", label: "Novella (about 8 chapters / 35,000 words)" },
        { value: "novel", label: "Novel (about 25 chapters / 90,000 words)" },
        { value: "epic_novel", label: "Epic novel (about 45 chapters / 150,000 words)" },
      ];
      var currentBookLength = (composition.dimensions || []).find(function (dimension) {
        return dimension.category === "BOOK_LENGTH" &&
          dimension.status !== "SUPERSEDED" && dimension.status !== "REJECTED";
      });
      var currentBookLengthValue = currentBookLength
        ? String(currentBookLength.label || "").trim().toLowerCase().replace(/[ -]+/g, "_")
        : "";
      var lengthSelectOptions = '<option value="" disabled' +
        (bookLengthOptions.some(function (option) { return option.value === currentBookLengthValue; }) ? "" : " selected") +
        '>Choose a single-Book length</option>';
      bookLengthOptions.forEach(function (option) {
        lengthSelectOptions += '<option value="' + option.value + '"' +
          (option.value === currentBookLengthValue ? " selected" : "") + ">" + option.label + "</option>";
      });
      var identityAccepted = (projection.canonical_refs || []).some(function (reference) {
        return reference.milestone_id === "story_identity";
      });
      var identityRevisionActive = projection.revision && projection.revision.active_revision_id;
      var canSetBookLength = !identityAccepted || Boolean(identityRevisionActive);
      var revisionAction = canSetBookLength ? "" :
        '<button id="open-book-length-revision" type="button">Open a Story Identity revision</button>';
      bookLengthBody.innerHTML = '<div class="book-length-control">' +
        '<p class="hint">Optional author decision. Chapter and word counts are planning estimates, not fixed requirements. ' +
        'This updates a working Identity proposal; Story Identity review and acceptance make it canonical.</p>' +
        '<label for="book-length-choice">Single-Book length</label>' +
        '<select id="book-length-choice">' + lengthSelectOptions + '</select>' +
        '<button id="set-book-length-choice" type="button"' + (canSetBookLength ? "" : " disabled") +
        '>Set Book length</button>' +
        (canSetBookLength ? "" : '<p class="hint">Open a Story Identity revision before changing the accepted Book length.</p>' + revisionAction) +
        '</div>';
    } else {
      bookLengthBody.innerHTML = "";
    }
    if (composition && composition.mapping_records && composition.mapping_records.length) {
      parts.push(detailsRow("Advanced mapping details", "<ul>" + composition.mapping_records.map(function (mapping) {
        return "<li>" + escapeHtml(mapping.rationale) + " · " +
          escapeHtml(compositionDispositionLabel(mapping.disposition)) + "</li>";
      }).join("") + "</ul>"));
    }
    // Legacy compatibility tokens: data-composition-label, data-composition-rationale,
    // Add a relationship lens, data-command="acknowledge", acknowledge-remainder.
    body.innerHTML = parts.join("");
    Array.prototype.forEach.call(body.querySelectorAll("[data-arch-command]"), function (button) {
      button.addEventListener("click", function () {
        var command = button.getAttribute("data-arch-command");
        var payload = {
          component_id: button.getAttribute("data-component-id"),
          rationale: "Author refinement from the beginner workspace.",
        };
        if (command === "rename-architecture-component") {
          var label = window.prompt("New label");
          if (!label) return;
          payload.label = label;
        }
        sendAction(command, payload, button.textContent.trim());
      });
    });
    Array.prototype.forEach.call(body.querySelectorAll("[data-role]"), function (button) {
      button.addEventListener("click", function () {
        sendAction("set-architecture-component-role", {
          component_id: button.getAttribute("data-component-id"),
          role: button.getAttribute("data-role"),
          rationale: "Author changed the component emphasis.",
        }, button.textContent.trim());
      });
    });
    Array.prototype.forEach.call(body.querySelectorAll("[data-alternative]"), function (button) {
      button.addEventListener("click", function () {
        sendAction("choose-architecture-alternative", {
          component_id: button.getAttribute("data-component-id"),
          alternative_label: button.getAttribute("data-alternative"),
          rationale: "Author chose this interpretation.",
        }, button.textContent.trim());
      });
    });
    var addButton = $("add-architecture-component");
    if (addButton) addButton.addEventListener("click", function () {
      var label = $("new-component-label").value.trim();
      if (!label) return;
      sendAction("add-architecture-component", {
        facet: $("new-component-facet").value,
        label: label,
        role: "supporting",
        rationale: "Author added a missing story component.",
      }, "Add missing component");
    });
    var bookLengthButton = bookLengthBody.querySelector("#set-book-length-choice");
    if (bookLengthButton) bookLengthButton.addEventListener("click", function () {
      var selectedLength = $("book-length-choice").value;
      if (!selectedLength) return;
      sendAction("add-dimension", {
        category: "BOOK_LENGTH",
        label: selectedLength,
        rationale: "The author explicitly selected this finite Book length in Studio.",
      }, "Set Book length");
    });
    var openBookLengthRevisionButton = bookLengthBody.querySelector("#open-book-length-revision");
    if (openBookLengthRevisionButton) openBookLengthRevisionButton.addEventListener("click", function () {
      sendAction("open-revision", {
        stage: "story_identity",
        revision_id: nextCommandId("identity-revision"),
      }, "Opening Story Identity revision");
    });
  }

  function renderContinuation(projection) {
    var body = $("continuation-body");
    var continuation = projection.continuation;
    var acceptedIds = (projection.canonical_refs || []).map(function (ref) { return ref.milestone_id; });
    var foundationAccepted = !((projection.revision || {}).active_revision_id) &&
      acceptedIds.indexOf("whole_story_structure") >= 0;
    var stepByStepLabels = {
      "seed-blueprint": "Create Blueprint from accepted Identity",
      "propose-outline": "Create outline proposal",
      "reopen-outline": "Prepare a new Outline proposal",
      "accept-outline": "Continue with this outline",
      "propose-chapter-plan": "Plan Chapter 1",
      "accept-chapter-plan": "Continue with this chapter plan",
      "propose-scene-plans": "Plan scenes",
      "accept-scene-plans": "Continue with these scene plans",
      "prepare-draft-handoff": "Prepare Chapter 1 draft",
    };
    var projectedPrimary = projection.primary_action || null;
    var available = projection.available_actions || [];

    if (foundationAccepted && available.indexOf("seed-blueprint") >= 0) {
      body.innerHTML =
        '<section class="phase-transition chapter-launch" role="status" aria-label="Prepare the Blueprint">' +
        '<p class="phase-transition-kicker">One setup step remains</p>' +
        '<h3>Create the working Blueprint</h3>' +
        '<p>Auteur will derive this Blueprint from the accepted Story Identity. This keeps the accepted Identity and Structure unchanged. ' +
        'If no Book length was explicitly accepted, any seeded length is only a planning default. Set and accept a Book length in Story interpretation first if it should reflect author intent.</p>' +
        '<button type="button" class="continue-button primary-next-action" data-continuation-action="seed-blueprint">' +
        escapeHtml(stepByStepLabels["seed-blueprint"]) + " →</button>" +
        "</section>";
      var seedButton = body.querySelector("[data-continuation-action]");
      if (seedButton) seedButton.addEventListener("click", function () {
        sendAction("seed-blueprint", {}, seedButton.textContent.trim());
      });
      return;
    }

    if (!continuation && !foundationAccepted) {
      body.innerHTML = '<p class="muted">Finish the story shape to start Chapter 1.</p>';
      return;
    }

    var html = [];
    if (continuation && continuation.stale) {
      html.push(
        '<p class="blocking-inline" role="alert">' +
        escapeHtml(continuation.stale_reason || "The story changed; review the Chapter 1 plan before drafting.") +
        "</p>"
      );
      if (available.indexOf("propose-outline") >= 0) {
        html.push(
          '<section class="phase-transition" aria-label="Refresh stale outline proposal">' +
          '<p>The accepted Story Identity or Structure changed. Prepare a fresh working outline before continuing.</p>' +
          '<button type="button" data-stale-outline-refresh>Prepare a fresh outline proposal</button>' +
          '</section>'
        );
      }
    }

    var planningReady = continuation && continuation.draft_handoff &&
      continuation.draft_handoff.status === "ready";
    var hasSelectedLiterarySource = Boolean(
      projection.workspace && projection.workspace.literary_source
    );
    if (hasSelectedLiterarySource && continuation) {
      state.continuationCustomize = true;
    }
    var drafted = continuation && continuation.draft_status === "drafted";
    var accepted = continuation && continuation.draft_status === "accepted";

    if (foundationAccepted && !planningReady && !drafted && !accepted) {
      html.push(
        '<section class="phase-transition chapter-launch" role="status" aria-label="Chapter 1 planning">' +
        '<p class="phase-transition-kicker">Story foundation ready</p>' +
        '<h3>Ready for Chapter 1</h3>' +
        '<p>Auteur can build the working outline, Chapter 1 plan, and scene plan as one planning step. ' +
        'Auteur keeps those planning details separate so you can inspect them if you want.</p>' +
        "</section>"
      );

      if (state.continuationCustomize) {
        if (continuation && continuation.outline_proposal) {
          html.push("<h3>Whole-story outline</h3><p>" + escapeHtml(continuation.outline_proposal.title) + "</p>");
          if (continuation.outline_proposal.source_manifest_sha256) {
            var sourceDerivedChapters = (continuation.outline_proposal.chapters || []).every(function (chapter) {
              return !chapter.source_section_sha256;
            });
            html.push(sourceDerivedChapters
              ? '<p class="muted">These Chapter roles are a new working organization developed from selected source material. The source itself remains unchanged; no Scene boundaries are inferred.</p>'
              : '<p class="muted">The existing source divisions remain distinct. Outline review is separate from accepted native Structure; no Scene boundaries are inferred from these Chapters.</p>');
            if (continuation.outline_proposal.proposal_rationale) html.push('<p><strong>Why this organization:</strong> ' + escapeHtml(continuation.outline_proposal.proposal_rationale) + '</p>');
            if (continuation.outline_proposal.alternative_readings && continuation.outline_proposal.alternative_readings.length) html.push('<h4>Alternative readings</h4>' + listHtml(continuation.outline_proposal.alternative_readings));
            if (continuation.outline_proposal.tradeoffs && continuation.outline_proposal.tradeoffs.length) html.push('<h4>Tradeoffs</h4>' + listHtml(continuation.outline_proposal.tradeoffs));
            if (continuation.outline_proposal.risks && continuation.outline_proposal.risks.length) html.push('<h4>Risks to keep in view</h4>' + listHtml(continuation.outline_proposal.risks));
            if (continuation.outline_accepted) {
              html.push('<ol class="source-outline-reading">');
              (continuation.outline_proposal.chapters || []).forEach(function (chapter) {
                html.push('<li><h4>' + escapeHtml(chapter.source_heading || ("Chapter " + chapter.chapter_index + (chapter.role ? ": " + chapter.role : ""))) + '</h4>' +
                  '<p><strong>Function:</strong> ' + escapeHtml(chapter.role) + '</p>' +
                  '<p><strong>Purpose:</strong> ' + escapeHtml(chapter.purpose) + '</p>' +
                  '<p><strong>Reader after:</strong> ' + escapeHtml(chapter.reader_after) + '</p></li>');
              });
              html.push('</ol>');
              if (available.indexOf("reopen-outline") >= 0) {
                html.push('<button type="button" data-reopen-source-outline>Reopen Outline to revise</button>');
              }
            } else {
              html.push('<div class="source-outline-editor" aria-label="Review and revise source-grounded Outline">');
              (continuation.outline_proposal.chapters || []).forEach(function (chapter) {
                html.push('<fieldset class="source-outline-chapter"><legend>Chapter ' + chapter.chapter_index + ': ' + escapeHtml(chapter.source_heading || chapter.role || "Proposed literary role") + '</legend>');
                if (chapter.source_evidence) html.push('<blockquote><strong>Source evidence:</strong> ' + escapeHtml(chapter.source_evidence) + '</blockquote>');
                if (chapter.source_interpretation) html.push('<p><strong>Initial interpretation:</strong> ' + escapeHtml(chapter.source_interpretation) + '</p>');
                [
                  ["role", "Literary function", chapter.role],
                  ["purpose", "Chapter purpose", chapter.purpose],
                  ["advancing_threads", "Advancing threads (one per line)", (chapter.advancing_threads || []).join("\n")],
                  ["character_pressure", "Character pressure", chapter.character_pressure],
                  ["setup", "Setups (one per line)", (chapter.setup || []).join("\n")],
                  ["payoff", "Payoffs (one per line)", (chapter.payoff || []).join("\n")],
                  ["reader_after", "What the reader understands or experiences afterward", chapter.reader_after],
                  ["source_uncertainties", "Uncertainties (one per line)", (chapter.source_uncertainties || []).join("\n")],
                  ["proposed_developments", "Possible developments (one per line)", (chapter.proposed_developments || []).join("\n")]
                ].forEach(function (field) {
                  html.push('<label>' + escapeHtml(field[1]) + '<textarea data-outline-chapter="' + chapter.chapter_index + '" data-outline-field="' + field[0] + '">' + escapeHtml(field[2] || "") + '</textarea></label>');
                });
                html.push('</fieldset>');
              });
              html.push('</div><div class="surface-actions"><button type="button" data-save-source-outline>Save Outline revisions</button><button type="button" data-reject-source-outline>Reject this Outline proposal</button></div>');
            }
          } else {
            html.push(listHtml((continuation.outline_proposal.chapters || []).map(function (chapter) {
              return "Chapter " + chapter.chapter_index + ": " + chapter.purpose;
            })));
          }
          if (continuation.outline_proposal.structure_constraints && continuation.outline_proposal.structure_constraints.length) {
            html.push("<h4>Accepted Structure choices</h4>" + listHtml(continuation.outline_proposal.structure_constraints));
          }
        }
        var sourceOrganization = projection.source_organization;
        var needsSourceDerivedOutline = hasSelectedLiterarySource && !sourceOrganization &&
          !(continuation && continuation.outline_proposal) && available.indexOf("propose-outline") >= 0;
        if (needsSourceDerivedOutline) {
          html.push('<section class="phase-transition source-derived-outline" aria-label="Develop a working Outline from exploratory literary material">' +
            '<h3>Develop the literary organization</h3>' +
            '<p>The selected source has no explicit Chapter divisions. Ask your coding agent to propose a source-grounded working Outline, preserving what is established while marking interpretation and new development.</p>' +
            '<button type="button" class="continue-button primary-next-action" data-source-outline-prepare>Prepare source-grounded Outline request</button></section>');
        }
        if (state.sourceOutlineHandoff) {
          var outlineHandoff = state.sourceOutlineHandoff;
          html.push('<section class="quick-draft-host-controls source-outline-handoff" aria-label="Pending source-grounded Outline request">' +
            '<p class="hint">Auteur prepared this exact request. Have your coding agent read it and return the complete response envelope.</p>' +
            '<p>Request file: <code>' + escapeHtml(outlineHandoff.request_path) + '</code></p>' +
            '<p>Request SHA-256: <code>' + escapeHtml(outlineHandoff.request_sha256) + '</code></p>' +
            '<pre aria-label="Instructions for your coding agent">' + escapeHtml(sourceOutlineInstructions(outlineHandoff)) + '</pre>' +
            '<label for="source-outline-response">Paste the complete JSON response envelope</label>' +
            '<textarea id="source-outline-response" rows="8" spellcheck="false"></textarea>' +
            '<div class="surface-actions"><button type="button" data-source-outline-complete>Review working Outline</button></div></section>');
        }
        if (continuation && continuation.chapter_plan) {
          html.push("<h3>Chapter 1 plan</h3><p>" + escapeHtml(continuation.chapter_plan.what_changes) + "</p>");
        }
        if (continuation && continuation.scene_plans && continuation.scene_plans.length) {
          if (continuation.scene_plans_accepted) {
            html.push("<h3>Accepted Scene plans</h3>" + listHtml(continuation.scene_plans.map(function (scene) {
              return scene.scene_id + ": " + scene.purpose;
            })));
          } else {
            html.push('<h3>Working Scene proposal</h3><p>Refine these boundaries and purposes for this Chapter. They remain a proposal until you continue with them.</p>');
            html.push('<div aria-label="Review and revise working Scene proposal">' + continuation.scene_plans.map(scenePlanEditorHtml).join("") + '</div>');
            html.push('<div class="surface-actions"><button type="button" data-add-scene-plan>Add Scene</button><button type="button" data-save-scene-plans>Save Scene revisions</button></div>');
          }
        }
        var stepAction = needsSourceDerivedOutline ? null : projectedPrimary && stepByStepLabels[projectedPrimary.action_id]
          ? projectedPrimary.action_id
          : available.filter(function (action) { return stepByStepLabels[action]; })[0];
        if (stepAction) {
          html.push(
            '<button type="button" class="continue-button primary-next-action" data-continuation-action="' +
            escapeHtml(stepAction) + '">' + escapeHtml(stepByStepLabels[stepAction]) + " →</button>"
          );
        }
        if (!hasSelectedLiterarySource) html.push('<button type="button" data-streamlined-planning>Use streamlined planning</button>');
      } else {
        html.push(
          '<div class="surface-actions">' +
          '<button type="button" class="continue-button primary-next-action" data-chapter-launch="prepare">Plan Chapter 1 →</button>' +
          '<button type="button" data-continuation-customize>Plan step by step</button>' +
          "</div>"
        );
        if (projectedPrimary && projectedPrimary.reason) {
          html.push('<p class="muted primary-action-reason">' + escapeHtml(projectedPrimary.reason) + "</p>");
        }
      }
    }

    if (planningReady && !drafted && !accepted) {
      html.push(
        '<section class="chapter-launch-summary">' +
        '<p class="phase-transition-kicker">Chapter 1 launch</p>' +
        '<h3>Here is how Auteur will approach Chapter 1</h3>'
      );
      if (continuation.outline_proposal) {
        html.push("<p><strong>Story direction:</strong> " + escapeHtml(continuation.outline_proposal.title) + "</p>");
      }
      if (continuation.chapter_plan) {
        html.push("<p><strong>What Chapter 1 changes:</strong> " + escapeHtml(continuation.chapter_plan.what_changes) + "</p>");
      }
      if (continuation.scene_plans && continuation.scene_plans.length) {
        html.push(
          "<p><strong>Likely movement:</strong></p>" +
          listHtml(continuation.scene_plans.map(function (scene) { return scene.purpose; }))
        );
      }
      html.push(
        detailsRow(
          "Planning details",
          (continuation.outline_proposal
            ? "<h4>Whole-story outline</h4>" +
              listHtml((continuation.outline_proposal.chapters || []).map(function (chapter) {
                return "Chapter " + chapter.chapter_index + ": " + chapter.purpose;
              })) +
              (continuation.outline_proposal.structure_constraints && continuation.outline_proposal.structure_constraints.length
                ? "<h4>Accepted Structure choices</h4>" + listHtml(continuation.outline_proposal.structure_constraints)
                : "")
            : "") +
          (continuation.scene_plans && continuation.scene_plans.length
            ? "<h4>Scene plan</h4>" +
              listHtml(continuation.scene_plans.map(function (scene) {
                return scene.scene_id + ": " + scene.purpose;
              }))
            : "")
        ) +
        '<div class="surface-actions">' +
        (projectedPrimary && projectedPrimary.action_id === "prepare-host-agent-chapter"
          ? '<button type="button" class="continue-button primary-next-action" data-chapter-launch="host-agent">' +
            escapeHtml(projectedPrimary.label) + " →</button>"
          : "") +
        (available.indexOf("draft-chapter-1") >= 0
          ? '<details><summary>Use a configured provider instead</summary>' +
            '<button type="button" data-chapter-launch="draft">Draft with configured provider</button>' +
            '</details>'
          : "") +
        '</div>' +
        "</section>"
      );
      if (state.chapterAgentHandoff) {
        var handoff = state.chapterAgentHandoff;
        html.push(
          '<section class="quick-draft-host-controls chapter-agent-handoff" data-testid="chapter-agent-handoff" aria-label="Pending Chapter coding-agent request">' +
          '<p class="hint">Auteur prepared the exact request below. This browser cannot invoke the coding agent; give these instructions to the agent working in this project.</p>' +
          '<p>Request file: <code>' + escapeHtml(handoff.request_path) + '</code></p>' +
          '<p>Request SHA-256: <code>' + escapeHtml(handoff.request_sha256) + '</code></p>' +
          '<pre data-chapter-agent-instructions aria-label="Instructions for your coding agent">' +
          escapeHtml(chapterAgentInstructions(handoff)) + '</pre>' +
          '<div class="surface-actions">' +
          '<button type="button" data-chapter-agent-copy>Copy agent instructions</button>' +
          '<button type="button" data-chapter-agent-check>Check for Chapter</button>' +
          '</div></section>'
        );
      }
    }

    if (drafted) {
      html.push(
        '<section class="chapter-launch-summary">' +
        '<h3>Chapter 1 is ready</h3>' +
        '<p>Read the generated draft below. It is still a working draft until you explicitly keep it.</p>' +
        '<button type="button" class="continue-button primary-next-action" data-chapter-launch="read">Read Chapter 1 →</button>' +
        "</section>"
      );
    } else if (accepted && !(currentChapterFromQuery() > 1)) {
      // The launch surface describes Chapter 1 only; later Chapters carry
      // their own kept status in the Chapter review (T4 trial).
      html.push(
        '<section class="chapter-launch-summary"><h3>Chapter 1 is kept</h3>' +
        '<p>The accepted chapter is now part of the story.</p></section>'
      );
    }

    body.innerHTML = html.join("");

    var refreshOutlineButton = body.querySelector("[data-stale-outline-refresh]");
    if (refreshOutlineButton) refreshOutlineButton.addEventListener("click", function () {
      state.continuationCustomize = true;
      sendAction("propose-outline", {}, refreshOutlineButton.textContent.trim());
    });
    var sourceOutlinePrepareButton = body.querySelector("[data-source-outline-prepare]");
    if (sourceOutlinePrepareButton) sourceOutlinePrepareButton.addEventListener("click", prepareSourceOutline);
    var sourceOutlineCompleteButton = body.querySelector("[data-source-outline-complete]");
    if (sourceOutlineCompleteButton) sourceOutlineCompleteButton.addEventListener("click", completeSourceOutline);

    var planButton = body.querySelector('[data-chapter-launch="prepare"]');
    if (planButton) planButton.addEventListener("click", prepareChapterLaunch);
    var draftButton = body.querySelector('[data-chapter-launch="draft"]');
    if (draftButton) draftButton.addEventListener("click", draftAndShowChapterOne);
    var agentButton = body.querySelector('[data-chapter-launch="host-agent"]');
    if (agentButton) agentButton.addEventListener("click", prepareChapterAgentDraft);
    var copyAgentButton = body.querySelector("[data-chapter-agent-copy]");
    if (copyAgentButton) copyAgentButton.addEventListener("click", copyChapterAgentHandoff);
    var checkAgentButton = body.querySelector("[data-chapter-agent-check]");
    if (checkAgentButton) checkAgentButton.addEventListener("click", checkChapterAgentDraft);
    var readButton = body.querySelector('[data-chapter-launch="read"]');
    if (readButton) readButton.addEventListener("click", function () { openChapterReview(1); });

    var customize = body.querySelector("[data-continuation-customize]");
    if (customize) customize.addEventListener("click", function () {
      state.continuationCustomize = true;
      renderContinuation(projection);
    });
    var streamline = body.querySelector("[data-streamlined-planning]");
    if (streamline) streamline.addEventListener("click", function () {
      state.continuationCustomize = false;
      renderContinuation(projection);
    });

    var saveSourceOutline = body.querySelector("[data-save-source-outline]");
    if (saveSourceOutline) saveSourceOutline.addEventListener("click", function () {
      var chapters = (continuation.outline_proposal.chapters || []).map(function (chapter) {
        var revised = Object.assign({}, chapter);
        body.querySelectorAll('[data-outline-chapter="' + chapter.chapter_index + '"]').forEach(function (input) {
          var field = input.getAttribute("data-outline-field");
          var value = input.value;
          revised[field] = ["advancing_threads", "setup", "payoff", "source_uncertainties", "proposed_developments"].indexOf(field) >= 0
            ? value.split("\n").map(function (item) { return item.trim(); }).filter(Boolean)
            : value;
        });
        return revised;
      });
      sendAction("revise-outline", { chapters: chapters }, "Saving Outline revisions", { keepStatus: true })
        .then(function (saved) {
          if (saved) setStatus("Outline revisions saved (" + chapters.length + " chapters).");
        });
    });
    var addScenePlan = body.querySelector("[data-add-scene-plan]");
    var scenePlanHolder = body.querySelector('[aria-label="Review and revise working Scene proposal"]');
    if (scenePlanHolder) scenePlanHolder.addEventListener("click", function (event) {
      var removeButton = event.target.closest("[data-remove-scene-plan]");
      if (removeButton) removeButton.closest(".source-scene-plan").remove();
    });
    if (addScenePlan) addScenePlan.addEventListener("click", function () {
      var sceneNumber = scenePlanHolder.querySelectorAll(".source-scene-plan").length + 1;
      var outline = continuation.outline_proposal || {};
      scenePlanHolder.insertAdjacentHTML("beforeend", scenePlanEditorHtml(emptyScenePlan(sceneNumber, outline), sceneNumber - 1));
    });
    var saveScenePlans = body.querySelector("[data-save-scene-plans]");
    if (saveScenePlans) saveScenePlans.addEventListener("click", function () {
      var scenePlans = Array.from(scenePlanHolder.querySelectorAll(".source-scene-plan")).map(function (fieldset) {
        var scene = {};
        fieldset.querySelectorAll("[data-scene-field]").forEach(function (input) {
          var field = input.getAttribute("data-scene-field");
          var value = input.value.trim();
          scene[field] = ["key_events", "continuity_constraints"].indexOf(field) >= 0
            ? input.value.split("\n").map(function (item) { return item.trim(); }).filter(Boolean)
            : (field === "location" && !value ? null : value);
        });
        scene.key_events_overridden = true;
        scene.source_cartographer_scene = JSON.parse(fieldset.querySelector("[data-scene-source]").value);
        return scene;
      });
      sendAction("revise-scene-plans", { scene_plans: scenePlans }, "Saving Scene revisions");
    });
    var rejectSourceOutline = body.querySelector("[data-reject-source-outline]");
    if (rejectSourceOutline) rejectSourceOutline.addEventListener("click", function () {
      sendAction("reject-outline", {}, "Rejecting this Outline proposal");
    });
    var reopenSourceOutline = body.querySelector("[data-reopen-source-outline]");
    if (reopenSourceOutline) reopenSourceOutline.addEventListener("click", function () {
      sendAction("reopen-outline", {}, "Reopening the Outline for revision");
    });

    var stepButton = body.querySelector("[data-continuation-action]");
    if (stepButton) stepButton.addEventListener("click", function () {
      var action = stepButton.getAttribute("data-continuation-action");
      sendAction(action, {}, stepButton.textContent.trim());
    });
  }

  function render(projection) {
    if (!projection) {
      return;
    }
    rememberProjection(projection);
    renderNavigator(projection);
    renderStoryMap(projection);
    renderPrimarySurface(projection);
    renderDecisionCard(projection);
    renderInspector(projection);
    syncInspector();
    renderReviews(projection);
    renderWorkingComposition(projection);
    renderContinuation(projection);
    renderLiterarySource(projection);
  }

  function studioProseDraftReadiness(projection) {
    var continuation = projection && projection.continuation;
    if (!continuation) {
      return { ready: false, reason: "Finish the accepted Chapter 1 planning before using Studio working prose." };
    }
    if (continuation.draft_status === "accepted") {
      return { ready: false, reason: "Chapter 1 is already accepted; use the existing revision path." };
    }
    if (!continuation.chapter_plan_accepted || !continuation.scene_plans_accepted) {
      return { ready: false, reason: "Accept the Chapter 1 plan and scene plans before using Studio working prose as a draft." };
    }
    if (!continuation.draft_handoff || continuation.draft_handoff.status !== "ready") {
      return { ready: false, reason: "Prepare the Chapter 1 draft handoff first." };
    }
    if ((projection.available_actions || []).indexOf("seed-blueprint") >= 0) {
      return { ready: false, reason: "Create the Blueprint from accepted story setup before staging Studio working prose." };
    }
    return { ready: true, reason: "" };
  }

  function studioProseDraftAction(source, sourceItem, item, projection) {
    if (!sourceItem || sourceItem.kind !== "scene" || !String(sourceItem.content || "").trim()) return "";
    if (source.scope !== "book") {
      return '<p class="hint">This Studio snapshot has ' + escapeHtml(String(source.scope || "unknown")) +
        ' scope. The Chapter 1 working-prose bridge is available only for book-scope snapshots.</p>';
    }
    var readiness = studioProseDraftReadiness(projection);
    if (!readiness.ready) return '<p class="hint">' + escapeHtml(readiness.reason) + '</p>';
    return '<button type="button" class="continue-button" data-use-studio-prose="' +
      escapeHtml(item.item_id) + '">Use this working prose as a new Chapter 1 draft</button>' +
      '<p class="hint">Creates a working draft only. Nothing is accepted; use the existing Keep this draft path.</p>';
  }

  function renderLiterarySource(projection) {
    var panel = $("literary-source-context");
    if (!panel) return;
    var source = projection && projection.workspace && projection.workspace.literary_source;
    if (!source) {
      panel.hidden = true;
      return;
    }
    panel.hidden = false;
    $("literary-source-summary").textContent =
      "Working " + source.scope + " scope from Studio Canvas " + source.canvas_id +
      " revision " + source.canvas_revision + ". This snapshot is preserved as source material; Identity and Structure decisions remain separate.";
    var architecture = source.studio_architecture;
    var architectureHtml = architecture
      ? '<details><summary>Working Studio Architecture Â· WORKING / NOT ACCEPTED</summary>' +
        '<p class="hint">Canvas revision ' + escapeHtml(String(architecture.canvas_revision)) +
        ' Â· request SHA-256 ' + escapeHtml(architecture.candidate_request_sha256) +
        ' Â· candidate SHA-256 ' + escapeHtml(architecture.candidate_sha256) +
        '. This is preserved as interpretive context; it has not been accepted as Story Identity or Structure.</p>' +
        '<pre>' + escapeHtml(JSON.stringify(architecture.candidate, null, 2)) + '</pre></details>'
      : "";
    $("literary-source-items").innerHTML = architectureHtml + (source.items || []).map(function (item) {
      var sourceItem = item.canvas_item || {};
      return '<details><summary>' + escapeHtml(sourceItem.title) + ' · ' + escapeHtml(sourceItem.kind) +
        '</summary><p class="hint">Source item ' + escapeHtml(item.item_id) +
        ' · content SHA-256 ' + escapeHtml(item.content_sha256) + '</p><pre>' +
        escapeHtml(sourceItem.content) + '</pre>' +
        (sourceItem.scene_intent ? '<p><strong>Scene intention:</strong> ' + escapeHtml(sourceItem.scene_intent) + '</p>' : '') +
        (sourceItem.scene_reader_experience ? '<p><strong>Reader experience:</strong> ' + escapeHtml(sourceItem.scene_reader_experience) + '</p>' : '') +
        (sourceItem.scene_premise ? '<p><strong>Scene premise:</strong> ' + escapeHtml(sourceItem.scene_premise) + '</p>' : '') +
        studioProseDraftAction(source, sourceItem, item, projection) +
        '</details>';
    }).join("");
    Array.prototype.forEach.call(
      $("literary-source-items").querySelectorAll("[data-use-studio-prose]"),
      function (button) {
        button.addEventListener("click", function () {
          var itemId = button.getAttribute("data-use-studio-prose");
          if (!itemId) return;
          button.disabled = true;
          sendAction(
            "use-studio-working-prose-draft",
            { source_item_id: itemId },
            "Staging Studio working prose"
          ).then(function (next) {
            if (!next) {
              button.disabled = false;
              return null;
            }
            return openChapterReview(1).then(function (review) {
              var reviewPanel = $("post-draft-review");
              if (reviewPanel) reviewPanel.scrollIntoView({ behavior: "smooth", block: "start" });
              return review;
            });
          });
        });
      }
    );
  }

  function bookUpdateStatusLabel(status) {
    var labels = {
      not_started: "not started",
      reconciled: "up to date",
      partially_reconciled: "partly updated",
      divergent: "needs review",
      abandoned: "stopped",
      superseded: "replaced by a newer update",
    };
    return labels[status] || String(status || "not started").replace(/_/g, " ");
  }

  function bookAuthorityLabel(status) {
    if (!status || status === "DERIVED / NOT CANON") return "WORKING / NOT ACCEPTED";
    return String(status).replace(/DERIVED/g, "WORKING").replace(/NOT CANON/g, "NOT ACCEPTED");
  }

  function renderBookNoticeList(items, emptyText) {
    var notices = items || [];
    if (!notices.length) return '<p class="muted">' + escapeHtml(emptyText) + "</p>";
    return '<ul class="book-orientation-list">' + notices.map(function (item) {
      var chapter = item.chapter_index ? "Chapter " + item.chapter_index + " · " : "";
      return "<li><strong>" + escapeHtml(chapter + (item.state || "")) +
        "</strong><br>" + escapeHtml(item.summary || "") + "</li>";
    }).join("") + "</ul>";
  }

  function renderBookProgress(progress) {
    var chapter = Number(progress.current_chapter || 1);
    var chapterState = progress.current_chapter_state || "Working";
    $("book-current-position").textContent = "Chapter " + chapter + " · " + chapterState;
    $("book-orientation-reason").textContent =
      progress.orientation_reason || "Auteur is orienting this Book from kept and working Chapter state.";
    $("book-recent-changes").innerHTML = renderBookNoticeList(
      progress.recent_changes,
      "No kept story changes yet."
    );
    $("book-pending-updates").innerHTML = renderBookNoticeList(
      progress.pending_updates,
      "Nothing unresolved is currently blocking your writing."
    );
    $("book-needs-attention").innerHTML = renderBookNoticeList(
      progress.needs_attention,
      "Nothing needs attention."
    );
    $("book-next-story-action").textContent =
      progress.next_story_action || "Continue writing";
    $("book-review-copy").hidden = !(
      progress.next_story_action === "Review your Book" &&
      String(progress.book_expression || "").indexOf("accepted") === 0
    );
    var openChapter = $("book-open-current-chapter");
    var actionChapter = Number(progress.next_action_chapter);
    if (Number.isInteger(actionChapter) && actionChapter > 0) {
      openChapter.hidden = false;
      openChapter.dataset.chapter = String(actionChapter);
      openChapter.textContent = "Open Chapter " + actionChapter;
    } else {
      openChapter.hidden = true;
      openChapter.dataset.chapter = "";
    }

    $("book-progress-summary").textContent =
      progress.accepted_chapters + " accepted chapter(s) · " +
      progress.planned_chapters + " planned chapter(s).";
    $("book-expression-status").textContent = progress.book_expression || "missing";
    $("book-reconciliation-status").textContent = bookUpdateStatusLabel(progress.reconciliation_status);
    $("book-next-command").textContent = progress.next_command || "No owning command is currently required.";
    $("book-authority-status").textContent = bookAuthorityLabel(progress.authority_status);

    if (progress.publication_ready) {
      $("book-publication-status").innerHTML =
        "<p><strong>Publication handoff ready.</strong> The accepted Book passed the existing publishing preflight.</p>" +
        listHtml(progress.publish_commands || []);
    } else {
      $("book-publication-status").innerHTML =
        '<p class="muted"><strong>Publication not ready:</strong> ' +
        escapeHtml(progress.publication_blocker || "An accepted Book is required.") +
        "</p>";
    }
  }

  function loadBookProgress() {
    return fetch("/api/beginner/book/progress", {
      headers: { Accept: "application/json" },
    })
      .then(readJson)
      .then(function (progress) {
        renderBookProgress(progress);
        return progress;
      })
      .catch(function (error) {
        $("book-progress-summary").textContent =
          "Unable to load whole-book progress: " + error.message;
        return null;
      });
  }

  function downloadBookReviewCopy() {
    var button = $("book-review-copy");
    var status = $("book-review-copy-status");
    button.disabled = true;
    status.textContent = "Preparing the current accepted Book…";
    return fetch("/api/beginner/book/review-copy", {
      headers: { Accept: "application/json" },
    })
      .then(readJson)
      .then(function (reviewCopy) {
        var blob = new Blob([reviewCopy.content], { type: "text/markdown;charset=utf-8" });
        var url = window.URL.createObjectURL(blob);
        var link = document.createElement("a");
        link.href = url;
        link.download = reviewCopy.filename;
        link.hidden = true;
        document.body.appendChild(link);
        link.click();
        link.remove();
        window.setTimeout(function () { window.URL.revokeObjectURL(url); }, 1000);
        status.textContent = "Clean accepted Book downloaded for review. No story state changed.";
      })
      .catch(function (error) {
        status.textContent = "Unable to prepare the Book review copy: " + error.message;
      })
      .finally(function () {
        button.disabled = false;
      });
  }

  function currentChapterFromQuery() {
    try {
      var params = new URLSearchParams(window.location.search);
      var value = params.get("chapter");
      if (!value) return null;
      var parsed = Number(value);
      return Number.isInteger(parsed) && parsed > 0 ? parsed : null;
    } catch (error) {
      return null;
    }
  }

  // Opening a Chapter that has no draft yet means planning it from the
  // accepted previous Chapter; reloading its empty review would loop.
  function openCurrentChapter(chapter) {
    if (chapter <= 1) return openChapterReview(chapter);
    return fetch("/api/beginner/chapters/" + chapter + "/review", {
      headers: { Accept: "application/json" },
    })
      .then(readJson)
      .then(function (review) { return review && review.draft_text ? review : null; })
      .catch(function () { return null; })
      .then(function (review) {
        if (review) return openChapterReview(chapter);
        return openChapterReview(chapter - 1).then(function (previous) {
          if (previous && previous.accepted) return loadNextChapterPlan();
          return previous;
        });
      });
  }

  function openChapterReview(chapter) {
    var url = new URL(window.location.href);
    url.searchParams.set("chapter", String(chapter));
    window.history.pushState({}, "", url.pathname + url.search);
    return loadPostDraftReview();
  }

  function draftImportSourceHtml(importSource, planningFingerprint) {
    if (!importSource) return "";
    var pieces = [];
    if (importSource.source_kind === "studio_working_prose" || importSource.manifest_sha256) {
      pieces.push("Studio scene " + String(importSource.item_title || importSource.item_id || "unknown"));
      if (importSource.item_id) pieces.push("Item " + String(importSource.item_id));
      if (importSource.scope) pieces.push("Scope " + String(importSource.scope));
      if (importSource.canvas_revision != null) pieces.push("Canvas revision " + String(importSource.canvas_revision));
      if (importSource.manifest_sha256) pieces.push("Snapshot " + String(importSource.manifest_sha256).slice(0, 12));
      if (importSource.item_content_sha256) pieces.push("Content " + String(importSource.item_content_sha256).slice(0, 12));
    } else {
      pieces.push("Imported working draft");
      if (importSource.source_ref) pieces.push("Source " + String(importSource.source_ref));
      if (importSource.source_sha256) pieces.push("Source SHA-256 " + String(importSource.source_sha256).slice(0, 12));
    }
    if (planningFingerprint) pieces.push("Planning " + String(planningFingerprint).slice(0, 12));
    return '<p class="hint"><strong>Working draft source:</strong> ' +
      pieces.map(escapeHtml).join(" - ") + "</p>";
  }

  function renderCriticHandoff(chapter, review) {
    var panel = $("critic-handoff");
    var prepare = $("critic-prepare");
    var submit = $("critic-submit");
    var status = $("critic-status");
    var answer = $("critic-response");
    var request;
    // A new projection invalidates outstanding callbacks, even for the same Chapter.
    function current() {
      return prepare.onclick === start && currentChapterFromQuery() === chapter;
    }
    function post(action, body) {
      return fetch("/api/beginner/chapters/" + chapter + "/review-host-agent-" + action, {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify(body),
      }).then(readJson);
    }
    async function start() {
      if (!current()) return;
      prepare.disabled = true;
      status.textContent = "Preparing review…";
      try {
        var handoff = await post("prepare", {
          draft_version: review.draft_version,
          candidate_sha256: review.draft_sha256,
        });
        if (!current()) return;
        request = handoff.request;
        $("critic-path").textContent = ".auteur/beginner/chapter-reviews/" + request.request_sha256 + "/request.json";
        $("critic-request").value = JSON.stringify(request, null, 2);
        prepare.hidden = true;
        $("critic-exchange").hidden = false;
        status.textContent = "Ready for Chapter " + chapter + ", draft " + review.draft_version + ".";
      } catch (error) {
        if (!current()) return;
        status.textContent = error.message;
        prepare.disabled = false;
      }
    }
    panel.hidden = !review.review_action_ready;
    prepare.onclick = start;
    prepare.disabled = prepare.hidden = submit.disabled = answer.readOnly = false;
    $("critic-exchange").hidden = true;
    $("critic-request").value = answer.value = "";
    $("critic-path").textContent = status.textContent = "";
    submit.onclick = async function () {
      if (!current() || !request) return;
      var response;
      try {
        response = JSON.parse(answer.value);
      } catch (_) {
        status.textContent = "Paste a JSON object without Markdown fences.";
        return;
      }
      if (!response || response.request_sha256 !== request.request_sha256) {
        status.textContent = "This answer belongs to a different request or lacks its fingerprint. Check the request above.";
        return;
      }
      submit.disabled = answer.readOnly = true;
      status.textContent = "Checking feedback against your draft…";
      try {
        await post("response", { response: response });
        if (!current()) return;
        status.textContent = "Feedback saved. Refreshing Chapter…";
        await loadPostDraftReview();
      } catch (error) {
        if (!current()) return;
        status.textContent = error.message;
        submit.disabled = answer.readOnly = false;
      }
    };
  }

  function renderPostDraftReview(chapter, review) {
    var panel = $("post-draft-review");
    if (!panel) return;
    panel.hidden = false;
    $("post-draft-heading").textContent = "Chapter " + chapter;
    $("post-draft-status").textContent =
      "Chapter " + chapter + " · " + String(review.production_status || "unknown").replace(/_/g, " ");
    $("post-draft-next-action").textContent = review.recommended_next_action || "Review the current chapter state.";

    var evidence = [];
    if (typeof review.draft_text === "string") {
      evidence.push(
        '<article class="chapter-draft"><h4>Chapter ' + chapter + ' draft</h4>' +
        '<div class="draft-prose" aria-label="Chapter draft prose">' +
        escapeHtml(review.draft_text) +
        "</div></article>"
      );
    }
    var prior = review.revision_comparison;
    if (prior) {
      evidence.push('<details id="revision-comparison"><summary>Compare with draft ' +
        prior.version + '</summary><p><strong>Your revision aim</strong></p><div class="draft-prose">' +
        escapeHtml(prior.aim) + '</div><h4>Earlier draft ' + prior.version +
        '</h4><div class="draft-prose">' + escapeHtml(prior.text) + '</div></details>');
    }
    if (review.import_source) {
      evidence.push(draftImportSourceHtml(review.import_source, review.planning_fingerprint));
      evidence.push(detailsRow(
        "Draft provenance",
        "<pre>" + escapeHtml(JSON.stringify({
          import_source: review.import_source,
          planning_fingerprint: review.planning_fingerprint || null
        }, null, 2)) + "</pre>"
      ));
    }
    var evidenceContainer = $("post-draft-evidence");
    evidenceContainer.dataset.draftVersion = review.draft_version == null ? "" : String(review.draft_version);
    evidenceContainer.dataset.candidateSha256 = review.draft_sha256 || "";
    var reviewNotes = [];
    renderCriticHandoff(chapter, review);
    if (review.review_available) {
      evidence.push('<p role="status">Review complete · ' + (review.blocking_findings || []).length +
        ' blocking findings · ' + (review.warnings || []).length + ' warnings</p>');
    }
    if (review.review_error && !review.review_action_ready) {
      var reviewLead = review.accepted
        ? "Accepted Chapter preserved."
        : "Automated review unavailable.";
      var reviewFollowup = review.accepted
        ? "The acceptance remains unchanged; this review warning does not reopen the Chapter."
        : "Read the draft before deciding whether to keep it.";
      evidence.push(
        '<p class="hint" data-review-unavailable><strong>' + reviewLead + '</strong> ' +
        escapeHtml(review.review_error) + " " + reviewFollowup + "</p>"
      );
    }
    if (review.blocking_findings && review.blocking_findings.length) {
      reviewNotes.push("<h4>Needs attention</h4>" + listHtml(review.blocking_findings));
    }
    if (review.warnings && review.warnings.length) {
      reviewNotes.push("<h4>Auteur noticed</h4>" + listHtml(review.warnings));
    }
    if (review.plan_alignment) {
      reviewNotes.push(
        "<h4>Planning comparison</h4><pre>" +
        escapeHtml(JSON.stringify(review.plan_alignment, null, 2)) +
        "</pre>"
      );
    }
    if (reviewNotes.length) {
      evidence.push(detailsRow("Auteur review", reviewNotes.join("")));
    }
    evidenceContainer.innerHTML = evidence.join("") ||
      '<p class="muted">No Chapter ' + chapter + ' draft exists yet.</p>';

    var runReview = $("post-draft-run-review");
    var reviewMissing = typeof review.review_error === "string" &&
      /^review artifact missing for draft_v\d+$/.test(review.review_error);
    runReview.hidden = !review.automated_review_available ||
      !reviewMissing || !review.source_draft || review.accepted || review.stale || !review.draft_sha256;
    $("post-draft-review-provider-note").hidden = runReview.hidden;
    $("artistic-revision-panel").hidden = !(
      chapter > 1 && review.source_draft && review.draft_version != null &&
      !review.accepted && !review.stale && !review.review_stale
    );

    var accept = $("post-draft-accept");
    var revise = $("post-draft-revise");
    var planNext = $("post-draft-plan-next");
    var reconcile = $("post-draft-reconcile");
    var needsReconciliation =
      !!review.reconciliation_available &&
      !review.accepted &&
      !!review.source_draft &&
      !review.stale;

    reconcile.hidden = !needsReconciliation;
    if (needsReconciliation) {
      var discoveries = review.creative_discoveries || [];
      $("post-draft-discoveries").innerHTML = discoveries.length
        ? discoveries.map(function (item) {
            return '<article class="discovery-chip"><strong>' +
              escapeHtml(item.label || "Story change") +
              '</strong><p>' + escapeHtml(item.value || "") + "</p></article>";
          }).join("")
        : '<p>Auteur noticed that the draft changed after its previous review.</p>';
    }

    accept.hidden =
      review.accepted ||
      !review.source_draft ||
      review.stale ||
      !!review.review_stale ||
      needsReconciliation ||
      (review.blocking_findings || []).length > 0;
    revise.hidden = review.accepted || !review.source_draft || needsReconciliation ||
      (chapter > 1 && $("artistic-revision-panel").hidden);
    planNext.hidden = !review.accepted || (!!state.workspaceId && chapter > 0);
    accept.textContent = "Keep this draft";
    revise.textContent = "Revise";
    planNext.textContent = "Plan Chapter " + (chapter + 1);
  }

  function updateNextChapterAvailability(review) {
    var button = $("post-draft-plan-next");
    if (!button) return;
    // Scene Realization is optional: next-Chapter planning reads the accepted
    // Chapter prose, not realized Scenes, so it must not gate planning.
    button.hidden = !review || !review.accepted;
  }

  function renderSelectedSceneRealization() {
    var select = $("scene-realization-scene");
    var data = state.sceneRealization;
    if (!select || !data || !Array.isArray(data.scenes)) return;
    var selected = data.scenes.find(function (scene) { return scene.scene_id === select.value; });
    if (!selected && data.scenes.length) selected = data.scenes[0];
    var multiple = data.scenes.length > 1;
    $("scene-realization-passage-label").hidden = !multiple;
    $("scene-realization-passage").hidden = !multiple;
    $("scene-realization-passage-help").hidden = !multiple;
    var request = state.sceneRealizationRequest;
    var requestForScene = request && selected && request.scene_id === selected.scene_id;
    $("scene-realization-agent-handoff").hidden = !requestForScene;
    if (requestForScene) {
      $("scene-realization-agent-message").value = request.agent_message || "";
      $("scene-realization-request-path").textContent = request.request_path || "";
      $("scene-realization-response-path").textContent = request.response_path || "";
      $("scene-realization-request-sha").textContent = request.request_sha256 || "";
    }

    var candidate = selected && selected.candidate;
    var candidatePanel = $("scene-realization-candidate");
    candidatePanel.hidden = !candidate;
    if (candidate) {
      $("scene-realization-candidate-status").textContent =
        "Proposal " + String(candidate.candidate_status || "unknown").replace(/_/g, " ") +
        (candidate.candidate_status === "stale" ? ". Prepare a new request from the current accepted sources." : ".");
      $("scene-realization-candidate-body").textContent = JSON.stringify(candidate.candidate, null, 2);
      var accept = $("scene-realization-accept");
      accept.hidden = candidate.candidate_status !== "awaiting_author_acceptance";
      accept.dataset.commandId = candidate.command_id || "";
      accept.dataset.sceneId = selected.scene_id;
    }
    var alreadyCurrent = selected && selected.status === "accepted" &&
      selected.scene_status === "ready" && selected.health === "valid" && selected.freshness === "fresh";
    $("scene-realization-prepare").disabled = !selected || !!alreadyCurrent;
    updateNextChapterAvailability({ accepted: data.chapter_accepted });
  }

  function renderSceneRealization(review, data) {
    var panel = $("scene-realization-handoff");
    if (!panel) return;
    var enabled = !!currentChapterFromQuery() && !!state.workspaceId && !!review && review.accepted;
    panel.hidden = !enabled;
    state.sceneRealization = enabled ? data : null;
    if (!enabled) {
      updateNextChapterAvailability(review);
      return;
    }
    var scenes = Array.isArray(data.scenes) ? data.scenes : [];
    $("scene-realization-scenes").innerHTML = scenes.length
      ? '<ol>' + scenes.map(function (scene) {
          var plan = scene.plan || {};
          var label = plan.title || plan.summary || plan.function || scene.scene_id;
          return '<li><strong>' + escapeHtml(scene.scene_id) + ' · ' + escapeHtml(label) +
            '</strong><span> — ' + escapeHtml(scene.status + ", " + scene.scene_status + ", " +
              scene.health + ", " + scene.freshness).replace(/_/g, " ") + '</span></li>';
        }).join("") + '</ol>'
      : '<p>No planned Scenes are available for this accepted Chapter.</p>';
    var select = $("scene-realization-scene");
    var previousValue = select.value;
    select.innerHTML = scenes.map(function (scene) {
      return '<option value="' + escapeHtml(scene.scene_id) + '">' +
        escapeHtml(scene.scene_id + " · " + (scene.plan.title || scene.plan.summary || scene.plan.function || "Planned Scene")) +
        '</option>';
    }).join("");
    if (scenes.some(function (scene) { return scene.scene_id === previousValue; })) select.value = previousValue;
    renderSelectedSceneRealization();
    updateNextChapterAvailability(review);
  }

  function loadSceneRealization(review) {
    var chapter = currentChapterFromQuery();
    if (!chapter || !state.workspaceId || !review || !review.accepted) {
      renderSceneRealization(review, null);
      return Promise.resolve(null);
    }
    var url = "/api/beginner/workspaces/" + encodeURIComponent(state.workspaceId) +
      "/chapters/" + chapter + "/scene-realization";
    var projection = chapter > 1
      ? fetch(url + "/project", { method: "POST", headers: { Accept: "application/json" } }).then(readJson)
      : Promise.resolve(null);
    return projection.then(function () {
      return fetch(url, { headers: { Accept: "application/json" } });
    })
      .then(readJson)
      .then(function (data) {
        var previous = state.sceneRealization;
        if (previous && (previous.outline_sha256 !== data.outline_sha256 ||
            previous.chapter_sha256 !== data.chapter_sha256)) {
          state.sceneRealizationRequest = null;
        }
        $("scene-realization-status").textContent = "Scene Realization is bound to the current accepted Chapter plan and prose.";
        renderSceneRealization(review, data);
        return data;
      })
      .catch(function (error) {
        state.sceneRealization = null;
        $("scene-realization-handoff").hidden = false;
        $("scene-realization-scenes").textContent = "Unable to load current Scene Realization state: " + error.message;
        $("scene-realization-status").textContent = "Planning the next Chapter is unavailable until this source state can be checked.";
        updateNextChapterAvailability(review);
        return null;
      });
  }

  function sceneRealizationUrl(action) {
    var chapter = currentChapterFromQuery();
    return "/api/beginner/workspaces/" + encodeURIComponent(state.workspaceId) +
      "/chapters/" + chapter + "/scene-realization" + (action ? "/" + action : "");
  }

  function prepareSceneRealization() {
    var data = state.sceneRealization;
    var select = $("scene-realization-scene");
    var scene = data && data.scenes.find(function (item) { return item.scene_id === select.value; });
    if (!scene) return;
    var payload = {
      command_id: nextCommandId("scene-realization"),
      scene_id: scene.scene_id,
      instruction: $("scene-realization-instruction").value,
    };
    if (data.scenes.length > 1) {
      payload.source_excerpt = $("scene-realization-passage").value;
      if (!payload.source_excerpt.trim()) {
        $("scene-realization-status").textContent =
          "Select the exact contiguous accepted-prose passage this Scene realizes.";
        return;
      }
    }
    var button = $("scene-realization-prepare");
    button.disabled = true;
    $("scene-realization-status").textContent = "Preparing a source-bound Scene request…";
    fetch(sceneRealizationUrl("prepare"), {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify(payload),
    })
      .then(readJson)
      .then(function (prepared) {
        state.sceneRealizationRequest = prepared;
        $("scene-realization-response").value = "";
        $("scene-realization-status").textContent = "Request prepared. Review your agent’s response before accepting any Scene facts.";
        renderSelectedSceneRealization();
      })
      .catch(function (error) {
        $("scene-realization-status").textContent = "Could not prepare the Scene request: " + error.message;
      })
      .finally(function () {
        button.disabled = false;
        renderSelectedSceneRealization();
      });
  }

  function reviewSceneRealizationResponse() {
    var request = state.sceneRealizationRequest;
    if (!request) return;
    var response;
    try {
      response = JSON.parse($("scene-realization-response").value);
    } catch (error) {
      $("scene-realization-status").textContent = "Paste the HostAgentResponse JSON before reviewing it.";
      return;
    }
    var button = $("scene-realization-review-response");
    button.disabled = true;
    fetch(sceneRealizationUrl("complete"), {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({ command_id: request.command_id, scene_id: request.scene_id, response: response }),
    })
      .then(readJson)
      .then(function (result) {
        state.sceneRealizationRequest = null;
        $("scene-realization-status").textContent = result.candidate_status === "awaiting_author_acceptance"
          ? "A ready proposal is available for your explicit acceptance."
          : "This proposal is incomplete and needs revision before it can be accepted.";
        return loadSceneRealization({ accepted: true });
      })
      .catch(function (error) {
        $("scene-realization-status").textContent = "Could not review the proposal: " + error.message;
      })
      .finally(function () { button.disabled = false; });
  }

  function acceptSceneRealization() {
    var button = $("scene-realization-accept");
    var sceneId = button.dataset.sceneId;
    var commandId = button.dataset.commandId;
    if (!sceneId || !commandId || !window.confirm("Accept these proposed facts for " + sceneId + "?")) return;
    button.disabled = true;
    fetch(sceneRealizationUrl("accept"), {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({ command_id: commandId, scene_id: sceneId }),
    })
      .then(readJson)
      .then(function () {
        $("scene-realization-status").textContent = "Scene Realization accepted and checked against its current sources.";
        return loadSceneRealization({ accepted: true });
      })
      .catch(function (error) {
        $("scene-realization-status").textContent = "Scene acceptance failed: " + error.message;
      })
      .finally(function () { button.disabled = false; });
  }

  function copySceneRealizationMessage() {
    var text = $("scene-realization-agent-message").value;
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(function () {
        $("scene-realization-status").textContent = "Agent request copied.";
      }).catch(function () { $("scene-realization-status").textContent = "Copy failed; select and copy the request text."; });
      return;
    }
    $("scene-realization-agent-message").select();
    var copied = document.execCommand("copy");
    $("scene-realization-status").textContent = copied ? "Agent request copied." : "Select and copy the request text.";
  }

  function offerRevisionFeedback(review) {
    var box = $("revision-feedback");
    box.replaceChildren();
    if (!review.review_available) return;
    var goal = $("artistic-revision-goal");
    function offer(label, note) {
      var item = document.createElement("p");
      item.textContent = label + " · " + note + " ";
      var add = document.createElement("button");
      add.type = "button";
      add.textContent = "Add to editable aim";
      add.onclick = function () {
        var proposed = (goal.value ? goal.value + "\n" : "") + note;
        if (proposed.length > goal.maxLength) {
          $("artistic-revision-status").textContent =
            "This would exceed 2,000 characters. Summarize the feedback in your own words.";
          return;
        }
        goal.value = proposed;
        goal.focus();
      };
      item.appendChild(add);
      box.appendChild(item);
    }
    (review.blocking_findings || []).forEach(function (note) { offer("Needs attention", note); });
    (review.warnings || []).forEach(function (note) { offer("Optional warning", note); });
    if (box.childElementCount) {
      var lead = document.createElement("p");
      lead.textContent = "Choose feedback to explore. Edit the aim to say what to change and what to protect.";
      box.prepend(lead);
    }
  }

  function loadArtisticRevisionContext(chapter, review) {
    var panel = $("artistic-revision-panel");
    var enabled = chapter > 1 && review && review.source_draft && review.draft_version != null &&
      !review.accepted && !review.stale && !review.review_stale;
    panel.hidden = !enabled;
    var identity = [chapter, review.draft_version, review.draft_sha256].join("/");
    if (!enabled || panel.dataset.source !== identity) {
      $("artistic-revision-goal").value = "";
      $("artistic-revision-handoff").replaceChildren();
    }
    panel.dataset.source = identity;
    $("artistic-revision-prepare").disabled = true;
    $("artistic-revision-expression-options").replaceChildren();
    if (!enabled) return Promise.resolve(null);
    offerRevisionFeedback(review);
    $("artistic-revision-status").textContent = "Loading accepted earlier passages for this Chapter…";
    return fetch("/api/beginner/chapters/" + chapter + "/plan", {
      headers: { Accept: "application/json" },
    })
      .then(readJson)
      .then(function (payload) {
        if (panel.dataset.source !== identity || panel.hidden) return null;
        var planning = payload.planning || payload;
        var author = ((planning.context || {}).author_context || {});
        var expressions = author.accepted_expression || [];
        $("artistic-revision-expression-options").innerHTML = expressions.length
          ? '<fieldset><legend>Accepted earlier passages (optional; select up to four)</legend>' +
            expressions.map(function (item) {
              var ref = String(item.source_ref || "");
              return '<div class="chapter-context-source"><label><input type="checkbox" data-artistic-expression-ref="' +
                escapeHtml(ref) + '"> Chapter ' + escapeHtml(String(item.chapter_index || "")) +
                ' · ' + escapeHtml(ref) + '</label><details><summary>Read this accepted passage</summary><p>' +
                escapeHtml(item.text || "") + '</p></details></div>';
            }).join("") + '</fieldset>'
          : '<p class="muted">No accepted earlier Expression is currently available for explicit selection.</p>';
        $("artistic-revision-status").textContent = planning.outline_ready
          ? "This request will revise " + review.source_draft + " and create a separate Working candidate."
          : "The current accepted Chapter plan is not ready for a revision request.";
        $("artistic-revision-prepare").disabled = !planning.outline_ready;
        return planning;
      })
      .catch(function (error) {
        if (panel.dataset.source !== identity || panel.hidden) return null;
        $("artistic-revision-expression-options").textContent =
          "Unable to load accepted earlier passages: " + error.message;
        $("artistic-revision-status").textContent = "The Chapter plan must be available before a source-bound revision can be prepared.";
        $("artistic-revision-prepare").disabled = true;
        return null;
      });
  }

  function prepareArtisticRevision() {
    var chapter = currentChapterFromQuery();
    var evidence = $("post-draft-evidence");
    var version = Number(evidence.dataset.draftVersion);
    var goal = $("artistic-revision-goal").value.trim();
    var selected = Array.from(document.querySelectorAll("[data-artistic-expression-ref]:checked"));
    var refs = selected.map(function (item) { return item.getAttribute("data-artistic-expression-ref"); });
    if (!chapter || !Number.isInteger(version) || version < 1) return;
    if (!goal) {
      $("artistic-revision-status").textContent = "Describe the artistic aim for this revision first.";
      $("artistic-revision-goal").focus();
      return;
    }
    if (refs.length > 4) {
      $("artistic-revision-status").textContent = "Select at most four accepted earlier passages.";
      return;
    }
    var panel = $("artistic-revision-panel");
    var identity = panel.dataset.source;
    function current() {
      return !panel.hidden && panel.dataset.source === identity && currentChapterFromQuery() === chapter;
    }
    var button = $("artistic-revision-prepare");
    button.disabled = true;
    $("artistic-revision-status").textContent = "Preparing a source-bound Working revision request…";
    fetch("/api/beginner/chapters/" + chapter + "/generation/prepare", {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({
        command_id: nextCommandId("artistic-revision"),
        revision_draft_version: version,
        revision_draft_sha256: evidence.dataset.candidateSha256,
        selected_expression_refs: refs,
        artistic_goal: goal,
      }),
    })
      .then(readJson)
      .then(function (handoff) {
        if (!current()) return;
        $("artistic-revision-handoff").innerHTML = nextChapterHandoffHtml(handoff, "draft");
        $("artistic-revision-status").textContent =
          "The request is bound to " + evidence.dataset.draftVersion + " and selected accepted context. Complete it through the Chapter owner; the source draft remains intact.";
      })
      .catch(function (error) {
        if (!current()) return;
        $("artistic-revision-status").textContent = "Could not prepare the artistic revision: " + error.message;
      })
      .finally(function () { if (current()) button.disabled = false; });
  }

  function loadPostDraftReview() {
    var chapter = currentChapterFromQuery();
    if (!chapter) return Promise.resolve(null);
    return fetch("/api/beginner/chapters/" + chapter + "/review", {
      headers: { Accept: "application/json" },
    })
      .then(readJson)
      .then(function (review) {
        renderPostDraftReview(chapter, review);
        return Promise.all([
          loadSceneRealization(review),
          loadArtisticRevisionContext(chapter, review),
        ]).then(function () { return review; });
      })
      .catch(function (error) {
        var panel = $("post-draft-review");
        if (panel) {
          panel.hidden = false;
          $("post-draft-status").textContent = "Unable to load post-draft review: " + error.message;
        }
        return null;
      });
  }

  function runPostDraftReview() {
    var chapter = currentChapterFromQuery();
    var evidence = $("post-draft-evidence");
    var button = $("post-draft-run-review");
    if (!chapter || !evidence.dataset.draftVersion || !evidence.dataset.candidateSha256) return;
    button.disabled = true;
    button.textContent = "Running Chapter critics…";
    return fetch("/api/beginner/chapters/" + chapter + "/review", {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({
        draft_version: Number(evidence.dataset.draftVersion),
        candidate_sha256: evidence.dataset.candidateSha256,
      }),
    })
      .then(readJson)
      .then(loadPostDraftReview)
      .catch(function (error) {
        $("post-draft-status").textContent = "Chapter review failed: " + error.message;
        button.disabled = false;
        button.textContent = "Run Chapter critics";
      });
  }

  function acceptLatestDraft() {
    var chapter = currentChapterFromQuery();
    if (!chapter) return;
    if (!window.confirm("Keep this Chapter " + chapter + " draft as the accepted version?")) {
      return;
    }
    setStatus("Accepting Chapter " + chapter + "…");
    fetch("/api/beginner/chapters/" + chapter + "/accept-latest-draft", {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({ command_id: nextCommandId("accept-draft") }),
    })
      .then(readJson)
      .then(function () {
        setStatus("");
        loadBookProgress();
        return loadProjection().then(function () {
          return loadPostDraftReview();
        });
      })
      .catch(function (error) {
        setStatus("Chapter acceptance failed: " + error.message);
      });
  }

  function resolveCreativeDivergence(decision) {
    var chapter = currentChapterFromQuery();
    if (!chapter) return Promise.resolve(null);
    var label = decision === "keep_and_reconcile"
      ? "Keeping the draft and preparing story updates…"
      : (decision === "keep_intentional_divergence"
        ? "Keeping the draft as an intentional divergence…"
        : "Preparing a revision toward the plan…");
    setStatus(label);
    return fetch("/api/beginner/chapters/" + chapter + "/reconcile-new-elements", {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({
        command_id: nextCommandId("reconcile-new-elements"),
        decision: decision,
      }),
    })
      .then(readJson)
      .then(function (result) {
        if (decision === "revise_to_plan") {
          return sendAction("draft-chapter-1", {}, "Revising Chapter " + chapter)
            .then(function () { return loadPostDraftReview(); });
        }
        setStatus(
          decision === "keep_and_reconcile"
            ? "Draft kept. Auteur prepared " + String(result.proposal_count || 0) + " suggested story update(s)."
            : "Draft kept. The difference from the current plan remains intentional."
        );
        loadBookProgress();
        return loadProjection().then(function () { return loadPostDraftReview(); });
      })
      .catch(function (error) {
        setStatus("Could not resolve the story change: " + error.message);
        return null;
      });
  }

  function preparePostDraftRevision() {
    var chapter = currentChapterFromQuery();
    if (!chapter) return;
    if (chapter > 1) {
      $("artistic-revision-goal").focus();
      return;
    }
    setStatus("Preparing revision handoff…");
    fetch("/api/beginner/chapters/" + chapter + "/revision-handoff", {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({
        command_id: nextCommandId("revision-handoff"),
        decision: "revise current candidate from post-draft review",
        route: "retry",
      }),
    })
      .then(readJson)
      .then(function () {
        return sendAction("draft-chapter-1", {}, "Revising Chapter " + chapter);
      })
      .then(function () {
        return loadPostDraftReview();
      })
      .catch(function (error) {
        setStatus("Chapter revision failed: " + error.message);
      });
  }

  function loadNextChapterPlan() {
    var chapter = currentChapterFromQuery();
    if (!chapter) return;
    var next = chapter + 1;
    setStatus("Planning Chapter " + next + "…");
    fetch("/api/beginner/chapters/" + next + "/plan", {
      headers: { Accept: "application/json" },
    })
      .then(readJson)
      .then(function (payload) {
        var evidence = $("post-draft-evidence");
        var planning = payload.planning || {};
        var context = planning.context || {};
        var author = context.author_context || {};
        var history = author.accepted_history || [];
        var expressions = author.accepted_expression || [];
        var historyHtml = history.length
          ? "<ul>" + history.map(function (item) {
              var deltas = Object.keys(item.deltas || {}).map(function (key) {
                return key + ": " + String(item.deltas[key]);
              }).join(" · ");
              return "<li><strong>Chapter " + escapeHtml(String(item.chapter_index)) + "</strong> " +
                escapeHtml(item.summary || "Accepted story outcome") +
                (deltas ? " <span class=\"muted\">(" + escapeHtml(deltas) + ")</span>" : "") +
                "</li>";
            }).join("") + "</ul>"
          : '<p class="muted">No accepted outcome record is available for earlier Chapters.</p>';
        var expressionHtml = expressions.length
          ? expressions.map(function (item) {
              var excerpt = String(item.text || "").trim();
              if (excerpt.length > 540) excerpt = excerpt.slice(0, 540).trimEnd() + "…";
              return '<details class="chapter-context-source"><summary>Accepted Chapter ' +
                escapeHtml(String(item.chapter_index)) + " · " + escapeHtml(item.source_ref || "") +
                "</summary><p>" + escapeHtml(excerpt) + "</p></details>";
            }).join("")
          : '<p class="muted">No accepted prose passage is selected for this Chapter yet.</p>';
        var sceneHtml = (planning.candidate && planning.candidate.scenes || []).map(function (scene) {
          return '<li><strong>' + escapeHtml(scene.scene_id || "Scene") + "</strong> — " +
            escapeHtml(scene.summary || "") + "</li>";
        }).join("");
        var planHtml = "";
        if (planning.outline_status === "accepted" && planning.outline_ready && planning.outline) {
          planHtml = '<section class="chapter-plan-card"><h4>Accepted Chapter plan</h4><p>' +
            escapeHtml(planning.outline.chapter_summary || "") +
            (sceneHtml ? "<ol>" + sceneHtml + "</ol>" : "") +
            '<button type="button" class="continue-button" data-next-chapter-action="prepare-draft" data-chapter="' + next + '">Prepare Chapter ' + next + ' draft</button></section>';
        } else if (planning.outline_status === "accepted" && !(planning.latest_plan && planning.latest_plan.status === "proposed" && planning.candidate)) {
          planHtml = '<section class="chapter-plan-card"><h4>Accepted Chapter plan needs review</h4>' +
            '<p class="hint">Its recorded dependencies or accepted earlier-Chapter context have changed. Review the current plan before drafting.</p></section>';
        } else if (planning.latest_plan && planning.latest_plan.status === "proposed" && planning.candidate) {
          var candidateScenes = (planning.candidate.scenes || []).map(function (scene) {
            return "<li><strong>" + escapeHtml(scene.scene_id || "Scene") + "</strong> — " +
              escapeHtml(scene.summary || "") + "</li>";
          }).join("");
          var replacingPlan = planning.outline_status === "accepted";
          planHtml = '<section class="chapter-plan-card"><h4>Chapter ' + next + (replacingPlan ? ' replacement plan proposal' : ' plan proposal') + '</h4><p>' +
            escapeHtml(planning.candidate.chapter_summary || "") +
            (candidateScenes ? "<ol>" + candidateScenes + "</ol>" : "") +
            '<p class="hint">This is a proposal. ' + (replacingPlan ? 'Accept it to replace the stale current Chapter plan.' : 'Accept it to make it the current Chapter plan and unlock drafting.') + '</p>' +
            '<button type="button" class="continue-button" data-next-chapter-action="accept-plan" data-chapter="' + next + '" data-candidate="' + escapeHtml(planning.latest_plan.candidate_id || "") + '">' + (replacingPlan ? 'Accept replacement Chapter ' : 'Accept Chapter ') + next + ' plan</button></section>';
        } else if (planning.latest_plan && planning.latest_plan.status === "awaiting_host_agent") {
          var planHandoff = {
            chapter_index: next,
            command_id: planning.latest_plan.command_id,
            request_sha256: planning.latest_plan.request_sha256,
            request_path: planning.latest_plan.request_path,
            response_path: planning.latest_plan.response_path,
          };
          planHtml = nextChapterHandoffHtml(planHandoff, "plan");
        } else if (planning.latest_plan && planning.latest_plan.status === "conflict") {
          planHtml = '<p class="hint"><strong>Planning paused.</strong> ' +
            escapeHtml(planning.latest_plan.conflict_report || "The current inputs conflict; review them before planning this Chapter.") +
            "</p>";
        } else if (planning.outline_status === "accepted") {
          planHtml = '<section class="chapter-plan-card"><h4>Accepted Chapter plan needs review</h4>' +
            '<p class="hint">Its recorded dependencies or accepted earlier-Chapter context have changed. Review it or propose a replacement before drafting.</p>' +
            '<button type="button" class="continue-button" data-next-chapter-action="prepare-plan" data-chapter="' + next + '">Plan a replacement for Chapter ' + next + '</button></section>';
        } else {
          planHtml = '<button type="button" class="continue-button" data-next-chapter-action="prepare-plan" data-chapter="' + next + '">Ask your agent to plan Chapter ' + next + '</button>';
        }
        var sourceRefs = (planning.source_refs || []).map(function (ref) {
          return "<li><code>" + escapeHtml(ref) + "</code></li>";
        }).join("");
        evidence.innerHTML =
          '<section class="chapter-context-card"><h4>Chapter ' + next + ' context</h4>' +
          '<p><strong>Working direction:</strong> ' +
          escapeHtml(planning.intended_role || "Continue from the accepted whole-story Structure and prior Chapter outcomes.") +
          '</p><h5>Accepted story outcomes</h5>' + historyHtml +
          '<h5>Accepted prose to carry forward</h5>' + expressionHtml +
          (planning.divergences && planning.divergences.length
            ? "<h5>Changes from the earlier plan</h5>" + listHtml(planning.divergences.map(function (item) {
                return { label: item.field, value: "Planned: " + String(item.planned) + " · Accepted: " + String(item.accepted) + " · " + String(item.recommendation || "Review") };
              }))
            : "") +
          (sourceRefs ? '<details><summary>Context sources</summary><ul>' + sourceRefs + "</ul></details>" : "") +
          planHtml + '</section>';
        evidence.dataset.chapter = String(next);
        setStatus("");
      })
      .catch(function (error) {
        setStatus("Next-chapter planning failed: " + error.message);
      });
  }

  function nextChapterHandoffHtml(handoff, kind) {
    var chapter = handoff.chapter_index;
    var revision = kind === "draft" && Number.isInteger(handoff.revision_draft_version);
    var instructions = kind === "plan"
      ? "In this Auteur project, plan Chapter " + chapter + " from the exact staged Cartographer request.\n" +
        "Request file: " + handoff.request_path + "\nExpected request SHA-256: " + handoff.request_sha256 + "\n\n" +
        "Load the exact request with auteur.host_agent.load_host_agent_request and follow its system and user prompts. Return only the Chapter-scoped YAML outline requested; do not edit chapters/" + String(chapter).padStart(2, "0") + "/outline.yaml. Build a response with auteur.host_agent.build_host_agent_response using the YAML text, then save it with write_host_agent_response to " + handoff.response_path + ". Record the actual backend, runtime, and model; use UNAVAILABLE when unknown.\n\n" +
        "Complete the proposal through the existing planning owner:\npython -m auteur.beginner.chapter_planning --project . --chapter " + chapter + " complete --command-id " + JSON.stringify(handoff.command_id) + " --response-file " + JSON.stringify(handoff.response_path) + "\n\nReturn to Auteur and choose Check for Chapter plan. The proposal will remain Working until you explicitly accept it."
      : revision
        ? "In this Auteur project, revise only the specified Working draft for Chapter " + chapter + " from the exact staged Chapter Generation request. Preserve the source draft; the Chapter owner will write a separate new Working version. Do not accept story facts or edit final.md.\n" +
          "Revision source: draft_v" + handoff.revision_draft_version + ".md\n" +
          "Artistic aim: " + handoff.artistic_goal + "\n" +
          "Selected accepted earlier passages: " + (handoff.selected_expression_refs || []).join(", ") + "\n" +
          "Request file: " + handoff.request_path + "\nExpected request SHA-256: " + handoff.request_sha256 + "\n\n" +
          "Load the exact request with auteur.host_agent.load_host_agent_request and follow its system and user prompts. Return the revised prose only. Build a response with auteur.host_agent.build_host_agent_response and save it with write_host_agent_response to " + handoff.response_path + ". Record the actual backend, runtime, and model; use UNAVAILABLE when unknown.\n\n" +
          "Complete through the existing Chapter owner:\npython -m auteur.beginner.chapter_generation --project . --chapter " + chapter + " complete --command-id " + JSON.stringify(handoff.command_id) + " --response-file " + JSON.stringify(handoff.response_path) + "\n\nReturn to Auteur and choose Check for revised draft. The new candidate will remain Working until you explicitly accept it."
        : "In this Auteur project, write a Working draft for Chapter " + chapter + " from the exact staged Chapter Generation request.\n" +
        "Request file: " + handoff.request_path + "\nExpected request SHA-256: " + handoff.request_sha256 + "\n\n" +
        "Load the exact request with auteur.host_agent.load_host_agent_request and follow its system and user prompts. Return prose only; do not accept story facts or edit final.md. Build a response with auteur.host_agent.build_host_agent_response and save it with write_host_agent_response to " + handoff.response_path + ". Record the actual backend, runtime, and model; use UNAVAILABLE when unknown.\n\n" +
        "Complete through the existing Chapter owner:\npython -m auteur.beginner.chapter_generation --project . --chapter " + chapter + " complete --command-id " + JSON.stringify(handoff.command_id) + " --response-file " + JSON.stringify(handoff.response_path) + "\n\nReturn to Auteur and choose Check for Chapter. Review and acceptance remain separate.";
    return '<section class="chapter-agent-handoff" data-chapter="' + chapter + '"' +
      (revision ? ' data-artistic-revision-source="' + handoff.revision_draft_version + '"' : '') + '><h4>' +
      (kind === "plan" ? "Plan with your coding agent" : "Draft with your coding agent") +
      '</h4><p class="hint">Request file: <code class="handoff-identifier">' + escapeHtml(handoff.request_path || "") +
      '</code><br>Save the response to: <code class="handoff-identifier">' + escapeHtml(handoff.response_path || "") +
      '</code><br>Then run: <code class="handoff-identifier">python -m auteur.beginner.' +
      (kind === "plan" ? "chapter_planning" : "chapter_generation") + " --project . --chapter " + chapter +
      " complete --command-id " + escapeHtml(JSON.stringify(handoff.command_id || "")) + " --response-file " +
      escapeHtml(JSON.stringify(handoff.response_path || "")) +
      '</code><br>Request SHA-256: <code>' + escapeHtml(handoff.request_sha256 || "") +
      '</code></p><textarea readonly rows="9" aria-label="Chapter agent instructions">' +
      escapeHtml(instructions) + '</textarea><div class="surface-actions">' +
      '<button type="button" data-next-chapter-action="copy-handoff">Copy instructions</button>' +
      '<button type="button" class="continue-button" data-next-chapter-action="' +
      (kind === "plan" ? "check-plan" : revision ? "check-revision" : "check-draft") + '" data-chapter="' + chapter + '">' +
      (kind === "plan" ? "Check for Chapter plan" : revision ? "Check for revised draft" : "Check for Chapter") + '</button>' +
      '</div></section>';
  }

  function handleNextChapterAction(button) {
    var chapter = Number(button.getAttribute("data-chapter") || $("post-draft-evidence").dataset.chapter);
    var action = button.getAttribute("data-next-chapter-action");
    if (!chapter || !action) return;
    if (action === "prepare-plan") {
      setStatus("Preparing Chapter " + chapter + " plan request…");
      fetch("/api/beginner/chapters/" + chapter + "/plan/prepare", {
        method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify({
          command_id: nextCommandId("chapter-plan"),
          workspace_id: state.workspaceId || null,
        }),
      }).then(readJson).then(function () { return refreshNextChapterPlan(chapter); })
        .catch(function (error) { setStatus("Could not prepare Chapter plan: " + error.message); });
    } else if (action === "check-plan") {
      refreshNextChapterPlan(chapter);
    } else if (action === "accept-plan") {
      if (!window.confirm("Accept this Chapter " + chapter + " plan and use it for drafting?")) return;
      setStatus("Accepting Chapter " + chapter + " plan…");
      fetch("/api/beginner/chapters/" + chapter + "/plan/accept", {
        method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify({
          candidate_id: button.getAttribute("data-candidate"),
          command_id: nextCommandId("accept-chapter-plan"),
        }),
      }).then(readJson).then(function () { return refreshNextChapterPlan(chapter); })
        .catch(function (error) { setStatus("Chapter plan acceptance failed: " + error.message); });
    } else if (action === "prepare-draft") {
      setStatus("Preparing Chapter " + chapter + " draft request…");
      fetch("/api/beginner/chapters/" + chapter + "/generation/prepare", {
        method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify({ command_id: nextCommandId("chapter-draft") }),
      }).then(readJson).then(function (handoff) {
        var evidence = $("post-draft-evidence");
        evidence.insertAdjacentHTML("beforeend", nextChapterHandoffHtml(handoff, "draft"));
        setStatus("");
      }).catch(function (error) { setStatus("Could not prepare Chapter draft: " + error.message); });
    } else if (action === "copy-handoff") {
      var textarea = button.closest(".chapter-agent-handoff").querySelector("textarea");
      var value = textarea ? textarea.value : "";
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(value).then(function () { setStatus("Instructions copied to your coding agent."); })
          .catch(function () { textarea.focus(); textarea.select(); setStatus("Select and copy the Chapter agent instructions."); });
      } else if (textarea) {
        textarea.focus(); textarea.select(); setStatus("Select and copy the Chapter agent instructions.");
      }
    } else if (action === "check-draft") {
      openChapterReview(chapter).then(function (review) {
        if (!review || !review.source_draft) setStatus("No Chapter " + chapter + " draft is ready yet.");
      });
    } else if (action === "check-revision") {
      var handoff = button.closest(".chapter-agent-handoff");
      var sourceVersion = Number(handoff && handoff.dataset.artisticRevisionSource);
      openChapterReview(chapter).then(function (review) {
        if (review && review.draft_version > sourceVersion) {
          if (handoff) handoff.remove();
          setStatus("Chapter " + chapter + " Working revision v" + review.draft_version + " is ready for review.");
        } else {
          setStatus("No newer Chapter " + chapter + " Working draft is ready yet.");
        }
      });
    }
  }

  function refreshNextChapterPlan(chapter) {
    return fetch("/api/beginner/chapters/" + chapter + "/plan", {
      headers: { Accept: "application/json" },
    }).then(readJson).then(function (payload) {
      var priorChapter = chapter - 1;
      var evidence = $("post-draft-evidence");
      evidence.dataset.chapter = String(priorChapter);
      return fetch("/api/beginner/chapters/" + priorChapter + "/review", {
        headers: { Accept: "application/json" },
      }).then(readJson).then(function (review) {
        renderPostDraftReview(priorChapter, review);
        // Render the next-Chapter section without changing the current Chapter route.
        var planning = payload.planning || {};
        var context = planning.context || {};
        var author = context.author_context || {};
        var history = author.accepted_history || [];
        var expressions = author.accepted_expression || [];
        var html = '<section class="chapter-context-card"><h4>Chapter ' + chapter + ' context</h4>' +
          '<p><strong>Working direction:</strong> ' + escapeHtml(planning.intended_role || "Continue from the accepted whole-story Structure and prior Chapter outcomes.") + '</p>' +
          '<h5>Accepted outcomes</h5>' + (history.length ? "<ul>" + history.map(function(item){ return "<li><strong>Chapter " + escapeHtml(String(item.chapter_index)) + "</strong> " + escapeHtml(item.summary || "Accepted outcome") + "</li>"; }).join("") + "</ul>" : '<p class="muted">No accepted outcome record is available.</p>') +
          '<h5>Accepted prose carried forward</h5>' + (expressions.length ? expressions.map(function(item){ var excerpt=String(item.text||"").trim(); if(excerpt.length>540) excerpt=excerpt.slice(0,540).trimEnd()+"…"; return '<details><summary>Chapter '+escapeHtml(String(item.chapter_index))+' · '+escapeHtml(item.source_ref||"")+'</summary><p>'+escapeHtml(excerpt)+'</p></details>'; }).join("") : '<p class="muted">No accepted prose passage is selected yet.</p>');
        if (planning.outline_status === "accepted" && planning.outline_ready && planning.outline) {
          html += '<h5>Accepted Chapter plan</h5><p>' + escapeHtml(planning.outline.chapter_summary || "") + '</p><button type="button" class="continue-button" data-next-chapter-action="prepare-draft" data-chapter="' + chapter + '">Prepare Chapter ' + chapter + ' draft</button>';
        } else if (planning.outline_status === "accepted" && !(planning.latest_plan && planning.latest_plan.status === "proposed" && planning.candidate)) {
          html += '<h5>Accepted Chapter plan needs review</h5><p class="hint">Its recorded dependencies or accepted earlier-Chapter context have changed. Review it or propose a replacement before drafting.</p><button type="button" class="continue-button" data-next-chapter-action="prepare-plan" data-chapter="'+chapter+'">Plan a replacement for Chapter '+chapter+'</button>';
        } else if (planning.latest_plan && planning.latest_plan.status === "proposed" && planning.candidate) {
          html += '<h5>Plan proposal</h5><p>' + escapeHtml(planning.candidate.chapter_summary || "") + '</p><ol>' + (planning.candidate.scenes || []).map(function(scene){ return '<li><strong>'+escapeHtml(scene.scene_id||"Scene")+'</strong> — '+escapeHtml(scene.summary||"")+'</li>'; }).join("") + '</ol><p class="hint">Review and explicitly accept this plan before drafting.</p><button type="button" class="continue-button" data-next-chapter-action="accept-plan" data-chapter="'+chapter+'" data-candidate="'+escapeHtml(planning.latest_plan.candidate_id||"")+'">Accept Chapter '+chapter+' plan</button>';
        } else if (planning.latest_plan && planning.latest_plan.status === "awaiting_host_agent") {
          html += nextChapterHandoffHtml({chapter_index:chapter,command_id:planning.latest_plan.command_id,request_sha256:planning.latest_plan.request_sha256,request_path:planning.latest_plan.request_path,response_path:planning.latest_plan.response_path}, "plan");
        } else {
          html += '<button type="button" class="continue-button" data-next-chapter-action="prepare-plan" data-chapter="'+chapter+'">Ask your agent to plan Chapter '+chapter+'</button>';
        }
        evidence.insertAdjacentHTML("beforeend", html + '</section>');
        setStatus("");
        return payload;
      });
    }).catch(function(error){ setStatus("Next-chapter planning failed: " + error.message); return null; });
  }

  function currentWorkspaceFromQuery() {
    try {
      var params = new URLSearchParams(window.location.search);
      return params.get("workspace");
    } catch (error) {
      return null;
    }
  }

  function currentQuickDraftFromQuery() {
    try {
      var params = new URLSearchParams(window.location.search);
      return params.get("quick_draft");
    } catch (error) {
      return null;
    }
  }

  function currentStudioCanvasFromQuery() {
    try {
      var params = new URLSearchParams(window.location.search);
      return params.get("studio_canvas");
    } catch (error) {
      return null;
    }
  }

  function loadStudioCanvasHandoff(canvasId) {
    if (!/^[a-z0-9][a-z0-9_-]{0,79}$/.test(canvasId || "")) {
      $("home-status").textContent = "This Story Vision link is invalid. No workspace was created.";
      return Promise.resolve(null);
    }
    return fetch("/api/beginner/workspaces", { headers: { Accept: "application/json" } })
      .then(readJson)
      .then(function (payload) {
        var existing = ((payload && payload.workspaces) || []).find(function (workspace) {
          return workspace.workspace_id === canvasId;
        });
        if (existing) {
          if (existing.project_id !== canvasId) {
            throw new Error("A different project already uses this canvas ID. No workspace was opened or changed.");
          }
          state.studioCanvasId = canvasId;
          openWorkspace(canvasId);
          return null;
        }
        var sameProject = ((payload && payload.workspaces) || []).filter(function (workspace) {
          return workspace.project_id === canvasId;
        });
        if (sameProject.length === 1) {
          openWorkspace(sameProject[0].workspace_id, true, canvasId);
          return null;
        }
        if (sameProject.length > 1) {
          throw new Error("Several workspaces use this project identity. Choose the intended workspace from Auteur Home.");
        }
        return fetch("/api/beginner/studio/canvases/" + encodeURIComponent(canvasId), {
          headers: { Accept: "application/json" },
        }).then(readJson);
      })
      .then(function (canvas) {
        if (!canvas) return null;
        var vision = (canvas.items || []).find(function (item) {
          return item.id === "story-vision";
        });
        if (!vision || !String(vision.content || "").trim()) {
          throw new Error("This canvas has no saved Story Vision. No workspace was created.");
        }
        state.studioCanvasId = canvasId;
        state.studioCanvasSnapshot = canvas;
        $("new-story-premise").value = vision.content;
        renderStudioSourceOptions(canvas);
        return fetch(
          "/api/beginner/studio/canvases/" + encodeURIComponent(canvasId) + "/architecture",
          { headers: { Accept: "application/json" } }
        )
          .then(readJson)
          .then(function (architecture) {
            renderStudioArchitectureContext(architecture);
            return canvas;
          })
          .catch(function () {
            renderStudioArchitectureContext(null);
            return canvas;
          });
      })
      .then(function (canvas) {
        if (canvas) {
          $("home-status").textContent =
            "Your saved Story Vision is ready as a working idea. No project or accepted story decisions have been created yet.";
        }
        return canvas;
      })
      .catch(function (error) {
        $("home-status").textContent = "Could not open this Story Vision: " + error.message;
        return null;
      });
  }

  function renderStudioSourceOptions(canvas) {
    var section = $("studio-source-picker");
    if (!section) return;
    section.hidden = false;
    $("studio-source-revision").textContent =
      "Source Canvas " + canvas.canvas_id + " · revision " + canvas.revision +
      ". The saved Project will retain this exact snapshot.";
    $("studio-source-options").innerHTML = (canvas.items || []).map(function (item) {
      // Carry every authored item by default; the author unticks what to leave
      // behind (T4 trial: the author's own scenes were left out silently).
      var checked = String(item.content || "").trim() ? " checked" : "";
      return '<div class="studio-source-choice"><label><input type="checkbox" name="studio-source-item" value="' +
        escapeHtml(item.id) + '"' + checked + '> Carry “' + escapeHtml(item.title) + '” (' +
        escapeHtml(item.kind) + ') into the Project</label><p class="hint">Source item ID: <code>' +
        escapeHtml(item.id) + '</code></p><details><summary>Inspect this source</summary><p>' +
        escapeHtml(item.content) + '</p></details></div>';
    }).join("");
  }

  function renderStudioArchitectureContext(projection) {
    var panel = $("studio-architecture-context");
    var choice = $("studio-architecture-choice");
    var detail = $("studio-architecture-detail");
    if (!panel) return;
    var candidate = projection && projection.candidate;
    if (!candidate) {
      panel.hidden = true;
      state.studioArchitectureSnapshot = null;
      return;
    }
    panel.hidden = false;
    detail.hidden = false;
    $("studio-architecture-candidate").textContent = JSON.stringify(candidate, null, 2);
    var requestSha = projection.candidate_request_sha256;
    var current = projection.status === "ready" && /^[a-f0-9]{64}$/.test(requestSha || "");
    choice.hidden = !current;
    if (current) {
      state.studioArchitectureSnapshot = projection;
      $("carry-studio-architecture").checked = true;
      $("studio-architecture-status").textContent =
        "Current applied candidate, request " + requestSha + ". It will be preserved as WORKING / NOT ACCEPTED context; this does not accept Story Identity or Structure.";
    } else {
      state.studioArchitectureSnapshot = null;
      $("studio-architecture-status").textContent =
        "A saved candidate exists, but its current status is " + String(projection.status || "unknown") + ". Refresh and review it in Studio before carrying it; you can continue with the selected Vision and source items.";
    }
  }

  function restoreStudioCanvasForWorkspace(workspaceId, canvasId) {
    if (!workspaceId || !canvasId || canvasId === workspaceId) return Promise.resolve(false);
    return fetch("/api/beginner/workspaces", { headers: { Accept: "application/json" } })
      .then(readJson)
      .then(function (payload) {
        var matches = ((payload && payload.workspaces) || []).filter(function (workspace) {
          return workspace.workspace_id === workspaceId && workspace.project_id === canvasId;
        });
        if (matches.length !== 1) return false;
        state.studioCanvasId = canvasId;
        updateStudioButton();
        return true;
      })
      .catch(function () { return false; });
  }

  function initDrawer() {
    var toggle = $("nav-toggle");
    var nav = $("story-navigator");
    function syncAria() {
      toggle.setAttribute("aria-expanded", document.body.classList.contains("nav-open") ? "true" : "false");
    }
    toggle.addEventListener("click", function () {
      document.body.classList.toggle("nav-open");
      syncAria();
    });
    nav.addEventListener("click", function (event) {
      // On narrow screens the navigator is a drawer: dismiss after choosing.
      if (window.innerWidth <= 800 && event.target.closest("li")) {
        document.body.classList.remove("nav-open");
        syncAria();
      }
    });
    syncAria();
  }

  function init() {
    initDrawer();
    $("open-inspector").addEventListener("click", function () {
      if (
        state.currentProjection &&
        state.currentProjection.primary_surface === "architecture" &&
        !state.activeLensId
      ) {
        var lenses = orderedStoryLenses(
          (state.currentProjection.story_orientation || {}).story_lenses || []
        );
        if (lenses.length) state.activeLensId = lenses[0].lens_id;
        renderInspector(state.currentProjection);
      }
      state.inspectorOpen = true;
      syncInspector();
      $("close-inspector").focus();
    });
    $("close-inspector").addEventListener("click", function () {
      state.inspectorOpen = false;
      syncInspector();
      $("open-inspector").focus();
    });
    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && state.inspectorOpen) {
        state.inspectorOpen = false;
        syncInspector();
        $("open-inspector").focus();
      }
    });
    $("post-draft-evidence").addEventListener("click", function (event) {
      var button = event.target.closest("[data-next-chapter-action]");
      if (button) handleNextChapterAction(button);
    });
    var fromQuery = currentWorkspaceFromQuery();
    var quickDraftFromQuery = currentQuickDraftFromQuery();
    var studioCanvasFromQuery = currentStudioCanvasFromQuery();
    if (fromQuery) {
      if (studioCanvasFromQuery && studioCanvasFromQuery !== fromQuery) {
        restoreStudioCanvasForWorkspace(fromQuery, studioCanvasFromQuery);
      }
      state.workspaceId = fromQuery;
      $("workspace-id").value = fromQuery;
      loadProjection();
      loadPostDraftReview();
      loadBookProgress();
    } else if (currentChapterFromQuery()) {
      // A source-bound Studio Chapter link can open read-only review without
      // inventing a Beginner workspace identity for the existing Book.
      showWorkspace();
      $("decision-card").hidden = true;
      loadPostDraftReview();
      loadBookProgress();
    } else {
      state.studioCanvasId = studioCanvasFromQuery;
      showHome();
      var recentStoriesLoad = loadRecentStories();
      if (studioCanvasFromQuery) {
        recentStoriesLoad.then(function () { loadStudioCanvasHandoff(studioCanvasFromQuery); });
      }
      if (quickDraftFromQuery) {
        state.quickDraftSessionId = quickDraftFromQuery;
        loadQuickDraftSession(quickDraftFromQuery);
      }
    }
    $("new-story-form").addEventListener("submit", function (event) {
      event.preventDefault();
      createStoryFromHome();
    });
    $("quick-draft-start").addEventListener("click", startQuickDraft);
    $("quick-draft-copy-handoff").addEventListener("click", copyQuickDraftHandoff);
    $("quick-draft-check-result").addEventListener("click", checkQuickDraftResult);
    document.addEventListener("visibilitychange", function () {
      if (!document.hidden) scheduleQuickDraftPoll();
    });
    $("quick-draft-editor").addEventListener("input", function () {
      state.quickDraftDirty = true;
      resetReadings();
      state.quickDraftDiscoveriesVisible = false;
      state.quickDraftDiscoveries = [];
      $("quick-draft-discoveries").innerHTML =
        '<p class="muted">Draft changed. Save it before reviewing discoveries.</p>';
    });
    $("reading-prepare").addEventListener("click", function () { readDraft(true); });
    $("reading-check").addEventListener("click", function () { readDraft(false); });
    $("quick-draft-save").addEventListener("click", saveQuickDraft);
    $("quick-draft-discover").addEventListener("click", discoverQuickDraftElements);
    $("quick-draft-shape").addEventListener("click", shapeQuickDraftStory);
    $("refresh-stories").addEventListener("click", loadRecentStories);
    $("home-button").addEventListener("click", function () {
      state.workspaceId = null;
      state.studioCanvasId = null;
      updateWorkspaceUrl(null);
      showHome();
      loadRecentStories();
    });
    $("workspace-form").addEventListener("submit", function (event) {
      event.preventDefault();
      var value = $("workspace-id").value.trim();
      if (!value) {
        $("home-status").textContent = "Enter a workspace ID to open.";
        return;
      }
      setSaveFeedback("");
      openWorkspace(value);
    });
    window.addEventListener("popstate", function () {
      var workspace = currentWorkspaceFromQuery();
      var quickDraft = currentQuickDraftFromQuery();
      if (workspace) {
        var studioCanvas = currentStudioCanvasFromQuery();
        state.studioCanvasId = null;
        openWorkspace(workspace, false);
        if (studioCanvas && studioCanvas !== workspace) {
          restoreStudioCanvasForWorkspace(workspace, studioCanvas);
        }
      } else {
        state.workspaceId = null;
        state.studioCanvasId = currentStudioCanvasFromQuery();
        showHome();
        var recentStoriesLoad = loadRecentStories();
        if (state.studioCanvasId) {
          var canvasToOpen = state.studioCanvasId;
          recentStoriesLoad.then(function () { loadStudioCanvasHandoff(canvasToOpen); });
        }
        if (quickDraft) {
          state.quickDraftSessionId = quickDraft;
          loadQuickDraftSession(quickDraft);
        }
      }
    });
    $("continue-architecture").addEventListener("click", function () {
      sendAction("continue-architecture", {}, "Continue with this interpretation");
    });
    $("refine-architecture").addEventListener("click", function () {
      $("refinement-panel").open = true;
      $("refinement-panel").scrollIntoView({ behavior: "smooth", block: "start" });
    });
    $("explain-architecture").addEventListener("click", function () {
      if (state.currentProjection && state.currentProjection.story_orientation) {
        var lenses = orderedStoryLenses(state.currentProjection.story_orientation.story_lenses || []);
        if (lenses.length) setActiveStoryLens(lenses[0].lens_id);
      }
    });
    $("reset-lens-layout").addEventListener("click", function () {
      try {
        window.localStorage.removeItem(storyLensLayoutKey());
      } catch (error) {
        // Layout storage is optional and never blocks story work.
      }
      if (state.currentProjection) renderArchitectureSurface(state.currentProjection);
    });
    $("continue-button").addEventListener("click", function () {
      var stage = $("continue-button").dataset.reviewStage;
      if (stage) {
        sendAction("open-review", { stage: stage }, $("continue-button").textContent.trim());
      } else {
        sendContinue();
      }
    });
    $("post-draft-accept").addEventListener("click", acceptLatestDraft);
    $("post-draft-revise").addEventListener("click", preparePostDraftRevision);
    $("post-draft-run-review").addEventListener("click", runPostDraftReview);
    $("artistic-revision-prepare").addEventListener("click", prepareArtisticRevision);
    $("artistic-revision-handoff").addEventListener("click", function (event) {
      var button = event.target.closest("[data-next-chapter-action]");
      if (button) handleNextChapterAction(button);
    });
    $("scene-realization-scene").addEventListener("change", renderSelectedSceneRealization);
    $("scene-realization-prepare").addEventListener("click", prepareSceneRealization);
    $("scene-realization-copy-message").addEventListener("click", copySceneRealizationMessage);
    $("scene-realization-review-response").addEventListener("click", reviewSceneRealizationResponse);
    $("scene-realization-accept").addEventListener("click", acceptSceneRealization);
    $("post-draft-keep-reconcile").addEventListener("click", function () {
      resolveCreativeDivergence("keep_and_reconcile");
    });
    $("post-draft-keep-divergence").addEventListener("click", function () {
      resolveCreativeDivergence("keep_intentional_divergence");
    });
    $("post-draft-revise-plan").addEventListener("click", function () {
      resolveCreativeDivergence("revise_to_plan");
    });
    $("post-draft-plan-next").addEventListener("click", loadNextChapterPlan);
    $("book-open-current-chapter").addEventListener("click", function () {
      var chapter = Number($("book-open-current-chapter").dataset.chapter);
      if (Number.isInteger(chapter) && chapter > 0) openCurrentChapter(chapter);
    });
    $("book-review-copy").addEventListener("click", downloadBookReviewCopy);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();

import pytest

from auteur.beginner.author_context import compose_author_context


def _events():
    return [
        {"chapter_index": 1, "summary": "The pump prediction becomes active.", "deltas": {"pump_prediction": "active"}},
        {"chapter_index": 1, "summary": "Nia carries a red umbrella.", "deltas": {"umbrella_color": "red"}},
        {"chapter_index": 2, "summary": "The convent link is accepted.", "deltas": {"convent_link": "accepted"}},
        {"chapter_index": 3, "summary": "Mara is revealed as Nia's older sister.", "deltas": {"mara_identity": "older_sister"}},
        {"chapter_index": 4, "summary": "Tom's trust is strained.", "deltas": {"tom_trust": "strained"}},
        {"chapter_index": 5, "summary": "The pump disaster is prevented.", "deltas": {"pump_status": "prevented"}},
        {"chapter_index": 5, "summary": "Record provenance remains unresolved.", "deltas": {"record_provenance": "unresolved"}},
    ]



def _expressions():
    return [
        {"chapter_index": 1, "source_ref": "chapters/01/final.md", "text": "Nia verifies the pump prediction while carrying a red umbrella."},
        {"chapter_index": 2, "source_ref": "chapters/02/final.md", "text": "Sister Beatrice reveals the convent link to the old forecasting office."},
        {"chapter_index": 3, "source_ref": "chapters/03/final.md", "text": "The Lantern is Mara, Nia's older sister; trust remains incomplete."},
        {"chapter_index": 4, "source_ref": "chapters/04/final.md", "text": "Tom's trust in Nia is strained as the investigation widens."},
        {"chapter_index": 5, "source_ref": "chapters/05/final.md", "text": "The pump disaster is prevented while record provenance remains unresolved."},
    ]

def _outline():
    return {
        "chapter_index": 6,
        "chapter_summary": "Expose forecasting misuse while preserving origin ambiguity.",
        "scenes": [{
            "purpose": "Nia chooses what can responsibly become public.",
            "continuity_constraints": [
                "Sister Beatrice's convent link supports the public-history choice.",
                "Mara's identity as Nia's older sister is already known.",
                "Tom's strained trust affects collaboration.",
                "The pump disaster was already prevented.",
                "Record provenance remains unresolved.",
            ],
        }],
    }


def test_glass_archive_context_keeps_dependencies_and_drops_old_trivia():
    result = compose_author_context(
        chapter_index=6,
        role="resolve forecasting misuse while preserving origin ambiguity",
        role_ref="chapters/06/outline.yaml",
        current_outline=_outline(),
        accepted_events=_events(),
        accepted_expressions=_expressions(),
        prior_chapter_refs=[{"chapter_index": i, "path": f"chapters/{i:02d}/final.md"} for i in range(1, 6)],
        structure_refs=["story_identity.yaml", "outline.yaml"],
    )
    fields = set(result["accepted_state"])
    assert "umbrella_color" not in fields
    assert {"convent_link", "mara_identity", "tom_trust", "pump_status", "record_provenance"} <= fields
    assert result["accepted_state"]["record_provenance"]["value"] == "unresolved"
    expression_chapters = {item["chapter_index"] for item in result["accepted_expression"]}
    assert expression_chapters == {2, 3, 4, 5}
    assert 1 not in expression_chapters
    assert len(result["evidence_index"]["accepted_chapter_refs"]) == 5
    assert len(result["evidence_index"]["accepted_event_refs"]) == 7
    assert "bible.json#/events/1" in result["evidence_index"]["omitted_accepted_event_refs"]


def test_recent_events_stay_available_without_semantic_retrieval():
    result = compose_author_context(
        chapter_index=6,
        role="A completely unrelated immediate goal",
        role_ref=None,
        current_outline={"chapter_summary": "A completely unrelated immediate goal"},
        accepted_events=_events(),
        accepted_expressions=_expressions(),
        prior_chapter_refs=[],
        structure_refs=[],
    )
    assert {item["chapter_index"] for item in result["accepted_history"]} == {4, 5}
    assert result["selection"]["mode"] == "bounded_recency_plus_current_plan_overlap"


def test_pending_and_attention_are_not_flattened_into_accepted_state():
    result = compose_author_context(
        chapter_index=3,
        role="continue investigation",
        role_ref="chapters/03/outline.yaml",
        current_outline={},
        accepted_events=[],
        prior_chapter_refs=[],
        structure_refs=[],
        pending_updates=[{
            "summary": "Sister Beatrice: carry forward",
            "source_ref": ".auteur/beginner/reconciliation/2.json#/proposal_items/0",
            "chapter_index": 2,
            "blocking": False,
        }],
        needs_attention=[{
            "summary": "Old review is stale.",
            "source_ref": "chapters/02/validation_v1.json",
            "chapter_index": 2,
            "blocking": False,
        }],
    )
    assert result["accepted_state"] == {}
    assert result["pending_updates"][0]["authority"] == "suggested"
    assert result["uncertainty"][0]["authority"] == "needs_attention"
    assert result["pending_updates"][0]["blocking"] is False


def test_inputs_are_not_mutated():
    events, outline = _events(), _outline()
    snapshot = repr((events, outline))
    compose_author_context(
        chapter_index=6,
        role="resolve",
        role_ref=None,
        current_outline=outline,
        accepted_events=events,
        prior_chapter_refs=[],
        structure_refs=[],
    )
    assert repr((events, outline)) == snapshot

def _longitudinal_inputs():
    passages = [
        "Two taps came from the pantry, then a pause, then one. Nell always answered before the third.",
        "The lease expired. Rooms were repainted.",
        "Visitors returned. The landlord changed the lock.",
        "A storm delayed her departure.",
        "Clara considers the possibility of a visitor.",
        "Clara anticipates a visitor, but the house is empty.",
    ]
    expressions = [
        {"chapter_index": i, "source_ref": f"chapters/{i:02d}/final.md", "text": text}
        for i, text in enumerate(passages, 1)
    ]
    return {
        "chapter_index": 7,
        "role": "Clara encounters an unexpected visitor; recognition creates dread",
        "role_ref": "chapters/07/outline.yaml",
        "current_outline": {"purpose": "Clara encounters an unexpected visitor; recognition creates dread"},
        "accepted_events": [],
        "prior_chapter_refs": [
            {"chapter_index": row["chapter_index"], "path": row["source_ref"]}
            for row in expressions
        ],
        "structure_refs": [],
        "accepted_expressions": expressions,
    }


def test_explicit_expression_selection_recovers_distant_prose_without_overlap():
    inputs = _longitudinal_inputs()
    early = inputs["accepted_expressions"][0]
    baseline = compose_author_context(**inputs)
    assert early["source_ref"] in baseline["evidence_index"]["omitted_accepted_expression_refs"]
    assert [row["chapter_index"] for row in baseline["accepted_expression"]] == [6, 5]

    result = compose_author_context(
        **inputs, selected_expression_refs=[early["source_ref"]],
        artistic_goal="Let recognition of the earlier sound generate tenderness and dread.",
    )
    selected = result["accepted_expression"]
    assert [row["chapter_index"] for row in selected] == [1, 6, 5]
    assert selected[0]["text"] == early["text"]
    assert selected[0]["authority"] == "accepted_expression"
    assert selected[0]["relevance_reasons"] == ["explicit_expression_selection"]
    assert early["source_ref"] not in result["evidence_index"]["omitted_accepted_expression_refs"]
    assert result["selection"]["selected_expression_refs"] == [early["source_ref"]]
    assert result["selection"]["accepted_expression_chapter_limit"] == 4
    assert result["accepted_state"] == baseline["accepted_state"] == {}
    assert result["accepted_history"] == baseline["accepted_history"]
    assert result["current_plan"]["authority"] == "planning_context"
    assert result["current_plan"]["artistic_goal"].startswith("Let recognition")
    assert "artistic_goal" not in baseline["current_plan"]


def test_explicit_selection_order_and_existing_cap():
    inputs = _longitudinal_inputs()
    refs = ["chapters/03/final.md", "chapters/01/final.md", "chapters/04/final.md"]
    result = compose_author_context(**inputs, selected_expression_refs=refs)
    assert [row["source_ref"] for row in result["accepted_expression"]] == [
        *refs, "chapters/06/final.md"
    ]
    assert len(result["accepted_expression"]) == 4
    assert "chapters/05/final.md" in result["evidence_index"]["omitted_accepted_expression_refs"]


def test_no_options_preserves_default_packet_and_aim_alone_preserves_selection():
    inputs = _longitudinal_inputs()
    original = compose_author_context(**inputs)
    assert original == compose_author_context(**inputs, selected_expression_refs=[], artistic_goal=None)
    aimed = compose_author_context(**inputs, artistic_goal="Use a restrained, uncanny register.")
    assert aimed["accepted_expression"] == original["accepted_expression"]
    assert aimed["selection"] == original["selection"]
    assert aimed["current_plan"]["artistic_goal"] == "Use a restrained, uncanny register."


@pytest.mark.parametrize("refs", [
    "chapters/01/final.md", None, [""], [123], ["chapters/01/final.md"] * 2,
    [f"chapters/{i:02d}/final.md" for i in range(1, 6)],
    ["chapters/07/final.md"], ["chapters/08/final.md"], ["../outside.md"],
    ["chapters/01/draft_v1.md"],
])
def test_invalid_explicit_selection_fails_closed(refs):
    with pytest.raises(ValueError, match="selected_expression_refs|selected Expression reference"):
        compose_author_context(**_longitudinal_inputs(), selected_expression_refs=refs)


def test_ambiguous_and_unreadable_selected_sources_are_refused():
    inputs = _longitudinal_inputs()
    source = inputs["accepted_expressions"][0]
    ref = source["source_ref"]
    inputs["accepted_expressions"].append(dict(source))
    with pytest.raises(ValueError, match="unavailable or ambiguous"):
        compose_author_context(**inputs, selected_expression_refs=[ref])
    inputs["accepted_expressions"].pop()
    source["text"] = None
    with pytest.raises(ValueError, match="unavailable or ambiguous"):
        compose_author_context(**inputs, selected_expression_refs=[ref])


@pytest.mark.parametrize("goal", ["", "  ", 12, "x" * 2001])
def test_invalid_artistic_goal_is_not_accepted(goal):
    with pytest.raises(ValueError, match="artistic_goal"):
        compose_author_context(**_longitudinal_inputs(), artistic_goal=goal)

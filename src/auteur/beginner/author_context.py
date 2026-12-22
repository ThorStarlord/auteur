"""Bounded, provenance-preserving context composition for Chapter continuation.

This module is deliberately not retrieval. It selects from already accepted,
addressable evidence using recency and overlap with the current Chapter plan.
All accepted evidence remains indexed by source reference even when omitted from
the compact generation-facing view.
"""
from __future__ import annotations

import re
from typing import Any


_RECENT_CHAPTER_WINDOW = 2
_MAX_EXPRESSION_CHAPTERS = 4
_STOPWORDS = {
    "about", "after", "again", "against", "already", "because", "before",
    "being", "chapter", "continue", "current", "from", "have", "into",
    "later", "only", "other", "preserve", "should", "story", "their",
    "there", "these", "this", "through", "using", "while", "with",
}


def _text_values(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        values: list[str] = []
        for item in value.values():
            values.extend(_text_values(item))
        return values
    if isinstance(value, (list, tuple)):
        values = []
        for item in value:
            values.extend(_text_values(item))
        return values
    if value is None:
        return []
    return [str(value)]


def _tokens(*values: Any) -> set[str]:
    words: set[str] = set()
    for value in values:
        for text in _text_values(value):
            normalized = re.sub(r"[^a-z0-9]+", " ", text.casefold())
            words.update(
                word for word in normalized.split()
                if len(word) >= 4 and word not in _STOPWORDS
            )
    return words


def _outline_focus(outline: dict[str, Any], role: str | None) -> set[str]:
    """Use existing planning text; do not infer a new semantic representation."""
    values: list[Any] = [role or ""]
    for key in ("chapter_summary", "summary", "purpose", "role", "setup", "payoff"):
        if key in outline:
            values.append(outline[key])
    scenes = outline.get("scenes")
    if isinstance(scenes, list):
        for scene in scenes:
            if not isinstance(scene, dict):
                continue
            for key in (
                "summary", "purpose", "key_events", "character_state_changes",
                "arc_advancements", "continuity_constraints", "entry_state",
                "immediate_goal", "conflict", "important_change", "ending_state",
            ):
                if key in scene:
                    values.append(scene[key])
    return _tokens(values)


def _event_tokens(event: dict[str, Any]) -> set[str]:
    deltas = event.get("deltas") if isinstance(event.get("deltas"), dict) else {}
    return _tokens(event.get("summary", ""), deltas)


def _normalized_notice(item: dict[str, Any], *, authority: str) -> dict[str, Any]:
    return {
        "summary": str(item.get("summary", "")),
        "source_ref": str(item.get("source_ref", "")),
        "chapter_index": item.get("chapter_index") if type(item.get("chapter_index")) is int else None,
        "authority": authority,
        "blocking": bool(item.get("blocking", False)),
    }


def compose_author_context(
    *,
    chapter_index: int,
    role: str | None,
    role_ref: str | None,
    current_outline: dict[str, Any],
    accepted_events: list[dict[str, Any]],
    prior_chapter_refs: list[dict[str, Any]],
    structure_refs: list[str],
    accepted_expressions: list[dict[str, Any]] | tuple[dict[str, Any], ...] = (),
    pending_updates: list[dict[str, Any]] | tuple[dict[str, Any], ...] = (),
    needs_attention: list[dict[str, Any]] | tuple[dict[str, Any], ...] = (),
    selected_expression_refs: list[str] | tuple[str, ...] = (),
    artistic_goal: str | None = None,
) -> dict[str, Any]:
    """Compose a bounded Chapter-N context while preserving full evidence access.

    Selection is intentionally modest: retain events from the prior two Chapters
    plus older events whose accepted summary/state overlaps the current plan's
    existing text. This is deterministic lexical relevance over accepted data,
    not semantic search, embeddings, or a new source of story truth. Explicit
    selections take precedence within the same Expression chapter limit.
    """
    if chapter_index < 1:
        raise ValueError("chapter_index must be positive")
    if (
        not isinstance(selected_expression_refs, (list, tuple))
        or len(selected_expression_refs) > _MAX_EXPRESSION_CHAPTERS
        or any(not isinstance(ref, str) or not ref for ref in selected_expression_refs)
    ):
        raise ValueError("selected_expression_refs must contain at most four nonempty references")
    if len(set(selected_expression_refs)) != len(selected_expression_refs):
        raise ValueError("selected_expression_refs must be distinct")
    if artistic_goal is not None and (
        not isinstance(artistic_goal, str)
        or not artistic_goal.strip()
        or len(artistic_goal) > 2000
    ):
        raise ValueError("artistic_goal must be nonblank text of at most 2000 characters")
    explicit_priority = {
        ref: len(selected_expression_refs) - position
        for position, ref in enumerate(selected_expression_refs)
    }

    focus = _outline_focus(current_outline, role)
    recent_floor = max(1, chapter_index - _RECENT_CHAPTER_WINDOW)
    accepted_history: list[dict[str, Any]] = []
    all_event_refs: list[str] = []
    omitted_event_refs: list[str] = []

    # Resolve current values against the entire eligible ledger, not just
    # lexical matches. A reversal may share no words with the original event.
    latest: dict[str, int] = {}
    selected_fields: set[str] = set()
    selected_reasons: dict[int, list[str]] = {}
    eligible: list[int] = []
    for position, event in enumerate(accepted_events):
        if not isinstance(event, dict):
            continue
        event_chapter = event.get("chapter_index")
        if type(event_chapter) is not int or event_chapter < 1 or event_chapter >= chapter_index:
            continue
        source_ref = f"bible.json#/events/{position}"
        all_event_refs.append(source_ref)
        eligible.append(position)
        deltas = event.get("deltas")
        if not isinstance(deltas, dict):
            deltas = {}
        for field in deltas:
            latest[field] = position
        reasons: list[str] = []
        if event_chapter >= recent_floor:
            reasons.append("recent_accepted_outcome")
        overlap = sorted(focus & _event_tokens(event))
        if overlap:
            reasons.append("current_plan_overlap:" + ",".join(overlap[:6]))
        if reasons:
            selected_fields.update(deltas)
            selected_reasons[position] = reasons

    # One extra event at most per selected field. Do not recursively expand
    # the selection through unrelated fields from those additional events.
    for position in eligible:
        event = accepted_events[position]
        event_chapter = event["chapter_index"]
        source_ref = f"bible.json#/events/{position}"
        deltas = event.get("deltas")
        deltas = dict(deltas) if isinstance(deltas, dict) else {}
        reasons = selected_reasons.get(position, [])
        if not reasons:
            deltas = {
                field: value for field, value in deltas.items()
                if field in selected_fields and latest[field] == position
            }
            if not deltas:
                omitted_event_refs.append(source_ref)
                continue
            reasons = [f"latest_accepted_update:{field}" for field in deltas]
        accepted_history.append(
            {
                "chapter_index": event_chapter,
                "summary": event.get("summary") if isinstance(event.get("summary"), str) else None,
                "deltas": deltas,
                "source_ref": source_ref,
                "authority": "accepted",
                "relevance_reasons": reasons,
            }
        )

    accepted_state: dict[str, dict[str, Any]] = {}
    for event in accepted_history:
        for field, value in event["deltas"].items():
            accepted_state[str(field)] = {
                "value": value,
                "chapter_index": event["chapter_index"],
                "source_ref": event["source_ref"],
                "authority": "accepted",
            }

    # Accepted Expression remains downstream evidence even when realized-state
    # synchronization is incomplete. Select at Chapter granularity so the
    # composer stays deterministic and inspectable rather than inventing a
    # semantic summarizer or hidden retrieval layer.
    expression_candidates: list[tuple[int, bool, int, int, dict[str, Any]]] = []
    all_expression_refs: list[str] = []
    for item in accepted_expressions:
        if not isinstance(item, dict):
            continue
        expression_chapter = item.get("chapter_index")
        source_ref = item.get("source_ref")
        text = item.get("text")
        if (
            type(expression_chapter) is not int
            or expression_chapter < 1
            or expression_chapter >= chapter_index
            or not isinstance(source_ref, str)
            or not source_ref
            or not isinstance(text, str)
        ):
            continue
        all_expression_refs.append(source_ref)
        overlap = focus & _tokens(text)
        recent = expression_chapter >= recent_floor
        priority = explicit_priority.get(source_ref, 0)
        if recent or overlap or priority:
            expression_candidates.append(
                (priority, recent, len(overlap), expression_chapter, {
                    "chapter_index": expression_chapter,
                    "text": text,
                    "source_ref": source_ref,
                    "authority": "accepted_expression",
                    "relevance_reasons": (
                        (["explicit_expression_selection"] if priority else [])
                        + (["recent_accepted_expression"] if recent else [])
                        + (["current_plan_overlap:" + ",".join(sorted(overlap)[:6])] if overlap else [])
                    ),
                })
            )
    for ref in selected_expression_refs:
        if all_expression_refs.count(ref) != 1:
            raise ValueError(f"selected Expression reference is unavailable or ambiguous: {ref!r}")
    expression_candidates.sort(key=lambda row: row[:4], reverse=True)
    selected_expression = [row[4] for row in expression_candidates[:_MAX_EXPRESSION_CHAPTERS]]
    included_expression_refs = {item["source_ref"] for item in selected_expression}

    history_refs = [
        str(ref["path"])
        for ref in prior_chapter_refs
        if isinstance(ref, dict) and isinstance(ref.get("path"), str)
    ]
    pending = [
        _normalized_notice(item, authority="suggested")
        for item in pending_updates
        if isinstance(item, dict)
    ]
    uncertainty = [
        _normalized_notice(item, authority="needs_attention")
        for item in needs_attention
        if isinstance(item, dict)
    ]

    return {
        "schema": "beginner_author_context_v1",
        "current_plan": {
            "chapter_index": chapter_index,
            "role": role,
            "source_ref": role_ref,
            "authority": "planning_context",
            **({"artistic_goal": artistic_goal} if artistic_goal is not None else {}),
        },
        "accepted_history": accepted_history,
        "accepted_expression": selected_expression,
        "accepted_state": accepted_state,
        "pending_updates": pending,
        "uncertainty": uncertainty,
        "evidence_index": {
            "accepted_chapter_refs": history_refs,
            "accepted_expression_refs": all_expression_refs,
            "omitted_accepted_expression_refs": [
                ref for ref in all_expression_refs if ref not in included_expression_refs
            ],
            "accepted_event_refs": all_event_refs,
            "structure_refs": list(structure_refs),
            "omitted_accepted_event_refs": omitted_event_refs,
        },
        "selection": {
            "mode": (
                "explicit_selection_plus_bounded_recency_and_overlap"
                if selected_expression_refs else "bounded_recency_plus_current_plan_overlap"
            ),
            **({"selected_expression_refs": list(selected_expression_refs)}
               if selected_expression_refs else {}),
            "recent_chapter_window": _RECENT_CHAPTER_WINDOW,
            "accepted_events_considered": len(all_event_refs),
            "accepted_events_selected": len(accepted_history),
            "accepted_events_omitted": len(omitted_event_refs),
            "accepted_expression_chapters_selected": len(selected_expression),
            "accepted_expression_chapter_limit": _MAX_EXPRESSION_CHAPTERS,
        },
    }

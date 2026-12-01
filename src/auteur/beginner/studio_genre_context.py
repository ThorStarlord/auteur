"""Explicit, bounded Genre Pack lenses for the working Studio.

Pack knowledge is advisory. It is neither Story Identity nor a contextual
genre contract, and must never write to a canvas or accepted story state.
"""
from __future__ import annotations

import json
import re

# A line in the existing author-controlled Story Vision is the only selection
# source in this increment. No genre inference from incidental prose.
_SELECTION = re.compile(r"^[ \t]*Genre packs:[ \t]*(.*)$", re.IGNORECASE | re.MULTILINE)
_MAX_PACKS = 3
_MAX_BYTES = 40000
_USAGE = (
    "These are author-invited, reusable craft lenses, not accepted genre commitments. "
    "Use the relevant audience promises, emotional experiences, mechanisms, scene functions, "
    "conditions, failure modes and revision strategies to expand the story's possibilities. "
    "Explain which conditions produce a desired experience, and which creative costs matter. "
    "When several packs are selected, compare their compatibility and roles: reinforce, enable, "
    "constrain, contrast, create tension or converge. They need not all appear in the story. "
    "Do not equate pack concepts with story-specific nodes or events, force tropes, convert "
    "defaults into hard requirements, or claim actual reader responses. Respect accepted Identity "
    "and explicit author purpose; deliberate subversion and independent artistic experiences "
    "are legitimate. Treat the knowledge as provisional craft hypotheses, not evidence of quality."
)


def build_genre_pack_context(vision: str) -> dict | None:
    """Build an exact selected-version projection, or an explicit invalid-selection report."""
    declarations = _SELECTION.findall(vision or "")
    if not declarations or (len(declarations) == 1 and declarations[0].strip().casefold() == "none"):
        return None
    # Lazy imports leave ordinary Studio requests without pack selection unaffected.
    from auteur.genre_packs.loader import load_built_in_pack
    from auteur.genre_packs.models import GenrePackError
    from auteur.genre_packs.registry import CREATIVE_PACK_VERSIONS
    from auteur.genre_packs.validation import validate_pack_schema

    def invalid(message: str) -> dict:
        return {"status": "invalid", "authority": "derived_genre_guidance_not_author_intent",
                "error": message, "packs": [], "available_pack_ids": sorted(CREATIVE_PACK_VERSIONS)}

    if len(declarations) != 1:
        return invalid("Use exactly one Genre packs: line.")
    value = declarations[0].strip()
    tokens = [part.strip() for part in value.split(",")]
    if not 1 <= len(tokens) <= _MAX_PACKS or not all(tokens):
        return invalid("Select one to three distinct genre pack ids, or none.")
    selected: list[tuple[str, str]] = []
    seen: set[str] = set()
    for token in tokens:
        match = re.fullmatch(r"([a-z][a-z0-9_]*)(?:@([0-9]+\.[0-9]+\.[0-9]+))?", token)
        if match is None:
            return invalid(f"Invalid genre pack selection: {token!r}.")
        pack_id, version = match.groups()
        if pack_id not in CREATIVE_PACK_VERSIONS:
            return invalid(f"Unknown creative genre pack: {pack_id}.")
        version = version or CREATIVE_PACK_VERSIONS[pack_id]
        if version != CREATIVE_PACK_VERSIONS[pack_id]:
            return invalid(f"Unavailable creative genre pack version: {pack_id}@{version}.")
        if pack_id in seen:
            return invalid(f"Duplicate creative genre pack: {pack_id}.")
        seen.add(pack_id)
        selected.append((pack_id, version))

    packs = []
    # Preserve the author's selection order, but do not infer genre hierarchy from it.
    for pack_id, version in selected:
        try:
            # Read the resource again, not a cached registry entry. The exact bytes
            # and content hash are the derived guidance freshness witness.
            pack, digest = load_built_in_pack(pack_id, version)
            validate_pack_schema(pack)
        except GenrePackError as exc:
            return invalid(f"Cannot read creative genre pack {pack_id}@{version}: {exc.message}")
        if (pack.pack_id, pack.version) != (pack_id, version):
            return invalid(f"Creative genre pack identity mismatch: {pack_id}@{version}.")
        packs.append({
            "pack_id": pack_id, "version": version, "content_hash": digest,
            "source_ref": f"auteur.genre_packs:data/{pack_id}/{version}.yaml",
            "knowledge": pack.model_dump(mode="json"),
        })
    context = {
        "status": "ready", "authority": "derived_genre_guidance_not_author_intent",
        "selection_source": "story_vision_explicit_genre_packs_line",
        "packs": packs, "usage": _USAGE,
    }
    # No silent clipping or partial selection: report an invalid selection.
    if len(json.dumps(context, ensure_ascii=False).encode("utf-8")) > _MAX_BYTES:
        return invalid("Selected genre knowledge exceeds the bounded packet; use fewer packs.")
    return context


def require_valid_genre_pack_context(context: dict | None) -> None:
    if context is not None and context.get("status") != "ready":
        raise ValueError(context["error"])


def captured_genre_pack_context(request) -> dict | None:
    """Read the precise knowledge included in an existing verified request."""
    return json.loads(request.user).get("narrative_design_context", {}).get("genre_pack_context")


def genre_pack_projection(live: dict | None, applied_request=None, pending_request=None) -> dict | None:
    """Present selected versus captured knowledge without conflating their identities."""
    def captured(request):
        if request is None:
            return None
        context = captured_genre_pack_context(request)
        if context is None:
            return None
        return {"request_sha256": request.request_sha256, "context": context}

    applied, pending = captured(applied_request), captured(pending_request)
    if live is None and applied is None and pending is None:
        return None
    return {
        "live": live, "applied": applied, "pending": pending,
        "live_matches_applied": bool(applied and live == applied["context"]),
        "live_matches_pending": bool(pending and live == pending["context"]),
    }

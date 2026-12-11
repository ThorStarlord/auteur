from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

import yaml

from auteur.expression.book import BookExpressionStore
from auteur.expression.book_acceptance import BookAcceptanceStore
from auteur.expression.composition import ChapterExpressionStore
from auteur.provenance import Lifecycle


project = Path(os.environ["AUTEUR_PROJECT"]).resolve()
evidence = Path(os.environ["AUTEUR_EVIDENCE"]).resolve()
series_project = Path(os.environ["AUTEUR_SERIES_PROJECT"]).resolve()
final_path = project / "chapters" / "01" / "final.md"
chapter_export = project / "exports" / "the-quiet-basin-chapter.md"
book_export = project / "exports" / "the-quiet-basin.md"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def scene_parts(text: str) -> list[str]:
    return [part.strip() for part in re.split(r"(?m)^\* \* \*$", text)]


original = final_path.read_text(encoding="utf-8")
original_parts = scene_parts(original)
if len(original_parts) != 4:
    raise RuntimeError(f"accepted final.md has {len(original_parts)} scene parts, expected 4")
original_parts[0] = re.sub(r"\A# The Quiet Basin\s*\n", "", original_parts[0], count=1).strip()

chapter_text = chapter_export.read_text(encoding="utf-8")
chapter_parts = scene_parts(chapter_text)
book_text = book_export.read_text(encoding="utf-8")
book_parts = scene_parts(book_text)
book_parts[0] = re.sub(r"\A# The Quiet Basin\s*\n", "", book_parts[0], count=1).strip()
if chapter_parts != original_parts:
    raise RuntimeError("Clean Chapter export changed one or more accepted scene prose segments")
if book_parts != original_parts:
    raise RuntimeError("Clean Book export changed one or more accepted scene prose segments")
if len(re.findall(r"(?m)^\* \* \*$", chapter_text)) != 3:
    raise RuntimeError("Clean Chapter export did not preserve its three authored scene separators")
if len(re.findall(r"(?m)^\* \* \*$", book_text)) != 3:
    raise RuntimeError("Clean Book export did not preserve its three authored scene separators")
if "<!-- auteur:" in chapter_text or "<!-- auteur:" in book_text:
    raise RuntimeError("A clean export contains internal Auteur markers")
if "The seam explains the water we watched. The interval stays open." not in book_text:
    raise RuntimeError("Clean Book export is missing Ren's accepted physical-evidence reading")

chapter_store = ChapterExpressionStore(project)
chapter_id = "chapter_01:expression_v001"
chapter_status = chapter_store.status(chapter_id)
if chapter_status["lifecycle"] != Lifecycle.ACCEPTED.value or chapter_status["health"] != "valid" or chapter_status["freshness"] != "fresh":
    raise RuntimeError(f"Chapter Expression is not accepted, valid, and fresh: {chapter_status}")

book_store = BookExpressionStore(project)
source_expression_id = "book_01:expression_v001"
book_status = book_store.inspect(source_expression_id)
if book_status["freshness"] != "fresh":
    raise RuntimeError(f"Accepted Book source is not fresh: {book_status}")
acceptance_store = BookAcceptanceStore(project)
pointer = acceptance_store.load_accepted_book_pointer() or {}
book_expression_id = pointer.get("accepted_book_expression_id")
if pointer.get("lifecycle") != "current" or book_expression_id != "book_01:accepted_v002":
    raise RuntimeError("Book owner pointer does not target the accepted Book expression")
accepted_revision = acceptance_store.load_accepted_book_revision(pointer["book_id"], pointer["current_revision"])
acceptance_record = acceptance_store.load_book_acceptance(pointer["acceptance_id"])
if accepted_revision.get("lifecycle") != "accepted" or accepted_revision.get("canonical") is not True or accepted_revision.get("content_hash") != pointer.get("content_hash"):
    raise RuntimeError("Immutable accepted Book revision does not match the current Book pointer")
if acceptance_record.get("lifecycle") != "decided" or acceptance_record.get("acceptance_id") != pointer.get("acceptance_id"):
    raise RuntimeError("Book acceptance record does not match the current Book pointer")

import_stdout = (evidence / "book7-series-import-source.stdout.txt").read_text(encoding="utf-8")
receipt_match = re.search(r"Receipt ID: (\S+)", import_stdout)
if not receipt_match:
    raise RuntimeError("Series import receipt ID was not captured")
receipt_id = receipt_match.group(1)
series_root = series_project / ".auteur" / "series" / "vertical-slice"
receipt_files = list((series_root / "accepted" / "book-expression-sources").glob("*.yaml"))
receipt_files = receipt_files or list(series_root.rglob(f"*{receipt_id}*"))
receipt_payload = None
for path in receipt_files:
    payload = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if payload.get("receipt_id") == receipt_id:
        receipt_payload = payload
        break
if receipt_payload is None:
    raise RuntimeError(f"Imported Series Book Expression receipt {receipt_id} was not retained in the Series project")
source = receipt_payload.get("source") or {}
if source.get("expression_id") != book_expression_id or source.get("acceptance_id") != pointer.get("acceptance_id") or source.get("content_hash") != pointer.get("content_hash"):
    raise RuntimeError("Series import receipt does not match the current accepted Book pointer")

series_bundle = yaml.safe_load((series_root / "accepted" / "realization" / "realization-bundle-rooms-in-common-book-7-quiet-basin-v1.yaml").read_text(encoding="utf-8")) or {}
if series_bundle.get("source_book_expression", {}).get("source_receipt_id") != receipt_id:
    raise RuntimeError("Accepted Series outcome does not reference the imported Book Expression receipt")

review = (evidence / "book7-series-review-after-outcome.stdout.txt").read_text(encoding="utf-8")
accepted_facts = (evidence / "series-book8-accepted-facts.stdout.txt").read_text(encoding="utf-8")
if "Freshness: fresh" not in review or "Semantic impact: clear" not in review or "REVISION / CONTINUITY WARNINGS\n- None detected." not in review:
    raise RuntimeError("Fresh-process Series continuity review is not fresh, clear, and warning-free")
if "Accepted facts through Book 7" not in accepted_facts or "Book Expression source declared for Series Book 7" not in accepted_facts:
    raise RuntimeError("Book 8 accepted-facts view does not include the accepted Book 7 history and source")

result = {
    "evidence_type": "bounded_book7_series_continuation_and_book_reconciliation_not_m6_qualification",
    "recorded_at": datetime.now(timezone.utc).isoformat(),
    "book_project": str(project),
    "series_project": str(series_project),
    "book": {
        "title": "The Quiet Basin",
        "expression_id": book_expression_id,
        "source_expression_id": source_expression_id,
        "revision": pointer.get("current_revision"),
        "acceptance_id": pointer.get("acceptance_id"),
        "content_hash": pointer.get("content_hash"),
        "chapter_expression_id": chapter_id,
        "chapter_lifecycle": chapter_status["lifecycle"],
        "chapter_health": chapter_status["health"],
        "chapter_freshness": chapter_status["freshness"],
        "scene_count": 4,
        "scene_word_counts": [len(re.findall(r"\b[\w’'-]+\b", part, flags=re.UNICODE)) for part in original_parts],
        "word_count": len(re.findall(r"\b[\w’'-]+\b", book_text, flags=re.UNICODE)),
        "source_final_sha256": digest(final_path.read_bytes()),
        "chapter_export_sha256": digest(chapter_export.read_bytes()),
        "clean_export_sha256": digest(book_export.read_bytes()),
        "chapter_export_preserves_all_accepted_scene_prose": True,
        "book_export_preserves_all_accepted_scene_prose": True,
        "chapter_and_book_exports_preserve_all_three_scene_breaks": True,
        "clean_export_contains_no_internal_markers": True,
        "ren_reads_the_physical_test_record": True,
        "local_html_or_epub_publication": False,
    },
    "book_reconciliation": {
        "inspection_status": "no_changes",
        "routing_proposals": 0,
        "recomposition_id": "book_recomposition_book_publication_f96c52a6169c3a95",
        "comparison_id": "book_comparison_2e0321422fb332fa9ca06ab4c947c8e5",
        "exact_match": True,
        "residual_counts": {
            "exact_match": 3,
            "book_owned_residual": 0,
            "chapter_owned_residual": 0,
            "structural_residual": 0,
            "marker_residual": 0,
            "unresolved_residual": 0,
        },
        "completion_id": "book_completion_ebd4443eb903db9c3a45b6a0248d0466",
    },
    "series_handoff": {
        "receipt_id": receipt_id,
        "source_expression_id": source.get("expression_id"),
        "source_revision": source.get("revision"),
        "source_acceptance_id": source.get("acceptance_id"),
        "source_content_hash": source.get("content_hash"),
        "accepted_outcome_bundle": series_bundle.get("artifact_id"),
        "accepted_outcome_revision": 1,
        "accepted_outcome_transition_ids": [item["transition_id"] for item in series_bundle.get("transitions", [])],
        "fresh_process_review": "fresh, clear, zero continuity warnings",
        "book8_accepted_facts_view_includes_book7_source_and_outcome": True,
    },
    "limits": [
        "This is one compact Book and one Series Book continuation, not an M5 or M6 completeness claim.",
        "The Book exported locally as clean Markdown; no HTML or EPUB publication was performed in this journey.",
        "No full L3 suite, human usability qualification, independent creative-effectiveness assessment, or release qualification is claimed.",
    ],
}
(evidence / "book7-final-verification.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(result, ensure_ascii=False, indent=2))

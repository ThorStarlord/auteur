from __future__ import annotations

import json
import hashlib
import sys
from pathlib import Path


REPO = Path(__file__).resolve().parents[4]
SRC = REPO / "src"
sys.path.insert(0, str(SRC))

import auteur  # noqa: E402
from auteur.host_agent import HostAgentRequest, build_host_agent_response  # noqa: E402
from auteur.beginner.studio_store import CanvasStore  # noqa: E402
from auteur.series.working_book_architecture import (  # noqa: E402
    book_apply_review,
    book_complete,
    book_project,
    book_resume,
)


if not Path(auteur.__file__).resolve().is_relative_to(SRC.resolve()):
    raise RuntimeError(f"wrong Auteur import: {auteur.__file__}")

EVIDENCE = REPO / "docs" / "qualification-evidence" / "p6-book11-series-continuation-20261209"
PROJECT = EVIDENCE / "series-project"
COMMANDS = EVIDENCE / "commands"
STORE = CanvasStore(PROJECT, "rooms-in-common-series")
EXPECTED_REQUEST = "d48425e1e95b5153d5519e834f61d25d69d6bd052a544effbd9909dd18a9eb36"


def add_ref(element: dict, ref: dict) -> None:
    if ref not in element.setdefault("refs", []):
        element["refs"].append(ref)


def derived(element: dict, source_id: str, interpretation: str) -> None:
    element.pop("provenance", None)
    element["attribution"] = "derived"
    element["epistemic_status"] = "asserted"
    element["interpretation"] = interpretation
    add_ref(element, {"kind": "source_item", "id": source_id})


def unresolved(element: dict, source_id: str) -> None:
    element.pop("provenance", None)
    element["attribution"] = "derived"
    element["epistemic_status"] = "unresolved"
    element.pop("interpretation", None)
    add_ref(element, {"kind": "source_item", "id": source_id})


def proposed(element: dict, status: str = "asserted") -> None:
    element.pop("provenance", None)
    element["attribution"] = "agent_proposed"
    element["epistemic_status"] = status
    element.pop("interpretation", None)


def rebind_old_direction(element: object, old_id: str, new_id: str) -> bool:
    if isinstance(element, list):
        changed = False
        for child in element:
            changed = rebind_old_direction(child, old_id, new_id) or changed
        return changed
    elif isinstance(element, dict):
        if element.get("kind") == "source_item" and element.get("id") == old_id:
            element["id"] = new_id
            return True
        changed = False
        for child in element.values():
            changed = rebind_old_direction(child, old_id, new_id) or changed
        if changed and "id" in element and "text" in element:
            element.pop("provenance", None)
            element.setdefault("attribution", "derived")
            element.setdefault("epistemic_status", "asserted")
        return changed
    return False


def superseded_direction_refs(element: object, visible_source_ids: set[str]) -> set[str]:
    found: set[str] = set()
    if isinstance(element, list):
        for child in element:
            found.update(superseded_direction_refs(child, visible_source_ids))
    elif isinstance(element, dict):
        if (
            element.get("kind") == "source_item"
            and element.get("id", "").startswith("series-book-direction-11-")
            and element["id"] not in visible_source_ids
        ):
            found.add(element["id"])
        for child in element.values():
            found.update(superseded_direction_refs(child, visible_source_ids))
    return found


def main() -> None:
    if len(sys.argv) == 2 and sys.argv[1] == "--apply-reviewed-request":
        canvas_root = PROJECT / ".auteur" / "beginner" / "studio" / "canvases" / "rooms-in-common-series"
        series_current = canvas_root / "architecture" / "current.json"
        accepted_direction = PROJECT / ".auteur" / "series" / "vertical-slice" / "accepted" / "book-11-direction.yaml"
        before_series = hashlib.sha256(series_current.read_bytes()).hexdigest()
        before_direction = hashlib.sha256(accepted_direction.read_bytes()).hexdigest()
        applied = book_apply_review(STORE, 11, EXPECTED_REQUEST)
        resumed = book_resume(STORE, 11)
        after_series = hashlib.sha256(series_current.read_bytes()).hexdigest()
        after_direction = hashlib.sha256(accepted_direction.read_bytes()).hexdigest()
        result = {
            "application": applied.get("result", "applied"),
            "request_sha256": EXPECTED_REQUEST,
            "revision": resumed.get("revision"),
            "freshness": resumed.get("freshness"),
            "source_changed": resumed.get("source_changed"),
            "series_changed": resumed.get("series_changed"),
            "accepted_book_direction": {
                "proposal_id": resumed["packet"]["accepted_book_direction"]["proposal_id"],
                "revision": resumed["packet"]["accepted_book_direction"]["revision"],
                "freshness": resumed["packet"]["accepted_book_direction"]["freshness"],
            },
            "unresolved": [item["id"] for item in resumed["artifact"]["unresolved"]],
            "series_architecture_unchanged": before_series == after_series,
            "accepted_direction_unchanged": before_direction == after_direction,
        }
        (COMMANDS / "book11-novella-working-architecture-apply.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    if len(sys.argv) != 1:
        raise SystemExit("usage: complete_book11_novella_working_architecture.py [--apply-reviewed-request]")
    status = book_project(STORE, 11)
    if status.get("pending_request_sha256") != EXPECTED_REQUEST:
        raise RuntimeError(
            "the pending Book 11 request changed; recover it before completing this response"
        )
    request = HostAgentRequest(**status["request"])
    packet = json.loads(request.user)
    direction = packet["accepted_book_direction"]
    if direction["freshness"] != "current" or direction["direction"]["identity"]["story_type"]["length_class"] != "novella":
        raise RuntimeError("the current accepted Book Direction is not the expected novella source")

    source_id = direction["source_item_id"]
    story_vision_id = "story-vision"
    current_path = PROJECT / ".auteur" / "beginner" / "studio" / "canvases" / "rooms-in-common-series" / "architecture" / "books" / "11" / "current.json"
    current_record = json.loads(current_path.read_text(encoding="utf-8"))
    candidate = json.loads(json.dumps(current_record["artifact"]))
    old_direction_ids = superseded_direction_refs(candidate, set(packet["visible_source_ids"]))
    if len(old_direction_ids) != 1:
        raise RuntimeError(f"expected one superseded Book Direction source, found {sorted(old_direction_ids)}")
    for old_id in old_direction_ids:
        rebind_old_direction(candidate, old_id, source_id)

    function = candidate["function"]
    function["text"] = (
        "A compact novella mystery gives one fair physical clue chain room to establish the shared-building context, "
        "make the ground-level airflow comparison intelligible, and realize Inez's bounded change in judgment and "
        "neighbor connection. It does not use a resident's identity, movements, or private reason as evidence."
    )
    function["pressure"] = (
        "The vane and courtyard ribbon appear to disagree, inviting a premature claim of fault or tampering. "
        "Inez must distinguish what the fixed courtyard ribbon and a hand-held public-walkway ribbon show, while "
        "keeping the explanation limited to the observed air flows."
    )
    derived(
        function,
        source_id,
        "The accepted novella Direction sets the physical explanation and independent relationship choices; this working function reserves enough runway for one fair clue chain without adding parallel machinery.",
    )

    engine = next(item for item in candidate["engines"] if item["id"] == "local-airflow-discrepancy")
    engine.update({
        "text": (
            "The fixed ribbon in the sheltered courtyard and a temporary hand-held ribbon on the adjoining public "
            "walkway provide two ground-level observations; the visible vane is a reference, not a reason to enter "
            "the roof. The accepted explanation is a local eddy where the neighboring parapet redirects the breeze."
        ),
        "condition": "The visible vane and sheltered courtyard ribbon appear to indicate different air flows.",
        "choice": "Inez compares the fixed courtyard ribbon with a hand-held ribbon on the public walkway, without roof entry or resident-focused observation.",
        "consequence": "A fair comparison can distinguish a local physical airflow difference from a claim about a resident.",
        "changed_state": "The mismatch becomes a bounded spatial explanation only through an observable comparison that supports it.",
        "new_possibility": "A single clue chain can deliver curiosity and recognition while leaving private lives outside the evidence.",
    })
    derived(engine, source_id, "The current Direction supplies the two ground-level comparison points and the parapet explanation; the scene-level evidence remains to be realized.")

    participation = next(item for item in candidate["engines"] if item["id"] == "independent-participation")
    participation["text"] = (
        "Nessa freely chooses to share one public observation and later accepts one tea invitation after the mystery. "
        "These choices support a peer connection without making her career decision evidence or creating a future obligation."
    )
    derived(participation, source_id, "These are the choices in the accepted Book Direction; their scene-level realization remains working material.")

    for agent in candidate["agents"]:
        if agent["id"] == "inez":
            agent["text"] = (
                "Inez compares the fixed courtyard ribbon with the hand-held public-walkway ribbon, tests what each "
                "can establish, and keeps the conclusion no broader than the physical evidence."
            )
        elif agent["id"] == "nessa":
            agent["text"] = (
                "Nessa chooses whether and how to share one public observation, then accepts one tea invitation after "
                "the mystery. Her career remains hers, and neither choice promises future contact."
            )
        derived(agent, source_id, "The accepted Direction states these bounded roles; no additional motive or commitment is inferred.")
        agent["name_source"] = {"kind": "source_item", "id": source_id}

    contact = next(item for item in candidate["inherited"] if item["id"] == "inez-nessa-contact-bounded")
    contact["text"] = (
        "The Book 9 dinner and Book 10 interview conversation remain bounded history. The accepted Book 11 Direction "
        "adds one tea conversation around shared curiosity, with no scheduled future meeting or career disclosure."
    )
    derived(contact, source_id, "The Book 11 relationship change is limited to the one accepted invitation; prior events remain as recorded in the Story Vision.")
    add_ref(contact, {"kind": "source_item", "id": story_vision_id})

    choice = candidate["choice"]
    choice["text"] = (
        "The working architecture follows a ground-level comparison of the fixed courtyard ribbon and the hand-held "
        "public-walkway ribbon, while leaving the exact clue sequence and reader-facing pattern open."
    )
    derived(choice, source_id, "The comparison points are accepted; this working choice keeps how the clue is presented unresolved.")
    chosen = next(option for option in choice["options"] if option["id"] == "compare-permitted-points")
    chosen["text"] = (
        "Compare the fixed courtyard ribbon with a hand-held ribbon on the adjoining public walkway, using the visible "
        "vane as a reference and never entering the roof."
    )
    derived(chosen, source_id, "This is the accepted ground-level comparison in the current Book Direction.")
    fallback = next(option for option in choice["options"] if option["id"] == "hold-the-discrepancy-open")
    fallback["text"] = (
        "If the observable pattern does not support the parapet explanation, keep the cause unclaimed in the realized "
        "work rather than infer tampering or resident behavior."
    )
    proposed(fallback, "hypothetical")
    cost = next(item for item in choice["costs_kept_visible"] if item["id"] == "permission-may-limit-evidence")
    cost["text"] = (
        "Two ground-level observations may not make the physical pattern legible on their own; the work must not claim "
        "more than its visible evidence establishes."
    )
    proposed(cost)
    transformation = choice["transformation"]
    transformation["text"] = (
        "Inez's understanding shifts from treating a mismatch as possible interference to asking how location changes "
        "what each ribbon measures; the conclusion stays local to the comparison."
    )
    derived(transformation, source_id, "The accepted change is epistemic and relational, not a claim about any resident.")

    evidence_open = next(item for item in candidate["local_resolution"] if item["id"] == "realized-evidence-still-open")
    evidence_open["text"] = (
        "The accepted physical explanation still needs a fair, observable pattern in the realized work. Its clue order, "
        "chapter arrangement, and ending remain for subsequent Structure and author review; no unsupported observation "
        "is supplied here."
    )
    derived(evidence_open, source_id, "The Direction fixes the explanation but leaves the reader-facing clue and ending for later construction.")

    assumption = next(item for item in candidate["assumptions"] if item["id"] == "two-observations-suffice")
    assumption["text"] = (
        "The fixed courtyard ribbon and hand-held public-walkway ribbon can make the local airflow difference "
        "intelligible without collecting information about residents."
    )
    assumption["reversal"] = (
        "If the comparison does not make the airflow pattern observable, do not claim that the reader can infer it; "
        "preserve the accepted cause while leaving its presentation unclear for further Structure work."
    )
    proposed(assumption)
    add_ref(assumption, {"kind": "source_item", "id": source_id})

    unresolved_items = []
    for item in candidate["unresolved"]:
        if item["id"] == "clue-order-and-ending":
            item["text"] = (
                "The first visible clue, the fair order for distinguishing vane fault, courtyard sheltering, and the "
                "parapet's local eddy, the observable pattern that earns recognition, the novella's chapter arrangement, "
                "and the ending beat remain open for later Structure and author review."
            )
            unresolved(item, source_id)
            unresolved_items.append(item)
        elif item["id"] == "current-roof-permission":
            item["text"] = (
                "The accepted Direction excludes roof entry. The exact sightlines and reader-legible measurements "
                "from the courtyard and adjoining public walkway remain for Structure; no rooftop permission is part "
                "of this Book."
            )
            unresolved(item, source_id)
            unresolved_items.append(item)
        elif item["id"] == "nessa-participation-and-contact":
            item["text"] = (
                "The accepted Direction includes one public observation Nessa chooses to share and one tea invitation "
                "she accepts. How the realized scenes make her separate priority legible without using her private "
                "career choice remains open."
            )
            unresolved(item, source_id)
            unresolved_items.append(item)
        elif item["id"] == "mystery-suspect-pool-fit":
            item["text"] = (
                "The accepted Direction replaces human suspects with a compact pool of physical explanations. The "
                "fair order for distinguishing vane fault, courtyard sheltering, and the parapet's local eddy remains "
                "for Structure; do not use resident identity or private reasons as evidence."
            )
            unresolved(item, source_id)
            unresolved_items.append(item)
    if {item["id"] for item in unresolved_items} != {
        "clue-order-and-ending",
        "current-roof-permission",
        "nessa-participation-and-contact",
        "mystery-suspect-pool-fit",
    }:
        raise RuntimeError("the baseline unresolved responsibilities changed; inspect the current Book again")
    candidate["unresolved"] = unresolved_items

    response = build_host_agent_response(
        request,
        json.dumps(candidate, ensure_ascii=False),
        runtime="codex",
        model="gpt-6.2-astra",
    ).model_dump()
    completed = book_complete(STORE, 11, response)
    candidate_path = COMMANDS / "book11-novella-working-architecture-candidate.json"
    candidate_path.write_text(json.dumps(candidate, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    review_path = COMMANDS / "book11-novella-working-architecture-review.json"
    review_path.write_text(json.dumps(completed.get("review"), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "request_sha256": completed.get("review", {}).get("request_sha256"),
        "status": completed["status"],
        "mode": completed.get("review", {}).get("mode"),
        "applicable": completed.get("review", {}).get("applicable"),
        "unexpected_changes": completed.get("review", {}).get("unexpected_changes"),
        "changed": completed.get("review", {}).get("changes", {}).get("changed"),
        "added": completed.get("review", {}).get("changes", {}).get("added"),
        "removed": completed.get("review", {}).get("changes", {}).get("removed"),
        "import": auteur.__file__,
        "candidate": str(candidate_path.relative_to(REPO)),
        "review": str(review_path.relative_to(REPO)),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

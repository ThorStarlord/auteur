"""Replay retained creative transformations through existing Auteur owners.

This is an authored-response replay, NOT a fresh model run or a release gate.
It creates only disposable working state. Run in an exact repository checkout:
    PYTHONPATH=src python docs/qualification-evidence/genre-grounded-creative-intelligence-20261201/run_integrated_replay.py
Supply --root NEW_DIRECTORY to keep the otherwise temporary working records.
A failed owner call terminates the run; earlier completed stages remain visible.
"""

from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path

from auteur.beginner.persistence import BeginnerConcurrencyError
from auteur.beginner.studio_architecture import (
    apply_architecture_review, complete_architecture, prepare_architecture, project_architecture,
)
from auteur.beginner.studio_book_development import (
    apply_book_revision, complete_book_revision, prepare_book_revision, project_book_development,
)
from auteur.beginner.studio_realization import (
    apply_realization_review, complete_realization, prepare_realization, project_realization,
)
from auteur.beginner.studio_store import CanvasStore
from auteur.cli_handlers import RecommendOpenEndedData, handle_identity_recommend
from auteur.host_agent import HostAgentRequest, build_host_agent_response
from auteur.series.working_book_architecture import book_complete, book_prepare, book_project
from auteur.story_design_packs.golden_path import (
    _DeterministicDiscoveryClient, build_story_identity_candidate,
)
from auteur.story_design_packs.integration import build_story_design_context


EVIDENCE = Path(__file__).resolve().parent
VISION = EVIDENCE.parent / "creative-portfolio-20261128/wandering-islands/story-vision.txt"
RUNTIME = "retained-authored-response-replay"
BOOK = 10
BOOK_REF = "book-10#choice-welcome"
FOCUS = ["en-unreturned-island", "en-bond-maintenance"]
REVISION = (
    "The missing island does not return within the twelve Books; its inhabitants' ultimate fate "
    "remains unconfirmed. Preserve wonder, warmth, real unpredictable migrations, the early "
    "investigations and independent acts of care. The late communal undertaking must achieve a "
    "concrete good without presenting hospitality as a replacement for reunion."
)
BOOK_INSTRUCTION = (
    "Holistically reconcile Book 10 with the revised Series. Preserve the named remembrance, "
    "the shared hall, finite capacity, legitimate assembly, dissent and independent warmth. "
    "Replace exclusive public reservation with nonexclusive hospitality and a feasible rotation."
)
PACKS = [
    "superhero", "anti_hero", "hard_determinism", "corporate_superhuman_metropolis",
    "reciprocal_expertise", "competence_delight", "emotional_ambivalence",
]


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def emit(stage: str, **details) -> None:
    print(json.dumps({"stage": stage, **details}, ensure_ascii=False), flush=True)


def load(relative: str) -> dict:
    return json.loads((EVIDENCE / relative).read_text(encoding="utf-8"))


def reply(view: dict, candidate: dict) -> dict:
    # The owner prepared this request; the stored fixture is explicitly replayed.
    # No invented request SHA, fake model identity, network call or direct state write.
    request = HostAgentRequest(**view["request"])
    return build_host_agent_response(
        request, json.dumps(candidate, ensure_ascii=False), runtime=RUNTIME,
    ).model_dump()


def story_discovery() -> None:
    # Independent premise-first entry path. Do not pretend this superhero fixture
    # supplies a StoryIdentity for the unrelated Studio fantasy or romance.
    premise = (
        "A government-contracted superhero discovers that a predictive system can forecast his "
        "choices with near-perfect accuracy. He uses determinism to justify increasingly "
        "instrumental actions."
    )
    context = build_story_design_context(PACKS)
    require(context is not None, "selected pack context was lost")
    require(len(context["selected_pack_knowledge"]) == len(PACKS), "selected source missing")
    require(build_story_design_context(None) is None, "no-selection path changed")
    client = _DeterministicDiscoveryClient(build_story_identity_candidate(premise))
    result = handle_identity_recommend(
        client=client, premise_text=premise, recommend_mode="open_ended", candidates_count=1,
        discovery_lenses=["thematic_coherence"], design_context=context,
    )
    require(result.is_success and isinstance(result.data, RecommendOpenEndedData),
            f"Story Discovery failed: {result.error}")
    require(bool(result.data.candidates), "Story Discovery produced no candidate")
    require(bool(client.requests), "no generation request captured")
    require(json.dumps(context, indent=2, ensure_ascii=False) in client.requests[0].system,
            "the complete selected source context did not reach generation")
    emit("discovery", candidate=result.data.candidates[0].candidate_id,
         source_count=len(context["selected_pack_knowledge"]), accepted=False,
         response_kind="existing offline candidate fixture")


def seed(root: Path, canvas: str, vision: str, book_source: str | None = None) -> CanvasStore:
    store = CanvasStore(root, canvas)
    store.create()
    items = [{"id": "story-vision", "kind": "note", "title": "Story Vision",
              "content": vision + "\n\nArchitecture focus: engine composition\n"}]
    if book_source is not None:
        items.append({"id": "book-10-purpose", "kind": "note", "title": "Book 10 brief",
                      "group": "book-10", "content": book_source})
    for i, item in enumerate(items):
        store.apply("create-item", expected_revision=store.load().revision,
                    command_id=f"seed-{item['id']}",
                    payload={"item": item, "position": {"x": 20, "y": 40 + i * 160}})
    return store


def develop_architecture(store: CanvasStore, payload: dict) -> str:
    waiting = prepare_architecture(store)
    require(waiting["status"] == "awaiting_host_agent", "Architecture did not prepare")
    require(waiting["request"]["output_contract"]["model"] == "ComposedArchitectureCandidate",
            "request did not invite the existing composed contract")
    sha = waiting["request"]["request_sha256"]
    ready = complete_architecture(store, reply(waiting, payload))
    require(ready["status"] == "ready" and ready["candidate_request_sha256"] == sha,
            "initial working Architecture was not completed")
    emit("architecture-developed", canvas=store.canvas_id, request_sha256=sha)
    return sha


def revise_architecture(store: CanvasStore, payload: dict, instruction: str, baseline: str) -> str:
    waiting = prepare_architecture(store, instruction=instruction)
    sha = waiting["request"]["request_sha256"]
    reviewed = complete_architecture(store, reply(waiting, payload))
    require(reviewed["status"] == "review_ready", "Architecture review did not complete")
    require(reviewed["candidate_request_sha256"] == baseline, "Architecture changed before Apply")
    applied = apply_architecture_review(store, sha)
    require(applied["status"] == "ready" and applied["candidate_request_sha256"] == sha,
            "Architecture revision was not explicitly applied")
    emit("architecture-revised", canvas=store.canvas_id, before=baseline, after=sha)
    return sha


def book_payload(revised: bool) -> dict:
    def ref(node: str) -> dict:
        return {"kind": "series_node", "id": node}

    def element(identifier: str, text: str, *nodes: str, **extra) -> dict:
        return {"id": identifier, "text": text, "attribution": "agent_proposed",
                "epistemic_status": "asserted", "refs": [ref(n) for n in nodes], **extra}

    bonds, absence = "en-bond-maintenance", "en-unreturned-island"
    policy = (
        "Adopt ordinary nonexclusive hospitality; retain voluntary named remembrance."
        if revised else
        "Retain the special return-week reservation with a limited exception power."
    )
    consequence = (
        "Actual guests can use the shared room without an assumed return; a rotation has named volunteers."
        if revised else
        "The reserved welcome remains available for a contingent return; a limited exception is possible."
    )
    return {
        "schema_version": 1, "book_number": BOOK, "title": "The East Room",
        "function": element(
            "fn-welcome", "Decide how the shared guest room will be governed.", bonds, absence,
            question="What does the town owe present guests and the missing delegates?",
            pressure="The annual reservation competes with real lodging needs and limited maintenance capacity.",
        ),
        "inherited": [element("inh-names", "The named absent people are particular and not interchangeable.", bonds)],
        "engines": [element(
            "eng-welcome", policy, bonds, absence,
            condition="The assembly can revise the shared rule; private property remains outside its authority.",
            choice=policy, consequence=consequence, changed_state=consequence,
            new_possibility="A concrete later welcome can exercise the selected arrangement.",
        )],
        "choice": element(
            "choice-welcome", policy, bonds, absence,
            options=[
                element("opt-reserve", "Keep the particular public reservation with exceptions.", absence),
                element("opt-open", "Allocate the shared room nonexclusively while preserving named remembrance.", bonds),
            ],
            chosen_option_id="opt-open" if revised else "opt-reserve",
            costs_kept_visible=[element(
                "cost-welcome",
                "The old arrangement cannot be guaranteed; shared hospitality still requires work."
                if revised else "Potential guests may lose a suitable room; exceptions require decisions.",
                bonds, absence,
            )],
            transformation=element("change-policy", consequence, bonds, absence),
        ),
        "local_resolution": [element(
            "close-assembly", "A legitimate assembly decision concludes the public policy question.",
            bonds, closure=True,
        )],
        "series_consequences": [element("con-policy", consequence, bonds, absence, kind="changes")],
        "later_possibilities": [element(
            "next-welcome", "A subsequent actual arrival can test the rule without proving the missing island's fate.",
            bonds, kind="enabled",
        )],
        "assumptions": [element(
            "asm-hall", "The assembly has legitimate authority over the common guest room.", bonds,
            reversal="If the room is privately controlled or authority is contested, reconsider the policy and consent path.",
        )],
        "alternatives": [], "unresolved": [],
    }


def welcome_scene(waiting: dict, revised: bool, expected_book_sha: str, revision_number: int) -> dict:
    source = json.loads(waiting["request"]["user"])["source"]
    rows = source["creative_context"]["sources"]
    require(len(rows) == 1, "expected exactly one explicitly selected Working Book element")
    row = rows[0]
    require(row["source_ref"] == BOOK_REF and row["request_sha256"] == expected_book_sha
            and row["revision_number"] == revision_number, "incorrect Book context version")
    require(row["realization"] == "not_realized_prose", "Book plan was mistaken for realized prose")
    scene = (
        "Olan brings the old reservation list and votes against changing the rule. Tavi refuses to erase "
        "the names. Nera places a new guest register beside the old list. Volunteers offer a short "
        "cleaning rotation. The assembly adopts ordinary nonexclusive hospitality; Olan takes the "
        "list home by request while the town keeps an agreed copy. Next morning he repairs the hinge."
        if revised else
        "Olan opens the old reservation list. Tavi names the people she still hopes to welcome. "
        "Residents argue about a shortage of public lodging. The assembly retains the special "
        "reservation but authorizes a limited two-night exception. Nera takes the spare blankets "
        "upstairs. The names stay on the list; private help remains voluntary."
    )
    return {
        "schema_version": 2, "summary": "Provisional Book 10 assembly scene, not accepted Expression.",
        "elements": [{
            "id": "sc-assembly", "kind": "scene", "title": "Two books",
            "description": scene, "scope": "book-10", "architecture_refs": FOCUS,
            "anchor_refs": [], "context_refs": [row["ref"]],
        }],
        "links": [], "architecture_feedback": [], "open_questions": [],
    }


def wandering(root: Path) -> None:
    root.mkdir()
    store = seed(
        root, "welcome-replay", VISION.read_text(encoding="utf-8"),
        "Book 10: complete a legitimate decision about a shared guest room, an established "
        "return-week reservation, finite lodging capacity and voluntary named remembrance. "
        "Protect private property and the real possibility of disagreement. Do not make "
        "generosity cause a migration or claim evidence of a missing person's fate.",
    )
    canvas_revision = store.load().revision
    a_sha = develop_architecture(store, load("transformation-welcome/architecture-a.json"))
    initial = book_prepare(store, BOOK)
    book_a = book_complete(store, BOOK, reply(initial, book_payload(False)))
    require(book_a["status"] == "ready" and book_a["authority"] == "working_noncanonical",
            "Book 10 did not enter working state")
    book_a_sha = book_a["request_sha256"]
    emit("book-developed", request_sha256=book_a_sha)
    waiting = prepare_realization(store, FOCUS, book_element_refs=[BOOK_REF],
                                  creative_goal="Realize the assembly's choice without compulsory reconciliation.")
    r_a = complete_realization(store, reply(waiting, welcome_scene(waiting, False, book_a_sha, 0)))
    require(r_a["status"] == "ready" and r_a["candidate_architecture_request_sha256"] == a_sha,
            "initial contextual Realization was not completed")
    emit("realization-developed", request_sha256=r_a["candidate_request_sha256"],
         book_request_sha256=book_a_sha)
    b_sha = revise_architecture(store, load("transformation-welcome/architecture-b.json"), REVISION, a_sha)

    stale_book = book_project(store, BOOK)
    require(stale_book["status"] == "stale" and stale_book["request_sha256"] == book_a_sha,
            "old Book must remain historical and stale, not be silently changed")
    require(project_realization(store)["status"] == "stale", "old Realization must be stale")
    try:
        prepare_book_revision(root, store.canvas_id, BOOK, {
            "instruction": BOOK_INSTRUCTION, "targets": ["choice-welcome"],
            "expected_book_request_sha256": book_a_sha,
        })
    except BeginnerConcurrencyError as exc:
        require("whole-Book revision" in str(exc), f"unexpected refusal: {exc}")
    else:
        raise RuntimeError("stale Book accepted a targeted Studio revision")
    waiting = prepare_book_revision(root, store.canvas_id, BOOK, {
        "instruction": BOOK_INSTRUCTION, "holistic": True, "expected_book_request_sha256": book_a_sha,
    })
    require(waiting["phase"] == "awaiting_coding_agent", "whole-Book revision did not prepare")
    reviewed = complete_book_revision(root, store.canvas_id, BOOK, reply(waiting, book_payload(True)))
    require(reviewed["phase"] == "review_ready" and reviewed["review"]["applicable"],
            "Book revision was not applicable")
    require(reviewed["book"]["request_sha256"] == book_a_sha, "Book changed before explicit Apply")
    sha = reviewed["pending"]["request_sha256"]
    applied = apply_book_revision(root, store.canvas_id, BOOK, {"request_sha256": sha})
    require(applied["application"]["result"] == "applied" and applied["book"]["revision_number"] == 1
            and applied["book"]["freshness"] == "ready", "holistic Book revision did not rebase")
    emit("book-revised", before=book_a_sha, after=sha)
    try:
        prepare_realization(store, FOCUS, instruction="Reconcile the assembly scene.")
    except ValueError as exc:
        require("explicitly reselect" in str(exc), f"unexpected context refusal: {exc}")
    else:
        raise RuntimeError("Realization silently rebound an earlier selected Book record")
    waiting = prepare_realization(
        store, FOCUS, instruction="Reconcile with the new assembly decision, preserving the named attachment.",
        book_element_refs=[BOOK_REF],
    )
    reviewed = complete_realization(store, reply(waiting, welcome_scene(waiting, True, sha, 1)))
    require(reviewed["status"] == "review_ready"
            and reviewed["candidate_request_sha256"] == r_a["candidate_request_sha256"],
            "Realization changed before explicit Apply")
    applied = apply_realization_review(store, reviewed["review"]["request_sha256"])
    require(applied["status"] == "ready"
            and applied["candidate_architecture_request_sha256"] == b_sha,
            "revised Realization was not linked to the applied Architecture")
    # Recover through fresh objects, not a handcrafted projection or fixture state.
    reopened = CanvasStore(root, store.canvas_id)
    require(project_architecture(reopened)["candidate_request_sha256"] == b_sha,
            "recovered Architecture changed")
    book = project_book_development(root, store.canvas_id, BOOK)
    require(book["book"]["request_sha256"] == sha and book["book"]["freshness"] == "ready",
            "recovered Book changed")
    recovered = project_realization(reopened)
    require(recovered["candidate_creative_context"]["sources"][0]["request_sha256"] == sha,
            "recovered Realization lost the explicitly reselected Book version")
    require(recovered["status"] == "ready", "recovered Realization is not current")
    require(reopened.load().revision == canvas_revision, "the owner changed the canvas source")
    require(not (root / "story_identity.yaml").exists() and not (root / "blueprint.yaml").exists(),
            "working replay wrote canonical story files")
    emit("realization-revised-and-recovered", architecture=b_sha, book=sha,
         realization=recovered["candidate_request_sha256"], authority="working_noncanonical")


def matinee(root: Path) -> None:
    root.mkdir()
    store = seed(
        root, "matinee-replay",
        "Write a warm finite romantic comedy about two adults who become fond of one another "
        "through an anonymous film-program exchange during a neighborhood cinema's final six weeks. "
        "The cinema closes. Each keeps a separate future plan. End with a concrete mutual first date. "
        "Retain gentle humor, worthwhile shared work and a tender farewell; no intrusive identification.",
    )
    revision = store.load().revision
    a_sha = develop_architecture(store, load("last-matinee/architecture-a.json"))
    waiting = prepare_realization(store)
    original = complete_realization(store, reply(waiting, load("last-matinee/realization-a.json")))
    require(original["status"] == "ready", "initial Matinee Realization was not completed")
    b_sha = revise_architecture(
        store, load("last-matinee/architecture-b.json"),
        "Move mutual identity recognition to the midpoint; replace later uncertainty about identity "
        "with informed mutual invitations, a real scheduling refusal and a viable counteroffer. "
        "Preserve the cinema closure, separate plans, earlier pleasures and the Sunday date.", a_sha,
    )
    require(project_realization(store)["status"] == "stale", "Matinee old realization not marked stale")
    waiting = prepare_realization(store, instruction="Realize the revised midpoint recognition and later courtship.")
    reviewed = complete_realization(store, reply(waiting, load("last-matinee/realization-b.json")))
    require(reviewed["status"] == "review_ready"
            and reviewed["candidate_request_sha256"] == original["candidate_request_sha256"],
            "Matinee revision changed working Realization before Apply")
    applied = apply_realization_review(store, reviewed["review"]["request_sha256"])
    require(applied["status"] == "ready" and applied["candidate_architecture_request_sha256"] == b_sha,
            "Matinee revised Realization is not current")
    require(store.load().revision == revision, "Matinee canvas changed")
    require(not (root / "story_identity.yaml").exists() and not (root / "blueprint.yaml").exists(),
            "Matinee working replay wrote canonical story files")
    emit("matinee-complete", architecture=b_sha, realization=applied["candidate_request_sha256"])


def run(root: Path) -> None:
    emit("start", mode=RUNTIME, root=str(root), fresh_model=False)
    story_discovery()
    wandering(root / "wandering")
    matinee(root / "matinee")
    emit("complete", claim="authored-response owner-path replay only", fresh_model=False)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, help="NEW directory for disposable working records")
    args = parser.parse_args()
    if args.root is not None:
        root = args.root.resolve()
        root.mkdir(parents=True, exist_ok=False)
        run(root)
    else:
        with tempfile.TemporaryDirectory(prefix="auteur-creative-replay-") as path:
            run(Path(path))


if __name__ == "__main__":
    main()

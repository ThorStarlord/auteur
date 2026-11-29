"""Create the disposable forks for the Series-scale removal and substitution experiments, apply fixtures, and prepare the
owner-generated develop requests. Nothing here writes to the primary study fork or to the repository.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

SCR = Path("C:/Users/Admin/AppData/Local/Temp/claude/e91f3203f308aeba/bd7bca2c-32f1-43e5-ad86-8d497e2b3639/scratchpad")
WT = Path("H:/GithubRepositories/auteur/.worktrees/series-scale-inheritance")
PY = "H:/GithubRepositories/auteur/.venv/Scripts/python.exe"
SW = WT / "docs/qualification-evidence/series-scale-inheritance-20261128/tools/sw.py"
BASE = SCR / "inherit" / "project"
EXP = SCR / "exp"
FORKS = EXP / "forks"
PREP = EXP / "prep"
SYNTH = ["04f0dfef42a949471d297e4f69ead70241d06184b9acd4936a50fff4ebe37574",
         "072aca9eaf87c769afccb1c40f5c3edfcd2eeca6f042d16dcebf1a00aab72c34",
         "7a625166c74abc88e65be8185a059f8219b3f3573b866df7953bbccf05b6ff8e"]
SET = "f27841df8fc6ad43f126f87ab61716d9a466be1ba31e8bb61169f85599fd99c2"
REGROUND_CREATIVE = ["d-ctg", "d-gap", "d-drf", "d-bnd", "d-led", "d-isl", "d-rdg", "d-hope", "d-isl-fate", "d-isl-rtn", "d-rec", "d-hom"]
DEVELOP4_CREATIVE = ["d-opn", "d-led", "d-ctg", "d-bnd"]
DEVELOP3_CREATIVE = ["d-voy", "d-inq", "d-drf", "d-isl"]

# ---- fixtures -------------------------------------------------------------------------------------------------
B1_DEBT_REMOVE = {"remove": ["eng-waiting-debt", "unr-debt-due-season", "sc-complicates-debt", "lp-held-account-seeded"],
                  "log": "book1: withhold the waiting-debt record and its direct consequences"}
B1_DEBT_FORGIVEN = {"replace": {
    "eng-waiting-debt": "Shared cost, forgiven (counterfactual substitution, study fixture): the waiting's cost is recorded in the hospitality ledger and cancelled at the close of the first season by the communities' own act. No balance is carried forward, and no holder keeps a claim on anyone. The forgiveness is final within Book 1.",
    "unr-debt-due-season": "No due season arises in the record, because no balance is carried forward. Whether the forgiveness was owed, chosen or costly to the forgiver is not stated and is left unresolved.",
    "sc-complicates-debt": "The shared-cost choice was cancelled by the communities' own act, so later Books inherit no cost that must be honored or renegotiated. The warmth of Book 1 is recorded as generosity that was returned, not as a debt that stands.",
    "lp-held-account-seeded": "The observances kept toward the absent island are a first form of the gap the communities keep. A held account, proposed from Book 5 to Book 9, could later record what the communities keep toward the island. Book 1 supplies the practice such an account would draw on, but no balance is recorded in it."},
    "log": "book1: substitute forgiveness for the waiting debt"}
CARRIER_NO_LEDGER = ("A carrier role takes the gap's share of shared goods to the relay along the different route. Motive: keep the goods "
                     "reaching the gap. Constraint: the route exists only because the reach has changed. The carrier gives up time away from "
                     "their own gatherings and takes on the exposure of a route the gatherings did not use before. This is a role, not a named character.")
B2_DEBT_REMOVE = {"remove": ["inh-shared-cost-debt", "un-book1-debt-due-season", "lp-held-account"],
                  "replace": {"ag-carrier": CARRIER_NO_LEDGER},
                  "log": "book2: withhold the inherited debt record, its due-season question and the held account"}
B2_DEBT_FORGIVEN = {"replace": {
    "inh-shared-cost-debt": "Inherited shared cost, forgiven: Book 1 records the waiting's cost as cancelled at the close of the first season, so no balance is carried forward and no holder keeps a claim.",
    "un-book1-debt-due-season": "The inherited cost has no due season, because the Book 1 record carries no balance forward. The Book sets none.",
    "lp-held-account": "A later Book can build a held account of what the communities keep toward the gap they kept, starting from the marked gap, if the owner adopts that placement. The account records no balance carried from Book 1.",
    "ag-carrier": CARRIER_NO_LEDGER},
    "log": "book2: substitute forgiveness for the inherited debt"}
B2_REPLY_REMOVE = {"remove": ["eng-reply-turn", "as-reply-turn", "cl-reply-turn", "sc-reply-notation", "un-reply-sender", "un-open-turn-ending"],
                   "replace": {"ag-relay": "The relay is the recipient of the gap's shared goods, at the far end of the carrier's route. Motive: receive the goods for the gap. Constraint: the relay's own position in this Book is not staged."},
                   "log": "book2: withhold the counter-gift (reply turn, notation, sender and ending question)"}
B2_REPLY_READABLE = {"replace": {
    "eng-reply-turn": "Late turn in Book form (counterfactual substitution, study fixture): the relay returns a small carved token whose notation the relay's own people read. Read against the carrier's route, the token gives a bearing toward the drift zone where the island was last reported. The reply answers the goods and reopens the kept place in its outcome as well as its meaning.",
    "as-reply-turn": "Working change, not canon (counterfactual substitution): a late turn returns a small carved token from the relay in a notation the relay's people read. The token gives a bearing; its sender is left open.",
    "cl-reply-turn": "The late reply closes no local question, but it gives the communities a bearing they did not have, so the kept place's outcome is reopened in the direction of the drift zone.",
    "sc-reply-notation": "Changes the explanation arc: the reply is readable and gives a bearing, a partial answer about the island's position that can revise what communities assume is stable.",
    "sc-no-partial-explanation": "Preserves the withheld cause: synthesis 2 places partial explanation from Book 3 and keeps part of the cause withheld. The reply's bearing is a partial answer about the island's position, not about the cause, so the explanation arc of the cause is kept for later Books.",
    "ag-relay": "The relay is the recipient of the gap's shared goods, at the far end of the carrier's route. It returns a small carved token in answer, in a notation its own people read, and the token gives a bearing."},
    "log": "book2: substitute a readable counter-gift that gives a bearing"}
PLACEHOLDER3_REMOVE = [
    ("with an inscription in a tally notation that matches the counter-gift's notation, and no island.", "with an inscription, and no island."),
    ("The Book inherits the open entry and the counter-gift. It makes possible the notation, which serves retrodiction in Book 9.", "The Book inherits the open entry."),
]
CREATIVE_NO_LEDGER_LEVEL = None


def run(*args: str) -> str:
    result = subprocess.run([PY, *args], cwd=str(WT), capture_output=True, text=True,
                            env={**__import__("os").environ, "PYTHONPATH": str(WT / "src")})
    if result.returncode != 0:
        raise SystemExit(f"command failed: {args}\n{result.stderr[-2000:]}")
    return result.stdout


def make_fork(name: str, remove_book: int | None) -> Path:
    fork = FORKS / name
    if fork.exists():
        shutil.rmtree(fork)
    shutil.copytree(BASE, fork)
    if remove_book is not None:
        book_dir = fork / ".auteur/beginner/studio/canvases/wandering-islands/architecture/books" / str(remove_book)
        if book_dir.exists():
            shutil.rmtree(book_dir)
    return fork


def ablate(fork: Path, book: int, ops: dict, name: str) -> None:
    ops_path = EXP / f"ops-{name}-book{book}.json"
    ops_path.write_text(json.dumps(ops, ensure_ascii=False, indent=2), encoding="utf-8")
    run(str(EXP / "ablate.py"), "record", str(fork), str(book), str(ops_path))


def placeholder_neutral(fork: Path, name: str) -> None:
    canvas_dir = fork / ".auteur/beginner/studio/canvases/wandering-islands"
    canvas = json.loads((canvas_dir / "canvas.json").read_text(encoding="utf-8"))
    content = next(i for i in canvas["items"] if i.get("id") == "book-3-source")["content"]
    neutral = content
    for old, new in PLACEHOLDER3_REMOVE:
        assert neutral.count(old) == 1, f"placeholder text not found once: {old[:40]}"
        neutral = neutral.replace(old, new)
    path = EXP / f"placeholder-book3-neutral-{name}.txt"
    path.write_text(neutral, encoding="utf-8")
    run(str(EXP / "ablate.py"), "placeholder", str(fork), "3", str(path))


def prepare_develop(fork: Path, book: int, name: str, creative: list[str], prior: list[int], synth: list[str]) -> Path:
    prep = PREP / f"{name}.json"
    args = [str(SW), "prepare-book", str(fork), str(book), str(prep)]
    for sha in synth:
        args += ["--synthesis", sha]
    for ref in creative:
        args += ["--creative", ref if "#" in ref else f"{SET}#{ref}"]
    for number in prior:
        args += ["--prior", str(number)]
    out = json.loads(run(*args))
    return prep


def main() -> None:
    PREP.mkdir(parents=True, exist_ok=True)
    FORKS.mkdir(parents=True, exist_ok=True)
    manifest = {}

    def record(name: str, prep: Path, note: str):
        data = json.loads(prep.read_text(encoding="utf-8"))
        manifest[name] = {"prep": str(prep), "request_sha256": data["request"]["request_sha256"],
                          "request_json": str(FORKS / name / ".auteur/beginner/studio/canvases/wandering-islands/architecture/books"
                                              / str(data["book_number"]) / "requests" / data["request"]["request_sha256"] / "request.json"),
                          "note": note}

    # X1: Book 1 waiting debt -> Book 2 carrier payment (develop of Book 2 with predecessor Book 1 only)
    for name, ops, creative, note in [
        ("X1-A1", None, REGROUND_CREATIVE, "baseline: predecessor Book 1 intact"),
        ("X1-A1r", None, REGROUND_CREATIVE, "baseline replicate"),
        ("X1-B1", B1_DEBT_REMOVE, REGROUND_CREATIVE, "record-level removal of the waiting debt; proposal d-led retained"),
        ("X1-B2", B1_DEBT_REMOVE, [c for c in REGROUND_CREATIVE if c != "d-led"], "record removal plus concept removal (d-led withdrawn)"),
        ("X1-C1", B1_DEBT_FORGIVEN, REGROUND_CREATIVE, "substitution: debt forgiven in the predecessor record"),
    ]:
        fork = make_fork(name, 2)
        if ops:
            ablate(fork, 1, ops, name)
        prep = prepare_develop(fork, 2, name, creative, [1], SYNTH)
        record(name, prep, note)

    # X2: Book 1 waiting debt -> Book 4 held-debt institution (develop of Book 4 with predecessors 1 and 2)
    for name, ops1, ops2, note in [
        ("X2-A0", None, None, "accepted develop request replayed (controls)"),
        ("X2-A0r", None, None, "replicate of the accepted request"),
        ("X2-B0", B1_DEBT_REMOVE, B2_DEBT_REMOVE, "record-level removal in Books 1 and 2; placeholder and proposals intact"),
        ("X2-C0", B1_DEBT_FORGIVEN, B2_DEBT_FORGIVEN, "record-level substitution in Books 1 and 2; placeholder and proposals intact"),
    ]:
        fork = make_fork(name, 4)
        if ops1:
            ablate(fork, 1, ops1, name)
        if ops2:
            ablate(fork, 2, ops2, name)
        prep = prepare_develop(fork, 4, name, DEVELOP4_CREATIVE, [1, 2], [])
        record(name, prep, note)

    # X3: Book 2 counter-gift -> Book 3 investigation (develop of Book 3 with predecessors 1 and 2)
    for name, placeholder_on, ops2, note in [
        ("X3-A0", False, None, "accepted develop request replayed (controls)"),
        ("X3-A0r", False, None, "replicate of the accepted request"),
        ("X3-A3", True, None, "controlled baseline: counter-gift mentions removed from the Book 3 placeholder; Book 2 record intact"),
        ("X3-B3", True, B2_REPLY_REMOVE, "removal: counter-gift withheld from Book 2 record (placeholder neutral)"),
        ("X3-C3", True, B2_REPLY_READABLE, "substitution: readable counter-gift in Book 2 record (placeholder neutral)"),
    ]:
        fork = make_fork(name, 3)
        if placeholder_on:
            placeholder_neutral(fork, name)
        if ops2:
            ablate(fork, 2, ops2, name)
        prep = prepare_develop(fork, 3, name, DEVELOP3_CREATIVE, [1, 2], [])
        record(name, prep, note)

    (EXP / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    for name, info in manifest.items():
        print(f"{name}\t{info['request_sha256'][:16]}\t{info['note']}")


if __name__ == "__main__":
    main()

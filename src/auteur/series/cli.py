from __future__ import annotations

from pathlib import Path

import yaml

from auteur.series.formatters import (
    format_series_bible_success,
    format_series_compile_success,
    format_series_diagnostics_success,
    format_series_graph_success,
    format_series_validate_success,
)
from auteur.series.handlers import (
    handle_series_bible,
    handle_series_compile,
    handle_series_diagnose,
    handle_series_graph,
    handle_series_validate,
)
from auteur.series.models import SeriesIdentity
from auteur.series.repeated_map_focus import RepeatedDecisionSeed
from auteur.series.serializers import (
    serialize_series_bible,
    serialize_series_compile,
    serialize_series_diagnostics,
    serialize_series_graph,
)
from auteur.series.vertical_slice_formatters import (
    format_accepted_facts,
    format_repeated_series_focus,
    format_repeated_series_map,
    format_series_journey_focus,
    format_series_journey_map,
    format_author_focus,
    format_revision_impact,
    format_series_continuity_review,
    format_episode_one_direction_inspection,
)
from auteur.series.productization import SeriesProductizationService
from auteur.series.episode_one_direction import EpisodeDirection
from auteur.series.vertical_slice_models import (
    BookDirection,
    DecisionOption,
    RealizationCandidate,
    SeriesDirection,
)
from auteur.series.vertical_slice_service import SeriesVerticalSliceService


_CLI_AUTHOR = "author"


def register_series_subcommands(sub) -> None:
    parser = sub.add_parser("series", help="Manage whole-series narrative contracts.")
    commands = parser.add_subparsers(dest="series_command", required=True)

    p = commands.add_parser("validate", help="Validate a series_identity.yaml file.")
    p.add_argument("series", type=Path)

    p = commands.add_parser("compile", help="Compile series book plans into StoryIdentity files.")
    p.add_argument("series", type=Path)
    p.add_argument("--output", type=Path, required=True)

    p = commands.add_parser("diagnose", help="Run deterministic cross-book diagnostics.")
    p.add_argument("series", type=Path)
    p.add_argument("--output", type=Path, default=None)

    p = commands.add_parser("graph", help="Write narrative dependency graph.")
    p.add_argument("series", type=Path)
    p.add_argument("--output", type=Path, default=None)

    p = commands.add_parser("bible", help="Compile series_bible.json.")
    p.add_argument("series", type=Path)
    p.add_argument("--output", type=Path, default=None)

    p = commands.add_parser("focus", help="Show the author-facing Focus for a Book.")
    p.add_argument("project", type=Path)
    p.add_argument("--book", type=int, required=True)
    p.add_argument("--detail", action="store_true", help="Show source and Map identifiers.")

    working_book = commands.add_parser(
        "working-book", help="Inspect or resume a canvas's noncanonical Book architecture."
    )
    working_book_commands = working_book.add_subparsers(
        dest="working_book_command", required=True
    )
    for action in ("prepare", "show", "resume"):
        p = working_book_commands.add_parser(action)
        p.add_argument("project", type=Path)
        p.add_argument("--canvas", required=True)
        p.add_argument("--book", type=int, required=True)
        if action == "prepare":
            p.add_argument("--instruction", default=None)
            p.add_argument("--target", action="append", default=[])
            p.add_argument("--holistic", action="store_true")
            p.add_argument(
                "--series-decision",
                default=None,
                help="Explicitly include a resolved Series planning choice by proposal ID.",
            )

    p = commands.add_parser(
        "identity-candidate",
        help="Prepare a noncanonical Book Identity candidate from its accepted Direction.",
    )
    p.add_argument("project", type=Path)
    p.add_argument("--book", type=int, required=True)
    p.add_argument("--output", type=Path, required=True)

    p = commands.add_parser(
        "import-book-expression-source",
        help="Import a reference to a separately accepted Book Expression.",
    )
    p.add_argument("project", type=Path)
    p.add_argument("--book", type=int, required=True)
    p.add_argument("--book-project", type=Path, required=True)
    p.add_argument("--identity-candidate", type=Path, required=True)

    p = commands.add_parser(
        "impact", help="Show accepted-artifact impact and reconciliation review order."
    )
    p.add_argument("project", type=Path)

    p = commands.add_parser(
        "review",
        help=(
            "Review Series continuity from accepted history; refresh derived Map data as needed."
        ),
    )
    p.add_argument("project", type=Path)
    p.add_argument("--book", type=int, required=True)
    p.add_argument("--detail", action="store_true", help="Show source and Map identifiers.")

    journey = commands.add_parser(
        "journey", help="Guide the sparse Series vertical-slice journey."
    )
    journey_commands = journey.add_subparsers(
        dest="journey_command", required=True
    )

    p = journey_commands.add_parser(
        "propose-series", help="Create a sparse Series Direction proposal."
    )
    p.add_argument("project", type=Path)
    p.add_argument("--input", type=Path, required=True)

    p = journey_commands.add_parser(
        "accept-series", help="Accept a Series Direction proposal."
    )
    p.add_argument("project", type=Path)
    p.add_argument("proposal_id")

    p = journey_commands.add_parser(
        "propose-book", help="Create a local Book Direction proposal."
    )
    p.add_argument("project", type=Path)
    p.add_argument("--input", type=Path, required=True)

    p = journey_commands.add_parser(
        "accept-book", help="Accept a local Book Direction proposal."
    )
    p.add_argument("project", type=Path)
    p.add_argument("proposal_id")

    p = journey_commands.add_parser(
        "declare-episodic", help="Declare the Series entry form as episodic."
    )
    p.add_argument("project", type=Path)

    p = journey_commands.add_parser(
        "propose-episode", help="Create an Episode 1 Direction proposal."
    )
    p.add_argument("project", type=Path)
    p.add_argument("--input", type=Path, required=True)

    p = journey_commands.add_parser(
        "accept-episode", help="Accept an Episode 1 Direction proposal."
    )
    p.add_argument("project", type=Path)
    p.add_argument("proposal_id")

    p = journey_commands.add_parser(
        "inspect-episode",
        help="Inspect the Series and Episode 1 Directions distinctly.",
    )
    p.add_argument("project", type=Path)
    p.add_argument(
        "--detail",
        action="store_true",
        help="Show artifact identifiers hidden by default.",
    )

    p = journey_commands.add_parser(
        "propose-outcome", help="Create a bounded outcome candidate."
    )
    p.add_argument("project", type=Path)
    p.add_argument("--input", type=Path, required=True)
    p.add_argument(
        "--use-current-book-expression",
        action="store_true",
        help=(
            "Declare the current project Book Expression as this Series Book's "
            "source; the Series Book number comes from the candidate."
        ),
    )

    p = journey_commands.add_parser(
        "accept-outcome", help="Accept a bounded outcome candidate."
    )
    p.add_argument("project", type=Path)
    p.add_argument("candidate_id")

    p = journey_commands.add_parser(
        "plan-next-book", help="Explicitly enter later-Book planning."
    )
    p.add_argument("project", type=Path)
    p.add_argument("--book", type=int, required=True)
    p.add_argument(
        "--intent",
        type=str,
        default=None,
        help="Plain-language current Book-N planning intent (repeated planning).",
    )
    p.add_argument(
        "--relevance",
        action="append",
        default=None,
        metavar="SELECTION-TOKEN",
        help="Accepted-fact selection token to treat as a relevance trigger. "
        "Repeatable; requires --intent.",
    )

    p = journey_commands.add_parser(
        "map", help="Show established context and the next decision."
    )
    p.add_argument("project", type=Path)
    p.add_argument("--book", type=int, required=True)
    p.add_argument(
        "--detail",
        action="store_true",
        help="Show artifact and revision IDs hidden by default.",
    )
    p.add_argument(
        "--repeated",
        action="store_true",
        help="Use the repeated continuity Map for this Book.",
    )
    p = journey_commands.add_parser(
        "accepted-facts",
        help="List accepted historical facts in understandable language.",
    )
    p.add_argument("project", type=Path)
    p.add_argument("--book", type=int, required=True)
    p.add_argument(
        "--detail",
        action="store_true",
        help="Show internal artifact, revision, and fact IDs hidden by default.",
    )
    p = journey_commands.add_parser(
        "focus", help="Show one recommendation and the author choices."
    )
    p.add_argument("project", type=Path)
    p.add_argument("--book", type=int, required=True)
    p.add_argument(
        "--detail",
        action="store_true",
        help="Show artifact and revision IDs hidden by default.",
    )
    p.add_argument(
        "--input",
        type=Path,
        default=None,
        help="Load a caller-supplied bounded repeated Focus seed.",
    )
    p.add_argument(
        "--repeated",
        action="store_true",
        help="Use repeated continuity for this Book's Focus.",
    )

    p = journey_commands.add_parser(
        "decide", help="Record a bounded, non-authoritative workflow choice."
    )
    p.add_argument("project", type=Path)
    p.add_argument("proposal_id")
    p.add_argument(
        "--choice",
        required=True,
        metavar="recommended|<presented-option-id>|defer",
        help="Choose the recommendation, a presented option ID, or defer.",
    )
    p.add_argument(
        "--repeated",
        action="store_true",
        help="Validate the choice against repeated continuity context.",
    )


def load_series(path: Path) -> SeriesIdentity:
    if path.is_dir():
        path = path / "series_identity.yaml"
    return SeriesIdentity.from_yaml(path)


def _load_journey_input(path: Path, model_type):
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    return model_type.model_validate(payload)


def _load_repeated_decision_seed(path: Path) -> RepeatedDecisionSeed:
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    return RepeatedDecisionSeed(
        question=payload["question"],
        recommended_option_id=payload["recommended_option_id"],
        options=tuple(
            DecisionOption.model_validate(option)
            for option in payload["options"]
        ),
        rationale=payload["rationale"],
    )


def handle_series_journey_command(args) -> int:
    service = SeriesVerticalSliceService(args.project)
    try:
        if args.journey_command == "propose-series":
            proposal = service.propose_series_direction(
                _load_journey_input(args.input, SeriesDirection)
            )
            print("Series Direction proposal saved.")
            print(f"Proposal ID: {proposal.proposal_id}")
            return 0

        if args.journey_command == "accept-series":
            accepted = service.accept_series_direction(
                args.proposal_id, accepted_by=_CLI_AUTHOR
            )
            print(f"Accepted Series Direction: {accepted.direction.title}")
            return 0

        if args.journey_command == "propose-book":
            proposal = service.propose_book_direction(
                _load_journey_input(args.input, BookDirection)
            )
            print(
                f"Book {proposal.direction.book_number} Direction proposal "
                "saved."
            )
            print(f"Proposal ID: {proposal.proposal_id}")
            return 0

        if args.journey_command == "accept-book":
            accepted = service.accept_book_direction(
                args.proposal_id, accepted_by=_CLI_AUTHOR
            )
            print(
                f"Accepted Book {accepted.direction.book_number} Direction: "
                f"{accepted.direction.identity.title}"
            )
            return 0

        if args.journey_command == "declare-episodic":
            already = service.load_accepted_episodic_entry_form()
            accepted = service.declare_series_episodic(
                declaring_author=_CLI_AUTHOR
            )
            if already is not None:
                print("Series entry form already episodic; no change.")
            else:
                print(
                    "Series declared episodic by "
                    f"{accepted.declaration.declaring_author}."
                )
            return 0

        if args.journey_command == "propose-episode":
            proposal = service.propose_episode_direction(
                _load_journey_input(args.input, EpisodeDirection)
            )
            print("Episode 1 Direction proposal saved.")
            print(f"Proposal ID: {proposal.proposal_id}")
            return 0

        if args.journey_command == "accept-episode":
            result = service.accept_episode_direction(
                args.proposal_id, accepted_by=_CLI_AUTHOR
            )
            if result.changed:
                print(
                    "Accepted Episode 1 Direction: "
                    f"{result.accepted.direction.identity.title}"
                )
            else:
                print("Episode 1 Direction already accepted; no change.")
            return 0

        if args.journey_command == "inspect-episode":
            inspection = service.inspect_episode_direction()
            print(
                format_episode_one_direction_inspection(
                    inspection, detail=args.detail
                )
            )
            return 0

        if args.journey_command == "propose-outcome":
            candidate = _load_journey_input(args.input, RealizationCandidate)
            if args.use_current_book_expression:
                if candidate.source_book_expression is not None:
                    raise ValueError(
                        "A Book Expression source is already specified in the input"
                    )
                candidate = candidate.model_copy(
                    update={
                        "source_book_expression":
                            service.current_accepted_book_expression_ref(
                                candidate.book_number
                            )
                    }
                )
            candidate = service.propose_realization(candidate)
            print(f"Book {candidate.book_number} outcome proposal saved.")
            print(f"Candidate ID: {candidate.candidate_id}")
            if candidate.source_book_expression is not None:
                source = candidate.source_book_expression
                print(
                    f"Declared Series Book {source.book_number} Book Expression "
                    f"source: project Book {source.book_id}, "
                    f"{source.expression_id} (revision {source.revision}, "
                    f"acceptance {source.acceptance_id}, "
                    f"{source.content_hash})"
                )
            return 0

        if args.journey_command == "accept-outcome":
            accepted = service.accept_realization(
                args.candidate_id, accepted_by=_CLI_AUTHOR
            )
            print(f"Accepted Book {accepted.book_number} outcome.")
            return 0

        if args.journey_command == "plan-next-book":
            if args.relevance and args.intent is None:
                raise ValueError("--relevance requires --intent")
            if args.intent is not None:
                relevance_refs = [
                    service.resolve_accepted_fact_selection_token(
                        args.book, token
                    )
                    for token in (args.relevance or [])
                ]
                service.enter_repeated_book_planning(
                    args.book,
                    entered_by=_CLI_AUTHOR,
                    intent=args.intent,
                    relevance_refs=relevance_refs,
                )
                print(f"Entered planning intent for Book {args.book}.")
            else:
                entry = service.enter_book_planning(
                    args.book, entered_by=_CLI_AUTHOR
                )
                print(
                    f"Entered exploratory planning for Book {entry.book_number}."
                )
            return 0

        if args.journey_command == "accepted-facts":
            snapshot = service.load_repeated_history_for_book(args.book)
            print(
                format_accepted_facts(snapshot, detail=args.detail)
            )
            return 0

        if args.journey_command == "map":
            if args.book > 2 or args.repeated:
                context = service.derive_repeated_book_context(args.book)
                print(format_repeated_series_map(context, detail=args.detail))
            else:
                context = service.derive_book_context(args.book)
                decision = service.propose_next_decision(args.book)
                print(
                    format_series_journey_map(
                        context, decision, detail=args.detail
                    )
                )
            return 0

        if args.journey_command == "focus":
            if args.book > 2 or args.repeated:
                if args.input is None:
                    raise ValueError(
                        f"Book {args.book} Focus requires --input with a "
                        "bounded decision seed"
                    )
                decision = service.propose_repeated_next_decision(
                    args.book,
                    decision_seed=_load_repeated_decision_seed(args.input),
                )
                print(
                    format_repeated_series_focus(
                        decision, detail=args.detail
                    )
                )
            else:
                decision = service.propose_next_decision(args.book)
                print(
                    format_series_journey_focus(
                        decision, detail=args.detail
                    )
                )
            return 0

        if args.journey_command == "decide":
            if args.choice == "recommended":
                action = "choose_recommended"
                selected_option_id = None
            elif args.choice == "defer":
                action = "defer"
                selected_option_id = None
            else:
                action = "choose_other"
                selected_option_id = args.choice
            recorded = service.record_decision_action(
                args.proposal_id,
                action=action,
                selected_option_id=selected_option_id,
                repeated=args.repeated,
            )
            print(f"Recorded decision action: {recorded.action}")
            return 0
    except Exception as exc:
        print(f"Error: {exc}")
        return 1

    return 1


def handle_series_command(args) -> int:
    if args.series_command == "journey":
        return handle_series_journey_command(args)

    if args.series_command == "working-book":
        from auteur.beginner.studio_store import CanvasStore
        from auteur.series.working_book_architecture import (
            book_prepare,
            book_project,
            book_resume,
        )

        try:
            store = CanvasStore(args.project, args.canvas)
            if args.working_book_command == "prepare":
                result = book_prepare(
                    store,
                    args.book,
                    instruction=args.instruction,
                    targets=tuple(args.target),
                    holistic=args.holistic,
                    series_decision_id=args.series_decision,
                )
            elif args.working_book_command == "show":
                result = book_project(store, args.book)
            else:
                result = book_resume(store, args.book)
            import json

            print(json.dumps(result, indent=2, ensure_ascii=False))
            return 0
        except Exception as exc:
            print(f"Error: {exc}")
            return 1

    if args.series_command == "identity-candidate":
        try:
            candidate_path, source_record_path = (
                SeriesProductizationService(args.project)
                .prepare_book_identity_candidate(args.book, args.output)
            )
            print(f"Identity candidate written: {candidate_path}")
            print(f"Source record written: {source_record_path}")
            print("The candidate is noncanonical; accept it through the Identity owner.")
            return 0
        except Exception as exc:
            print(f"Error: {exc}")
            return 1

    if args.series_command == "import-book-expression-source":
        try:
            receipt = SeriesVerticalSliceService(
                args.project
            ).import_accepted_book_expression_source(
                args.book,
                book_project=args.book_project,
                identity_candidate=args.identity_candidate,
            )
            print(
                f"Imported accepted Book {receipt.source.book_number} "
                "Expression reference into the Series project."
            )
            print(f"Source: {receipt.source.expression_id}")
            print(f"Receipt ID: {receipt.receipt_id}")
            print("This records a Book reference; it does not accept a Series outcome.")
            return 0
        except Exception as exc:
            print(f"Error: {exc}")
            return 1

    if args.series_command == "focus":
        try:
            report = SeriesProductizationService(args.project).build_focus(args.book)
            print(format_author_focus(report, detail=args.detail))
            return 0
        except Exception as exc:
            print(f"Error: {exc}")
            return 1

    if args.series_command == "impact":
        try:
            report = SeriesProductizationService(args.project).revision_impact()
            print(format_revision_impact(report))
            return 0
        except Exception as exc:
            print(f"Error: {exc}")
            return 1

    if args.series_command == "review":
        try:
            report = SeriesProductizationService(args.project).build_continuity_review(
                args.book
            )
            print(format_series_continuity_review(report, detail=args.detail))
            return 0
        except Exception as exc:
            print(f"Error: {exc}")
            return 1

    try:
        series = load_series(args.series)
    except Exception as exc:
        print(f"Error: invalid series identity: {exc}")
        return 1

    if args.series_command == "validate":
        result = handle_series_validate(series)
        if not result.is_success:
            print(f"Error: {result.error}")
            return result.exit_code
        print(format_series_validate_success(str(args.series)))
        return result.exit_code

    if args.series_command == "compile":
        result = handle_series_compile(series)
        if not result.is_success:
            print(f"Error: {result.error}")
            return result.exit_code
        written = serialize_series_compile(result, args.output)
        for path in written:
            print(f"Wrote {path}")
        print(format_series_compile_success(len(written), str(args.output)))
        return result.exit_code

    if args.series_command == "diagnose":
        result = handle_series_diagnose(series)
        output = args.output or Path("series") / "diagnostics" / "series_report.json"
        serialize_series_diagnostics(result, output)
        print(format_series_diagnostics_success(str(output)))
        diagnostics = result.data.diagnostics
        return 1 if [d for d in diagnostics if getattr(d.severity, "value", d.severity) == "error"] else 0

    if args.series_command == "graph":
        result = handle_series_graph(series)
        output = args.output or Path("series") / "dependency_graph.yaml"
        serialize_series_graph(result, output)
        print(format_series_graph_success(str(output)))
        print(f"Mermaid visualization written to {output.with_suffix('.mmd')}")
        return result.exit_code

    if args.series_command == "bible":
        result = handle_series_bible(series)
        output = args.output or Path("series_bible.json")
        serialize_series_bible(result, output)
        print(format_series_bible_success(str(output)))
        return result.exit_code

    return 1

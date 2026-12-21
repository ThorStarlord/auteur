"""Canonical local Auteur application launcher."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import webbrowser
from pathlib import Path
from typing import Callable
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

from auteur.llm.factory import build_client

from .beginner.architecture_analysis import (
    DeterministicArchitectureAnalyzer,
    ProviderArchitectureAnalyzer,
    ResilientArchitectureAnalyzer,
)
from .beginner.discovery import DeterministicDiscoveryRecommender, StoryDiscoveryRecommender
from .beginner.server import BeginnerRuntimeDependencies, BeginnerWorkspaceServer


def _app_url(port: int) -> str:
    return f"http://127.0.0.1:{port}/"


def _health_url(port: int) -> str:
    return f"http://127.0.0.1:{port}/api/beginner/health"


def project_fingerprint(project: Path) -> str:
    """Stable, non-revealing identity of a project folder for local health checks."""
    normalized = os.path.normcase(str(Path(project).resolve()))
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:16]


def running_auteur_project(port: int, *, opener=urlopen) -> str | None:
    """Return the project fingerprint served on ``port``.

    ``None`` means no Auteur is there. An empty string means an Auteur that
    does not report its project (an older version), which is never assumed
    to be the requested project.
    """
    try:
        with opener(_health_url(port), timeout=0.35) as response:
            if response.status != 200:
                return None
            body = json.loads(response.read().decode("utf-8"))
    except (OSError, ValueError, HTTPError, URLError):
        return None
    if not isinstance(body, dict) or {
        key: body.get(key) for key in ("app", "surface", "status")
    } != {"app": "auteur", "surface": "beginner", "status": "ok"}:
        return None
    project = body.get("project")
    return project if isinstance(project, str) else ""


def is_auteur_running(port: int, *, opener=urlopen) -> bool:
    return running_auteur_project(port, opener=opener) is not None


_PORT_SEARCH_LIMIT = 50
_ADDRESS_IN_USE = {98, 48, 10048}  # EADDRINUSE on Linux, macOS, Windows


def _dependencies(provider: str | None, model: str | None) -> BeginnerRuntimeDependencies:
    if provider is None:
        return BeginnerRuntimeDependencies(
            architecture_analyzer=DeterministicArchitectureAnalyzer(),
            discovery_recommender=DeterministicDiscoveryRecommender(),
            drafting_client=None,
        )
    client = build_client(provider, model)
    resolved_model = model or ("gpt-4o" if provider == "openai" else "claude-sonnet-4-6")
    return BeginnerRuntimeDependencies(
        architecture_analyzer=ResilientArchitectureAnalyzer(
            primary=ProviderArchitectureAnalyzer(
                client=client,
                analyzer_id="beginner-architecture",
                analyzer_version="1",
                model_id=resolved_model,
                provider_id=provider,
            ),
            fallback=DeterministicArchitectureAnalyzer(),
        ),
        discovery_recommender=StoryDiscoveryRecommender(client=client),
        drafting_client=client,
    )


def open_auteur(
    *,
    project: Path,
    port: int = 8791,
    provider: str | None = None,
    model: str | None = None,
    open_browser: bool = True,
    browser_open: Callable[[str], object] = webbrowser.open,
    running_probe: Callable[[int], str | None] = running_auteur_project,
    server_factory=BeginnerWorkspaceServer,
) -> int:
    project = project.resolve()
    wanted = project_fingerprint(project)
    requested_port = port
    server = None
    for candidate in range(port, port + _PORT_SEARCH_LIMIT):
        served = running_probe(candidate)
        if served == wanted:
            url = _app_url(candidate)
            if open_browser:
                browser_open(url)
            print(f"Auteur is already running for this project: {url}")
            return 0
        if served is not None:
            print(
                f"Port {candidate} is serving a different Auteur project; "
                "looking for a free port for this project.",
                file=sys.stderr,
            )
            continue
        try:
            server = server_factory(
                project,
                port=candidate,
                dependencies=_dependencies(provider, model),
            )
        except OSError as exc:
            if exc.errno not in _ADDRESS_IN_USE:
                print(f"Could not start Auteur on 127.0.0.1:{candidate}: {exc}.", file=sys.stderr)
                return 1
            if candidate == requested_port:
                print(
                    f"Could not start Auteur on 127.0.0.1:{candidate}: {exc}. "
                    "Trying the next port.",
                    file=sys.stderr,
                )
            continue
        port = candidate
        break
    if server is None:
        print(
            f"Could not find a free port between {requested_port} and "
            f"{requested_port + _PORT_SEARCH_LIMIT - 1}. Pass --port <number>.",
            file=sys.stderr,
        )
        return 1
    url = _app_url(port)
    if port != requested_port:
        print(f"Port {requested_port} was unavailable; using port {port}.")

    print(f"Auteur: {url}")
    print(f"Project: {project}")
    print("Press Ctrl+C to stop the local Auteur server.")

    thread = server.start_in_thread()
    try:
        if open_browser:
            browser_open(url)
        thread.join()
    except KeyboardInterrupt:
        server.stop()
        thread.join(timeout=2)
        return 130
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="auteur open",
        description="Open the local Auteur application.",
    )
    parser.add_argument("--project", type=Path, default=Path.cwd())
    parser.add_argument("--port", type=int, default=8791)
    parser.add_argument("--provider", choices=("openai", "anthropic"))
    parser.add_argument("--model")
    parser.add_argument("--no-browser", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return open_auteur(
        project=args.project,
        port=args.port,
        provider=args.provider,
        model=args.model,
        open_browser=not args.no_browser,
    )


if __name__ == "__main__":
    raise SystemExit(main())

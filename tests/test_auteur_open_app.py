from __future__ import annotations

from pathlib import Path

from auteur import cli
from auteur.open_app import open_auteur, project_fingerprint


class FakeThread:
    def __init__(self):
        self.joined = False

    def join(self, timeout=None):
        self.joined = True


class FakeServer:
    instances = []

    def __init__(self, project, *, port, dependencies):
        self.project = Path(project)
        self.port = port
        self.dependencies = dependencies
        self.started = False
        self.stopped = False
        self.thread = FakeThread()
        self.__class__.instances.append(self)

    def start_in_thread(self):
        self.started = True
        return self.thread

    def stop(self):
        self.stopped = True


def test_launcher_reuses_running_auteur_and_only_opens_browser(tmp_path: Path) -> None:
    FakeServer.instances.clear()
    opened = []

    result = open_auteur(
        project=tmp_path,
        port=8791,
        browser_open=opened.append,
        running_probe=lambda port: project_fingerprint(tmp_path) if port == 8791 else None,
        server_factory=FakeServer,
    )

    assert result == 0
    assert opened == ["http://127.0.0.1:8791/"]
    assert FakeServer.instances == []


def test_launcher_never_reuses_a_server_for_a_different_project(tmp_path: Path) -> None:
    """T4 trial: port 8791 held another project's Auteur and `open` attached to it."""
    FakeServer.instances.clear()
    opened = []
    other = tmp_path / "other-book"
    other.mkdir()
    mine = tmp_path / "t4-trial"
    mine.mkdir()

    result = open_auteur(
        project=mine,
        port=8791,
        browser_open=opened.append,
        running_probe=lambda port: project_fingerprint(other) if port == 8791 else None,
        server_factory=FakeServer,
    )

    assert result == 0
    assert opened == ["http://127.0.0.1:8792/"]
    assert [(s.project, s.port) for s in FakeServer.instances] == [(mine.resolve(), 8792)]


def test_launcher_does_not_trust_an_auteur_that_hides_its_project(tmp_path: Path) -> None:
    FakeServer.instances.clear()

    result = open_auteur(
        project=tmp_path,
        port=8791,
        open_browser=False,
        running_probe=lambda port: "" if port == 8791 else None,
        server_factory=FakeServer,
    )

    assert result == 0
    assert [server.port for server in FakeServer.instances] == [8792]


def test_served_health_reports_the_project_fingerprint(tmp_path: Path) -> None:
    from auteur.beginner.server import BeginnerWorkspaceServer
    from auteur.open_app import running_auteur_project

    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    try:
        assert running_auteur_project(server.port) == project_fingerprint(tmp_path)
    finally:
        server.stop()
        thread.join(timeout=2)


def test_launcher_starts_local_server_and_opens_home(tmp_path: Path) -> None:
    FakeServer.instances.clear()
    opened = []

    result = open_auteur(
        project=tmp_path,
        port=9123,
        browser_open=opened.append,
        running_probe=lambda port: None,
        server_factory=FakeServer,
    )

    assert result == 0
    assert opened == ["http://127.0.0.1:9123/"]
    assert len(FakeServer.instances) == 1
    server = FakeServer.instances[0]
    assert server.project == tmp_path.resolve()
    assert server.port == 9123
    assert server.started is True
    assert server.thread.joined is True


def test_bare_auteur_and_auteur_open_route_to_application_launcher(monkeypatch) -> None:
    calls = []

    def fake_open_main(argv):
        calls.append(argv)
        return 17

    import auteur.open_app

    monkeypatch.setattr(auteur.open_app, "main", fake_open_main)

    assert cli.main([]) == 17
    assert cli.main(["open", "--no-browser", "--port", "9000"]) == 17
    assert calls == [[], ["--no-browser", "--port", "9000"]]

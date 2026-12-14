import socket
import sys
import time
from pathlib import Path

import pytest

import mcp_app_launcher as m

FAKE = str(Path(__file__).with_name("fake_app.py"))


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(autouse=True)
def state(tmp_path, monkeypatch):
    monkeypatch.setenv("MCP_APP_LAUNCHER_STATE", str(tmp_path / "state.json"))


def cfg(port, delay, **kw):
    return {**m.DEFAULTS, "exe": sys.executable, "args": [FAKE, "{port}", str(delay)], "port": port,
            "minimize": False, "stop_grace": 0.3, "ready_timeout": 10, **kw}


def test_start_ready_reuse_stop():
    port, c = free_port(), cfg(free_port(), 0.5)
    c["port"] = port
    t0 = time.monotonic()
    assert m.start("fake", c)
    took = time.monotonic() - t0
    assert 0.5 <= took < 3                      # waited for the port, not a fixed sleep
    pid = m.load_state()["fake"]["pid"]
    assert m.alive(pid) and m.port_open(port)

    assert m.start("fake", c)                    # second call: port open -> reuse
    assert m.load_state()["fake"]["pid"] == pid  # nothing new started

    m.stop("fake", c)
    assert not m.alive(pid) and not m.port_open(port)
    assert "fake" not in m.load_state()


def test_stop_leaves_apps_it_did_not_start(capsys):
    port = free_port()
    s = socket.socket()
    s.bind(("127.0.0.1", port))
    s.listen()
    try:
        c = cfg(port, 0)
        assert m.start("fake", c)                # reused
        m.stop("fake", c)
        assert m.port_open(port)                 # still open: not ours
        assert "leaving it alone" in capsys.readouterr().out
    finally:
        s.close()


def test_timeout_closes_the_app():
    port = free_port()
    c = cfg(port, 30, ready_timeout=1)           # opens the port far too late
    t0 = time.monotonic()
    assert not m.start("fake", c)
    assert 1 <= time.monotonic() - t0 < 5
    assert "fake" not in m.load_state()          # record removed, process killed


def test_app_that_exits_early_fails_fast():
    c = cfg(free_port(), 0, args=["-c", "raise SystemExit(3)"], ready_timeout=30)
    t0 = time.monotonic()
    assert not m.start("fake", c)
    assert time.monotonic() - t0 < 5             # did not wait the full 30 s


def test_missing_exe():
    assert not m.start("fake", cfg(free_port(), 0, exe="definitely-not-a-program"))


def test_config_toml_and_json(tmp_path, monkeypatch):
    monkeypatch.setenv("MY_EXE", "x")
    t = tmp_path / "a.toml"
    t.write_text('[apps.a]\nexe = "${MY_EXE}"\nport = 1234\n')
    j = tmp_path / "a.json"
    j.write_text('{"apps": {"a": {"exe": "y", "port": 1, "ready_timeout": 5}}}')
    assert m.load_config(str(t))["a"]["ready_timeout"] == 120   # default filled in
    assert m.load_config(str(j))["a"]["ready_timeout"] == 5
    assert m._expand("${MY_EXE} {port}", 9) == "x 9"


def test_cli_unknown_app(tmp_path):
    t = tmp_path / "a.toml"
    t.write_text('[apps.a]\nexe = "x"\nport = 1\n')
    with pytest.raises(SystemExit):
        m.main(["start", "nope", "--config", str(t)])


@pytest.mark.skipif(sys.platform != "win32", reason="tasklist-based pid lookup is Windows-only")
def test_pid_image_tracks_the_real_app_behind_a_launcher():
    port = free_port()
    # cmd.exe is the shim: it starts the fake app and exits, so the app is the only new python.exe
    c = cfg(port, 0.3, exe="cmd.exe", args=["/c", "start", "/B", sys.executable, FAKE, "{port}", "0.3"],
            pid_image="python.exe")
    assert m.start("fake", c)                    # launcher process already exited; real app tracked
    pid = m.load_state()["fake"]["pid"]
    assert m.alive(pid) and m.port_open(port)
    m.stop("fake", c)
    assert not m.alive(pid)


@pytest.mark.skipif(sys.platform != "win32", reason="window minimizing is Windows-only")
def test_minimize_without_windows_is_zero():
    assert m.minimize(99999999) == 0

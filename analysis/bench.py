"""Measures the launcher on this machine and writes analysis/results.json.
    python analysis/bench.py [--blender PATH_TO_blender.exe] [--runs 7]
Everything with the fake app is SIMULATED startup (the delay is chosen here); Blender numbers are real.
"""
import argparse
import json
import os
import platform
import socket
import statistics as st
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import mcp_app_launcher as m  # noqa: E402

FAKE = str(ROOT / "tests" / "fake_app.py")
STAND_IN = ("import socket,threading;s=socket.socket();s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1);"
            "s.bind(('127.0.0.1',{port}));s.listen()\n"
            "def _l():\n while 1: s.accept()[0].close()\nthreading.Thread(target=_l,daemon=True).start()")


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def cfg(**kw):
    return {**m.DEFAULTS, "minimize": False, "stop_grace": 0.3, "ready_timeout": 60, **kw}


def med(x):
    return {"median": round(st.median(x), 4), "min": round(min(x), 4), "max": round(max(x), 4), "n": len(x), "raw": [round(v, 4) for v in x]}


def fake_ready(delay, runs):
    """Detection lag: the fake app stamps the wall-clock time its port opens; the launcher's return time is compared."""
    lag, total = [], []
    stamp = Path(tempfile.mkdtemp()) / "stamp"
    for _ in range(runs):
        port = free_port()
        os.environ["FAKE_STAMP"] = str(stamp)
        c = cfg(exe=sys.executable, args=[FAKE, "{port}", str(delay)], port=port)
        t0 = time.time()
        assert m.start("bench", c)
        t1 = time.time()
        lag.append((t1 - float(stamp.read_text())) * 1000)
        total.append(t1 - t0)
        m.stop("bench", c)
    return {"delay_s": delay, "detection_lag_ms": med(lag), "total_ready_s": med(total)}


def reuse_latency(n=100):
    port = free_port()
    s = socket.socket()
    s.bind(("127.0.0.1", port))
    s.listen()
    c = cfg(port=port, exe="unused")
    import contextlib, io
    ts = []
    for _ in range(n):
        t0 = time.perf_counter()
        with contextlib.redirect_stdout(io.StringIO()):
            m.start("bench", c)
        ts.append((time.perf_counter() - t0) * 1000)
    cli = []
    conf = Path(tempfile.mkdtemp()) / "a.json"
    conf.write_text(json.dumps({"apps": {"bench": {"exe": "unused", "port": port}}}))
    for _ in range(10):
        t0 = time.perf_counter()
        subprocess.run([sys.executable, str(ROOT / "mcp_app_launcher.py"), "start", "bench", "--config", str(conf)],
                       capture_output=True, check=True)
        cli.append((time.perf_counter() - t0) * 1000)
    s.close()
    return {"in_process_ms": med(ts), "cli_process_ms": med(cli)}


def blender_bg(exe, runs):
    """Blender in background mode: time from Popen to the first line printed by --python-expr (process alive and
    running Python) and to a clean exit. No MCP add-on involved."""
    alive_t, exit_t = [], []
    for _ in range(runs):
        t0 = time.perf_counter()
        p = subprocess.Popen([exe, "-b", "--factory-startup", "--python-expr", "print('READY_MARK', flush=True)"],
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        for line in p.stdout:
            if "READY_MARK" in line:
                alive_t.append(time.perf_counter() - t0)
                break
        p.wait()
        exit_t.append(time.perf_counter() - t0)
    return {"to_python_running_s": med(alive_t), "to_exit_s": med(exit_t)}


def blender_window(exe, runs):
    """Real Blender window via the launcher: a socket server started from --python-expr stands in for the MCP
    add-on (the add-on is not used). Measures launch -> port open (+settle) and windows minimized."""
    out = []
    for _ in range(runs):
        port = free_port()
        c = cfg(exe=exe, args=["--no-window-focus", "--factory-startup", "--python-expr", STAND_IN.replace("{port}", "{port}")],
                port=port, minimize=True, settle=1.0, stop_grace=3, ready_timeout=90)
        t0 = time.perf_counter()
        ok = m.start("bench", c)
        took = time.perf_counter() - t0
        pid = m.load_state().get("bench", {}).get("pid")
        left = m.minimize(pid) if pid else -1  # 0 = every visible window is already minimized
        m.stop("bench", c)
        out.append({"ok": ok, "ready_incl_1s_settle_s": round(took, 3), "unminimized_windows_after": left,
                    "closed": bool(pid) and not m.alive(pid) and not m.port_open(port)})
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--blender")
    ap.add_argument("--runs", type=int, default=7)
    a = ap.parse_args()
    os.environ["MCP_APP_LAUNCHER_STATE"] = str(Path(tempfile.mkdtemp()) / "state.json")
    res = {"machine": f"{platform.system()} {platform.release()}, Python {platform.python_version()}, {os.cpu_count()} logical CPUs",
           "date": time.strftime("%Y-%m-%d"),
           "fake_app_SIMULATED": {str(d): fake_ready(d, a.runs) for d in (1.5, 4.0)},
           "reuse_latency": reuse_latency()}
    if a.blender:
        res["blender_version_exe"] = a.blender.split("\\")[-2] if "\\" in a.blender else a.blender
        res["blender_background"] = blender_bg(a.blender, 5)
        res["blender_window_standin_server"] = blender_window(a.blender, 5)
    (ROOT / "analysis" / "results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))

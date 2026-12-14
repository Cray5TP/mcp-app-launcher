"""Start GUI apps that host an MCP bridge (Blender + add-on, Rive, ...) only when needed.

    mcp-app-launcher start blender [--port 9876]   # port already open -> reuse it, start nothing
    mcp-app-launcher stop blender|all              # closes only what this tool started
    mcp-app-launcher status

Apps are defined in a TOML or JSON file (see mcp-apps.example.toml). Config lookup:
--config FILE, $MCP_APP_LAUNCHER_CONFIG, ./mcp-apps.toml. State file: $MCP_APP_LAUNCHER_STATE
or ~/.mcp-app-launcher/state.json. Windows: windows of the app are minimized without stealing
focus. macOS/Linux: everything else works, minimizing is a no-op.
"""
import argparse
import json
import os
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

WIN = sys.platform == "win32"
DEFAULTS = {"args": [], "ready_timeout": 120, "settle": 1.0, "minimize": True,
            "stop_grace": 8.0, "pid_image": None}
SW_SHOWMINNOACTIVE = 7
NO_WINDOW = 0x08000000

if WIN:
    import ctypes
    import ctypes.wintypes as W
    user32, k32 = ctypes.windll.user32, ctypes.windll.kernel32


def port_open(port, host="127.0.0.1"):
    with socket.socket() as s:
        s.settimeout(0.3)
        return s.connect_ex((host, port)) == 0


def minimize(pid):
    """Minimize visible top-level windows of pid without activating them. Returns how many. Windows only."""
    if not WIN:
        return 0
    hits = []

    @ctypes.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
    def each(hwnd, _):
        p = W.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
        if p.value == pid and user32.IsWindowVisible(hwnd) and not user32.IsIconic(hwnd):
            hits.append(hwnd)
        return True

    user32.EnumWindows(each, 0)
    for h in hits:
        user32.ShowWindow(h, SW_SHOWMINNOACTIVE)
    return len(hits)


def alive(pid):
    if WIN:
        h = k32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        code = W.DWORD()
        ok = k32.GetExitCodeProcess(h, ctypes.byref(code))
        k32.CloseHandle(h)
        return bool(ok) and code.value == 259  # STILL_ACTIVE
    try:
        if os.waitpid(pid, os.WNOHANG)[0] == pid:  # reap our own zombie child
            return False
    except ChildProcessError:
        pass
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def pids_of(image):
    """PIDs of running processes with this image name (Windows tasklist)."""
    out = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {image}", "/FO", "CSV", "/NH"],
                         capture_output=True, text=True, errors="replace").stdout
    return {int(r.split('","')[1]) for r in out.splitlines() if r.startswith('"')}


def load_config(path=None):
    path = path or os.environ.get("MCP_APP_LAUNCHER_CONFIG") or "mcp-apps.toml"
    p = Path(path)
    if not p.is_file():
        raise SystemExit(f"config not found: {p} (use --config or $MCP_APP_LAUNCHER_CONFIG)")
    if p.suffix == ".json":
        data = json.loads(p.read_text(encoding="utf-8"))
    else:
        import tomllib  # Python 3.11+
        data = tomllib.loads(p.read_text(encoding="utf-8"))
    apps = data.get("apps", data)
    return {name: {**DEFAULTS, **cfg} for name, cfg in apps.items()}


def state_path():
    return Path(os.environ.get("MCP_APP_LAUNCHER_STATE") or Path.home() / ".mcp-app-launcher" / "state.json")


def load_state():
    try:
        return json.loads(state_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_state(st):
    p = state_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(st, indent=1), encoding="utf-8")


def _expand(s, port):
    return os.path.expandvars(str(s)).replace("{port}", str(port))


def wait_ready(pid, port, cfg):
    """Poll until the port opens (minimizing windows as they appear). False on timeout or early exit."""
    t0 = time.monotonic()
    while time.monotonic() - t0 < cfg["ready_timeout"]:
        if cfg["minimize"]:
            minimize(pid)
        if port_open(port):
            if cfg["minimize"] and cfg["settle"]:
                time.sleep(cfg["settle"])  # catch splash screens that appear after the server is up
                minimize(pid)
            return True
        if not alive(pid):
            return False
        time.sleep(0.05)
    return False


def kill(pid, grace):
    """Ask nicely, wait `grace` seconds, then force. Takes the child tree too."""
    if not alive(pid):
        return
    if WIN:  # nonzero = no window to close politely (console/background app): skip the grace wait
        if subprocess.run(["taskkill", "/PID", str(pid), "/T"], capture_output=True).returncode:
            grace = 0
    else:
        _signal(pid, signal.SIGTERM)
    t0 = time.monotonic()
    while alive(pid) and time.monotonic() - t0 < grace:
        time.sleep(0.1)
    if alive(pid):
        if WIN:
            subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
        else:
            _signal(pid, signal.SIGKILL)
        for _ in range(30):  # let the OS finish
            if not alive(pid):
                break
            time.sleep(0.1)


def _signal(pid, sig):
    try:
        os.killpg(pid, sig)  # start_new_session made pid its own group leader
    except OSError:
        pass


def start(name, cfg, port=None):
    port = int(port or cfg["port"])
    st = load_state()
    if port_open(port):
        print(f"{name}: port {port} already open, reusing it "
              f"(started by this tool: {bool(st.get(name, {}).get('started'))})")
        return True
    exe = _expand(cfg["exe"], port)
    cmd = [exe] + [_expand(a, port) for a in cfg["args"]]
    before = pids_of(cfg["pid_image"]) if WIN and cfg["pid_image"] else set()
    kw = {"creationflags": NO_WINDOW} if WIN else {"start_new_session": True}
    try:
        p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, **kw)
    except OSError as e:
        print(f"{name}: cannot run {exe!r}: {e}")
        return False
    pid = p.pid
    if WIN and cfg["pid_image"]:  # launcher exits; the real app is a new process of that image
        t0 = time.monotonic()
        pid = None
        while pid is None and time.monotonic() - t0 < 30:
            time.sleep(0.2)
            new = pids_of(cfg["pid_image"]) - before
            pid = min(new) if new else None
        if pid is None:
            print(f"{name}: no new {cfg['pid_image']} process appeared")
            return False
    st[name] = {"pid": pid, "started": True, "port": port, "t": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_state(st)
    t0 = time.monotonic()
    ok = wait_ready(pid, port, cfg)
    if ok:
        print(f"{name}: pid {pid} ready on port {port} after {time.monotonic() - t0:.2f}s")
        return True
    print(f"{name}: port {port} did not open (timeout {cfg['ready_timeout']}s or the app exited); closing it")
    kill(pid, cfg["stop_grace"])
    st.pop(name, None)
    save_state(st)
    return False


def stop(name, cfg):
    st = load_state()
    rec = st.get(name)
    if not rec or not rec.get("started"):
        print(f"{name}: nothing started by this tool, leaving it alone")
        return
    kill(rec["pid"], cfg["stop_grace"])
    t0 = time.monotonic()
    while port_open(rec["port"]) and time.monotonic() - t0 < 5:  # the OS can lag a moment in freeing the port
        time.sleep(0.05)
    st.pop(name, None)
    save_state(st)
    print(f"{name}: pid {rec['pid']} closed")


def status(apps):
    st = load_state()
    for name, cfg in apps.items():
        rec = st.get(name, {})
        port = rec.get("port", cfg["port"])
        print(f"{name}: port {port} {'open' if port_open(port) else 'closed'}"
              f" | started by this tool: {bool(rec.get('started'))} | pid {rec.get('pid', '-')}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="mcp-app-launcher", description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["start", "stop", "status"])
    ap.add_argument("app", nargs="?", help="app name from the config, or 'all' (stop only)")
    ap.add_argument("--port", type=int)
    ap.add_argument("--config")
    a = ap.parse_args(argv)
    apps = load_config(a.config)
    if a.cmd == "status":
        return status(apps) or 0
    names = list(apps) if a.app == "all" and a.cmd == "stop" else [a.app]
    for n in names:
        if n not in apps:
            raise SystemExit(f"unknown app {n!r}; defined: {', '.join(apps)}")
    if a.cmd == "start":
        return 0 if start(a.app, apps[a.app], a.port) else 1
    for n in names:
        stop(n, apps[n])
    return 0


if __name__ == "__main__":
    sys.exit(main())

<p align="center"><img src="assets/hero.png" alt="No more sleep 15 before your MCP app is ready. 58 ms to notice readiness, measured." width="100%"></p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-191919?style=flat-square" alt="MIT"></a>
  <img src="https://img.shields.io/badge/python-3.11%2B-338ced?style=flat-square" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/tests-9_passing-00a888?style=flat-square" alt="9 tests passing">
  <img src="https://img.shields.io/badge/dependencies-none-d28e05?style=flat-square" alt="no dependencies">
</p>

<h1 align="center">⏱️ It notices your MCP app is ready 58 ms after its port opens.<br>No <code>sleep 15</code>.</h1>

<h3 align="center">One small Python file that starts a GUI app (Blender with an MCP add-on, Rive, anything with a port) minimized, waits for the port, reuses an app that is already open and closes only what it started.<br>Timed on Windows 11 with a fake app and with real Blender 5.3.0.</h3>

<br>

<table align="center"><tr>
<td align="center" width="33%"><h2>⏱️ 58 ms</h2><b>detection lag after the port opens</b><br><sub>median of 14 starts, simulated app</sub></td>
<td align="center" width="33%"><h2>♻️ 1 ms</h2><b>to reuse an app that is already open</b><br><sub>263 ms as a separate command, mostly Python startup</sub></td>
<td align="center" width="33%"><h2>🪟 8.4 s</h2><b>real Blender 5.3.0 window to ready</b><br><sub>5 runs, 7.2 to 10.3 s; 5/5 minimized and closed cleanly</sub></td>
</tr></table>

<p align="center"><a href="#-install">🚀 Install</a> · <a href="#-results">📊 Results</a> · <a href="#%EF%B8%8F-how-it-works">⚙️ How it works</a> · <a href="#%EF%B8%8F-limits">⚠️ Limits</a> · <a href="README.ko.md">🇰🇷 한국어</a></p>

<p align="center"><img src="assets/results.png" alt="Time to ready for 5 real Blender 5.3.0 window starts, simulated fake-app starts, reuse latency" width="100%"></p>

> [!TIP]
> **Scripting an agent that talks to Blender or another GUI app over MCP?** Call `start` before your first request and `stop` after the last one. If you already have the app open, `start` sees the open port and leaves your window alone.

## 🙋 New here?

Some AI helpers can control desktop programs (for example the 3D program Blender) through a "bridge" called MCP, but only while that program's window is open and ready. If a script starts the program and just waits a fixed 15 seconds, it either waits too long or tries too early. `mcp-app-launcher` starts the program minimized, keeps checking until it is truly ready, and then tells your script. It also leaves a program alone if you had already opened it yourself, and closes only the ones it started. It is for people who run AI agents or scripts against desktop apps. The headline "58 ms" means: once the program is ready, the launcher notices within about a twentieth of a second, so nothing is wasted.

### 📖 Words used here

- **MCP (Model Context Protocol)**: a standard way for an AI helper to talk to another program and use its features.
- **GUI app**: a normal program with windows and buttons, as opposed to a text-only command.
- **Port**: a numbered "door" on your computer that a program opens when it is ready to receive messages. When the door opens, the program is ready.
- **TCP connection**: the usual way two programs on a computer talk through a port. If a connection is accepted, the door is open.
- **Polling**: checking again and again at short intervals ("is it ready yet?").
- **sleep 15**: a script line that simply waits 15 seconds without checking anything.
- **Minimized / focus**: minimized means the window is tucked into the taskbar. Focus is which window you are typing into; the launcher does not steal it.
- **Add-on**: an extra plug-in installed inside a program. The Blender MCP add-on is what lets an AI talk to Blender.
- **Background mode**: running Blender with no window at all.
- **pid (process id)**: the number Windows gives each running program so it can be found and closed.
- **Exit code**: a small number a command returns when it ends. 0 means success, 1 means it failed.
- **Config file / TOML / JSON**: a plain text settings file; TOML and JSON are two ways of writing it.
- **Environment variable (`${ENV_VAR}`)**: a named setting stored by your system, used so file paths are not written into the config.
- **Median / n**: the middle value of the runs, and the number of runs.
- **Latency / lag**: the waiting time between something happening and the tool noticing it.
- **Simulated app / stand-in**: a small fake program that behaves like the real one for timing tests.
- **SIGTERM / SIGKILL / taskkill**: ways to close a program: first ask politely, then force it if it does not obey.
- **Shim**: a tiny launcher program that starts the real program and exits.
- **Splash window**: the small start-up picture some programs show for a moment.

## Before → After

<p align="center"><img src="assets/before-after.png" alt="Before and after" width="100%"></p>

Left: a script that guesses with a fixed sleep. Right: the launcher's real start, status and stop output on the same stand-in app that opens its port after 2 s. Regenerate with `python analysis/before_after.py`.

## 🤔 Why

MCP bridges for GUI apps only work while the app's window is up: the Blender MCP add-on, for example, refuses to serve in background mode. Keeping the app open all day wastes memory, and a script that does `start app; sleep 15` is either too slow or too short, because a cold Blender start took 7 to 10 s here and varies from run to run. This tool starts the app minimized without stealing focus, polls the port every 50 ms, and tells you when it is ready.

| Command | What it does |
|---|---|
| `start APP [--port N]` | Port open already: reuse it, start nothing. Otherwise launch, minimize, wait for the port, exit code 0 when ready. If the port never opens or the app exits early, it closes the app and returns 1 |
| `stop APP\|all` | Closes only apps this tool started (politely first, then by force after `stop_grace` s). An app you opened yourself is left alone |
| `status` | Port open or closed, whether this tool started it, pid |

## 🚀 Install

<p align="center"><img src="assets/terminal.gif" alt="status, start, start again (reuse), status, stop, status with real output" width="88%"></p>

No dependencies, Python 3.11 or newer (TOML parsing is in the standard library).

```sh
git clone https://github.com/Cray5TP/mcp-app-launcher
cd mcp-app-launcher
cp mcp-apps.example.toml mcp-apps.toml    # set exe / port for your app
python mcp_app_launcher.py start blender  # or: pip install .  ->  mcp-app-launcher start blender
python mcp_app_launcher.py stop blender
```

The config file is `--config FILE`, `$MCP_APP_LAUNCHER_CONFIG` or `./mcp-apps.toml` (JSON works too). Paths are never hard-coded: use `${ENV_VAR}` in `exe` and `args`; `{port}` is replaced by the port.

```toml
[apps.blender]
exe = "${BLENDER_EXE}"
args = ["--no-window-focus", "--python-expr", "import bpy; bpy.context.scene.blendermcp_port = {port}"]
port = 9876
ready_timeout = 120   # seconds. Also: settle = 1.0, minimize = true, stop_grace = 8.0
```

State (which pid this tool started) is kept in `$MCP_APP_LAUNCHER_STATE` or `~/.mcp-app-launcher/state.json`.

## 📊 Results

Windows 11, Python 3.12.8, 32 logical CPUs, 2026-12-14. Reproduce: `python analysis/bench.py --blender PATH_TO_blender.exe` (raw numbers in `analysis/results.json`).

- **Detection lag, 58 ms median (22 to 239 ms, n = 14).** A fake app (`tests/fake_app.py`) opens its port after 1.5 s or 4.0 s and writes a timestamp; the launcher's return time is compared with it. **SIMULATED app**, real launcher. The lag moves between runs (an earlier run of the same script gave 218 ms median for the 1.5 s app), so read it as "tens to a couple of hundred ms".
- **Reuse, 1.0 ms in-process, 263 ms as a command.** Port already open, 100 calls in-process and 10 separate `python mcp_app_launcher.py start` runs.
- **Real Blender 5.3.0 in window mode, 8.4 s median, 5 runs: 7.2, 7.5, 8.4, 8.5, 10.3 s** (includes the 1 s `settle`). The Blender window was launched by the launcher and minimized; after readiness no visible window of that process was left un-minimized, and the process and port were gone after `stop` in 5/5 runs. **What was NOT used:** the MCP add-on. A small socket server started from Blender's `--python-expr` stood in for it, so this measures Blender startup + minimize + port detection, not the add-on's own startup.
- **Real Blender 5.3.0 in background mode (`-b`), 1.3 s median** from process start to the first line printed by a Python script (5 runs). No window, no add-on. Shown to say what a window costs.
- **Fixed sleep, for comparison:** a blind sleep has to cover the slowest start (10.3 s here, so at least 11 s). The launcher returned between 7.2 and 10.3 s. That is a modest win on this PC; the bigger win is not failing when a start is slower than your guess.

**How to read the numbers.** Detection lag: lower is better, and anything under a few hundred ms is invisible next to an app that takes seconds to start. Reuse time: should be near zero (1 ms), because nothing needs to start. Blender start-to-ready: this is mostly Blender's own start-up, so a wide spread (7.2 to 10.3 s) is normal; what matters is that the launcher follows the real time instead of a guess. "5/5 minimized and closed cleanly" is the good outcome; a lower count would mean a leftover window or process.

## ⚙️ How it works

1. `start`: if the port accepts a TCP connection, print "reusing" and return. The state file is not touched.
2. Otherwise launch `exe` with `args`. If the launcher is only a shim (Windows `explorer.exe shell:AppsFolder\...`), set `pid_image = "App.exe"` and the new process with that image name is tracked.
3. Poll every 50 ms: minimize the app's windows (Windows: `ShowWindow(SW_SHOWMINNOACTIVE)` on each visible top-level window of the pid, no focus steal), check the port, and stop early if the process died. After the port opens, wait `settle` seconds and minimize again to catch late splash windows.
4. `stop`: Windows `taskkill /T` (polite), then `/F` after `stop_grace` seconds; apps with no window to close are force-killed at once. macOS/Linux: SIGTERM to the process group, then SIGKILL. Waits until the port is closed.

**Windows-only:** minimizing, `pid_image`. On macOS and Linux the rest works but minimizing does nothing (the window stays visible).

## ⚠️ Limits

- Tested on Windows 11 only. The macOS/Linux code path (process groups, signals) has not been run.
- Blender timing used a stand-in socket server, not a real MCP add-on. The `blendermcp_port` argument in the example config is the property of one popular add-on; check your add-on's own setting.
- `pid_image` is covered by a test with a fake launcher, not with a real Windows Store app (Rive).
- Readiness means "the TCP port accepts connections", not "the MCP server answers". An add-on that opens the port before it can serve will be reported ready early.
- Minimizing polls on a timer; a window that appears and is shown briefly before the first poll may flash.
- Numbers are from one PC and few runs (5 for Blender). They are noisy; see the raw JSON.

## ⭐ If this helped

A star helps others find it. 📮 Issues with other apps' config blocks are welcome.

## 📄 License

MIT, see [LICENSE](LICENSE).

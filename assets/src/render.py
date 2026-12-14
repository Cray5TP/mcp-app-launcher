"""Renders the README images. Stills: python render.py [hero results]; GIF: python gif.py.
data.js is rebuilt from ../../analysis/results.json first, so figures always show the measured numbers."""
import json, pathlib, statistics as st, sys
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).parent
OUT = HERE.parent
SIZES = {"hero": (1280, 640), "results": (1280, 720)}

def build_data():
    r = json.loads((HERE.parent.parent / "analysis" / "results.json").read_text(encoding="utf-8"))
    f = r["fake_app_SIMULATED"]
    lag = f["1.5"]["detection_lag_ms"]["raw"] + f["4.0"]["detection_lag_ms"]["raw"]
    win = sorted(x["ready_incl_1s_settle_s"] for x in r["blender_window_standin_server"])
    d = {"lag_med": st.median(lag), "lag_min": min(lag), "lag_max": max(lag), "lag_n": len(lag),
         "win": win, "win_med": st.median(win), "win_ok": sum(x["closed"] and x["ok"] and x["unminimized_windows_after"] == 0
                                                         for x in r["blender_window_standin_server"]),
         "bg": r["blender_background"]["to_python_running_s"]["median"],
         "reuse_ms": r["reuse_latency"]["in_process_ms"]["median"], "reuse_cli_ms": r["reuse_latency"]["cli_process_ms"]["median"],
         "fake": {k: v["total_ready_s"]["median"] for k, v in f.items()}, "machine": r["machine"]}
    (HERE / "data.js").write_text("const D=" + json.dumps(d) + ";", encoding="utf-8")

def shoot(page, name, w, h):
    page.set_viewport_size({"width": w, "height": h})
    page.goto((HERE / f"{name}.html").as_uri())
    page.wait_for_load_state("networkidle")
    page.evaluate("document.fonts.ready")
    page.screenshot(path=str(OUT / f"{name}.png"), clip={"x": 0, "y": 0, "width": w, "height": h})

if __name__ == "__main__":
    build_data()
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(device_scale_factor=2)
        for n in sys.argv[1:] or list(SIZES):
            shoot(page, n, *SIZES[n]); print("wrote", OUT / f"{n}.png")
        b.close()

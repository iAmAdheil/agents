"""Render a .excalidraw file to PNG via vendored Excalidraw UMD served over localhost.

Usage: render.py <file.excalidraw> <out.png> [--crop x0,y0,x1,y1] [--scale 1] [--maxw 2400]
"""
import argparse
import functools
import http.server
import json
import socketserver
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).parent


def serve():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(HERE))
    handler.log_message = lambda *a, **k: None
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input", type=Path)
    ap.add_argument("output", type=Path)
    ap.add_argument("--crop", default=None)
    ap.add_argument("--scale", type=float, default=1)
    ap.add_argument("--maxw", type=int, default=2400)
    a = ap.parse_args()

    data = json.loads(a.input.read_text(encoding="utf-8"))
    crop = [float(v) for v in a.crop.split(",")] if a.crop else None

    httpd = serve()
    port = httpd.server_address[1]
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1200, "height": 800}, device_scale_factor=a.scale)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(f"http://127.0.0.1:{port}/index.html")
        page.wait_for_function("window.__ready === true && !!window.ExcalidrawLib", timeout=30000)
        res = page.evaluate("([d, c]) => window.renderDiagram(d, c)", [data, crop])
        if not res.get("success"):
            print("RENDER FAILED:", res.get("error"), errors, file=sys.stderr)
            sys.exit(1)
        w, h = float(res["w"]), float(res["h"])
        page.set_viewport_size({"width": int(min(w, 16000)) + 10, "height": int(min(h, 16000)) + 10})
        svg = page.query_selector("#root svg")
        svg.screenshot(path=str(a.output))
        browser.close()
    httpd.shutdown()
    print(f"{a.output} ({int(w)}x{int(h)} svg units)")


if __name__ == "__main__":
    main()

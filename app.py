"""Smart-Vision: a small vision pipeline you can look inside.

Standard library server. The scene generator lives in scenes.py, the detector in
detect.py, and the benchmark in bench.py.
"""

import base64
import json
import os
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import bench
import detect
import scenes

ROOT = os.path.dirname(os.path.abspath(__file__))
STATIC = os.path.join(ROOT, "static")
FONTS = os.path.join(ROOT, "fonts")
if not os.path.isdir(FONTS):
    FONTS = ROOT
PORT = int(os.environ.get("PORT", "8097"))

RESULTS = {}
results_path = os.path.join(ROOT, "results.json")
if os.path.exists(results_path):
    with open(results_path) as fh:
        RESULTS = json.load(fh)


def score(truth, found):
    tp = fp = 0
    ok = 0
    used = [False] * len(found)
    for t in truth:
        best, best_iou = -1, 0.0
        for i, f in enumerate(found):
            if used[i]:
                continue
            v = bench.iou(t["box"], f["box"])
            if v > best_iou:
                best, best_iou = i, v
        if best >= 0 and best_iou >= bench.IOU:
            used[best] = True
            tp += 1
            if found[best]["label"] == t["label"]:
                ok += 1
        else:
            pass
    fp = used.count(False)
    missed = len(truth) - tp
    precision = tp / float(max(1, tp + fp))
    recall = tp / float(max(1, tp + missed))
    return {
        "precision": round(precision, 3),
        "recall": round(recall, 3),
        "shape_accuracy": round(ok / float(max(1, tp)), 3),
        "matched": tp,
        "missed": missed,
        "false_positives": fp,
        "truth": len(truth),
    }


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def _send(self, code, body, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj).encode(), "application/json")

    def _file(self, path, ctype=None):
        if not os.path.isfile(path):
            self._json({"error": "not found"}, 404)
            return
        with open(path, "rb") as fh:
            body = fh.read()
        if ctype is None:
            ctype = "text/html; charset=utf-8" if path.endswith(".html") else \
                    "text/css" if path.endswith(".css") else \
                    "application/javascript" if path.endswith(".js") else \
                    "font/ttf" if path.endswith(".ttf") else "application/octet-stream"
        self._send(200, body, ctype)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        if path in ("/", "/index.html"):
            return self._file(os.path.join(STATIC, "index.html"))
        if path.startswith("/static/"):
            return self._file(os.path.join(STATIC, os.path.basename(path)))
        if path.startswith("/fonts/"):
            return self._file(os.path.join(FONTS, os.path.basename(path)))
        if path == "/api/results":
            return self._json(RESULTS)
        if path == "/api/scene":
            q = parse_qs(parsed.query)
            seed = int(q.get("seed", ["4"])[0])
            dim = float(q.get("dim", ["1"])[0])
            pixels, truth = scenes.make(seed, dim=dim)
            t0 = time.perf_counter()
            found = detect.detect(pixels)
            ms = (time.perf_counter() - t0) * 1000.0
            return self._json({
                "seed": seed,
                "dim": dim,
                "w": scenes.W,
                "h": scenes.H,
                "png": base64.b64encode(scenes.png(pixels)).decode(),
                "truth": truth,
                "found": found,
                "ms": round(ms, 1),
                "score": score(truth, found),
            })
        return self._json({"error": "not found"}, 404)


if __name__ == "__main__":
    print("Smart-Vision on http://127.0.0.1:%d" % PORT)
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()

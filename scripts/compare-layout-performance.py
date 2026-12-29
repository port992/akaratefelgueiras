#!/usr/bin/env python3
"""Compare local Release builds with the same Lighthouse version and runner.

Gzip sidecars are served where available; external scripts/connections are
blocked by a response CSP. This deliberately does not emulate GitHub Pages'
CDN, HTTP/2 or production analytics. Use the production diagnostic separately.
"""
import argparse
from collections import defaultdict
import functools
import hashlib
import http.server
import json
import os
from pathlib import Path
import statistics
import subprocess
import threading
from urllib.parse import urlsplit


IMAGE_EXTENSIONS = {".webp", ".png", ".jpg", ".jpeg", ".svg", ".avif", ".gif", ".ico"}
METRICS = ("first-contentful-paint", "largest-contentful-paint", "total-blocking-time",
           "cumulative-layout-shift", "speed-index", "total-byte-weight",
           "mainthread-work-breakdown", "bootup-time")


class ReleaseHandler(http.server.SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *_):
        pass

    def send_head(self):
        path = Path(self.translate_path(self.path))
        if path.is_dir():
            path /= "index.html"
        if not path.is_file():
            self.send_error(404)
            return None
        sidecar = Path(str(path) + ".gz")
        gzip = "gzip" in self.headers.get("Accept-Encoding", "") and sidecar.is_file()
        content = sidecar if gzip else path
        fd = content.open("rb")
        try:
            self.send_response(200)
            self.send_header("Content-Type", self.guess_type(str(path)))
            self.send_header("Content-Length", str(content.stat().st_size))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Vary", "Accept-Encoding")
            # No production analytics are collected during this experiment.
            self.send_header("Content-Security-Policy",
                             "script-src 'self' 'unsafe-inline' 'unsafe-eval' 'wasm-unsafe-eval'; connect-src 'self'")
            if gzip:
                self.send_header("Content-Encoding", "gzip")
            self.end_headers()
            return fd
        except BaseException:
            fd.close()
            raise


def serve(root):
    handler = functools.partial(ReleaseHandler, directory=str(root))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server


def inventory(root):
    counts = defaultdict(lambda: {"files": 0, "bytes": 0})
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        relative = path.relative_to(root).as_posix()
        group = "brotli" if path.suffix == ".br" else "gzip" if path.suffix == ".gz" else "canonical"
        size = path.stat().st_size
        counts[group]["files"] += 1
        counts[group]["bytes"] += size
        counts["total"]["files"] += 1
        counts["total"]["bytes"] += size
        if group == "canonical":
            if relative.startswith("_framework/"):
                counts["framework_canonical"]["files"] += 1
                counts["framework_canonical"]["bytes"] += size
            if "mudblazor" in relative.lower():
                counts["mudblazor_canonical"]["files"] += 1
                counts["mudblazor_canonical"]["bytes"] += size
    return dict(counts)


def original_images(root):
    return {
        p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in root.rglob("*")
        if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
        and not p.relative_to(root).as_posix().startswith(("_framework/", "_content/"))
    }


def audit(lighthouse, chrome, url, profile, label, n, output):
    path = output / f"{profile}-{label}-{n}.json"
    command = [lighthouse, url, "--only-categories=performance", "--throttling-method=simulate",
               "--chrome-flags=--headless --disable-dev-shm-usage",
               "--no-enable-error-reporting", "--output=json", f"--output-path={path}",
               "--save-assets", "--quiet"]
    if profile == "desktop":
        command.append("--preset=desktop")
    subprocess.run(command, env={**os.environ, "CHROME_PATH": chrome}, check=True, timeout=100)
    report = json.loads(path.read_text())
    if report.get("runtimeError") or report["categories"]["performance"]["score"] is None:
        raise RuntimeError(f"Invalid report: {path}")
    audits = report["audits"]
    network = defaultdict(lambda: {"requests": 0, "bytes": 0})
    hero_requests = []
    for request in audits["network-requests"]["details"]["items"]:
        parsed = urlsplit(request["url"])
        if parsed.hostname not in ("127.0.0.1", "localhost"):
            # CSP blocks analytics; a non-zero external transfer invalidates
            # this controlled experiment.
            if request.get("transferSize", 0) > 0:
                raise RuntimeError(f"Unexpected external transfer: {parsed.hostname}")
            continue
        p = parsed.path
        group = ("framework" if p.startswith("/_framework/") else
                 "mudblazor_static" if p.startswith("/_content/MudBlazor/") else
                 "images" if request.get("resourceType") == "Image" else "other")
        network[group]["requests"] += 1
        network[group]["bytes"] += request.get("transferSize", 0)
        if p.startswith("/akaratefelgueiras/optimized/dojo-") or p.rsplit("/", 1)[-1] in (
                "d2d9fca1d86d3b22425d4c58a58d674d.webp", "e161bbf4f05e189caf839f9e901ae17a.webp"):
            hero_requests.append({"path": p, "bytes": request.get("transferSize", 0),
                                  "request_ms": request.get("networkRequestTime"),
                                  "end_ms": request.get("networkEndTime")})
    metrics = {k: audits[k]["numericValue"] for k in METRICS}
    metrics["performance_score"] = round(report["categories"]["performance"]["score"] * 100)
    lcp = audits.get("lcp-discovery-insight", {}).get("details", {}).get("items", [])
    result = {
        "sample": n, "score_and_metrics": metrics, "network": dict(network),
        "version": report["lighthouseVersion"], "benchmark_index": report["environment"]["benchmarkIndex"],
        "hero_requests": hero_requests,
        "hero_discoverable": next((x["items"]["requestDiscoverable"]["value"] for x in lcp
                                   if x.get("type") == "checklist" and "requestDiscoverable" in x.get("items", {})), None),
        "report_sha256": hashlib.sha256(path.read_bytes()).hexdigest()
    }
    print(profile, label, n, json.dumps(result, sort_keys=True), flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", type=Path, required=True)
    parser.add_argument("--after", type=Path, required=True)
    parser.add_argument("--chrome", required=True)
    parser.add_argument("--lighthouse", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output = args.output.resolve()
    args.output.mkdir(parents=True, exist_ok=True)
    roots = {"baseline": args.before.resolve(), "candidate": args.after.resolve()}
    images = original_images(roots["baseline"])
    assert images, "Missing baseline images"
    candidate_images = original_images(roots["candidate"])
    assert all(candidate_images.get(path) == digest for path, digest in images.items()), "Original image changed or removed"
    evidence = {
        "method": "same-runner local Release HTTP/1.1, gzip sidecars, no external scripts/connections, simulated throttling",
        "original_images_preserved": len(images),
        "inventory": {label: inventory(root) for label, root in roots.items()},
        "profiles": {}
    }
    print("INVENTORY", json.dumps(evidence["inventory"], sort_keys=True), flush=True)
    print("ORIGINAL_IMAGES_PRESERVED", len(images), flush=True)
    # This experiment expects the library to be absent in the candidate.
    assert "mudblazor_canonical" not in evidence["inventory"]["candidate"], "MudBlazor still in publish output"
    servers = {label: serve(root) for label, root in roots.items()}
    try:
        for profile in ("mobile", "desktop"):
            samples = {label: [] for label in roots}
            for n in range(1, 4):
                # Alternate order to reduce systematic warm-run bias.
                order = ("baseline", "candidate") if n % 2 else ("candidate", "baseline")
                for label in order:
                    url = f"http://127.0.0.1:{servers[label].server_port}/"
                    samples[label].append(audit(args.lighthouse, args.chrome, url, profile, label, n, args.output))
            medians = {
                label: {k: statistics.median(s["score_and_metrics"][k] for s in runs)
                        for k in runs[0]["score_and_metrics"]}
                for label, runs in samples.items()
            }
            evidence["profiles"][profile] = {"samples": samples, "median": medians}
            print("MEDIAN", profile, json.dumps(medians, sort_keys=True), flush=True)
        (args.output / "comparison.json").write_text(json.dumps(evidence, indent=2) + "\n")
    finally:
        for server in servers.values():
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    main()

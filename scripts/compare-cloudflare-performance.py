#!/usr/bin/env python3
"""Run the same Lighthouse version against the live and preview sites."""

import argparse
import json
import subprocess
from pathlib import Path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--preview", required=True)
    p.add_argument("--lighthouse", required=True)
    p.add_argument("--output", required=True, type=Path)
    args = p.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    results = {}
    for device in ("mobile", "desktop"):
        results[device] = {}
        for label, url in (("github-pages", "https://akaratefelgueiras.pt/"), ("cloudflare-preview", args.preview)):
            out = args.output / f"{device}-{label}.json"
            command = [args.lighthouse, url, "--only-categories=performance", "--output=json",
                       f"--output-path={out}", "--chrome-flags=--headless --no-sandbox",
                       "--quiet"]
            if device == "desktop":
                command.append("--preset=desktop")
            subprocess.run(command, check=True, timeout=240)
            report = json.loads(out.read_text())
            if report.get("runtimeError"):
                raise RuntimeError(report["runtimeError"])
            metrics = {name: report["audits"][name]["numericValue"] for name in
                       ("first-contentful-paint", "largest-contentful-paint", "total-blocking-time",
                        "cumulative-layout-shift", "speed-index")}
            results[device][label] = {"performance_score": round(report["categories"]["performance"]["score"] * 100),
                                       **{name: round(value, 3) for name, value in metrics.items()}}
    (args.output / "comparison.json").write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()

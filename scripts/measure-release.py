#!/usr/bin/env python3
"""Measure a Blazor static publish directory, without modifying its contents.

Usage: python scripts/measure-release.py release/wwwroot --source . --output baseline.json
Requires Python 3.10+ and Pillow for raster dimensions / decoded-pixel hashes.
Compressed sidecars are counted separately from canonical files; no network measurement.
"""

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from PIL import Image

IMAGE_EXTENSIONS = {".webp", ".jpeg", ".jpg", ".png", ".gif", ".avif", ".svg", ".ico"}
FONT_EXTENSIONS = {".woff", ".woff2", ".ttf", ".otf", ".eot"}
SIDECARS = {".br": "brotli", ".gz": "gzip"}
EXCLUDED_DIRS = {".git", "bin", "obj", "release", "node_modules", ".venv", "baseline-work"}


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def category(path):
    suffix = path.suffix.lower()
    if suffix == ".wasm":
        return "native_wasm" if path.name.startswith("dotnet.native.") else "managed_wasm"
    if suffix == ".dll":
        return "managed_wasm"
    if suffix == ".dat" and path.name.startswith("icudt"):
        return "icu"
    if suffix in IMAGE_EXTENSIONS:
        return "images"
    if suffix in FONT_EXTENSIONS:
        return "fonts"
    return {".css": "css", ".js": "javascript", ".mjs": "javascript",
            ".html": "html", ".pdf": "pdf"}.get(suffix, "other")


def attribute_dict(tag):
    # This is a lexical inspection of static attributes, not a Razor parser.
    return {m.group(1).lower(): m.group(2) if m.group(2) is not None else m.group(3)
            for m in re.finditer(r"""([\w:-]+)\s*=\s*(?:"([^"]*)"|'([^']*)')""", tag)}


def collect_sources(root):
    metrics = {}
    references = defaultdict(list)
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if any(part in EXCLUDED_DIRS for part in relative.parts) or not path.is_file():
            continue
        if path.suffix != ".razor" and relative.as_posix() != "wwwroot/index.html":
            continue
        raw = path.read_bytes()
        source = raw.decode("utf-8-sig")
        name = relative.as_posix()
        body = {
            "bytes": len(raw),
            "lines": len(source.splitlines()),
            "style_attributes": len(re.findall(r"\bstyle\s*=", source, re.I)),
            "css_blocks": len(re.findall(r"<style\b", source, re.I)),
            "embedded_css_bytes": sum(len(m.encode("utf-8")) for m in
                                      re.findall(r"<style[^>]*>(.*?)</style>", source, re.I | re.S)),
            "mud_components": dict(sorted(Counter(re.findall(r"<(Mud[A-Z]\w*)\b", source)).items())),
            "native_img_tags": len(re.findall(r"<img\b", source, re.I)),
        }
        metrics[name] = body
        for match in re.finditer(r"<(img|MudImage|link)\b[^>]*>", source, re.I | re.S):
            tag = match.group(1).lower()
            attrs = attribute_dict(match.group())
            if tag == "link" and "icon" not in attrs.get("rel", "").split():
                continue
            line = source.count("\n", 0, match.start()) + 1
            base = {
                "source": name, "line": line, "tag": tag, "alt": attrs.get("alt"),
                "loading": attrs.get("loading", "unspecified"),
                "fetchpriority": attrs.get("fetchpriority", "unspecified"),
                "width_attribute": attrs.get("width"), "height_attribute": attrs.get("height"),
            }
            def add(url, role, descriptor=None):
                path = url.removeprefix("./").lstrip("/")
                if path and "://" not in path and not path.startswith(("data:", "@")):
                    references[path].append(dict(base, role=role, descriptor=descriptor))
            src = attrs.get("href") if tag == "link" else attrs.get("src")
            if src:
                add(src, "favicon" if tag == "link" else "src")
            for candidate in attrs.get("srcset", "").split(","):
                parts = candidate.split()
                if parts:
                    add(parts[0], "srcset", parts[1] if len(parts) > 1 else None)
    return metrics, references


def image_metadata(path):
    if path.suffix.lower() == ".svg":
        element = ET.parse(path).getroot()
        return {key: element.get(key) for key in ("width", "height", "viewBox")}
    with Image.open(path) as image:
        pixels = image.convert("RGBA")
        return {
            "width": image.width,
            "height": image.height,
            "decoded_rgba_sha256": sha256(pixels.tobytes()),
        }


def measure(root, source_root):
    all_files = {p.relative_to(root).as_posix(): p for p in root.rglob("*") if p.is_file()}
    if not all_files:
        raise ValueError(f"No files in {root}")
    source_metrics, references = collect_sources(source_root) if source_root else ({}, {})
    groups = defaultdict(lambda: {"files": 0, "raw_bytes": 0, "brotli_files": 0,
                                  "brotli_bytes": 0, "gzip_files": 0, "gzip_bytes": 0})
    for key in ("native_wasm", "managed_wasm", "icu", "css", "javascript",
                "fonts", "images", "html", "pdf", "other"):
        groups[key]  # Preserve explicit zero categories in comparisons.
    inventory = []
    hashes, pixels = defaultdict(list), defaultdict(list)
    for name, path in sorted(all_files.items()):
        if path.suffix in SIDECARS:
            if name[:-len(path.suffix)] not in all_files:
                raise ValueError(f"Compressed file has no canonical sibling: {name}")
            continue
        data = path.read_bytes()
        record = {"path": name, "category": category(path), "raw_bytes": len(data),
                  "sha256": sha256(data)}
        group = groups[record["category"]]
        group["files"] += 1
        group["raw_bytes"] += len(data)
        hashes[record["sha256"]].append(name)
        for extension, coding in SIDECARS.items():
            sibling = all_files.get(name + extension)
            size = sibling.stat().st_size if sibling else None
            record[coding + "_bytes"] = size
            if sibling:
                group[coding + "_files"] += 1
                group[coding + "_bytes"] += size
        if record["category"] == "images":
            metadata = image_metadata(path)
            record["image"] = metadata
            record["image_references"] = references.get(name, [])
            if "decoded_rgba_sha256" in metadata:
                key = (metadata["width"], metadata["height"], metadata["decoded_rgba_sha256"])
                pixels[key].append(name)
        inventory.append(record)
    totals = {key: sum(group[key] for group in groups.values()) for key in
              ("files", "raw_bytes", "brotli_files", "brotli_bytes", "gzip_files", "gzip_bytes")}
    totals["published_files"] = len(all_files)
    totals["published_bytes"] = sum(path.stat().st_size for path in all_files.values())
    assert totals["published_bytes"] == totals["raw_bytes"] + totals["brotli_bytes"] + totals["gzip_bytes"]

    boot = None
    boot_path = root / "_framework" / "dotnet.js"
    if boot_path.is_file():
        source = boot_path.read_text(encoding="utf-8")
        match = re.search(r"/\*json-start\*/(.*?)/\*json-end\*/", source, re.S)
        if match:
            config = json.loads(match.group(1))
            resources = config.get("resources", {})
            boot = {key: config.get(key) for key in
                    ("mainAssemblyName", "debugLevel", "linkerEnabled", "globalizationMode")}
            boot["resource_counts"] = {key: len(value) for key, value in resources.items()
                                       if isinstance(value, (list, dict))}
    return {
        "schema_version": 1,
        "totals": totals,
        "categories": dict(sorted(groups.items())),
        "exact_byte_duplicate_groups": [names for names in hashes.values() if len(names) > 1],
        "identical_decoded_rgba_image_groups": [names for names in pixels.values() if len(names) > 1],
        "boot_configuration": boot,
        "source_metrics": source_metrics,
        "files": inventory,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("publish_root", type=Path)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not args.publish_root.is_dir() or (args.source and not args.source.is_dir()):
        parser.error("Publish and source roots must be existing directories")
    result = measure(args.publish_root, args.source)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

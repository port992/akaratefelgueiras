#!/usr/bin/env python3
"""Check the exact static payload before deploy; optionally verify public delivery."""

import argparse
import hashlib
import re
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen

MAX_FILES = 20_000
MAX_BYTES = 25 * 1024 * 1024
PDF_PATH = "akaratefelgueiras/horarios.pdf"


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def validate_assets(root):
    require(root.is_dir(), f"Missing site: {root}")
    files = []
    for path in root.rglob("*"):
        relative = path.relative_to(root)
        require(not path.is_symlink(), f"Symlink forbidden: {relative}")
        require(not any(
            part.startswith((".env", ".terraform", ".dev.vars"))
            or part == "infrastructure"
            or ".tfstate" in part
            or part.endswith(".tfplan")
            for part in relative.parts
        ), f"Private or infrastructure file in publish output: {relative}")
        if path.is_file():
            files.append(path)
            require(path.stat().st_size <= MAX_BYTES, f"File exceeds 25 MiB: {relative}")
    require(len(files) <= MAX_FILES, f"Too many files: {len(files)}")
    for relative in ("index.html", PDF_PATH, "_headers"):
        require((root / relative).is_file() and (root / relative).stat().st_size > 0,
                f"Missing or empty: {relative}")
    require(re.search(r'<base\s+href="/"\s*/?>', (root / "index.html").read_text(encoding="utf-8")),
            "Blazor base href must be /")
    require("X-Robots-Tag: noindex" in (root / "_headers").read_text(encoding="utf-8"),
            "Preview must be excluded from indexing")
    wasm = sorted((root / "_framework").rglob("*.wasm"), key=lambda p: p.stat().st_size)
    require(bool(wasm) and wasm[0].read_bytes()[:4] == b"\x00asm", "No valid WebAssembly file")
    print(f"Static files: {len(files):,}/{MAX_FILES:,}; total {sum(p.stat().st_size for p in files)/1024**2:.2f} MiB")
    for path in sorted(files, key=lambda p: p.stat().st_size, reverse=True)[:5]:
        print(f"  {path.relative_to(root)}: {path.stat().st_size/1024**2:.2f} MiB")
    return wasm[0].relative_to(root).as_posix()


def read_remote(base, path, mode):
    request = Request(base + "/" + quote(path, safe="/"), headers={
        "Accept-Encoding": "identity",
        "Sec-Fetch-Mode": mode,
        "User-Agent": "AKF-preview-verification/1.0",
    })
    with urlopen(request, timeout=30) as response:
        require(response.status == 200 and urlsplit(response.geturl()).hostname == urlsplit(base).hostname,
                f"Unexpected response for {path or '/'}: {response.status}, {response.geturl()}")
        return response.headers, hashlib.sha256(response.read()).hexdigest()


def verify_remote(root, base, wasm):
    url = urlsplit(base)
    require(url.scheme == "https" and re.fullmatch(r"akaratefelgueiras-preview\.[a-z0-9-]+\.workers\.dev",
                                                  url.hostname or "")
            and url.path in ("", "/") and not url.query and not url.fragment,
            "Expected the dedicated workers.dev preview URL")
    base = base.rstrip("/")
    for attempt in range(6):
        try:
            for path, local, mode, mime in (
                ("", "index.html", "navigate", "text/html"),
                ("__akf_preview_routing_probe__", "index.html", "navigate", "text/html"),
                (wasm, wasm, "cors", "application/wasm"),
                (PDF_PATH, PDF_PATH, "cors", "application/pdf"),
            ):
                headers, sha = read_remote(base, path, mode)
                require(headers.get_content_type() == mime, f"Invalid MIME for {path}: {headers.get_content_type()}")
                require("noindex" in headers.get("X-Robots-Tag", "").lower(), f"Missing noindex: {path}")
                require(sha == hashlib.sha256((root / local).read_bytes()).hexdigest(), f"Content mismatch: {path}")
            print(f"Preview verified: {base} (HTML, SPA fallback, WASM and PDF)")
            return
        except (HTTPError, URLError, TimeoutError, SystemExit) as exc:
            if attempt == 5:
                raise
            print(f"Preview not ready ({attempt + 1}/6): {exc}; retrying")
            time.sleep(10)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--url")
    args = parser.parse_args()
    wasm = validate_assets(args.root)
    if args.url:
        verify_remote(args.root, args.url, wasm)


if __name__ == "__main__":
    main()

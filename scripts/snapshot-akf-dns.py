#!/usr/bin/env python3
"""Read public DNS for known AKF names; this is not a DNS zone export."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import argparse
import json
from pathlib import Path
import time
from urllib.parse import urlencode
from urllib.request import urlopen


DOMAIN = "akaratefelgueiras.pt"
RESOLVER = "https://dns.google/resolve"
QUERIES = (
    ("", ("NS", "SOA", "A", "AAAA", "MX", "TXT", "CAA", "DS")),
    ("www", ("A", "AAAA", "CNAME")),
    ("_dmarc", ("TXT",)),
    ("_domainkey", ("TXT",)),
    ("default._domainkey", ("TXT", "CNAME")),
    ("selector1._domainkey", ("TXT", "CNAME")),
    ("selector2._domainkey", ("TXT", "CNAME")),
    ("_mta-sts", ("TXT",)),
    ("_smtp._tls", ("TXT",)),
    ("mta-sts", ("A", "AAAA", "CNAME")),
    ("_autodiscover._tcp", ("SRV",)),
    *((label, ("A", "AAAA", "CNAME")) for label in
      ("mail", "webmail", "smtp", "imap", "pop", "autoconfig", "autodiscover")),
)


def resolve(query):
    name, kind = query
    url = RESOLVER + "?" + urlencode({"name": name, "type": kind, "do": "false"})
    for attempt in range(2):
        try:
            with urlopen(url, timeout=10) as response:
                data = json.load(response)
            return {"name": name, "type": kind, "status": data["Status"],
                    "authenticated_data": data.get("AD", False),
                    "answers": data.get("Answer", [])}
        except (OSError, ValueError, KeyError) as exc:
            if attempt == 1:
                return {"name": name, "type": kind, "error": str(exc)}
            time.sleep(1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("public-dns-snapshot.json"))
    args = parser.parse_args()
    queries = [(f"{label}.{DOMAIN}" if label else DOMAIN, kind)
               for label, kinds in QUERIES for kind in kinds]
    with ThreadPoolExecutor(max_workers=4) as executor:
        results = list(executor.map(resolve, queries))
    snapshot = {"domain": DOMAIN, "resolver": RESOLVER,
                "queried_at_utc": datetime.now(timezone.utc).isoformat(),
                "complete_zone_export": False, "records": results}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(snapshot, indent=2) + "\n", encoding="utf-8")
    print("Public DNS observations only; unknown hostnames/selectors may be absent.")
    for item in results:
        print(f"{item['name']} {item['type']} status={item.get('status', 'ERROR')}")
        for answer in item.get("answers", []):
            # JSON quoting keeps even unusual TXT values on one log line.
            print("  " + json.dumps(answer, ensure_ascii=True))
        if "error" in item:
            print("  " + json.dumps(item["error"]))
    if any(item.get("status") not in (0, 3) for item in results):
        raise SystemExit("Some public DNS queries failed; do not treat snapshot as complete.")
    ns = next(item for item in results if item["name"] == DOMAIN and item["type"] == "NS")
    if not any(record["type"] == 2 for record in ns["answers"]):
        raise SystemExit("No public nameserver answer; investigate before any DNS change.")


if __name__ == "__main__":
    main()

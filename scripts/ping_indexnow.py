#!/usr/bin/env python3
"""Submit updated production URLs to IndexNow (safe CI post-deploy step)."""
import argparse
import json
import subprocess
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOST = "www.emuqi.com"
KEY = "4d8a9f2e1c7b3a60e5d198f4a2b7c310"
KEY_LOCATION = f"https://{HOST}/{KEY}.txt"
SKIP_PREFIXES = (
    ".git/", ".github/", "research/", "scripts/", "templates/",
    "scratch/", "distribution_packages/", "node_modules/", "emuqi/",
)


def changed_urls_from_git():
    res = subprocess.run(
        ["git", "diff", "--name-only", "HEAD~1", "HEAD"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        return []
    urls = []
    for line in res.stdout.splitlines():
        p = line.strip()
        if not p or p.startswith(SKIP_PREFIXES):
            continue
        if p.endswith(".html") or p.endswith(".pdf"):
            if p.endswith("index.html"):
                rel = p[:-10]
                urls.append(f"https://{HOST}/{rel}")
            else:
                urls.append(f"https://{HOST}/{p}")
    return sorted(set(urls))


def main():
    parser = argparse.ArgumentParser(description="Submit changed URLs to IndexNow")
    parser.add_argument("--urls", nargs="*", help="Explicit URLs to submit")
    parser.add_argument("--dry-run", action="store_true", help="Print payload without sending")
    args = parser.parse_args()

    key_file = ROOT / f"{KEY}.txt"
    if not key_file.is_file():
        print(f"WARNING: IndexNow key file {key_file.name} missing; skipping.")
        return

    url_list = args.urls if args.urls else changed_urls_from_git()
    if not url_list:
        print("IndexNow: no changed HTML/PDF URLs to submit.")
        return

    payload = {
        "host": HOST,
        "key": KEY,
        "keyLocation": KEY_LOCATION,
        "urlList": url_list[:100],
    }
    if args.dry_run:
        print("IndexNow DRY RUN:", json.dumps(payload, indent=2))
        return

    req = urllib.request.Request(
        "https://api.indexnow.org/indexnow",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            print(f"IndexNow submitted {len(payload['urlList'])} URLs -> HTTP {resp.status}")
    except urllib.error.HTTPError as e:
        print(f"WARNING: IndexNow returned HTTP {e.code} (non-blocking)")
    except Exception as e:
        print(f"WARNING: IndexNow request failed: {e} (non-blocking)")


if __name__ == "__main__":
    main()

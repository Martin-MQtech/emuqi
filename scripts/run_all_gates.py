#!/usr/bin/env python3
"""Single unified pre-push and CI verification gate runner."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

COMMANDS = [
    ("Blog chronological order", [sys.executable, "scripts/verify_blog_chronological_order.py"]),
    ("Canonical headers & footers", [sys.executable, "scripts/unify_blog_headers_footers.py", "--check"]),
    ("Canonical EN share bars", [sys.executable, "scripts/inject_en_share_bars.py", "--check"]),
    ("Canonical ZH share bars", [sys.executable, "scripts/inject_share_bars.py", "--check"]),
    ("SEO/GEO/bilingual audit", [sys.executable, "research/seo-geo-audit-2026-11-04/audit.py", "."]),
    ("V2.0 21-gate suite", [sys.executable, "research/seo-geo-audit-2026-11-07/gates.py", "."]),
    ("Self-hosted QR check", [sys.executable, "scripts/make_qr.py", "--check"]),
    ("Security/Redirect/PDF/SSOT", [sys.executable, "scripts/verify_security_and_redirects.py"]),
    ("Git diff whitespace check", ["git", "diff", "--check"]),
]


def main():
    for name, cmd in COMMANDS:
        print(f"\n==> [{name}] {' '.join(cmd)}")
        res = subprocess.run(cmd, cwd=ROOT)
        if res.returncode != 0:
            print(f"\nBLOCKED at gate: {name} (exit {res.returncode})", file=sys.stderr)
            sys.exit(res.returncode)

    qr_leak = subprocess.run(
        ["git", "grep", "-n", "api.qrserver.com", "--", "*.html"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if qr_leak.returncode == 0 and qr_leak.stdout.strip():
        print("\nBLOCKED: External QR service found:\n" + qr_leak.stdout, file=sys.stderr)
        sys.exit(1)

    print("\nALL 10 PRODUCTION GATES PASSED (0 ISSUES).")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Security, Redirect Parity, PDF Integrity, and SSOT Regression Gate."""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {
    ".git", ".github", "research", "scripts", "templates",
    "scratch", "distribution_packages", "node_modules", "emuqi",
}

EXPECTED_PDF_PAGES = {
    "h2report/downloads/China_Hydrogen_Health_Landscape_EN.pdf": 199,
    "h2report/downloads/China_Hydrogen_Health_Landscape_JP.pdf": 193,
    "h2report/downloads/China_Hydrogen_Health_Landscape_KR.pdf": 169,
    "h2report/downloads/China_Hydrogen_Health_Landscape_ZH.pdf": 149,
    "Solid-State-vs-PEM-9-Dimension-Brand-Guide.pdf": 6,
}

NEW_EN_BRIEF = "assets/downloads/MUQI-Solid-State-Hydrogen-OEM-Technical-Brief-EN.pdf"

BANNED_PATTERNS = [
    ("h2well.eu.org", re.compile(r"h2well\.eu\.org", re.I)),
    ("guangweice_gdmicro", re.compile(r"广微测|Guangdong Detection Center of Microbiology|GDDCM|GDMICRO", re.I)),
    ("orp_minus_mv_range", re.compile(r"-[3-9]\d\d\s*(?:to|~|-|–|—)\s*-?\d+\s*mV", re.I)),
    ("free_sample_zh", re.compile(r"免费送样|免费寄样")),
    ("banned_cn_name", re.compile(r"陈滨")),
]

SECRET_PATTERNS = [
    ("github_classic_pat", re.compile(r"ghp" + r"_[A-Za-z0-9]{20,}")),
    ("github_fine_pat", re.compile(r"github_pat" + r"_[A-Za-z0-9_]{20,}")),
    ("google_api_key", re.compile(r"AIza" + r"[0-9A-Za-z\-_]{20,}")),
    ("openai_key", re.compile(r"sk-" + r"[A-Za-z0-9]{24,}")),
    ("legacy_ci_tokens", re.compile(r"(?:DEVTO_API_KEY|BAIDU_PUSH_TOKEN)\s*=\s*['\"][^'\"]+['\"]")),
    ("hardcoded_secret_assign", re.compile(r"(?:api_key|api_secret|access_token|private_key)\s*[:=]\s*['\"][A-Za-z0-9_\-\.]{16,}['\"]", re.I)),
]


def pdf_page_count(path: Path) -> int:
    try:
        import pypdf
        return len(pypdf.PdfReader(str(path)).pages)
    except Exception:
        import fitz
        return len(fitz.open(str(path)))


def main():
    failures = []

    # 1. Stub HTML <-> .htaccess 301 parity
    ht_path = ROOT / ".htaccess"
    ht = ht_path.read_text(encoding="utf-8")
    for p in sorted(ROOT.rglob("*.html")):
        rel = p.relative_to(ROOT)
        if rel.parts[0] in SKIP_DIRS:
            continue
        txt = p.read_text(encoding="utf-8", errors="ignore")
        if re.search(r"http-equiv=[\"']refresh[\"']", txt[:4000], re.I) and len(txt) < 6000:
            r = rel.as_posix()
            in_ht = (r.replace(".", r"\.") in ht) or (r.replace("/index.html", "") in ht)
            if not in_ht:
                failures.append(f"[Redirect Parity] Meta-refresh stub missing .htaccess 301 rule: /{r}")

    # 2. .htaccess & robots.txt security directives
    if "Options -Indexes" not in ht:
        failures.append("[Security] .htaccess missing 'Options -Indexes'")
    for d in ("research", "scripts", "templates", "distribution_packages", "scratch", "emuqi", r"\.github"):
        if d not in ht:
            failures.append(f"[Security] .htaccess 403 block missing '{d}'")
    for hdr in (
        "Strict-Transport-Security",
        "X-Frame-Options",
        "X-Content-Type-Options",
        "Referrer-Policy",
        "Permissions-Policy",
        "Cross-Origin-Opener-Policy",
        "Content-Security-Policy",
        "upgrade-insecure-requests",
        "object-src 'none'",
    ):
        if hdr not in ht:
            failures.append(f"[Security] .htaccess missing security header directive: {hdr}")

    robots = (ROOT / "robots.txt").read_text(encoding="utf-8")
    for path_rule in ("/research/", "/scripts/", "/templates/", "/distribution_packages/", "/scratch/", "/.github/"):
        if f"Disallow: {path_rule}" not in robots:
            failures.append(f"[Robots] robots.txt missing 'Disallow: {path_rule}'")

    # 3. PDF integrity, page counts & broken PDF link check
    for rel_pdf, expected in EXPECTED_PDF_PAGES.items():
        pdf_p = ROOT / rel_pdf
        if not pdf_p.is_file():
            failures.append(f"[PDF] Missing PDF: {rel_pdf}")
            continue
        actual = pdf_page_count(pdf_p)
        if actual != expected:
            failures.append(f"[PDF] {rel_pdf} page count mismatch: expected {expected}, got {actual}")

    brief_p = ROOT / NEW_EN_BRIEF
    if not brief_p.is_file():
        failures.append(f"[PDF] Missing English OEM Brief PDF: {NEW_EN_BRIEF}")
    else:
        brief_pages = pdf_page_count(brief_p)
        if brief_pages < 2:
            failures.append(f"[PDF] {NEW_EN_BRIEF} must have >=2 pages, got {brief_pages}")

    h2report_html = (ROOT / "h2report" / "index.html").read_text(encoding="utf-8")
    for label in ("199 PAGES", "193 PAGES", "169 PAGES", "149 PAGES"):
        if label not in h2report_html:
            failures.append(f"[PDF] h2report/index.html missing expected label {label!r}")

    # Verify every .pdf link in production HTML resolves to a real file on disk
    for p in sorted(ROOT.rglob("*.html")):
        rel = p.relative_to(ROOT)
        if rel.parts[0] in SKIP_DIRS:
            continue
        txt = p.read_text(encoding="utf-8", errors="ignore")
        for href in re.findall(r'href=["\']([^"\']*\.pdf(?:\?[^"\']*)?)["\']', txt, re.I):
            clean = href.split("?", 1)[0].split("#", 1)[0]
            if clean.startswith(("http://", "https://")):
                if "www.emuqi.com/" in clean:
                    clean = "/" + clean.split("www.emuqi.com/", 1)[1]
                else:
                    continue
            target = (ROOT / clean.lstrip("/")) if clean.startswith("/") else (p.parent / clean)
            if not target.resolve().is_file():
                failures.append(f"[PDF Link] Broken PDF link in {rel.as_posix()}: {href}")

    # 4. SSOT regression & dead-domain scan across production files
    for p in sorted(ROOT.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(ROOT)
        if rel.parts[0] in SKIP_DIRS:
            continue
        if p.suffix not in (".html", ".js", ".txt", ".xml"):
            continue
        txt = p.read_text(encoding="utf-8", errors="ignore")
        for label, rx in BANNED_PATTERNS:
            if rx.search(txt):
                failures.append(f"[SSOT Ban:{label}] Forbidden match in {rel.as_posix()}")
        if p.suffix == ".html":
            for tag in re.findall(r'<a\b[^>]*target=["\']_blank["\'][^>]*>', txt, re.I):
                if "noopener" not in tag.lower():
                    failures.append(f"[Security] target=_blank missing noopener in {rel.as_posix()}")

    # 5. Tracked files credential scan
    ls_res = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True)
    if ls_res.returncode == 0:
        for line in ls_res.stdout.splitlines():
            fp = ROOT / line.strip()
            if not fp.is_file() or fp.suffix not in (".py", ".js", ".html", ".yml", ".yaml", ".sh", ".json", ".md", ".txt"):
                continue
            txt = fp.read_text(encoding="utf-8", errors="ignore")
            for label, rx in SECRET_PATTERNS:
                if rx.search(txt):
                    failures.append(f"[Credential:{label}] Potential secret in tracked file {line.strip()}")

    if failures:
        print(f"FAILED: {len(failures)} security/redirect/PDF issue(s):")
        for item in failures:
            print("  -", item)
        sys.exit(1)

    print("PASSED: All security headers, 301 redirect parity, PDF integrity/page counts, SSOT bans, and credential checks passed (0 issues).")


if __name__ == "__main__":
    main()

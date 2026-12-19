#!/usr/bin/env python3
"""Security, Redirect Parity, PDF Integrity, Image Integrity, and SSOT Regression Gate."""
import json
import os
import posixpath
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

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
    ("exposed_phone_tel", re.compile(r"tel:\+?86[-\s]*139[-\s]*6441[-\s]*6725", re.I)),
    ("exposed_phone_jsonld", re.compile(r'"telephone"\s*:\s*"[^"]*139[^"]*6725"', re.I)),
    ("exposed_phone_text", re.compile(r"(?<!wa\.me/)(?<!wa\.me/86)(?:0086|\+?86)?[-\s]*139\s*[-\s]?\s*6\s*[-\s]?\s*441\s*[-\s]?\s*6725")),
    ("broken_wa_placeholder", re.compile(r"__WA_ME_KEEP_")),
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


def detect_image_magic(head: bytes):
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if head.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if len(head) >= 12 and head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "webp"
    if head.startswith(b"GIF8"):
        return "gif"
    low = head.lower()
    if b"<svg" in low or b"<?xml" in low:
        return "svg"
    if head.startswith(b"\x00\x00\x01\x00") or head.startswith(b"\x00\x00\x02\x00"):
        return "ico"
    return "unknown"


def check_all_site_images(tracked: set[str], failures: list[str]) -> None:
    """Verify every local image ref across HTML/CSS/JS/JSON/JSON-LD is tracked in Git (case-sensitive), non-zero, and valid."""
    tracked_lower = {p.lower(): p for p in tracked}
    checked_files: set[str] = set()
    img_ext_rx = re.compile(
        r'["\'(]([^"\'()\s]+\.(?:webp|png|jpe?g|gif|svg|avif|ico))(?:\?[^"\'()\s]*)?["\')]',
        re.I,
    )
    ld_rx = re.compile(r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', re.I | re.S)

    def resolve_local(owner_rel: str, raw_url: str):
        u = raw_url.strip()
        if not u or u.startswith(("data:", "javascript:", "#", "{", "$")):
            return None
        u = u.split("#", 1)[0].split("?", 1)[0]
        if not u:
            return None
        pr = urlparse(u)
        if pr.scheme in ("http", "https"):
            if "emuqi.com" not in pr.netloc:
                return None
            path = unquote(pr.path)
        else:
            if u.startswith("//"):
                return None
            path = unquote(u)
            if not path.startswith("/"):
                parent = posixpath.dirname(owner_rel)
                path = posixpath.normpath("/" + (parent + "/" if parent else "") + path)
        return posixpath.normpath("/" + path.lstrip("/")).lstrip("/")

    def verify_asset(owner_rel: str, kind: str, raw_url: str) -> None:
        path = resolve_local(owner_rel, raw_url)
        if not path:
            return
        if path not in tracked:
            if path.lower() in tracked_lower:
                failures.append(f"[Image Case] {owner_rel} ({kind}): {path} != {tracked_lower[path.lower()]}")
            else:
                failures.append(f"[Image Missing/Untracked] {owner_rel} ({kind}): {raw_url} -> {path}")
            return
        if path in checked_files:
            return
        checked_files.add(path)
        fp = ROOT / path
        if not fp.is_file() or fp.stat().st_size == 0:
            failures.append(f"[Image Empty/Missing] {path}")
            return
        ext = fp.suffix.lower().lstrip(".")
        if ext == "jpeg":
            ext = "jpg"
        if ext in ("png", "jpg", "webp", "gif", "svg"):
            actual = detect_image_magic(fp.read_bytes()[:64])
            if actual != ext:
                failures.append(f"[Image Magic] {path}: extension .{ext} has {actual} bytes")

    def walk_jsonld(obj, owner_rel: str) -> None:
        if isinstance(obj, dict):
            for k, v in obj.items():
                if k in ("image", "logo", "thumbnailUrl", "contentUrl"):
                    if isinstance(v, str):
                        verify_asset(owner_rel, f"jsonld:{k}", v)
                    elif isinstance(v, list):
                        for item in v:
                            if isinstance(item, str):
                                verify_asset(owner_rel, f"jsonld:{k}", item)
                    elif isinstance(v, dict) and isinstance(v.get("url"), str):
                        verify_asset(owner_rel, f"jsonld:{k}", v["url"])
                walk_jsonld(v, owner_rel)
        elif isinstance(obj, list):
            for item in obj:
                walk_jsonld(item, owner_rel)

    for p in sorted(ROOT.rglob("*.html")):
        rel = p.relative_to(ROOT)
        if rel.parts[0] in SKIP_DIRS:
            continue
        rp = rel.as_posix()
        txt = p.read_text(encoding="utf-8", errors="ignore")
        for tag in re.findall(r"<img\b[^>]*>", txt, re.I | re.S):
            ms = re.search(r'\bsrc=(["\'])(.*?)\1', tag, re.I | re.S)
            if ms:
                verify_asset(rp, "img_src", ms.group(2))
            mss = re.search(r'\bsrcset=(["\'])(.*?)\1', tag, re.I | re.S)
            if mss:
                for part in mss.group(2).split(","):
                    tok = part.strip().split()
                    if tok:
                        verify_asset(rp, "img_srcset", tok[0])
        for tag in re.findall(r"<source\b[^>]*>", txt, re.I | re.S):
            mss = re.search(r'\bsrcset=(["\'])(.*?)\1', tag, re.I | re.S)
            if mss:
                for part in mss.group(2).split(","):
                    tok = part.strip().split()
                    if tok:
                        verify_asset(rp, "source_srcset", tok[0])
        for u in re.findall(r'url\(\s*["\']?([^"\')]+)["\']?\s*\)', txt, re.I):
            if any(ext in u.lower() for ext in (".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg")):
                verify_asset(rp, "css_url", u)
        for tag in re.findall(r"<meta\b[^>]*>", txt, re.I):
            if re.search(r'(?:property|name)=["\'](?:og:image|twitter:image)["\']', tag, re.I):
                mc = re.search(r'content=(["\'])(.*?)\1', tag, re.I)
                if mc:
                    verify_asset(rp, "og_image", mc.group(2))
        for jm in ld_rx.finditer(txt):
            try:
                walk_jsonld(json.loads(jm.group(1)), rp)
            except Exception:
                pass

    for ext in ("*.css", "*.js", "*.json"):
        for p in sorted(ROOT.rglob(ext)):
            rel = p.relative_to(ROOT)
            if rel.parts[0] in SKIP_DIRS:
                continue
            rp = rel.as_posix()
            txt = p.read_text(encoding="utf-8", errors="ignore")
            for m in img_ext_rx.finditer(txt):
                verify_asset(rp, f"{ext[2:]}_ref", m.group(1))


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

    # 5. Tracked files credential scan & full-site image integrity gate
    ls_res = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True)
    if ls_res.returncode == 0:
        tracked = {line.strip() for line in ls_res.stdout.splitlines() if line.strip()}
        for line in tracked:
            fp = ROOT / line
            if not fp.is_file() or fp.suffix not in (".py", ".js", ".html", ".yml", ".yaml", ".sh", ".json", ".md", ".txt"):
                continue
            txt = fp.read_text(encoding="utf-8", errors="ignore")
            for label, rx in SECRET_PATTERNS:
                if rx.search(txt):
                    failures.append(f"[Credential:{label}] Potential secret in tracked file {line}")
        check_all_site_images(tracked, failures)

    # 6. Cloudflare Workers Static Assets config & worker parity
    wrangler_path = ROOT / "wrangler.jsonc"
    worker_path = ROOT / "scripts" / "cf_worker.js"
    if not wrangler_path.is_file():
        failures.append("[CF Workers] Missing wrangler.jsonc")
    else:
        raw_jsonc = re.sub(r"^\s*//.*$", "", wrangler_path.read_text(encoding="utf-8"), flags=re.M)
        try:
            wrangler = json.loads(raw_jsonc)
        except Exception as exc:
            failures.append(f"[CF Workers] Invalid wrangler.jsonc: {exc}")
            wrangler = {}
        assets = wrangler.get("assets", {})
        if assets.get("html_handling") != "none":
            failures.append(f"[CF Workers] assets.html_handling must be 'none', got {assets.get('html_handling')!r}")
        if assets.get("run_worker_first") is not True and assets.get("not_found_handling") != "none":
            failures.append(
                "[CF Workers] assets.not_found_handling must be 'none' when html_handling='none' "
                "(otherwise Cloudflare intercepts Sec-Fetch-Mode: navigate on / and /dir/ as 404 before cf_worker.js runs)"
            )
    if not worker_path.is_file():
        failures.append("[CF Workers] Missing scripts/cf_worker.js")
    else:
        w_txt = worker_path.read_text(encoding="utf-8")
        if "idxResp.status === 200" in w_txt:
            failures.append("[CF Workers] cf_worker.js must check idxResp.status !== 404 (not === 200) so 304 Not Modified passes through")
        if '"/404.html"' not in w_txt:
            failures.append("[CF Workers] cf_worker.js missing custom /404.html fallback")
        if "request.method" not in w_txt:
            failures.append("[CF Workers] cf_worker.js missing GET/HEAD method guard")

    # 7. Favicon, deep 404 root-relative paths, sitemap vs _redirects, and _headers cache isolation
    ico_path = ROOT / "favicon.ico"
    if not ico_path.is_file() or ico_path.read_bytes()[:4] != b"\x00\x00\x01\x00":
        failures.append("[Favicon] Missing or invalid ROOT /favicon.ico")

    not_found_path = ROOT / "404.html"
    if not_found_path.is_file():
        nf_txt = not_found_path.read_text(encoding="utf-8", errors="ignore")
        for m in re.finditer(r'(?:href|src)=(["\'])(.*?)\1', nf_txt, re.I):
            val = m.group(2).strip()
            if not val or val.startswith(("/", "http://", "https://", "#", "mailto:", "tel:", "data:")):
                continue
            failures.append(f"[404 Relative Ref] 404.html has non-root-relative path {val!r} (breaks on /subdir/404)")

    redir_path = ROOT / "_redirects"
    sm_path = ROOT / "sitemap.xml"
    if redir_path.is_file() and sm_path.is_file():
        redir_srcs = {
            line.strip().split()[0]
            for line in redir_path.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.strip().startswith("#")
        }
        for loc in re.findall(r"<loc>\s*(.*?)\s*</loc>", sm_path.read_text(encoding="utf-8")):
            p = urlparse(loc).path
            if p in redir_srcs:
                failures.append(f"[Sitemap 301] sitemap.xml contains redirected URL {loc!r}")

    hdr_path = ROOT / "_headers"
    if hdr_path.is_file():
        hdr_txt = hdr_path.read_text(encoding="utf-8")
        if "! Cache-Control" not in hdr_txt:
            failures.append("[Headers] _headers missing '! Cache-Control' detach under /assets/downloads/*")

    if failures:
        print(f"FAILED: {len(failures)} security/redirect/PDF/image issue(s):")
        for item in failures:
            print("  -", item)
        sys.exit(1)

    print("PASSED: All security headers, 301 redirect parity, PDF integrity, full-site images, SSOT bans, and credential checks passed (0 issues).")


if __name__ == "__main__":
    main()

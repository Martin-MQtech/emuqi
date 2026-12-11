#!/usr/bin/env python3
"""Post-deploy live edge verification simulating real Chrome browser navigation & revalidation."""
import argparse
import base64
import concurrent.futures
import os
import struct
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CHROME_NAV_HEADERS = [
    ("Accept", "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8"),
    ("Accept-Encoding", "gzip, deflate"),
    ("Sec-Fetch-Dest", "document"),
    ("Sec-Fetch-Mode", "navigate"),
    ("Sec-Fetch-Site", "none"),
    ("Sec-Fetch-User", "?1"),
    ("Upgrade-Insecure-Requests", "1"),
]

_IV = [
    0x6A09E667, 0xBB67AE85, 0x3C6EF372, 0xA54FF53A,
    0x510E527F, 0x9B05688C, 0x1F83D9AB, 0x5BE0CD19,
]
_MSG_PERM = [2, 6, 3, 10, 7, 0, 4, 13, 1, 11, 12, 5, 9, 14, 15, 8]
_CHUNK_START, _CHUNK_END, _PARENT, _ROOT_FLAG = 1, 2, 4, 8


def _rotr(x: int, n: int) -> int:
    return ((x >> n) | (x << (32 - n))) & 0xFFFFFFFF


def _g(s, a, b, c, d, mx, my):
    s[a] = (s[a] + s[b] + mx) & 0xFFFFFFFF
    s[d] = _rotr(s[d] ^ s[a], 16)
    s[c] = (s[c] + s[d]) & 0xFFFFFFFF
    s[b] = _rotr(s[b] ^ s[c], 12)
    s[a] = (s[a] + s[b] + my) & 0xFFFFFFFF
    s[d] = _rotr(s[d] ^ s[a], 8)
    s[c] = (s[c] + s[d]) & 0xFFFFFFFF
    s[b] = _rotr(s[b] ^ s[c], 7)


def _compress(cv, block: bytes, counter: int, block_len: int, flags: int):
    m = list(struct.unpack("<16I", block.ljust(64, b"\x00")))
    s = list(cv) + _IV[:4] + [counter & 0xFFFFFFFF, counter >> 32, block_len, flags]
    for r in range(7):
        _g(s, 0, 4, 8, 12, m[0], m[1])
        _g(s, 1, 5, 9, 13, m[2], m[3])
        _g(s, 2, 6, 10, 14, m[4], m[5])
        _g(s, 3, 7, 11, 15, m[6], m[7])
        _g(s, 0, 5, 10, 15, m[8], m[9])
        _g(s, 1, 6, 11, 12, m[10], m[11])
        _g(s, 2, 7, 8, 13, m[12], m[13])
        _g(s, 3, 4, 9, 14, m[14], m[15])
        if r < 6:
            m = [m[i] for i in _MSG_PERM]
    return [(s[i] ^ s[i + 8]) & 0xFFFFFFFF for i in range(8)]


def blake3_hex(data: bytes) -> str:
    def chunk_cv(chunk: bytes, idx: int, is_root: bool):
        cv = list(_IV)
        n = max(1, (len(chunk) + 63) // 64)
        for i in range(n):
            blk = chunk[i * 64 : (i + 1) * 64]
            fl = (
                (_CHUNK_START if i == 0 else 0)
                | (_CHUNK_END if i == n - 1 else 0)
                | (_ROOT_FLAG if is_root and i == n - 1 else 0)
            )
            cv = _compress(cv, blk, idx, len(blk), fl)
        return cv

    chunks = [data[i : i + 1024] for i in range(0, len(data), 1024)] or [b""]
    if len(chunks) == 1:
        return struct.pack("<8I", *chunk_cv(chunks[0], 0, True)).hex()
    stack = []
    for idx, ch in enumerate(chunks):
        cv = chunk_cv(ch, idx, False)
        total = idx + 1
        while total & 1 == 0:
            left = stack.pop()
            blk = struct.pack("<8I8I", *left, *cv)
            is_last = idx == len(chunks) - 1 and not stack
            cv = _compress(_IV, blk, 0, 64, _PARENT | (_ROOT_FLAG if is_last else 0))
            total >>= 1
        stack.append(cv)
    while len(stack) > 1:
        right = stack.pop()
        left = stack.pop()
        blk = struct.pack("<8I8I", *left, *right)
        cv = _compress(_IV, blk, 0, 64, _PARENT | (_ROOT_FLAG if not stack else 0))
        stack.append(cv)
    return struct.pack("<8I", *stack[0]).hex()


def cf_asset_etag(file_path: Path) -> str:
    raw = file_path.read_bytes()
    ext = file_path.suffix.lstrip(".")
    payload = (base64.b64encode(raw).decode("ascii") + ext).encode("utf-8")
    return blake3_hex(payload)[:32]


def curl_fetch(url: str, method: str = "GET", headers=None, follow: bool = False):
    with tempfile.NamedTemporaryFile(delete=False) as hdr_tmp, tempfile.NamedTemporaryFile(delete=False) as body_tmp:
        hdr_path, body_path = hdr_tmp.name, body_tmp.name
    try:
        cmd = [
            "curl", "-sS", "--compressed",
            "-X", method,
            "-D", hdr_path,
            "-o", body_path,
            "--max-time", "20",
        ]
        if follow:
            cmd.append("-L")
        for k, v in (headers or []):
            cmd.extend(["-H", f"{k}: {v}"])
        cmd.append(url)
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(f"curl failed ({res.returncode}) for {url}: {res.stderr.strip()}")
        raw_hdrs = Path(hdr_path).read_text(encoding="utf-8", errors="ignore")
        blocks = [b.strip() for b in raw_hdrs.replace("\r\n", "\n").split("\n\n") if b.strip()]
        # Skip proxy CONNECT blocks if present; take the last HTTP response block.
        http_blocks = [b for b in blocks if b.startswith("HTTP/") and "Connection established" not in b.splitlines()[0]]
        last_block = http_blocks[-1] if http_blocks else (blocks[-1] if blocks else "")
        lines = last_block.splitlines()
        status = int(lines[0].split()[1]) if lines and len(lines[0].split()) >= 2 else 0
        hdr_map = {}
        for line in lines[1:]:
            if ":" in line:
                k, v = line.split(":", 1)
                hdr_map[k.strip().lower()] = v.strip()
        body = Path(body_path).read_text(encoding="utf-8", errors="ignore")
        return status, hdr_map, body
    finally:
        for p in (hdr_path, body_path):
            try:
                os.unlink(p)
            except OSError:
                pass


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="https://www.emuqi.com")
    parser.add_argument("--full-sitemap", action="store_true", help="Also verify every <loc> in sitemap.xml returns 200")
    args = parser.parse_args()
    base = args.base_url.rstrip("/")

    failures = []

    # 1. Directory URLs with real Chrome navigation headers
    for path in [
        "/",
        "/zh/",
        "/blog/",
        "/zh/blog/",
        "/h2-wellness-hub/",
        "/h2-wellness-hub/zh/",
        "/h2report/",
        "/certificates/",
    ]:
        status, _, body = curl_fetch(f"{base}{path}", headers=CHROME_NAV_HEADERS)
        if status != 200 or "<title>" not in body or "Page Not Found (404)" in body:
            failures.append(f"[1.Dir] {path}: expected 200 real page, got status={status}")

    # 2. Bare directory URLs -> 301 trailing slash -> 200
    for path in ["/zh", "/blog", "/h2-wellness-hub", "/certificates"]:
        status, hdrs, _ = curl_fetch(f"{base}{path}", headers=CHROME_NAV_HEADERS)
        loc = hdrs.get("location", "")
        if status != 301 or not loc.endswith(f"{path}/"):
            failures.append(f"[2.BareDir] {path}: expected 301 -> {path}/, got status={status} location={loc!r}")
        else:
            f_status, _, f_body = curl_fetch(f"{base}{path}", headers=CHROME_NAV_HEADERS, follow=True)
            if f_status != 200 or "<title>" not in f_body:
                failures.append(f"[2.BareDirFollow] {path}: final status={f_status}")

    # 3. Exact .html URLs -> direct 200 (zero .html stripping)
    for path in [
        "/index.html",
        "/contact-mqtech-hydrogen-health.html",
        "/blog/global-hydrogen-sheet-masks-three-b2b-solutions-en.html",
    ]:
        status, hdrs, _ = curl_fetch(f"{base}{path}", headers=CHROME_NAV_HEADERS)
        if status != 200 or "location" in hdrs:
            failures.append(f"[3.ExactHtml] {path}: expected direct 200, got status={status} loc={hdrs.get('location')!r}")

    # 4. _redirects rules -> 301 -> 200
    for src, dst in [("/hub.html", "/h2-wellness-hub/"), ("/h2report", "/h2report/")]:
        status, hdrs, _ = curl_fetch(f"{base}{src}", headers=CHROME_NAV_HEADERS)
        loc = hdrs.get("location", "")
        if status != 301 or not loc.endswith(dst):
            failures.append(f"[4.Redirects] {src}: expected 301 -> {dst}, got status={status} loc={loc!r}")
        else:
            f_status, _, f_body = curl_fetch(f"{base}{src}", headers=CHROME_NAV_HEADERS, follow=True)
            if f_status != 200 or "<title>" not in f_body:
                failures.append(f"[4.RedirectsFollow] {src}: final status={f_status}")

    # 5. Conditional revalidation (If-None-Match) on / with Chrome nav headers -> 304 (not 404)
    index_etag = cf_asset_etag(ROOT / "index.html")
    for etag_hdr in [f'"{index_etag}"', f'W/"{index_etag}"']:
        status, _, _ = curl_fetch(
            f"{base}/",
            headers=CHROME_NAV_HEADERS + [("If-None-Match", etag_hdr)],
        )
        if status != 304:
            failures.append(f"[5.304] / with If-None-Match={etag_hdr}: expected 304, got {status}")

    # 6. Custom 404 page & security headers
    status, hdrs, body = curl_fetch(f"{base}/nonexistent-edge-probe-404", headers=CHROME_NAV_HEADERS)
    if status != 404 or "Page Not Found" not in body:
        failures.append(f"[6.404] /nonexistent-edge-probe-404: expected custom 404, got status={status}")
    for req_hdr in ("strict-transport-security", "content-security-policy"):
        if req_hdr not in hdrs:
            failures.append(f"[6.Headers] Missing {req_hdr} on 404 response")

    # 7. Internal files/directories must not be exposed
    for internal in ["/research/seo-geo-audit-2026-11-04/REPORT.md", "/scripts/cf_worker.js", "/wrangler.jsonc"]:
        status, _, _ = curl_fetch(f"{base}{internal}", headers=CHROME_NAV_HEADERS)
        if status not in (403, 404):
            failures.append(f"[7.Isolation] {internal}: expected 403/404, got {status}")

    # 8. Non-GET/HEAD -> 405 (not 500)
    status, _, _ = curl_fetch(f"{base}/", method="POST", headers=CHROME_NAV_HEADERS)
    if status != 405:
        failures.append(f"[8.Method] POST /: expected 405, got {status}")

    # 9. /favicon.ico -> 200
    status, _, _ = curl_fetch(f"{base}/favicon.ico", headers=CHROME_NAV_HEADERS)
    if status != 200:
        failures.append(f"[9.Favicon] /favicon.ico: expected 200, got {status}")

    # 10. Deep 404 page uses root-relative asset/link paths
    status, _, body = curl_fetch(f"{base}/blog/nonexistent-deep-404-test", headers=CHROME_NAV_HEADERS)
    if status != 404 or 'href="/style.css' not in body or 'src="/assets/images/logo.jpg' not in body:
        failures.append(f"[10.Deep404] /blog/nonexistent-deep-404-test: missing 404 or root-relative assets (status={status})")

    # 11. Cache-Control headers on versioned CSS & PDF downloads
    status, hdrs, _ = curl_fetch(f"{base}/style.css")
    cc_css = hdrs.get("cache-control", "")
    if status != 200 or "max-age=2592000" not in cc_css:
        failures.append(f"[11.CssCache] /style.css: expected max-age=2592000, got status={status} cc={cc_css!r}")

    status, hdrs, _ = curl_fetch(f"{base}/assets/downloads/MUQI-Solid-State-Hydrogen-OEM-Technical-Brief-EN.pdf")
    cc_pdf = hdrs.get("cache-control", "")
    if status != 200 or "max-age=86400" not in cc_pdf or "immutable" in cc_pdf:
        failures.append(f"[11.PdfCache] PDF cache-control invalid: status={status} cc={cc_pdf!r}")

    # 12. Optional full sitemap verification with Chrome navigation headers
    sitemap_count = 0
    if args.full_sitemap:
        tree = ET.parse(ROOT / "sitemap.xml")
        urls = [el.text.strip() for el in tree.getroot().iter() if el.tag.endswith("loc") and el.text]
        sitemap_count = len(urls)

        def check_sm(u):
            st, _, _ = curl_fetch(u, headers=CHROME_NAV_HEADERS)
            return u, st

        with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
            for u, st in ex.map(check_sm, urls):
                if st != 200:
                    failures.append(f"[12.Sitemap] {u}: expected 200, got {st}")

    if failures:
        print(f"FAILED: {len(failures)} live edge check(s) failed against {base}:", file=sys.stderr)
        for item in failures:
            print("  -", item, file=sys.stderr)
        sys.exit(1)

    extra = f" + {sitemap_count}/{sitemap_count} sitemap URLs" if args.full_sitemap else ""
    print(f"PASSED: All 11 live edge verification groups{extra} passed against {base} (ETag={index_etag}).")


if __name__ == "__main__":
    main()

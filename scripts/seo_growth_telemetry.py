#!/usr/bin/env python3
"""Deterministic SEO / GEO / AEO Growth Telemetry & Experiment Baseline Engine."""
import argparse
import json
import posixpath
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {
    ".git", ".github", "research", "scripts", "templates",
    "scratch", "distribution_packages", "node_modules", "emuqi",
}
CORE_MONEY_PAGES = [
    "/hydrogen-generate-ceramic-ball.html",
    "/maca-kdf-antibacterial-ceramic-ball.html",
    "/mph-condensate-neutralizer.html",
    "/product-functional-ceramic-materials.html",
    "/hydrogen-health-application.html",
    "/solid-state-hydrogen-vs-pem-electrolysis.html",
    "/solid-state-hydrogen-water-media.html",
    "/buyer-benchmark.html",
    "/dosage-calculator.html",
    "/certificates",
    "/facts",
    "/h2report",
    "/contact-mqtech-hydrogen-health.html",
    "/hydrogen-water-bottle-or-hydrogen-health.html",
    "/hydrogen-healthhydrogen-foot-bath-tablet.html",
    "/hydrogen-healthhydrogen-water-filter-cartridge.html",
    "/hydrogen-healthceramic-hydrogen-tablet.html",
    "/hydrogen-health-hydrogen-alkaline-water-sachet.html",
    "/solutions-hydrogen-agriculture.html",
]


def collect_snapshot():
    sm_txt = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
    sm_urls = re.findall(r"<loc>(.*?)</loc>", sm_txt)
    cats = Counter()
    sm_langs = Counter()
    for u in sm_urls:
        p = urlparse(u).path
        is_zh = p.startswith("/zh/") or "/zh/" in p
        sm_langs["zh" if is_zh else "en"] += 1
        if p in ("/", "/zh/"):
            cats["homepage"] += 1
        elif "/blog/" in p:
            cats["blog_zh" if is_zh else "blog_en"] += 1
        elif "/h2-wellness-hub/" in p:
            if "/cases/" in p:
                cats["hub_case"] += 1
            elif "/tags/" in p:
                cats["hub_tag"] += 1
            else:
                cats["hub_core"] += 1
        elif "/solutions-hydrogen-agriculture" in p:
            cats["agriculture"] += 1
        elif "/h2report" in p:
            cats["h2report"] += 1
        elif "/facts" in p:
            cats["facts"] += 1
        elif "/certificates" in p:
            cats["certificates"] += 1
        elif any(k in p for k in ("ceramic", "neutralizer", "bottle", "sachet", "tablet", "cartridge", "application", "store")):
            cats["product_oem"] += 1
        else:
            cats["other_core"] += 1

    inlinks = Counter()
    schemas = Counter()
    en_thin, zh_thin = [], []
    en_total = zh_total = 0
    en_direct_answer = zh_direct_answer = 0
    en_faq = zh_faq = 0
    forms_count = pdf_pages_count = table_pages_count = 0

    for p in sorted(ROOT.rglob("*.html")):
        rel = p.relative_to(ROOT)
        if rel.parts[0] in SKIP_DIRS:
            continue
        if p.name.startswith(("404", "baidu_verify", "ByteDanceVerify", "sogousiteverification")):
            continue
        txt = p.read_text(encoding="utf-8", errors="ignore")
        if re.search(r"http-equiv=[\"']refresh[\"']", txt[:4000], re.I) and len(txt) < 6000:
            continue

        rp = "/" + (rel.as_posix()[:-10] if rel.as_posix().endswith("index.html") else rel.as_posix())
        rp = rp.rstrip("/") or "/"
        is_zh = rp.startswith("/zh/") or rp == "/zh" or "/zh/" in rp

        body = re.search(r"<main\b[^>]*>(.*?)</main>", txt, re.S | re.I)
        chunk = body.group(1) if body else re.sub(r"<header.*?</header>|<footer.*?</footer>", "", txt, flags=re.S | re.I)
        vis = re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", chunk, flags=re.S | re.I)
        vis = re.sub(r"\s+", " ", vis).strip()

        has_tldr = bool(re.search(r"id=[\"']direct-answer[\"']|class=[\"'][^\"']*tl-dr", txt, re.I))
        has_faq = "FAQPage" in txt

        if is_zh:
            zh_total += 1
            if has_tldr:
                zh_direct_answer += 1
            if has_faq:
                zh_faq += 1
            cjk = len(re.findall(r"[\u4e00-\u9fff]", vis))
            if cjk < 400:
                zh_thin.append({"path": rel.as_posix(), "cjk_chars": cjk})
        else:
            en_total += 1
            if has_tldr:
                en_direct_answer += 1
            if has_faq:
                en_faq += 1
            wc = len(vis.split())
            if wc < 350:
                en_thin.append({"path": rel.as_posix(), "words": wc})

        if "<form" in txt.lower():
            forms_count += 1
        if ".pdf" in txt.lower():
            pdf_pages_count += 1
        if "<table" in txt.lower():
            table_pages_count += 1

        for m in re.findall(r"<script[^>]*type=[\"']application/ld\+json[\"'][^>]*>(.*?)</script>", txt, re.S | re.I):
            for t in re.findall(r'"@type"\s*:\s*"([^"]+)"', m):
                schemas[t] += 1

        seen = set()
        for href in re.findall(r"href=[\"']([^\"'#?]+)", txt, re.I):
            if href.startswith(("mailto:", "tel:", "javascript:", "data:")):
                continue
            pr = urlparse(href)
            if pr.scheme in ("http", "https"):
                if "emuqi.com" not in pr.netloc:
                    continue
                path = pr.path or "/"
            else:
                path = href if href.startswith("/") else posixpath.normpath("/" + rel.parent.as_posix() + "/" + href)
            path = posixpath.normpath(path)
            if path.endswith("/index.html"):
                path = path[:-10] or "/"
            path = path.rstrip("/") or "/"
            seen.add(path)
        for t in seen:
            if t != rp:
                inlinks[t] += 1

    core_inlinks = {m: inlinks[m] for m in CORE_MONEY_PAGES}
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "sitemap_urls": len(sm_urls),
        "sitemap_langs": dict(sm_langs),
        "sitemap_categories": dict(cats),
        "real_pages": {"total": en_total + zh_total, "en": en_total, "zh": zh_total},
        "thin_pages": {
            "en_lt_350w_count": len(en_thin),
            "zh_lt_400c_count": len(zh_thin),
            "en_sample": sorted(en_thin, key=lambda x: x["words"])[:10],
            "zh_sample": sorted(zh_thin, key=lambda x: x["cjk_chars"])[:10],
        },
        "aeo_geo_coverage": {
            "en_direct_answer_pct": round(100.0 * en_direct_answer / max(1, en_total), 1),
            "zh_direct_answer_pct": round(100.0 * zh_direct_answer / max(1, zh_total), 1),
            "en_faq_pct": round(100.0 * en_faq / max(1, en_total), 1),
            "zh_faq_pct": round(100.0 * zh_faq / max(1, zh_total), 1),
            "forms_pages": forms_count,
            "pdf_pages": pdf_pages_count,
            "table_pages": table_pages_count,
        },
        "schemas": {
            k: schemas[k]
            for k in (
                "Product", "Offer", "AggregateOffer", "FAQPage", "Dataset",
                "WebApplication", "SpeakableSpecification", "DefinedTermSet",
                "VideoObject", "HowTo", "TechArticle", "Report",
            )
        },
        "core_inlinks": core_inlinks,
    }


def main():
    parser = argparse.ArgumentParser(description="MUQI SEO/GEO/AEO telemetry scorecard")
    parser.add_argument("--save", help="Save JSON snapshot to path (relative to repo root)")
    parser.add_argument("--compare", help="Compare against a baseline JSON snapshot")
    args = parser.parse_args()

    snap = collect_snapshot()
    print("=== MUQI SEO / GEO / AEO GROWTH TELEMETRY ===")
    print(f"Sitemap URLs: {snap['sitemap_urls']} ({snap['sitemap_langs']})")
    print(f"Real Pages:   {snap['real_pages']['total']} (EN={snap['real_pages']['en']}, ZH={snap['real_pages']['zh']})")
    print(f"Thin Pages:   EN(<350w)={snap['thin_pages']['en_lt_350w_count']}, ZH(<400c)={snap['thin_pages']['zh_lt_400c_count']}")
    aeo = snap["aeo_geo_coverage"]
    print(f"AEO/GEO:      EN DirectAnswer={aeo['en_direct_answer_pct']}% | ZH DirectAnswer={aeo['zh_direct_answer_pct']}% | EN FAQ={aeo['en_faq_pct']}% | ZH FAQ={aeo['zh_faq_pct']}%")
    print(f"Conversion:   Forms={aeo['forms_pages']} pages | PDF-links={aeo['pdf_pages']} pages | Tables={aeo['table_pages']} pages")
    print(f"Schemas:      {snap['schemas']}")
    print("Core In-links:")
    for k, v in snap["core_inlinks"].items():
        print(f"  {v:4d}  {k}")

    if args.compare:
        base = json.loads((ROOT / args.compare).read_text(encoding="utf-8"))
        print("\n=== DELTA VS BASELINE ===")
        for k in ("en_direct_answer_pct", "en_faq_pct", "pdf_pages", "forms_pages"):
            print(f"  {k}: {base['aeo_geo_coverage'][k]} -> {snap['aeo_geo_coverage'][k]}")
        for k, v in snap["core_inlinks"].items():
            bv = base["core_inlinks"].get(k, 0)
            if v != bv:
                print(f"  inlinks {k}: {bv} -> {v} ({v - bv:+d})")

    if args.save:
        out = ROOT / args.save
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(snap, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"\nSaved telemetry snapshot to {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

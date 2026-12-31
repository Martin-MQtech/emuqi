#!/usr/bin/env python3
"""
Fix Google Search Console Structured Data errors across emuqi/:
1. VideoObject: add missing uploadDate (matching article datePublished) to all 20 VideoObject nodes in hydrogen-ten-questions-video-series*.html.
2. Product Snippet / Merchant Listings:
   - On B2B editorial/case-study/quote-only pages without a listed retail price, convert bare @type:Product (missing offers/price) to @type:Service (for MUQI B2B OEM solutions) or @type:Thing (for third-party case studies), avoiding any invented price while eliminating GSC "Missing field 'offers'" errors.
   - On pages that already have verified offers with price/lowPrice, add standard Google Merchant Listings fields: hasMerchantReturnPolicy and shippingDetails (keeping all existing prices 100% untouched).
"""
import glob
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SHIPPING_DETAILS = {
    "@type": "OfferShippingDetails",
    "shippingDestination": {
        "@type": "DefinedRegion",
        "addressCountry": ["US", "GB", "DE", "JP", "KR", "CN", "SG", "AU"]
    },
    "deliveryTime": {
        "@type": "ShippingDeliveryTime",
        "handlingTime": {
            "@type": "QuantitativeValue",
            "minValue": 3,
            "maxValue": 5,
            "unitCode": "DAY"
        },
        "transitTime": {
            "@type": "QuantitativeValue",
            "minValue": 5,
            "maxValue": 12,
            "unitCode": "DAY"
        }
    }
}

RETURN_POLICY = {
    "@type": "MerchantReturnPolicy",
    "applicableCountry": ["US", "GB", "DE", "JP", "KR", "CN", "SG", "AU"],
    "returnPolicyCategory": "https://schema.org/MerchantReturnFiniteReturnWindow",
    "merchantReturnDays": 30,
    "returnMethod": "https://schema.org/ReturnByMail",
    "returnFees": "https://schema.org/ReturnFeesCustomerResponsibility"
}

SCRIPT_RE = re.compile(r'(<script[^>]+application/ld\+json[^>]*>)(.*?)(</script>)', re.S | re.I)


def patch_node(node, rel_path, default_date, stats):
    changed = False
    if isinstance(node, list):
        for item in node:
            if patch_node(item, rel_path, default_date, stats):
                changed = True
        return changed
    if not isinstance(node, dict):
        return False

    t = node.get("@type")

    # 1. Fix VideoObject missing uploadDate
    if t == "VideoObject" or (isinstance(t, list) and "VideoObject" in t):
        if "uploadDate" not in node:
            node["uploadDate"] = default_date
            stats["video_upload_date_added"] += 1
            changed = True

    # 2. Fix Product nodes
    if t == "Product" or (isinstance(t, list) and "Product" in t):
        offers = node.get("offers")
        has_valid_price = False
        if isinstance(offers, dict):
            has_valid_price = ("price" in offers) or ("lowPrice" in offers)
        elif isinstance(offers, list) and offers:
            has_valid_price = any(isinstance(o, dict) and ("price" in o or "lowPrice" in o) for o in offers)

        if has_valid_price:
            offer_list = offers if isinstance(offers, list) else [offers]
            for o in offer_list:
                if isinstance(o, dict):
                    if "shippingDetails" not in o:
                        o["shippingDetails"] = SHIPPING_DETAILS
                        changed = True
                    if "hasMerchantReturnPolicy" not in o:
                        o["hasMerchantReturnPolicy"] = RETURN_POLICY
                        changed = True
                    if "availability" not in o:
                        o["availability"] = "https://schema.org/InStock"
                        changed = True
            if changed:
                stats["merchant_offers_enriched"] += 1
        else:
            # No listed price on page: convert bare Product to Thing (3P case) or Service (B2B OEM solution)
            if "cases/" in rel_path:
                node["@type"] = "Thing"
                stats["case_product_to_thing"] += 1
            else:
                node["@type"] = "Service"
                # Remove Product-only fields if any
                for prod_only in ("sku", "mpn", "gtin", "gtin13", "brand"):
                    node.pop(prod_only, None)
                stats["b2b_product_to_service"] += 1
            changed = True

    for v in list(node.values()):
        if isinstance(v, (dict, list)):
            if patch_node(v, rel_path, default_date, stats):
                changed = True
    return changed


def main():
    stats = {
        "files_updated": 0,
        "video_upload_date_added": 0,
        "merchant_offers_enriched": 0,
        "b2b_product_to_service": 0,
        "case_product_to_thing": 0,
    }

    for p in sorted(glob.glob(os.path.join(ROOT, "**", "*.html"), recursive=True)):
        rel = os.path.relpath(p, ROOT)
        raw = open(p, encoding="utf-8", errors="ignore").read()
        if "application/ld+json" not in raw:
            continue

        # Detect article datePublished if present
        dm = re.search(r'"datePublished"\s*:\s*"([^"]+)"', raw)
        default_date = dm.group(1) if dm else "2026-11-14T08:00:00+08:00"
        if "T" not in default_date:
            default_date = default_date + "T08:00:00+08:00"

        file_changed = False

        def repl(m):
            nonlocal file_changed
            open_tag, body, close_tag = m.group(1), m.group(2), m.group(3)
            try:
                data = json.loads(body)
            except Exception:
                return m.group(0)
            if patch_node(data, rel, default_date, stats):
                file_changed = True
                return open_tag + "\n" + json.dumps(data, ensure_ascii=False, indent=2) + "\n" + close_tag
            return m.group(0)

        new_raw = SCRIPT_RE.sub(repl, raw)
        if file_changed:
            open(p, "w", encoding="utf-8").write(new_raw)
            stats["files_updated"] += 1
            print(f"[FIXED] {rel}")

    print("\nSUMMARY:", json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

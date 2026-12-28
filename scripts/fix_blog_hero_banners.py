#!/usr/bin/env python3
"""
Fix text-over-text blog hero backgrounds across emuqi/blog and emuqi/zh/blog.
- Swaps to verified clean, text-free real photos where available.
- Replaces baked-in text posters/charts/bright-screen backgrounds with a clean executive ambient gradient.
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CLEAN_GRADIENT = (
    "radial-gradient(circle at 82% 24%, rgba(56, 189, 248, 0.18) 0%, transparent 45%), "
    "radial-gradient(circle at 18% 85%, rgba(244, 123, 32, 0.14) 0%, transparent 42%), "
    "linear-gradient(135deg, #071224 0%, #0f2547 55%, #0a1628 100%)"
)

# 1. Exact clean photo swaps: (relative_html_path, old_img_substr, new_clean_url)
PHOTO_SWAPS = [
    (
        "zh/blog/solid-state-hydrogen-foot-spa-consumables.html",
        "hero-foot-spa-consumables-w1600.webp",
        "/assets/images/blog/foot-spa/hero-foot-spa-concept-en-w1600.webp",
    ),
    (
        "blog/hydrogen-water-plant-protein-green-modification-en.html",
        "hero-research-paper-w1600.webp",
        "/assets/images/blog/hydrogen-water-protein/cover-plant-protein-hrw.webp",
    ),
    (
        "zh/blog/hydrogen-water-plant-protein-green-modification.html",
        "hero-research-paper-w1600.webp",
        "/assets/images/blog/hydrogen-water-protein/cover-plant-protein-hrw.webp",
    ),
    (
        "blog/uk-hydrogen-mask.html",
        "uk-hydrogen-mask-w1600.webp",
        "/assets/images/blog/covers/hydrogen-face-mask-w1600.webp",
    ),
    (
        "zh/blog/uk-hydrogen-mask.html",
        "uk-hydrogen-mask-w1600.webp",
        "/assets/images/blog/covers/hydrogen-face-mask-w1600.webp",
    ),
    (
        "blog/standards-ip-synergy-functional-ceramics-hydrogen-platform-en.html",
        "standards-ip-platform/hero-w1600.webp",
        "/assets/images/blog/standards-ip-platform/fig05_dean_zhu_guidance.webp",
    ),
    (
        "zh/blog/standards-ip-synergy-functional-ceramics-hydrogen-platform.html",
        "standards-ip-platform/hero-w1600.webp",
        "/assets/images/blog/standards-ip-platform/fig05_dean_zhu_guidance.webp",
    ),
    (
        "blog/sac-tc621-national-antimicrobial-standard-committee-en.html",
        "sac-tc621-meeting-cas-w1600.webp",
        "/assets/images/blog/sac-tc621/sac-tc621-lab-patents.webp",
    ),
    (
        "zh/blog/sac-tc621-national-antimicrobial-standard-committee.html",
        "sac-tc621-meeting-cas-w1600.webp",
        "/assets/images/blog/sac-tc621/sac-tc621-lab-patents.webp",
    ),
]

# 2. Poster / chart / text-heavy backgrounds -> remove url(...) and use clean executive gradient
GRADIENT_ONLY = [
    ("blog/ai-2027-time-displacement-elad-gil-factory-floor-en.html", "ai-2027-time-displacement/cover-en.webp"),
    ("zh/blog/ai-2027-time-displacement-elad-gil-factory-floor.html", "ai-2027-time-displacement/cover-zh.webp"),
    ("blog/ai-agent-huawei-mate20-harmonyos4-zero-root-google-stack-en.html", "ai-agent-huawei-mate20/cover-hero-en.webp"),
    ("zh/blog/ai-agent-huawei-mate20-harmonyos4-zero-root-google-stack.html", "ai-agent-huawei-mate20/cover-hero.webp"),
    ("blog/first-principles-ai-agent-cross-domain-breakthroughs-en.html", "first-principles-ai-agent/cover-en.webp"),
    ("zh/blog/first-principles-ai-agent-cross-domain-breakthroughs.html", "first-principles-ai-agent/cover-zh.webp"),
    ("blog/hydrogen-ten-questions-video-series-en.html", "hydrogen-ten-questions/hero-en-1920x1080-w1600.webp"),
    ("zh/blog/hydrogen-ten-questions-video-series.html", "hydrogen-ten-questions/hero-zh-1920x1080-w1600.webp"),
    ("blog/hydrogen-wellness-collection-en.html", "hydrogen-wellness-collection/hero-collection-w1600.webp"),
    ("zh/blog/hydrogen-wellness-collection.html", "hydrogen-wellness-collection/hero-collection-w1600.webp"),
    ("blog/longevity-fundamentals-attia-vs-blueprint-en.html", "longevity-2026/cover_en.webp"),
    ("zh/blog/longevity-fundamentals-attia-vs-blueprint.html", "longevity-2026/cover_zh.webp"),
    ("blog/multi-agent-orchestration-harness-manufacturing-b2b-en.html", "multi-agent-orchestration-harness-manufacturing-b2b/hero-w1600.webp"),
    ("zh/blog/multi-agent-orchestration-harness-manufacturing-b2b.html", "multi-agent-orchestration-harness-manufacturing-b2b/hero-w1600.webp"),
    ("blog/solid-hydrogen-procurement-decision-tree-en.html", "procurement-tree/hero-procurement-decision-tree.webp"),
    ("zh/blog/solid-hydrogen-procurement-decision-tree.html", "procurement-tree/hero-procurement-decision-tree.webp"),
    ("blog/gary-brecka-hydrogen-water-solid-state-breakthrough-en.html", "gary-brecka/gary-brecka-hydrogen-composite-w1600.webp"),
    ("zh/blog/gary-brecka-hydrogen-water-solid-state-breakthrough.html", "gary-brecka/gary-brecka-hydrogen-composite-w1600.webp"),
    ("blog/cjbe-beauty-expo.html", "covers/cjbe-beauty-expo-w1600.webp"),
    ("zh/blog/cjbe-beauty-expo.html", "covers/cjbe-beauty-expo-w1600.webp"),
    ("blog/deepseek-ceramics.html", "covers/deepseek-ceramics-w1600.webp"),
    ("zh/blog/deepseek-ceramics.html", "covers/deepseek-ceramics-w1600.webp"),
    ("blog/solid-hydrogen-dressings.html", "covers/solid-hydrogen-dressings-w1600.webp"),
    ("zh/blog/solid-hydrogen-dressings.html", "covers/solid-hydrogen-dressings-w1600.webp"),
    ("blog/hydrogen-agriculture-papers-to-fields-en.html", "papers-to-fields/hero-papers-to-fields-w1600.webp"),
    ("zh/blog/hydrogen-agriculture-papers-to-fields.html", "papers-to-fields/hero-papers-to-fields-w1600.webp"),
    ("blog/zibo-hydrogen-chamber-2026-dummy", ""),  # placeholder removed below
    ("blog/zibo-hydrogen-industry-chamber-2nd-council-3rd-session-2027-roadmap-en.html", "zibo-hydrogen-chamber-2026/hero-w1600.webp"),
    ("zh/blog/zibo-hydrogen-industry-chamber-2nd-council-3rd-session-2027-roadmap.html", "zibo-hydrogen-chamber-2026/hero-w1600.webp"),
    ("blog/hydrogen-industry-standardization-metrology-quality-symposium-en.html", "standards-symposium/hero-standardization-symposium.webp"),
    ("zh/blog/hydrogen-industry-standardization-metrology-quality-symposium.html", "standards-symposium/hero-standardization-symposium.webp"),
]


def main():
    swapped = 0
    gradiented = 0
    missed = []

    # 1. Clean photo swaps
    for rel, old_sub, new_url in PHOTO_SWAPS:
        p = os.path.join(ROOT, rel)
        assert os.path.isfile(os.path.join(ROOT, new_url.lstrip("/"))), f"Missing target image {new_url}"
        s = open(p, encoding="utf-8").read()
        pat = re.compile(r"url\((['\"])([^'\"]*" + re.escape(old_sub) + r")\1\)", re.I)
        new_s, n = pat.subn(f"url('{new_url}')", s)
        if n > 0:
            open(p, "w", encoding="utf-8").write(new_s)
            swapped += 1
            print(f"[PHOTO SWAP x{n}] {rel} -> {new_url}")
        else:
            missed.append((rel, old_sub))

    # 2. Gradient-only replacements (replace the entire CSS background / background-image declaration containing url(...old_sub...))
    for rel, old_sub in GRADIENT_ONLY:
        if not old_sub:
            continue
        p = os.path.join(ROOT, rel)
        if not os.path.isfile(p):
            missed.append((rel, "FILE_NOT_FOUND"))
            continue
        s = open(p, encoding="utf-8").read()
        # Match CSS background / background-image property containing this url(...) up to ';' or '}'
        pat = re.compile(
            r"background(?:-image)?\s*:\s*[^;{}]*url\((['\"])[^'\"]*"
            + re.escape(old_sub)
            + r"\1\)[^;{}]*(?=[;}])",
            re.I | re.S,
        )
        new_s, n = pat.subn(f"background: {CLEAN_GRADIENT}", s)
        if n > 0:
            open(p, "w", encoding="utf-8").write(new_s)
            gradiented += 1
            print(f"[GRADIENT x{n}] {rel}")
        else:
            missed.append((rel, old_sub))

    print(f"\nSUMMARY: photo_swaps={swapped}, gradient_replacements={gradiented}, missed={len(missed)}")
    if missed:
        print("MISSED:", missed)


if __name__ == "__main__":
    main()

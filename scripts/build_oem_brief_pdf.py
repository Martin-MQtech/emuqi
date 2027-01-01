#!/usr/bin/env python3
"""Generate the SSOT-verified English OEM Technical & Compliance Brief PDF."""
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_PDF = ROOT / "assets" / "downloads" / "MUQI-Solid-State-Hydrogen-OEM-Technical-Brief-EN.pdf"

CHROME_PATHS = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "google-chrome",
    "chromium",
]

HTML_DOC = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>MUQI Tech — Solid-State Hydrogen Water Media &amp; Functional Ceramic OEM Technical Brief</title>
<style>
  @page { size: A4; margin: 9mm 11mm 9mm 11mm; }
  * { box-sizing: border-box; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    color: #1e293b;
    margin: 0;
    padding: 0;
    font-size: 8.6pt;
    line-height: 1.38;
  }
  .hero {
    background: linear-gradient(135deg, #0a1628 0%, #172e52 100%);
    color: #ffffff;
    padding: 16px 20px;
    border-radius: 8px;
    border-bottom: 4px solid #f47b20;
    margin-bottom: 12px;
  }
  .hero-kicker {
    font-size: 7.5pt;
    font-weight: 700;
    letter-spacing: 1.6px;
    text-transform: uppercase;
    color: #f47b20;
    margin-bottom: 4px;
  }
  .hero h1 {
    font-size: 15.5pt;
    line-height: 1.2;
    margin: 0 0 6px;
    font-weight: 800;
  }
  .hero p {
    margin: 0;
    font-size: 8.8pt;
    color: #cbd5e1;
  }
  .meta-bar {
    display: flex;
    justify-content: space-between;
    font-size: 7.8pt;
    color: #94a3b8;
    margin-top: 8px;
    padding-top: 6px;
    border-top: 1px solid rgba(255,255,255,0.14);
  }
  h2 {
    font-size: 11pt;
    color: #0a1628;
    margin: 12px 0 6px;
    padding-bottom: 3px;
    border-bottom: 2px solid #f47b20;
    font-weight: 800;
  }
  .kpi-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 8px;
    margin: 8px 0 10px;
  }
  .kpi {
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-left: 3px solid #f47b20;
    border-radius: 6px;
    padding: 8px 10px;
  }
  .kpi-val { font-size: 11.5pt; font-weight: 800; color: #0a1628; }
  .kpi-lbl { font-size: 7.5pt; color: #475569; margin-top: 2px; }
  table {
    width: 100%;
    border-collapse: collapse;
    margin: 6px 0 10px;
    font-size: 8.4pt;
  }
  th {
    background: #0a1628;
    color: #ffffff;
    text-align: left;
    padding: 5px 6px;
    font-weight: 700;
  }
  td {
    padding: 4.5px 6px;
    border-bottom: 1px solid #e2e8f0;
    vertical-align: top;
  }
  tr:nth-child(even) td { background: #f8fafc; }
  .callout {
    background: #fffbeb;
    border: 1px solid #fde68a;
    border-left: 4px solid #f47b20;
    border-radius: 6px;
    padding: 8px 11px;
    font-size: 8.5pt;
    margin: 8px 0;
  }
  .two-col {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px;
    margin-top: 6px;
  }
  .card {
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 6px;
    padding: 9px 11px;
  }
  .card h3 {
    font-size: 9.2pt;
    color: #0a1628;
    margin: 0 0 4px;
    font-weight: 800;
  }
  ul { margin: 4px 0 0; padding-left: 15px; }
  li { margin-bottom: 3px; font-size: 8.4pt; }
  .page-break { page-break-before: always; }
  .footer-box {
    margin-top: 10px;
    background: #0a1628;
    color: #e2e8f0;
    border-radius: 6px;
    padding: 10px 14px;
    font-size: 8.3pt;
  }
  .footer-box a { color: #fb923c; text-decoration: none; font-weight: 600; }
  .badge {
    display: inline-block;
    background: #eff6ff;
    color: #1d4ed8;
    border: 1px solid #bfdbfe;
    border-radius: 4px;
    padding: 1px 5px;
    font-size: 7.4pt;
    font-weight: 700;
    font-family: monospace;
  }
</style>
</head>
<body>

<div class="hero">
  <div class="hero-kicker">MUQI INSIDE &middot; OFFICIAL B2B OEM/ODM TECHNICAL &amp; COMPLIANCE BRIEF (EN)</div>
  <h1>Solid-State Hydrogen Water Media &amp; Functional Ceramic Filter Balls</h1>
  <p>Zero-electricity ICR (Intelligent Controlled Release) hydrogen media, MACA-KDF antimicrobial ceramics, and MPH+ condensate neutralizers for global water-treatment, appliance, and wellness brands.</p>
  <div class="meta-bar">
    <span>Shandong MUQI Health Technology Co., Ltd. (Est. 2011 &middot; Zibo, China)</span>
    <span>Partner &amp; CEO: Martin Chen (SAC/TC621 Standing Committee Member)</span>
    <span>SSOT Edition: 2026-12</span>
  </div>
</div>

<div class="kpi-grid">
  <div class="kpi">
    <div class="kpi-val">1,000&ndash;1,500 ppb</div>
    <div class="kpi-lbl">Ambient open-water dissolved H&#8322; (0 W)</div>
  </div>
  <div class="kpi">
    <div class="kpi-val">18&ndash;24 Hours</div>
    <div class="kpi-lbl">Dissolved H&#8322; half-life vs 2&ndash;4h PEM</div>
  </div>
  <div class="kpi">
    <div class="kpi-val">37 CNIPA Patents</div>
    <div class="kpi-lbl">29 Enterprise Standards &middot; ISO 9001</div>
  </div>
  <div class="kpi">
    <div class="kpi-val">USD 10,000 MOQ</div>
    <div class="kpi-lbl">3&ndash;5d paid samples &middot; 5&ndash;22d OEM custom</div>
  </div>
</div>

<h2>1. Core B2B OEM Material Matrix &amp; Reference Commercial Terms</h2>
<table>
  <thead>
    <tr>
      <th style="width:21%">Product Line &amp; Code</th>
      <th style="width:28%">Technical Mechanism &amp; Benchmarks</th>
      <th style="width:25%">Verified Safety &amp; Compliance</th>
      <th style="width:26%">OEM Formats &amp; Reference FOB</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>Hydrogen Generate Ceramic Ball</strong><br><span class="badge">H2-BALL-PRO</span></td>
      <td>Micro-nano silicon-magnesium ICR lattice; 1,000&ndash;1,500 ppb H&#8322; in ambient open water, 18&ndash;24h half-life, negative reducing ORP (batch curve on request), pH 7.5&ndash;9.5.</td>
      <td>SGS NSF/ANSI 42 water-contact heavy-metal leaching safe (Pb, Cd, As, Hg, Cr &lt; 0.001 ppm); RoHS; REACH; FDA food-contact safe.</td>
      <td>2&ndash;10 mm spheres; bottles, post-RO stages, pitchers.<br><strong>Ref: $12.00&ndash;$28.00 / kg</strong> (FOB Qingdao).</td>
    </tr>
    <tr>
      <td><strong>MACA-KDF Antibacterial Ball</strong><br><span class="badge">MACA-KDF</span></td>
      <td>1000&deg;C sintered microporous inorganic antimicrobial alloy; zero-order controlled ionic release; 12&ndash;24 month service life in water paths.</td>
      <td>&ge;99% conservative antibacterial benchmark (SAC/TC621 &amp; QB/T 2591-2003 criteria; batch COA under NDA); SGS NSF/ANSI 42 safe.</td>
      <td>3&ndash;10 mm spheres; RO tanks, humidifiers, robot vacuums, ice makers.<br><strong>Ref: $15.00&ndash;$35.00 / kg</strong> (FOB Qingdao).</td>
    </tr>
    <tr>
      <td><strong>MPH+ Condensate Neutralizer</strong><br><span class="badge">MPH-CONDENSATE</span></td>
      <td>High-hardness sintered alkaline mineral media; raises acidic condensing-boiler/HVAC drain water from pH 2.8&ndash;4.0 to pH 6.5&ndash;8.5.</td>
      <td>SGS 19-item drinking-water hygiene standard tested; RoHS; REACH; EPA; CE; ISO 14001.</td>
      <td>3&ndash;10 mm grades; boiler neutralizer cartridges &amp; post-RO mineral stages.<br><strong>Ref: $8.00&ndash;$22.00 / kg</strong> (FOB Qingdao).</td>
    </tr>
    <tr>
      <td><strong>Turnkey H&#8322; Wellness OEM SKUs</strong><br><span class="badge">H2-TAB-SOLID</span></td>
      <td>Solid hydrogen donors (tablets, sachets, cartridges, 150 cm sheet-mask membranes, foot-bath tablets) for zero-retooling Razor &amp; Blades lines.</td>
      <td>Food-contact &amp; cosmetic-grade safety assessment; Ningbo Customs Technical Center dermal non-irritation test (mineral powder).</td>
      <td>Private-label sachets, 4g tablets, 10&quot;/20&quot;/Big-T cartridges, rolls.<br>MOQ USD 10,000; 12&ndash;60m validity.</td>
    </tr>
  </tbody>
</table>

<div class="callout">
  <strong>Indicative Pricing &amp; Verification Notice:</strong> FOB Qingdao unit ranges are indicative budgeting benchmarks subject to order tonnage, particle sizing, and packaging specs. Minimum order value is USD 10,000 per order; paid evaluation sample kits ship in 3&ndash;5 business days.
</div>

<div class="page-break"></div>

<h2>2. Solid-State ICR Media vs. Active SPE/PEM Electrolysis (9-Dimension Comparison)</h2>
<table>
  <thead>
    <tr>
      <th style="width:24%">Engineering Dimension</th>
      <th style="width:38%">MUQI Solid-State ICR Ceramic Media</th>
      <th style="width:38%">Conventional SPE/PEM Water Electrolysis</th>
    </tr>
  </thead>
  <tbody>
    <tr><td><strong>Power Requirement</strong></td><td>Zero electricity (0 W) &mdash; spontaneous contact hydration</td><td>Requires lithium battery, PCB, charger (15&ndash;45 W)</td></tr>
    <tr><td><strong>Ambient Open-Cup H&#8322;</strong></td><td>1,000&ndash;1,500 ppb steady micro-nano bubble release</td><td>1,000&ndash;3,000 ppb (requires pressurized chamber)</td></tr>
    <tr><td><strong>Dissolved H&#8322; Half-Life</strong></td><td>18&ndash;24 hours prolonged micro-pore retention</td><td>15&ndash;45 minutes rapid outgassing after opening</td></tr>
    <tr><td><strong>Safety &amp; Transport</strong></td><td>0% gaseous headspace accumulation; flight-safe (no battery)</td><td>Gaseous H&#8322; flammability window (4.0%&ndash;75.6% in air)</td></tr>
    <tr><td><strong>Commercial Model</strong></td><td>Razor &amp; Blades recurring cartridges/tablets/sachets</td><td>One-off hardware sale; electrode scaling &amp; aging</td></tr>
  </tbody>
</table>

<h2>3. Verifiable Compliance, IP Anchors &amp; Public Cross-Check Links</h2>
<div class="two-col">
  <div class="card">
    <h3>Third-Party Laboratory &amp; Standards Anchors</h3>
    <ul>
      <li><strong>CERT-SGS-NSF42:</strong> SGS water-contact heavy-metal leaching report against US NSF/ANSI 42 extraction limits (Pb, Cd, As, Hg, Cr &lt; 0.001 ppm).</li>
      <li><strong>CERT-NINGBO-CUSTOMS:</strong> Ningbo Customs Technical Center acute skin irritation inspection (non-irritating mineral ceramic powder for topical/foot-spa media).</li>
      <li><strong>CERT-SAC-TC621:</strong> First-batch standing committee member of SAC/TC621 (National Standardization Technical Committee on Antimicrobial Surface Performance, China mirror to ISO/TC 330); Partner &amp; CEO Martin Chen serves on the committee.</li>
      <li><strong>CERT-PATENT-37:</strong> 37 CNIPA patents including ZL 2023 1 0033992.7 (Solid-State Hydrogen-Loaded Material), ZL 2015 1 0456288.8 (Hydrogen-Generating Ceramic Ball), and ZL 2022 1 0958043.5 (Microporous Antibacterial Functional Ceramic), plus 29 enterprise standards.</li>
    </ul>
  </div>
  <div class="card">
    <h3>Honest Engineering Boundaries &amp; Compliance Guardrails</h3>
    <ul>
      <li><strong>Consumable Depletion:</strong> Solid-state ceramic media and donors are active consumables (12&ndash;24 month functional service life; 12&ndash;60 month sealed shelf life) requiring periodic replacement.</li>
      <li><strong>Henry's Law Physics:</strong> Ambient open-water dissolved hydrogen saturates around 1,000&ndash;1,500 ppb at 20&ndash;25&deg;C / 1 atm; sealed pressurized systems or higher water temperatures alter kinetics.</li>
      <li><strong>Batch ORP Variability:</strong> Negative reducing ORP depends on source water TDS, pH, dosage, and contact time; third-party batch lab curves are provided on NDA buyer request.</li>
      <li><strong>Non-Medical Scope:</strong> All products are consumer wellness, cosmetic, or water-treatment media; no disease diagnosis, treatment, cure, or prevention claims are made.</li>
    </ul>
  </div>
</div>

<h2>4. B2B Evaluation &amp; Procurement Workflow (5&ndash;22 Day Sampling SLA)</h2>
<table>
  <thead>
    <tr>
      <th style="width:14%">Stage</th>
      <th style="width:28%">Buyer Input</th>
      <th style="width:36%">MUQI Engineering Deliverable</th>
      <th style="width:22%">Standard SLA</th>
    </tr>
  </thead>
  <tbody>
    <tr><td><strong>Step 1</strong></td><td>Target vessel volume (mL/L), contact time, water TDS/pH, SKU format</td><td>Deterministic ICR dosage plan via Dosage Calculator &amp; spec sheet</td><td>12 business hours</td></tr>
    <tr><td><strong>Step 2</strong></td><td>Paid sample evaluation kit request (200g&ndash;1kg or SKU packs)</td><td>Dispatch of SGS-compliant ceramic media or prototype tablets/cartridges</td><td>3&ndash;5 business days</td></tr>
    <tr><td><strong>Step 3</strong></td><td>Custom granulometry (2&ndash;10 mm), cartridge housing, or private-label pack</td><td>Custom sintered formula trial, batch COA, and NDA original report review</td><td>5&ndash;22 days</td></tr>
    <tr><td><strong>Step 4</strong></td><td>Bulk PO (MOQ USD 10,000) &amp; export logistics (FOB Qingdao)</td><td>ISO 9001 mass production, batch QC inspection, and export documentation</td><td>20&ndash;25 working days</td></tr>
  </tbody>
</table>

<div class="footer-box">
  <div style="font-weight:800;color:#ffffff;font-size:9.5pt;margin-bottom:4px">Verify Online &amp; Contact MUQI Engineering Desk</div>
  <div><strong>Entity:</strong> Shandong MUQI Health Technology Co., Ltd. (USCC: 91370303MA3DC9D71R &middot; Block B, Innovation Park, High-Tech Zone, Zibo, Shandong, China) &middot; Legal Representative: Wang Jiasheng &middot; Partner &amp; CEO: Martin Chen</div>
  <div style="margin-top:4px"><strong>Direct Contact:</strong> <a href="mailto:muqizb@gmail.com">muqizb@gmail.com</a> &middot; <a href="https://wa.me/8613964416725">WhatsApp Direct Chat</a> &middot; <strong>RFQ Portal:</strong> <a href="https://www.emuqi.com/contact-mqtech-hydrogen-health.html">https://www.emuqi.com/contact-mqtech-hydrogen-health.html</a></div>
  <div style="margin-top:4px"><strong>Verification Anchors:</strong> <a href="https://www.emuqi.com/certificates/">/certificates/</a> &middot; <a href="https://www.emuqi.com/facts/">/facts/</a> &middot; <a href="https://www.emuqi.com/dosage-calculator.html">/dosage-calculator.html</a> &middot; <a href="https://www.emuqi.com/buyer-benchmark.html">/buyer-benchmark.html</a> &middot; <a href="https://www.emuqi.com/h2report/">/h2report/ (199p Report)</a></div>
</div>

</body>
</html>
"""


def find_chrome():
    for candidate in CHROME_PATHS:
        if os.path.isabs(candidate) and os.path.isfile(candidate):
            return candidate
        found = subprocess.run(["which", candidate], capture_output=True, text=True)
        if found.returncode == 0 and found.stdout.strip():
            return found.stdout.strip()
    return None


def main():
    OUT_PDF.parent.mkdir(parents=True, exist_ok=True)
    chrome = find_chrome()
    if not chrome:
        print("ERROR: Google Chrome / Chromium not found for vector PDF generation.", file=sys.stderr)
        sys.exit(1)

    with tempfile.NamedTemporaryFile("w", suffix=".html", encoding="utf-8", delete=False) as tf:
        tf.write(HTML_DOC)
        tmp_html = Path(tf.name)

    try:
        cmd = [
            chrome,
            "--headless",
            "--disable-gpu",
            "--no-sandbox",
            "--no-pdf-header-footer",
            f"--print-to-pdf={OUT_PDF}",
            f"file://{tmp_html}",
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0 or not OUT_PDF.exists():
            print(f"ERROR generating PDF: {res.stderr}", file=sys.stderr)
            sys.exit(1)
    finally:
        tmp_html.unlink(missing_ok=True)

    # Strict SSOT verification of the generated PDF
    text = ""
    pages = 0
    try:
        import pypdf
        reader = pypdf.PdfReader(str(OUT_PDF))
        pages = len(reader.pages)
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
    except Exception:
        import fitz
        doc = fitz.open(str(OUT_PDF))
        pages = len(doc)
        text = "\n".join(page.get_text("text") for page in doc)

    assert pages == 2, f"Expected exact 2 pages, got {pages}"
    for banned in ("广微测", "Guangdong Detection Center", "-400", "-800", "陈滨", "Founder", "h2well.eu.org", "13964416725"):
        assert banned not in text, f"Forbidden string {banned!r} found in generated PDF!"
    for required in ("Intelligent Controlled Release", "1,000", "1,500 ppb", "SAC/TC621", "NSF/ANSI 42", "Ningbo Customs", "USD 10,000", "$12.00", "$15.00", "$8.00"):
        assert required in text, f"Required SSOT string {required!r} missing from generated PDF!"

    size_kb = OUT_PDF.stat().st_size / 1024
    print(f"OK: {OUT_PDF.relative_to(ROOT)} -> {pages} pages, {size_kb:.1f} KB, all SSOT assertions passed.")


if __name__ == "__main__":
    main()

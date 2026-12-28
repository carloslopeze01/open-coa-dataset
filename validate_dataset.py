#!/usr/bin/env python3
"""Validate the Purity Forge Labs open COA dataset.

Checks:
  1. file inventory (coas.json, coas.csv, schema.json, README.md, CITATION.cff, 11 lot files)
  2. JSON syntax of every .json file; schema.json is a valid Draft 2020-12 schema
  3. coas.json and every lots/*.json validate against schema.json
  4. lot files equal the matching master records; file names match lot numbers
  5. CSV: expected header, 11 data rows, cell-by-cell parity with coas.json
  6. arithmetic: fill % = measured / nominal, blend totals, purity display strings
  7. live sources: fresh download of the 11 PDFs, SHA-256 match, and lot, code, purity,
     net content, report date and identity re-read from the PDF text
  8. live catalog: SKU and product name on each product page match the record
  9. PubChem: each confirmed CID's synonym list contains the confirmed CAS number
 10. HTTP status of every URL in the dataset (planned /coas/coas.json and /coas/coas.csv
     are reported separately because they are published by HQ later)
 11. confidentiality and wording scan of every file in the dataset folder
 12. CITATION.cff required keys

Exit status 0 only if every check passes. Needs: jsonschema, pdftotext (poppler-utils).
"""
import csv, glob, hashlib, json, os, re, subprocess, sys, tempfile
from decimal import Decimal, ROUND_HALF_UP
from html import unescape

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = "/workspace/pfl-sprint45-open-coa"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"
PLANNED = {"https://purityforgelabs.com/coas/coas.json", "https://purityforgelabs.com/coas/coas.csv"}
CSV_COLS = [
    "sku", "product_name", "nominal_mass", "nominal_mass_mg_total", "is_blend",
    "cas_number", "cas_status", "pubchem_cid", "pubchem_cid_status", "product_url",
    "lot_number", "testing_laboratory", "laboratory_report_id", "report_date",
    "rp_hplc_purity_pct", "rp_hplc_purity_display", "measured_vial_fill_mass_mg", "measured_vial_fill_pct_of_nominal",
    "component_fill_detail", "analytical_method_summary", "reported_identity",
    "fentanyl_screen_result", "verification_code_type", "verification_code", "verification_url",
    "tested_parameters", "not_tested_in_current_panel", "coa_pdf_url", "coa_pdf_sha256", "coa_summary_url",
]
NOT_TESTED = ["endotoxin", "sterility", "heavy_metals", "residual_solvents", "karl_fischer_moisture", "counter_ion_quantitation"]
BANNED = [
    r"\bcogs\b", r"wholesale", r"supplier\s+(cost|price)", r"\bus\s+research\s+peptides?\b",
    r"unit\s*147[^\n]{0,40}home", r"calculator",
]
ALLOWED_PHONES = {"3054239893"}

fails, notes = [], []
passed = {}

def ok(check, cond, msg):
    passed.setdefault(check, [0, 0])
    passed[check][1] += 1
    if cond:
        passed[check][0] += 1
    else:
        fails.append(f"[{check}] {msg}")

def curl(url, out=None):
    cmd = ["curl", "-sL", "-m", "40", "-A", UA, "-w", "%{stderr}%{http_code} %{content_type}"]
    if out:
        cmd += ["-o", out]
    cmd.append(url)
    res = subprocess.run(cmd, capture_output=True)
    tail = res.stderr.decode("utf-8", "ignore").strip().split(" ")
    code = tail[0] if tail and tail[0].isdigit() else "000"
    ctype = tail[1] if len(tail) > 1 else ""
    return code, ctype, ("" if out else res.stdout.decode("utf-8", "ignore"))

def pct(a, b):
    return float((Decimal(str(a)) / Decimal(str(b)) * 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))

def norm(txt):
    return "\n".join(re.sub(r"[ \t]+", " ", l).strip() for l in txt.splitlines())

def mdy(s):
    m, d, y = s.split("/")
    return f"{int(y):04d}-{int(m):02d}-{int(d):02d}"

# 1 inventory
expected = {"coas.json", "coas.csv", "schema.json", "README.md", "CITATION.cff", "validate_dataset.py"}
present = set(os.listdir(HERE))
for f in sorted(expected):
    ok("1_inventory", f in present, f"missing {f}")
lots = sorted(glob.glob(os.path.join(HERE, "lots", "*.json")))
ok("1_inventory", len(lots) == 11, f"expected 11 lot files, found {len(lots)}")
extra = present - expected - {"lots"}
if extra:
    notes.append(f"extra entries in folder: {sorted(extra)}")

# 2 JSON syntax
docs = {}
for f in ["coas.json", "schema.json"] + [os.path.relpath(x, HERE) for x in lots]:
    try:
        docs[f] = json.load(open(os.path.join(HERE, f), encoding="utf-8"))
        ok("2_json_syntax", True, "")
    except Exception as e:
        ok("2_json_syntax", False, f"{f}: {e}")

# 3 schema
try:
    from jsonschema import Draft202012Validator
    schema = docs["schema.json"]
    ok("3_schema", schema.get("$schema") == "https://json-schema.org/draft/2020-12/schema", "schema is not declared as Draft 2020-12")
    Draft202012Validator.check_schema(schema)
    ok("3_schema", True, "")
    v = Draft202012Validator(schema)
    for f in ["coas.json"] + [os.path.relpath(x, HERE) for x in lots]:
        errs = sorted(v.iter_errors(docs[f]), key=lambda e: list(e.path))
        ok("3_schema", not errs, f"{f}: " + "; ".join(f"{list(e.path)}: {e.message[:160]}" for e in errs[:4]))
except ImportError:
    ok("3_schema", False, "jsonschema is not installed")

master = docs.get("coas.json", {})
records = master.get("records", [])
ok("4_records", len(records) == 11, f"coas.json has {len(records)} records")
ok("4_records", len({r['sku'] for r in records}) == 11 and len({r['lot_number'] for r in records}) == 11, "duplicate SKU or lot")
ok("4_records", master.get("@type") == "Dataset" and master.get("@context") == "https://schema.org", "master is not Dataset JSON-LD")

# 4 lot files
for r in records:
    lf = r["lot_record_file"]
    want = "lots/" + r["lot_number"].replace("/", "-") + ".json"
    ok("4_lot_files", lf == want, f"{r['lot_number']}: lot_record_file {lf} != {want}")
    d = docs.get(lf)
    ok("4_lot_files", d is not None and d.get("record") == r, f"{lf}: lot record differs from master record")
ok("4_lot_files", sorted(os.path.basename(x) for x in lots) == sorted(os.path.basename(r["lot_record_file"]) for r in records), "lot file set does not match records")

# 5 CSV
def csv_expected(r):
    comps = r["components"]
    if len(comps) == 1:
        c = comps[0]
        cas_status, cid_status, detail = c["cas_status"], c["pubchem_cid_status"], ""
        cid = str(c["pubchem_cid"]) if c["pubchem_cid"] else ("Not listed" if c["pubchem_cid_status"] == "not_listed" else "No single CID assigned")
    else:
        cas_status = "; ".join(f"{c['component']}: {c['cas_status']}" for c in comps)
        cid_status = "; ".join(f"{c['component']}: {c['pubchem_cid_status']}" for c in comps)
        detail = "; ".join(f"{c['component']}: {c['measured_fill_mass_mg']:.2f} mg of {c['nominal_mass_mg']} mg nominal ({c['measured_fill_pct_of_nominal']:.2f}%)" for c in comps)
        cid = "; ".join(f"{c['component']}: " + (str(c['pubchem_cid']) if c['pubchem_cid'] else ('Not listed' if c['pubchem_cid_status'] == 'not_listed' else 'No single CID assigned')) for c in comps)
    fen = r["fentanyl_screen"]
    return {
        "sku": r["sku"], "product_name": r["product_name"], "nominal_mass": r["nominal_mass"],
        "nominal_mass_mg_total": str(r["nominal_mass_mg_total"]), "is_blend": "true" if r["is_blend"] else "false",
        "cas_number": r["cas_number"] if r["cas_number"] else "Not listed", "cas_status": cas_status,
        "pubchem_cid": cid, "pubchem_cid_status": cid_status, "product_url": r["product_url"],
        "lot_number": r["lot_number"], "testing_laboratory": r["testing_laboratory"],
        "laboratory_report_id": r["laboratory_report_id"], "report_date": r["report_date"],
        "rp_hplc_purity_pct": f"{r['rp_hplc_purity_pct']:.2f}", "rp_hplc_purity_display": r["rp_hplc_purity_display"],
        "measured_vial_fill_mass_mg": f"{r['measured_vial_fill_mass_mg']:.2f}",
        "measured_vial_fill_pct_of_nominal": f"{r['measured_vial_fill_pct_of_nominal']:.2f}",
        "component_fill_detail": detail, "analytical_method_summary": r["analytical_method_summary"],
        "reported_identity": r["reported_identity"],
        "fentanyl_screen_result": fen["result"] if fen["on_report"] else "Not on report",
        "verification_code_type": r["verification_code_type"], "verification_code": r["verification_code"],
        "verification_url": r["verification_url"], "tested_parameters": "; ".join(r["tested_parameters"]),
        "not_tested_in_current_panel": "; ".join(r["not_tested_in_current_panel"]),
        "coa_pdf_url": r["coa_pdf_url"], "coa_pdf_sha256": r["coa_pdf_sha256"], "coa_summary_url": r["coa_summary_url"],
    }

with open(os.path.join(HERE, "coas.csv"), encoding="utf-8", newline="") as fh:
    raw = fh.read()
ok("5_csv", "\r" not in raw, "CSV contains CR characters")
rows = list(csv.reader(raw.splitlines()))
ok("5_csv", rows and rows[0] == CSV_COLS, f"CSV header mismatch: {rows[0] if rows else None}")
ok("5_csv", len(rows) - 1 == 11, f"CSV has {len(rows)-1} data rows")
ok("5_csv", all(len(x) == len(CSV_COLS) for x in rows), "CSV row with wrong column count")
drows = list(csv.DictReader(raw.splitlines()))
for i, r in enumerate(records):
    if i >= len(drows):
        ok("5_csv_parity", False, f"missing CSV row {i}")
        continue
    exp = csv_expected(r)
    diffs = [k for k in CSV_COLS if drows[i].get(k) != exp[k]]
    ok("5_csv_parity", not diffs, f"row {i+1} ({r['sku']}): " + "; ".join(f"{k}: csv={drows[i].get(k)!r} json={exp[k]!r}" for k in diffs))
ok("5_csv_parity", [d["lot_number"] for d in drows] == [r["lot_number"] for r in records], "CSV row order differs from JSON")

# 6 arithmetic and consistency
for r in records:
    comps = r["components"]
    for c in comps:
        ok("6_arithmetic", c["measured_fill_pct_of_nominal"] == pct(c["measured_fill_mass_mg"], c["nominal_mass_mg"]), f"{r['lot_number']} {c['component']}: component % wrong")
        ok("6_arithmetic", c["measured_fill_pct_of_nominal_display"] == f"{pct(c['measured_fill_mass_mg'], c['nominal_mass_mg']):.2f}%", f"{r['lot_number']}: component display % wrong")
    nom = sum(c["nominal_mass_mg"] for c in comps)
    meas = round(sum(c["measured_fill_mass_mg"] for c in comps), 2)
    ok("6_arithmetic", r["nominal_mass_mg_total"] == nom, f"{r['lot_number']}: nominal total wrong")
    ok("6_arithmetic", r["measured_vial_fill_mass_mg"] == meas, f"{r['lot_number']}: measured total wrong")
    ok("6_arithmetic", r["measured_vial_fill_pct_of_nominal"] == pct(meas, nom), f"{r['lot_number']}: fill % wrong")
    ok("6_arithmetic", r["measured_vial_fill_pct_of_nominal_display"] == f"{pct(meas, nom):.2f}%", f"{r['lot_number']}: fill display wrong")
    ok("6_arithmetic", r["rp_hplc_purity_display"] == f"{r['rp_hplc_purity_pct']:.2f}%", f"{r['lot_number']}: purity display wrong")
    label = [int(x) for x in re.findall(r"(\d+) mg", r["nominal_mass"])]
    ok("6_arithmetic", label == [c["nominal_mass_mg"] for c in comps], f"{r['lot_number']}: nominal_mass label {r['nominal_mass']} != components")
    ok("6_arithmetic", r["not_tested_in_current_panel"] == NOT_TESTED, f"{r['lot_number']}: not_tested list differs")
    ok("6_arithmetic", r["is_blend"] == (len(comps) == 2), f"{r['lot_number']}: is_blend wrong")

# 7 live PDFs
tmp = tempfile.mkdtemp(prefix="pfl_coa_validate_")
for r in records:
    fn = os.path.join(tmp, r["lot_number"].replace("/", "-") + ".pdf")
    code, ctype, _ = curl(r["coa_pdf_url"], out=fn)
    ok("7_pdf_sources", code == "200" and "pdf" in ctype, f"{r['coa_pdf_url']}: HTTP {code} {ctype}")
    if code != "200":
        continue
    sha = hashlib.sha256(open(fn, "rb").read()).hexdigest()
    ok("7_pdf_sources", sha == r["coa_pdf_sha256"], f"{r['lot_number']}: PDF SHA-256 changed ({sha[:12]} vs {r['coa_pdf_sha256'][:12]})")
    txt = norm(subprocess.run(["pdftotext", "-layout", fn, "-"], capture_output=True, text=True).stdout)
    lot = r["lot_number"]
    ok("7_pdf_sources", lot in txt, f"{lot}: lot number not found in PDF")
    ok("7_pdf_sources", r["verification_code"] in txt, f"{lot}: verification code not in PDF")
    if r["testing_laboratory"] == "Freedom Diagnostics":
        pur = re.search(r"Purity \(HPLC-UV\)\s*([\d.]+)%", txt)
        rep = re.search(r"Reported:\s*([\d/]+)", txt)
        idn = re.search(r"Identity \(LC-MS\)\s*(.+)", txt)
        acc = re.search(r"Accession #:\s*(\d+)", txt)
        tail = txt[txt.find("Net Content", txt.find("Analytical Results")):].split("Method:")[0]
        nets = sorted(float(x) for x in re.findall(r"([\d.]+) mg", tail))
        ok("7_pdf_sources", acc and acc.group(1) == r.get("accession_number"), f"{lot}: accession mismatch")
        ok("7_pdf_sources", "Fentanyl" not in txt, f"{lot}: unexpected fentanyl row on Freedom report")
    else:
        pur = re.search(r"Peptide Purity \(HPLC\)\s*>=\s*95\.0%\s*([\d.]+)%", txt)
        rep = re.search(r"Issued:\s*([\d/]+)", txt)
        idn = re.search(r"Identity \(HPLC-RTM\)\s*(.+?)\s+Confirmed", txt)
        m = re.search(r"Net Peptide Content\s*Report Only\s*([\d.]+) mg", txt)
        nets = [float(m.group(1))] if m else []
        fen = re.search(r"Fentanyl Screen\s*Immunoassay, 50 ng/mL cutoff\s*(Not Detected|Detected)", txt)
        ok("7_pdf_sources", fen and fen.group(1) == r["fentanyl_screen"]["result"], f"{lot}: fentanyl result mismatch")
        ok("7_pdf_sources", r["laboratory_report_id"] in txt, f"{lot}: COA # not in PDF")
        ver = re.search(r"Verify:\s*(portal\.ils-lab\.com/verify/\S+)", txt)
        ok("7_pdf_sources", ver and "https://" + ver.group(1) == r["verification_url"], f"{lot}: ILS verify URL mismatch")
    ok("7_pdf_sources", pur and abs(float(pur.group(1)) - r["rp_hplc_purity_pct"]) < 1e-9, f"{lot}: purity mismatch with PDF")
    ok("7_pdf_sources", rep and mdy(rep.group(1)) == r["report_date"], f"{lot}: report date mismatch with PDF")
    ok("7_pdf_sources", idn and idn.group(1).strip() == r["reported_identity"], f"{lot}: identity mismatch with PDF")
    ok("7_pdf_sources", nets == sorted(c["measured_fill_mass_mg"] for c in r["components"]), f"{lot}: net content mismatch with PDF {nets}")

# 8 live catalog
for r in records:
    code, _, body = curl(r["product_url"] + "?nc=validate")
    ok("8_catalog", code == "200", f"{r['product_url']}: HTTP {code}")
    skus = set(re.findall(r'"sku"\s*:\s*"([^"]+)"', body))
    ok("8_catalog", r["sku"] in skus, f"{r['product_url']}: SKU {r['sku']} not in page JSON-LD {sorted(skus)}")
    h1 = re.findall(r"(?is)<h1[^>]*>(.*?)</h1>", body)
    h1t = unescape(re.sub(r"<[^>]+>", "", h1[0])).strip() if h1 else ""
    ok("8_catalog", h1t == r["product_name"], f"{r['product_url']}: H1 {h1t!r} != {r['product_name']!r}")
    ok("8_catalog", r["lot_number"] in unescape(body), f"{r['product_url']}: lot {r['lot_number']} not on product page")

# 9 PubChem
for r in records:
    for c in r["components"]:
        if c["pubchem_cid_status"] != "confirmed":
            continue
        code, _, body = curl(f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/{c['pubchem_cid']}/synonyms/JSON")
        try:
            syn = json.loads(body)["InformationList"]["Information"][0].get("Synonym", [])
        except Exception:
            syn = []
        ok("9_pubchem", code == "200" and c["cas_number"] in syn, f"{c['component']}: CID {c['pubchem_cid']} synonyms do not contain CAS {c['cas_number']} (HTTP {code})")

# 10 URLs
urls = set()
def walk(x):
    if isinstance(x, dict):
        for vv in x.values():
            walk(vv)
    elif isinstance(x, list):
        for vv in x:
            walk(vv)
    elif isinstance(x, str) and x.startswith("https://"):
        urls.add(x)
walk(master)
for x in lots:
    walk(docs.get(os.path.relpath(x, HERE), {}))
live_checked = 0
for u in sorted(urls):
    if u in PLANNED:
        code, _, _ = curl(u)
        notes.append(f"planned deployment URL {u}: HTTP {code} (expected 404 until HQ publishes)")
        continue
    code, ctype, _ = curl(u)
    live_checked += 1
    ok("10_urls_http_200", code == "200", f"{u}: HTTP {code}")
notes.append(f"live URLs checked: {live_checked}")

# 11 confidentiality
files = [os.path.join(dp, f) for dp, _, fs in os.walk(HERE) for f in fs if not dp.endswith("__pycache__")]
for f in files:
    if f.endswith(".pyc") or os.path.basename(f) == "validate_dataset.py":
        continue  # the validator holds the banned-pattern list itself
    t = open(f, encoding="utf-8", errors="ignore").read()
    rel = os.path.relpath(f, HERE)
    for b in BANNED:
        m = re.search(b, t, re.I)
        ok("11_confidentiality", not m, f"{rel}: banned pattern {b!r} -> {m.group(0) if m else ''}")
    for ph in re.findall(r"\(?\b\d{3}\)?[\s.-]?\d{3}[\s.-]\d{4}\b", t):
        digits = re.sub(r"\D", "", ph)
        ok("11_confidentiality", digits in ALLOWED_PHONES, f"{rel}: unexpected phone number {ph}")
    for em in re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", t):
        ok("11_confidentiality", em.lower().rstrip(".") == "support@purityforgelabs.com", f"{rel}: unexpected email {em}")

# 12 CITATION.cff
cff = open(os.path.join(HERE, "CITATION.cff"), encoding="utf-8").read()
for k in ["cff-version: 1.2.0", "message:", "title:", "type: dataset", "authors:", "version:", "date-released:"]:
    ok("12_citation", k in cff, f"CITATION.cff missing {k}")
try:
    import yaml
    y = yaml.safe_load(cff)
    ok("12_citation", isinstance(y, dict) and y.get("type") == "dataset", "CITATION.cff YAML invalid")
except ImportError:
    notes.append("PyYAML not installed; CITATION.cff checked for required keys only")

print("Purity Forge Labs open COA dataset validation")
for k in sorted(passed):
    a, b = passed[k]
    print(f"  {k}: {a}/{b} passed")
for n in notes:
    print("  note:", n)
if fails:
    print(f"RESULT: FAIL ({len(fails)} problems)")
    for f in fails:
        print("  -", f)
    sys.exit(1)
print("RESULT: PASS")

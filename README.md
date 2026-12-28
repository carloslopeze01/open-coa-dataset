# Purity Forge Labs open lot-specific COA dataset

Version 2026.12.27. Snapshot of the 11 lot reports published at https://purityforgelabs.com/coas/ on December 27, 2026.

## Citation

This release is archived on Zenodo under DOI [10.5281/zenodo.25706730](https://doi.org/10.5281/zenodo.25706730) ([Zenodo record 25706730](https://zenodo.org/records/25706730)).

Related Purity Forge Labs pages:

- Open dataset and citation: https://purityforgelabs.com/peptide-coa-dataset/
- Price per measured milligram: https://purityforgelabs.com/peptide-price-per-measured-mg/
- COA PDF SHA-256 checksums: https://purityforgelabs.com/peptide-coa-pdf-sha256-checksum/

This dataset transcribes the third-party certificates of analysis (COAs) for every product Purity Forge Labs currently lists. Seven lots were tested by Freedom Diagnostics and four by ILS Laboratories. Every value below was read from the original laboratory PDF, and each record links that PDF, its SHA-256 checksum, and the issuing laboratory's own verification page.

> **Research Use Only.** All products and records in this dataset are for laboratory research use only. Not for human or veterinary use. Not for human consumption.

## Files

| File | Contents |
| :--- | :--- |
| `coas.json` | Master dataset, 11 records, with schema.org `Dataset` JSON-LD metadata |
| `coas.csv` | The same 11 records as one flat table, one row per lot |
| `schema.json` | JSON Schema (Draft 2020-12) for `coas.json` and each lot file |
| `lots/<lot>.json` | One file per lot (11 files). Lot numbers that contain "/" use "-" in the file name, for example `lots/PFL-BPC-TB-5-5-2609-359.json` for lot `PFL-BPC/TB/5/5-2609-359` |
| `CITATION.cff` | Citation metadata |
| `validate_dataset.py` | Validator: JSON syntax, schema compliance, CSV/JSON parity, PDF checksums, source checks against the PDFs, URL status, and a confidentiality scan |

## Lot summary

| Product | SKU | Lot | Laboratory | Report date | HPLC purity | Measured fill (mg) | Fill as % of nominal | Verification code |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| BPC-157, 10 mg | PF-BPC157-10MG | PFL-BPC10-2609-775 | Freedom Diagnostics | 2026-09-11 | 99.83% | 10.85 | 108.50% | Search Code Puri2609100315 |
| TB-500 (Thymosin β-4), 10 mg | PF-TB500-10MG | PFL-TB10-2609-641 | Freedom Diagnostics | 2026-09-11 | 99.03% | 9.28 | 92.80% | Search Code Puri2609100312 |
| KPV, 10 mg | PF-KPV-10MG | PFL-KPV10-2609-637 | Freedom Diagnostics | 2026-09-11 | 99.59% | 10.58 | 105.80% | Search Code Puri2609100314 |
| BPC-157 + TB-500 Blend, 5 mg / 5 mg | PF-BPCTB-5MG-5MG | PFL-BPC/TB/5/5-2609-359 | Freedom Diagnostics | 2026-09-11 | 99.39% | 10.59 (BPC-157 5.73; Thymosin Beta-4 4.86) | 105.90% | Search Code Puri2609100317 |
| MOTS-C, 20 mg | PF-MOTSC-20MG | PFL-MOTS20-2609-882 | Freedom Diagnostics | 2026-09-11 | 99.53% | 23.71 | 118.55% | Search Code Puri2609100313 |
| GHK-Cu, 100 mg | PF-GHKCU-100MG | PFL-GHK100-2608-843 | ILS Laboratories | 2026-09-01 | 99.47% | 105.37 | 105.37% | Access Code P33HK8CM |
| NAD+, 1000 mg | PF-NAD-1000MG | PFL-NAD1000-2609-356 | Freedom Diagnostics | 2026-09-11 | 99.95% | 1080.74 | 108.07% | Search Code Puri2609100311 |
| CJC-1295 (Without DAC) + Ipamorelin Blend, 5 mg / 5 mg | PF-CJCIPA-5MG-5MG | PFL-CJC/IPA/5/5-2609-389 | Freedom Diagnostics | 2026-09-11 | 99.80% | 12.29 (CJC-1295 6.54; Ipamorelin 5.75) | 122.90% | Search Code Puri2609100316 |
| Semaglutide, 20 mg | PF-SEMA-20MG | PFL-SM20-2608-516 | ILS Laboratories | 2026-08-29 | 99.85% | 20.81 | 104.05% | Access Code WT2KHQUP |
| Tirzepatide, 20 mg | PF-TIRZ-20MG | PFL-TZ20-2608-284 | ILS Laboratories | 2026-08-29 | 99.80% | 20.49 | 102.45% | Access Code PPNHZY77 |
| Retatrutide, 20 mg | PF-RETA-20MG | PFL-RT20-2608-731 | ILS Laboratories | 2026-09-28 | 99.64% | 21.25 | 106.25% | Access Code RD5RL2DH |

For blends, the report gives one purity value for the blend and a separate net content for each component. The measured fill is the sum of the component masses, and each component's own percentage of its 5 mg nominal amount is listed in `components`.

## What the laboratories tested

**Freedom Diagnostics (7 lots).** The report states the method as "HPLC with UV detection coupled with mass spectrometry (LC-MS)". Recorded results: identity (LC-MS), purity (HPLC-UV), net content in mg, and appearance. `analytical_method_summary` is "RP-HPLC + LC-MS". `report_date` is the "Reported" date. `laboratory_report_id` is the Search Code, which is how the Purity Forge Labs COA library identifies the report; `accession_number` is the Accession # printed beside it.

**ILS Laboratories (4 lots).** Recorded results: identity by HPLC retention-time comparison with a reference standard, peptide purity by RP-HPLC area normalization at 214 nm, net peptide content in mg, and a fentanyl screen by immunoassay at a 50 ng/mL cutoff, reported as Not Detected on all four lots. `analytical_method_summary` is "RP-HPLC 214 nm + 50 ng/mL fentanyl immunoassay". `report_date` is the "Issued" date; `analysis_date` is also recorded.

The Freedom Diagnostics reports have no fentanyl screen row. That is recorded as `fentanyl_screen.on_report: false`, not as a negative result.

**Not in the current panel, all 11 lots:** endotoxin, sterility, heavy metals, residual solvents, Karl Fischer moisture, and counter-ion quantitation. HPLC purity is a peak-area result. It does not measure water or counter-ions, and it is not the share of the vial's total weight that is peptide.

Each report describes the sample submitted to the laboratory, not every vial of the lot.

## How to verify a lot at the issuing laboratory

1. Match the lot number on the vial to the lot number in this dataset and on the PDF, character for character.
2. **Freedom Diagnostics lots:** open https://freedomdiagnosticstesting.com/search-for-your-coa-based-on-the-unique-accession-number/ and enter the Search Code (for example `Puri2609100315`). Each record's `verification_url` opens the same lookup with the code filled in. Compare the laboratory's copy with the PDF linked in `coa_pdf_url`.
3. **ILS Laboratories lots:** open the `verification_url` printed on the report (for example https://portal.ils-lab.com/verify/s-n9VFZxrI43gBoi). If the portal asks for it, enter the Access Code (for example `P33HK8CM`).
4. To confirm the PDF itself has not changed, download it from `coa_pdf_url` and compare its SHA-256 with `coa_pdf_sha256`:

```bash
curl -sL -o lot.pdf "<coa_pdf_url>"
sha256sum lot.pdf
```

## Reference identifiers

CAS numbers and PubChem CIDs are reference identifiers. They are not laboratory results and are not printed on the lot reports. Each confirmed CID was checked against PubChem on December 27, 2026: the CID's synonym list contains the confirmed CAS number, and the record describes the named compound.

| Component | CAS number | PubChem CID |
| :--- | :--- | :--- |
| BPC-157 | 137525-51-0 | 9941957 |
| KPV | 67727-97-3 | 125672 |
| MOTS-C | 1627580-64-6 | 146675088 |
| GHK-Cu | 89030-95-5 | 71587328 |
| NAD+ | 53-84-9 | 5892 |
| Ipamorelin | 170851-70-4 | 9831659 |
| Semaglutide | 910463-68-2 | 56843331 |
| Tirzepatide | 2023788-19-2 | No single CID assigned |
| Thymosin Beta-4 (TB-500 lots and blend) | Not listed | Not listed |
| CJC-1295 (without DAC) | Not listed | Not listed |
| Retatrutide | Not listed | Not listed |

- **Tirzepatide:** five PubChem records carry CAS 2023788-19-2 (CIDs 166567236, 168009818, 163285897, 166639051 and 172915556), so no single CID is assigned.
- **Not listed** means no identifier has been confirmed for the material as identified on the report. The number of a related fragment, analog, or salt form is not substituted. PubChem lists the 7-residue TB-500 fragment (CID 62707662) separately from full-length thymosin beta-4, and the Freedom Diagnostics reports identify the TB-500 lots as Thymosin Beta-4. Database entries under the CJC-1295 name are inconsistent. PubChem records found under the retatrutide name are titled as the sodium salt or as impurities.

## Validation

```bash
python3 validate_dataset.py
```

The validator needs Python 3.9 or later and the `jsonschema` package (`pip install jsonschema`). It exits with status 0 only when every check passes.

## Publisher

Purity Forge LLC, doing business as Purity Forge Labs
12973 SW 112 Street, Unit 147, Miami, FL 33186
(305) 423-9893 · support@purityforgelabs.com

## License

This dataset is licensed under the Creative Commons Attribution 4.0 International License (CC BY 4.0): https://creativecommons.org/licenses/by/4.0/. See the LICENSE file. Credit Purity Forge Labs, link to the license, and indicate if changes were made.

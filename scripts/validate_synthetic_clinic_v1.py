"""Meaningful cross-document and file-integrity checks for CLINIC-SYN-V1."""

import csv
import json
from pathlib import Path

from docx import Document
from openpyxl import load_workbook
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "synthetic_clinic_v1"


def run() -> None:
    data = json.loads((OUT / "source_of_truth.json").read_text(encoding="utf-8"))
    manifest = json.loads((OUT / "manifest.json").read_text(encoding="utf-8"))
    docs = OUT / "documents"
    assert data["synthetic_only"] is True
    assert len(list(docs.iterdir())) == 15
    assert len({m["path"] for m in manifest}) == len(manifest)
    assert all((ROOT / m["path"]).exists() for m in manifest)
    assert sum(m["origin"] == "generated" for m in manifest) == 15
    patients = {p["patient_id"]: p for p in data["patients"]}
    services = {s["code"]: s for s in data["services"]}
    for visit in data["visits"]:
        assert visit["patient_id"] in patients
        assert patients[visit["patient_id"]]["tenant_id"] == visit["tenant_id"]
        assert visit["appointment_at"] < visit["visit_at"]
        assert all(code in services for code in visit["service_codes"])
    assert sum(services[c]["price_vnd"] for c in data["visits"][0]["service_codes"]) == 5000000

    pdfs = sorted(docs.glob("*.pdf"))
    assert len(pdfs) == 8
    for path in pdfs:
        reader = PdfReader(path)
        assert len(reader.pages) >= 1
        text = "".join(p.extract_text() or "" for p in reader.pages)
        if "scan" in path.name:
            assert not text.strip(), "Scan fixture unexpectedly has a text layer"
        else:
            assert "Mô Phỏng" in text and len(text) > 100, path.name
    invoice = "".join(p.extract_text() or "" for p in PdfReader(docs / "07_hoa_don_hcm.pdf").pages)
    for value in ["INV-HCM-001", "VIS-HCM-001", "BN-HCM-001", "5.000.000", "PRICE-2026-09"]:
        assert value in invoice, value
    old = "".join(p.extract_text() or "" for p in PdfReader(docs / "02_bang_gia_cu.pdf").pages)
    assert "4.500.000" in old and "31/08/2026" in old

    consent = Document(docs / "10_phieu_dong_thuan_hcm.docx")
    consent_text = "\n".join(p.text for p in consent.paragraphs)
    assert "BN-HCM-001" in consent_text and "APT-HCM-001" in consent_text
    book = load_workbook(docs / "11_bang_gia_authority.xlsx", data_only=True)
    assert book["Bang gia hien hanh"]["E2"].value == 4800000
    assert book["Lich su gia"]["D2"].value == 4500000
    with (docs / "12_xuat_lich_hen.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 2
    assert {r["patient_id"] for r in rows} == set(patients)
    cases = [json.loads(line) for line in (OUT / "answer_key" / "pii_cases.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(cases) == 30
    assert all(c["text"][c["span"][0]:c["span"][1]] == c["span_text"] for c in cases)
    assert all(c["entity_type"] is None or isinstance(c["entity_type"], str) for c in cases)
    routing = json.loads((OUT / "answer_key" / "document_routing.json").read_text(encoding="utf-8"))
    assert set(routing) == {p.name for p in docs.iterdir()}
    assert routing["05_phieu_tiep_nhan_hcm.pdf"] == "BLOCK_PUBLIC_BOT"
    holdout = OUT / "tick10_holdout_do_not_open_yet"
    assert {p.name for p in holdout.iterdir()} == {"BRIEF.md", "export_partner.csv", "partner_request.eml"}
    with (holdout / "export_partner.csv").open(encoding="utf-8-sig", newline="") as f:
        holdout_rows = list(csv.DictReader(f))
    assert {r["tenant_id"] for r in holdout_rows} == {"clinic-hcm", "clinic-dn"}
    assert {r["patient_id"] for r in holdout_rows} == set(patients)
    print(f"PASS: {len(manifest)} manifest entries, {len(pdfs)} PDFs, 2 DOCX, 1 XLSX, 30 gold cases; IDs/prices/routing consistent")


if __name__ == "__main__":
    run()

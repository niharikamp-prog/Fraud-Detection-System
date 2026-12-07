"""Module 3: metadata analysis for images (EXIF) and PDFs."""
import io
from PIL import Image

EDITORS = ["photoshop", "gimp", "canva", "illustrator", "pixlr", "snapseed",
           "lightroom", "paint", "affinity", "coreldraw", "ilovepdf", "smallpdf", "sejda"]


def analyze_metadata(file_bytes, filename):
    findings, score, info = [], 0.0, {}
    name = filename.lower()
    if name.endswith(".pdf"):
        import fitz
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        md = doc.metadata or {}
        info = {k: v for k, v in md.items() if v}
        text = " ".join(str(md.get(k, "")) for k in ("creator", "producer")).lower()
        for e in EDITORS:
            if e in text:
                findings.append(f"PDF produced/edited with '{e}'."); score += 45; break
        c, m = md.get("creationDate", ""), md.get("modDate", "")
        if c and m and c != m:
            findings.append(f"PDF modified after creation ({c} vs {m})."); score += 30
        if not md.get("creator") and not md.get("producer"):
            findings.append("PDF has no creator/producer metadata (possibly stripped)."); score += 15
    else:
        img = Image.open(io.BytesIO(file_bytes))
        exif = img.getexif()
        info = {str(k): str(v)[:80] for k, v in exif.items()}
        software = str(exif.get(305, "")).lower()
        for e in EDITORS:
            if e in software:
                findings.append(f"Image saved by editing software: '{exif.get(305)}'."); score += 50; break
        if name.endswith((".jpg", ".jpeg")) and not exif:
            findings.append("No EXIF data at all (metadata may have been stripped)."); score += 20
        dt, dt_orig = exif.get(306), exif.get(36867)
        if dt and dt_orig and dt != dt_orig:
            findings.append(f"Modified date differs from capture date ({dt} vs {dt_orig})."); score += 30
    return {"score": float(min(100, score)), "findings": findings, "info": info}

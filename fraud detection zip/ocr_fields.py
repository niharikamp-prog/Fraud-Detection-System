"""Module 2: OCR + field validation rules (Aadhaar, PAN, GSTIN, dates, invoice totals)."""
import re
from datetime import datetime
import cv2
import numpy as np

_reader = None


def get_reader():
    global _reader
    if _reader is None:
        import easyocr
        _reader = easyocr.Reader(["en"], gpu=False)
    return _reader


# Verhoeff checksum used by Aadhaar numbers
_D = [[0,1,2,3,4,5,6,7,8,9],[1,2,3,4,0,6,7,8,9,5],[2,3,4,0,1,7,8,9,5,6],[3,4,0,1,2,8,9,5,6,7],
      [4,0,1,2,3,9,5,6,7,8],[5,9,8,7,6,0,4,3,2,1],[6,5,9,8,7,1,0,4,3,2],[7,6,5,9,8,2,1,0,4,3],
      [8,7,6,5,9,3,2,1,0,4],[9,8,7,6,5,4,3,2,1,0]]
_P = [[0,1,2,3,4,5,6,7,8,9],[1,5,7,6,2,8,3,0,9,4],[5,8,0,3,7,9,6,1,4,2],[8,9,1,6,0,4,3,5,2,7],
      [9,4,5,3,1,2,6,8,7,0],[4,2,8,6,5,7,3,9,0,1],[2,7,9,3,8,0,6,4,1,5],[7,0,4,6,9,1,3,2,5,8]]


def verhoeff_ok(num):
    c = 0
    for i, ch in enumerate(reversed(num)):
        c = _D[c][_P[i % 8][int(ch)]]
    return c == 0


def _amount(s):
    try:
        return float(s.replace(",", ""))
    except ValueError:
        return None


def validate_text(text):
    findings, score = [], 0.0
    flat = text.replace("\n", " ")

    for m in re.findall(r"\b\d{4}\s?\d{4}\s?\d{4}\b", flat):
        digits = re.sub(r"\s", "", m)
        if not verhoeff_ok(digits):
            findings.append(f"Aadhaar-like number {m} fails Verhoeff checksum."); score += 40

    for m in re.findall(r"\b[A-Z]{5}\d{4}[A-Z]\b", flat):
        if m[3] not in "PCHFATBLJG":
            findings.append(f"PAN {m} has an invalid 4th-character category."); score += 30

    for m in re.findall(r"\b\d{2}[A-Z]{5}\d{4}[A-Z][A-Z\d]Z[A-Z\d]\b", flat):
        if int(m[:2]) > 38 or int(m[:2]) == 0:
            findings.append(f"GSTIN {m} has an invalid state code."); score += 30

    today = datetime.now()
    for d, mth, y in re.findall(r"\b(\d{1,2})[/-](\d{1,2})[/-](\d{4})\b", flat):
        try:
            dt = datetime(int(y), int(mth), int(d))
            if dt > today:
                findings.append(f"Date {d}/{mth}/{y} is in the future."); score += 20
        except ValueError:
            findings.append(f"Invalid calendar date {d}/{mth}/{y}."); score += 25

    def grab(label):
        m = re.search(r"(?:" + label + r")[^\d\n]{0,15}([\d,]+\.?\d*)", flat, re.I)
        return _amount(m.group(1)) if m else None

    sub, tax, tot = grab(r"sub\s?total"), grab(r"\b(?:gst|tax|vat)\b(?:\s*\d+%)?"), grab(r"grand\s?total|total\s?amount|\btotal")
    if sub is not None and tax is not None and tot is not None and abs(sub + tax - tot) > 1:
        findings.append(f"Arithmetic mismatch: subtotal {sub} + tax {tax} != total {tot}."); score += 45
    return {"score": float(min(100, score)), "findings": findings}


def analyze_fields(pil_img):
    arr = np.asarray(pil_img.convert("RGB"))
    results = get_reader().readtext(arr)
    text = "\n".join(t for _, t, _ in results)
    out = validate_text(text)
    boxed = arr.copy()
    low = 0
    for box, t, conf in results:
        pts = np.array(box, np.int32)
        flag = conf < 0.45
        low += flag
        cv2.polylines(boxed, [pts], True, (255, 0, 0) if flag else (0, 180, 0), 2)
    if results and low / len(results) > 0.3:
        out["findings"].append(f"{low}/{len(results)} text regions have low OCR confidence (blur, overwrite or re-print).")
        out["score"] = min(100, out["score"] + 15)
    out.update({"image": boxed, "text": text})
    return out

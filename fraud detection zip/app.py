import io, json
import numpy as np
import streamlit as st
from PIL import Image
from forensics import ela, copy_move
from metadata import analyze_metadata
from ocr_fields import analyze_fields
from scoring import fuse

st.set_page_config(page_title="Intelligent Document Fraud Detection", layout="wide")
st.title("Intelligent Document Fraud Detection")
st.caption("Computer vision + OCR + metadata forensics for IDs, invoices and certificates")

use_ocr = st.sidebar.checkbox("Run OCR field validation (slower)", value=True)
quality = st.sidebar.slider("ELA JPEG quality", 70, 95, 90)
up = st.file_uploader("Upload a document (JPG / PNG / PDF)", type=["jpg", "jpeg", "png", "pdf"])


def load_image(data, name):
    if name.lower().endswith(".pdf"):
        import fitz
        page = fitz.open(stream=data, filetype="pdf")[0]
        pix = page.get_pixmap(dpi=150)
        return Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")
    return Image.open(io.BytesIO(data)).convert("RGB")


@st.cache_resource
def warm():
    from ocr_fields import get_reader
    return get_reader()


if up:
    data = up.getvalue()
    img = load_image(data, up.name)
    with st.spinner("Analysing..."):
        e, c = ela(img, quality), copy_move(img)
        meta = analyze_metadata(data, up.name)
        fld = None
        if use_ocr:
            warm()
            fld = analyze_fields(img)
    visual = max(e["score"], c["score"])
    final, verdict = fuse({"visual": visual, "fields": fld["score"] if fld else None, "metadata": meta["score"]})

    st.subheader(f"Fraud risk: {final}/100  |  {verdict}")
    a, b, c3, d = st.columns(4)
    a.metric("Visual forensics", f"{visual:.0f}")
    b.metric("Field validation", f"{fld['score']:.0f}" if fld else "skipped")
    c3.metric("Metadata", f"{meta['score']:.0f}")
    d.metric("Final", f"{final:.0f}")

    t1, t2, t3, t4, t5 = st.tabs(["Original", "ELA heatmap", "Copy-move", "OCR fields", "Metadata"])
    t1.image(img, use_container_width=True)
    t2.image(e["image"], caption="Bright red/yellow = regions that compress differently (possible edits)", use_container_width=True)
    t3.image(c["image"], caption="Red lines connect duplicated regions", use_container_width=True)
    if fld:
        t4.image(fld["image"], caption="Red boxes = low OCR confidence", use_container_width=True)
        t4.text(fld["text"])
    t5.json(meta["info"] or {"info": "no metadata found"})

    all_findings = e["findings"] + c["findings"] + (fld["findings"] if fld else []) + meta["findings"]
    st.subheader("Why was it flagged?")
    for f in all_findings or ["No suspicious signals detected."]:
        st.write("- " + f)
    report = {"score": final, "verdict": verdict, "findings": all_findings}
    st.download_button("Download JSON report", json.dumps(report, indent=2), "report.json")
else:
    st.info("Upload a document to begin. Use make_samples.py to create a genuine + tampered invoice for the demo.")

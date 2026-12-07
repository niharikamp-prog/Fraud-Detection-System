"""Module 1: visual forensics (Error Level Analysis + copy-move detection)."""
import io
import cv2
import numpy as np
from PIL import Image


def ela(pil_img, quality=90, block=16):
    """Re-save as JPEG and compare. Edited regions compress differently."""
    rgb = pil_img.convert("RGB")
    buf = io.BytesIO()
    rgb.save(buf, "JPEG", quality=quality)
    resaved = Image.open(buf).convert("RGB")
    diff = np.abs(np.asarray(rgb, np.int16) - np.asarray(resaved, np.int16)).sum(axis=2).astype(np.float32)

    # block-level statistics: a tampered patch is an outlier among blocks
    h, w = diff.shape
    h2, w2 = h // block * block, w // block * block
    blocks = diff[:h2, :w2].reshape(h2 // block, block, w2 // block, block).mean(axis=(1, 3))
    mu, sd = blocks.mean(), blocks.std() + 1e-6
    z = (blocks - mu) / sd
    flagged = int((z > 4).sum())
    score = float(min(100, max(0, (z.max() - 4) * 20) + min(flagged, 20)))

    scaled = np.clip(diff / (diff.max() + 1e-6) * 255 * 2, 0, 255).astype(np.uint8)
    heat = cv2.applyColorMap(scaled, cv2.COLORMAP_JET)
    base = cv2.cvtColor(np.asarray(rgb), cv2.COLOR_RGB2BGR)
    overlay = cv2.cvtColor(cv2.addWeighted(base, 0.45, heat, 0.55, 0), cv2.COLOR_BGR2RGB)
    findings = []
    if score >= 40:
        findings.append(f"ELA: {flagged} block(s) compress very differently from the rest of the image (possible edit).")
    return {"score": score, "image": overlay, "findings": findings}


def copy_move(pil_img, min_dist=50, min_matches=30):
    """Detect duplicated regions inside one image using ORB feature matching."""
    bgr = cv2.cvtColor(np.asarray(pil_img.convert("RGB")), cv2.COLOR_RGB2BGR)
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    orb = cv2.ORB_create(nfeatures=3000)
    kp, des = orb.detectAndCompute(gray, None)
    out = bgr.copy()
    if des is None or len(kp) < 20:
        return {"score": 0.0, "image": cv2.cvtColor(out, cv2.COLOR_BGR2RGB), "findings": []}

    matches = cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(des, des, k=3)
    good = []
    for m in matches:
        if len(m) < 3:
            continue
        _, a, b = m  # m[0] is the keypoint matching itself
        if a.distance < 0.6 * b.distance:
            p1, p2 = np.array(kp[a.queryIdx].pt), np.array(kp[a.trainIdx].pt)
            if np.linalg.norm(p1 - p2) > min_dist:
                good.append((p1, p2))
    # A real clone gives many matches with the SAME shift vector; repeated letters do not.
    from collections import Counter
    def shift(p1, p2):
        v = p2 - p1
        if v[0] < 0 or (v[0] == 0 and v[1] < 0):
            v = -v
        return (int(round(v[0] / 8)), int(round(v[1] / 8)))
    counts = Counter(shift(p1, p2) for p1, p2 in good)
    best, n = counts.most_common(1)[0] if counts else (None, 0)
    good = [(p1, p2) for p1, p2 in good if shift(p1, p2) == best]
    for p1, p2 in good:
        cv2.line(out, tuple(p1.astype(int)), tuple(p2.astype(int)), (0, 0, 255), 1)
        cv2.circle(out, tuple(p1.astype(int)), 3, (0, 255, 0), -1)
    score = float(min(100, max(0, n - min_matches) * 8))
    findings = [f"Copy-move: {n} duplicated feature pairs found (possible cloned region)."] if n >= min_matches else []
    return {"score": score, "image": cv2.cvtColor(out, cv2.COLOR_BGR2RGB), "findings": findings}

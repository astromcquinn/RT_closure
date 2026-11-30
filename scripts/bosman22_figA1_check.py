#!/usr/bin/env python3
"""Read the tau_eff CDFs of Bosman et al. 2022, Fig. A1 (fixed 50 cMpc/h bins) from the
vector graphics of the published PDF (MNRAS 514, 55; page 75 of the journal, page 21 of the file)
and compare the 84-16 % widths with data/taueff_width_obs.txt, which was read from the arXiv PDF.

    python3 scripts/bosman22_figA1_check.py stac1046.pdf [page_index=20]

Needs pdfplumber and Pillow. The published figure is flattened: each CDF line is a set of filled
outline polygons (CMYK black 0.70-0.94; the band between the two CDFs is 0.35; text is 1.0).
The polygons of a panel are rasterized at 40 pixels per point; the upper CDF (non-detections at
their limits) is the top edge of the lines and the lower CDF (non-detections at infinity) their
bottom edge. Each step is one sightline; N is taken from the table (it equals N_los of their
Table A1). Constant offsets of the edges cancel in the width. Percentiles: numpy 'linear'.

Result 2026-11-30: both widths of all eight bins agree with the table to 0.0013 or better.
"""
import sys, os
import numpy as np
import pdfplumber
from PIL import Image, ImageDraw

pdf = sys.argv[1]
ipage = int(sys.argv[2]) if len(sys.argv) > 2 else 20
tab = {}
for l in open(os.path.join(os.path.dirname(__file__), "..", "data", "taueff_width_obs.txt")):
    if not l.startswith("#"):
        v = l.split(); tab[float(v[0])] = v
pg = pdfplumber.open(pdf).pages[ipage]
frames = [r for r in pg.rects if r["x1"] - r["x0"] > 150 and r["bottom"] - r["top"] > 80]
frames.sort(key=lambda r: (round(r["top"]), r["x0"]))
assert len(frames) == len(tab) == 8, (len(frames), len(tab))
S, HW = 40.0, 0.87          # pixels per point; half the thickness of the two overlaid strokes [pt]

def percentile(a, q):       # numpy 'linear', with infinities allowed at the top
    i = q * (len(a) - 1); lo = int(np.floor(i)); f = i - lo
    return a[lo] if f == 0 else (a[lo] * (1 - f) + a[lo + 1] * f if np.isfinite(a[lo + 1]) else np.inf)

print("# z N n_nondet  width_lo(pdf) width_lo(table)  width_hi(pdf) width_hi(table)")
worst = 0.0
for fr, z in zip(frames, sorted(tab)):
    x0, x1, y0, y1 = fr["x0"], fr["x1"], fr["top"], fr["bottom"]
    W, H = int((x1 - x0) * S) + 1, int((y1 - y0) * S) + 1
    im = Image.new("L", (W, H), 0); d = ImageDraw.Draw(im)
    for c in pg.curves:
        p = c["pts"]; col = c.get("non_stroking_color")
        if len(p) < 4 or not isinstance(col, (list, tuple)) or len(col) != 4 or not 0.6 < col[3] < 0.97:
            continue
        xs = [q[0] for q in p]; ys = [q[1] for q in p]
        if min(xs) < x0 - 1 or max(xs) > x1 + 1 or min(ys) < y0 - 1 or max(ys) > y1 + 1:
            continue
        d.polygon([((q[0] - x0) * S, (q[1] - y0) * S) for q in p], fill=255)
    a = np.array(im) > 0
    cols = np.where(a.any(axis=0))[0]
    top = a[:, cols].argmax(axis=0) / S + y0
    bot = (H - 1 - a[::-1, cols].argmax(axis=0)) / S + y0
    unit = (y1 - y0) / 1.05                       # the CDF axis runs from 0 to 1.05
    ppt = (x1 - x0) / 8.0                         # points per unit tau_eff (axis 0 to 8)
    tau = (cols / S) / ppt
    N, nd = int(tab[z][3]), int(tab[z][4])
    vals = []
    for edge, sgn in ((top + HW, +1), (bot - HW, -1)):
        k = np.maximum.accumulate(np.rint((y1 - edge) / unit * N).astype(int))
        v = []
        for i in np.where(np.diff(k) > 0)[0]:
            v += [tau[i + 1] + sgn * HW / ppt] * int(k[i + 1] - k[i])
        vals.append(np.sort(np.array(v)))
    up, lo = vals
    assert len(up) == N, (z, len(up), N)
    if len(lo) < N - nd:                          # the line's left end cap can hide the first step
        lo = np.sort(np.concatenate([[up[0]] * (N - nd - len(lo)), lo]))
    assert len(lo) == N - nd, (z, len(lo), N, nd)
    lo = np.concatenate([lo, np.full(nd, np.inf)])
    w_lo = percentile(up, 0.84) - percentile(up, 0.16)
    w_hi = percentile(lo, 0.84) - percentile(lo, 0.16)
    t_lo, t_hi = float(tab[z][5]), float(tab[z][9])
    for w, t in ((w_lo, t_lo), (w_hi, t_hi)):
        if np.isfinite(t): worst = max(worst, abs(w - t))
        else: assert not np.isfinite(w)
    print(f"{z:.3f} {N:3d} {nd:2d}  {w_lo:.4f} {t_lo:.4f}  {w_hi:.4f} {t_hi:.4f}")
print(f"# largest difference of a finite width: {worst:.4f}")

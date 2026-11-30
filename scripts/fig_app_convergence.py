#!/usr/bin/env python3
"""Appendix figure of main.tex: the uniform mean free path test of the moment
transport against the analytic transfer functions, at every resolution run.

usage: fig_app_convergence.py [--variants] [--inject2 [--order2]]
reads data/convergence/T_N<N>_l{4,1}.txt (tools/analysis/moment_transfer.py of
NewRadHydroCode, branch moment-order2), writes figures/fig_app_convergence.{pdf,png}

Columns: M1, OTVET, rays. Rows: lambda = L/4, lambda = L. Per resolution: the code
with the settings of the suite (first order, first-cell injection: moment_inject = 2
of NewRadHydroCode), and the exact linear solution of the discrete scheme
(data/convergence/Tlin_N*.txt, scripts/transfer_exact_linear.py). --variants adds,
at the reference resolution of each row, injection after and before the transport
(each with its exact linear solution) and second order with the first-cell injection.

--inject2: the same figure for the injection over the sources' first cell of
travel (moment_inject = 2 of NewRadHydroCode, docs/rt_moments.md section 10):
the points are data/convergence/T2_N<N>_l{4,1}.txt, the curves the columns
m1_inj2 / otvet_inj2 of data/convergence/Tlin2_N<N>_l{4,1}.txt (tools/analysis/
moment_transfer_exact.py). With --variants the open symbols at the reference
resolution are the two other injections. Written to
figures/fig_app_convergence_inject2.{pdf,png}; not in the paper.

--inject2 --order2: the first-cell injection with the second-order transport
(moment_order = 2, six transport updates per substep): the filled points are
data/convergence/T2o2_N<N>_l{4,1}.txt. With --variants the open symbols are
the first-order transport with the same injection at the same resolution
(T2_N<N>_l{4,1}.txt). With --lin it adds the linear solution of the
second-order scheme with its slope limiter inactive (Tlin2o2_N<N>_l{4,1}.txt,
moment_transfer_exact.py --order 2): a lower bound, not a prediction, since
the limiter acts on the white-noise sources of this test. Written to
figures/fig_app_convergence_inject2_o2.{pdf,png}; not in the paper.

Rays (third column): data/convergence/T_rays_N128_l{4,1}.txt (tools/analysis/
ray_transfer.cpp, branch rt-convergence-runs; sources in one cell in 512) at
ray pool sizes of 8, 15, 64 and 120 per cell, with the exact solution plus
white shot noise of rms SIG0 / sqrt(rays per cell) per cell (scripts/ray_noise.py;
rays per cell from data/convergence/rays_pool.txt).
"""
import os
import re
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import NullFormatter

here = os.path.dirname(os.path.abspath(__file__))
variants = "--variants" in sys.argv
order2 = "--order2" in sys.argv
lin2 = "--lin" in sys.argv
inject2 = "--inject2" in sys.argv or order2
T2, TLIN2, KEY2 = ("T2o2", "Tlin2o2", "_inj2_o2") if order2 else ("T2", "Tlin2", "_inj2_o1")
NS = (32, 64, 128, 256)
COL = {32: "#86b6ef", 64: "#3987e5", 128: "#1c5cab", 256: "#0d366b"}  # one hue, light to dark
NREF = 128  # resolution of the variants
POOLS = (8, 15, 64, 120)
RCOL = {8: "#f2b28a", 15: "#e57a3c", 64: "#b24a17", 120: "#6b2706"}  # a second hue, light to dark
SIG0 = 0.95  # rms per cell of the ray noise times sqrt(rays per cell), scripts/ray_noise.py
SRC = 512.0  # cells per source in the ray test: P_L / Lbar^2 = SRC cells
DASHDOT = (0, (4, 1.2, 1, 1.2))  # linear solution, injection after the transport
DOT = (0, (1, 1.2))  # linear solution, injection before the transport


def load_lin(N, frac, stem):
    """{column name: values} of a moment_transfer_exact.py table"""
    f = os.path.join(here, "..", "data", "convergence", "%s_N%d_l%d.txt" % (stem, N, frac))
    hdr = [ln for ln in open(f) if ln.startswith("# k*lam")][0]
    names = hdr[2:].split()
    a = np.loadtxt(f)
    return {n: a[:, i] for i, n in enumerate(names)}


def load(N, frac, stem="T"):
    f = os.path.join(here, "..", "data", "convergence", "%s_N%d_l%d.txt" % (stem, N, frac))
    if not os.path.exists(f):
        return None
    hdr = [ln for ln in open(f) if ln.startswith("# k*lam")][0]
    names = re.split(r"\s{2,}", hdr[2:].strip())
    a = np.array([[float(x) for x in ln.replace("(", " ").replace(")", " ").split()]
                  for ln in open(f) if not ln.startswith("#")])
    d = {n: a[:, i] for i, n in enumerate(names[:8])}
    for j, n in enumerate(names[8:]):
        n = re.sub(r"_N\d+_l\d", "", n)
        d[n], d["r_" + n] = a[:, 8 + 2 * j], a[:, 9 + 2 * j]
    return d


pool = {ln.split()[0]: float(ln.split()[1])
        for ln in open(os.path.join(here, "..", "data", "convergence", "rays_pool.txt"))}
fig, ax = plt.subplots(2, 3, figsize=(10.4, 5.7), sharex="row", sharey="row")
for ir, frac in enumerate((4, 1)):
    for ic, (m, lin, glf, name) in enumerate((("m1", "M1 lin", "M1 lin+GLF", "M1"),
                                              ("otvet", "OTVET lin", "OTVET lin+GLF", "OTVET"))):
        p = ax[ir, ic]
        fine = None
        for N in NS:
            d = load(N, frac)
            if d is None:
                continue
            if inject2:
                d2 = load(N, frac, T2)
                if d2 is None:
                    continue
                fine = d2
                kl = d2["k*lam"]
                if lin2 or not order2:
                    t2 = load_lin(N, frac, TLIN2)
                    p.loglog(t2["k*lam"], t2[m + "_inj2"], color=COL[N], lw=1.1, zorder=2.5)
                # (second order without the theory curves: the points of a run joined, to tell the runs apart)
                p.loglog(kl, d2[m + KEY2], ls="-" if order2 and not lin2 else "none", lw=0.9, marker="o", ms=4.2,
                         color=COL[N], mec="white", mew=0.5, zorder=3)
                if variants and order2:
                    d1 = load(N, frac, "T2")
                    p.loglog(kl, d1[m + "_inj2_o1"], ls=(0, (2.5, 1.5)), lw=0.9, color=COL[N], marker="D", ms=3.8,
                             mfc="white", mec=COL[N], mew=1.0, zorder=2.8)
                elif variants and N == NREF:
                    for key, mk in ((m + "_inj1_o1", "D"), (m + "_inj0_o1", "o")):
                        ok = d["r_" + key] > 0.5
                        p.loglog(kl[ok], d[key][ok], ls="none", marker=mk, ms=4.6 if mk == "o" else 4.0, mfc="none",
                                 mec=COL[N], mew=1.0, zorder=4)
                continue
            fine = d
            lam = N / frac
            f = 1 - np.exp(-1 / lam)
            kl = d["k*lam"]
            t = np.loadtxt(os.path.join(here, "..", "data", "convergence", "Tlin_N%d_l%d.txt" % (N, frac)))
            # columns: k lam, m1 inj1, m1 inj0, otvet inj1, otvet inj0, m1 inj2, otvet inj2
            jc = 1 if m == "m1" else 3
            p.loglog(t[:, 0], t[:, 5 if m == "m1" else 6], color=COL[N], lw=1.1, zorder=2.5)
            if variants and N == NREF:
                p.loglog(t[:, 0], t[:, jc], color=COL[N], lw=1.0, ls=DASHDOT, zorder=2.4)
                p.loglog(t[:, 0], t[:, jc + 1], color=COL[N], lw=1.0, ls=DOT, zorder=2.4)
            p.loglog(kl, d[m + "_inj2_o1"], ls="none", marker="o", ms=4.2, color=COL[N], mec="white", mew=0.5, zorder=3)
            if variants and N == NREF:
                for key, mk in ((m + "_inj1_o1", "^"), (m + "_inj0_o1", "o"), (m + "_inj2_o2", "s")):
                    ok = d["r_" + key] > 0.5
                    p.loglog(kl[ok], d[key][ok], ls="none", marker=mk, ms=4.6, mfc="none", mec=COL[N], mew=1.0, zorder=4)
        # analytic curves on the finest grid's k range, extended to the coarsest's first bin
        kmin = fine["k*lam"].min() * 0.75
        kk = np.geomspace(kmin, fine["k*lam"].max() * 1.05, 300)
        p.loglog(kk, np.arctan(kk) / kk, "k-", lw=1.8, zorder=2)
        cont = 1 / (1 + kk ** 2 / 3)
        if m == "otvet":
            cont *= 1 + 2 * np.pi ** 2 * kk / (3 * 7.66 * frac)  # lambda / L_O = 1 / (7.66 frac)
        p.loglog(kk, cont, color="0.4", ls="--", lw=1.4, zorder=2)
        p.set_ylim(2e-4 if frac == 4 else 3e-5, 1.5)
        p.set_xlim(kmin, fine["k*lam"].max() * 1.1)
        p.text(0.97, 0.94, r"%s, $\lambda=L%s$" % (name, "/4" if frac == 4 else ""), transform=p.transAxes,
               ha="right", va="top", fontsize=10)
        p.tick_params(which="both", direction="in", top=True, right=True, labelsize=8.5)
        p.xaxis.set_minor_formatter(NullFormatter())  # a range under two decades would label the minor ticks
        if ic == 0:
            p.set_ylabel(r"$T(k)$", fontsize=10)
        p.set_xlabel(r"$k\lambda$", fontsize=10)
    # the rays
    p = ax[ir, 2]
    d = load(NREF, frac, "T_rays")
    kl = d["k*lam"]
    kk = np.geomspace(kmin, kl.max() * 1.05, 300)
    ex = np.arctan(kk) / kk
    p.loglog(kk, ex, "k-", lw=1.8, zorder=2)
    for f in POOLS:
        nray = pool["rays_N%d_l%d_f%d" % (NREF, frac, f)]
        p.loglog(kk, np.sqrt(ex ** 2 + SIG0 ** 2 / nray / SRC), color=RCOL[f], lw=1.1, zorder=2.5)
        p.loglog(kl, d["rays_f%d" % f], ls="none", marker="o", ms=4.2, color=RCOL[f], mec="white", mew=0.5, zorder=3)
    p.loglog(kl, d["rays_f15_avg"], ls="none", marker="o", ms=4.6, mfc="none", mec=RCOL[15], mew=1.0, zorder=4)
    p.text(0.97, 0.94, r"Rays, $\lambda=L%s$" % ("/4" if frac == 4 else ""), transform=p.transAxes,
           ha="right", va="top", fontsize=10)
    p.tick_params(which="both", direction="in", top=True, right=True, labelsize=8.5)
    p.xaxis.set_minor_formatter(NullFormatter())
    p.set_xlabel(r"$k\lambda$", fontsize=10)

h = [Line2D([], [], color="k", lw=1.8, label=r"$(k\lambda)^{-1}\arctan(k\lambda)$"),
     Line2D([], [], color="0.4", ls="--", lw=1.4, label="closure's linear theory")]
h += [Line2D([], [], ls="-" if order2 and not lin2 else "none", lw=0.9, marker="o", ms=4.5, color=COL[N],
             label=(r"$2^{\rm nd}$ order, first-cell injection, $%d^3$" if order2 else
                    r"code, first-cell injection, $%d^3$" if inject2 else r"code, $%d^3$") % N) for N in NS
      if not inject2 or load(N, 4, T2) is not None]
ax[0, 0].legend(handles=h, fontsize=7.4, loc="lower left", frameon=False, handlelength=1.8, labelspacing=0.35)
h = [Line2D([], [], color=COL[NREF], lw=1.1, label="linear theory of the\ndiscretized equations")]
if variants:
    h += [Line2D([], [], color=COL[NREF], lw=1.0, ls=DASHDOT, marker="^", ms=4.6, mfc="none", mec=COL[NREF],
                 label=r"inject after, $%d^3$" % NREF),
          Line2D([], [], color=COL[NREF], lw=1.0, ls=DOT, marker="o", ms=4.6, mfc="none", mec=COL[NREF],
                 label=r"inject before, $%d^3$" % NREF),
          Line2D([], [], ls="none", marker="s", ms=4.6, mfc="none", mec=COL[NREF], label=r"$2^{\rm nd}$ order solver, $%d^3$" % NREF)]
ax[1, 1 if variants else 0].legend(handles=h, fontsize=7.4, loc="lower left", frameon=False,
                                   handlelength=3.0 if variants else 1.8, labelspacing=0.35)
h = [Line2D([], [], ls="none", marker="o", ms=4.5, color=RCOL[f],
            label=r"Rays, $%d^3$, pool %d%s" % (NREF, f, {15: " (suite)", 64: " (original)"}.get(f, ""))) for f in POOLS]
ax[0, 2].legend(handles=h, fontsize=7.4, loc="lower left", frameon=False, handlelength=1.8, labelspacing=0.35)
h = [Line2D([], [], color=RCOL[15], lw=1.1, label="arctan with shot noise\nof Rays"),
     Line2D([], [], ls="none", marker="o", ms=4.6, mfc="none", mec=RCOL[15], label="pool 15, mean of 16 substeps")]
ax[1, 2].legend(handles=h, fontsize=7.4, loc="lower left", frameon=False, handlelength=1.8, labelspacing=0.35)
fig.tight_layout(h_pad=0.6, w_pad=0.4)
out = os.path.join(here, "..", "figures", "fig_app_convergence" + ("_inject2_o2" if order2 else "_inject2" if inject2 else ""))
fig.savefig(out + ".pdf")
fig.savefig(out + ".png", dpi=170)

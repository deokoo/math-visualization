# -*- coding: utf-8 -*-
"""Numeric sanity check for all eight series (no rendering)."""
import numpy as np
from infinite_series_scene import (SeriesData, ensure_formulas, init_layers,
                                   render_frame, W, H, FPS, NFRAMES)


def chk(name, arr, finite=True):
    a = np.asarray(arr, dtype=float)
    ok = np.isfinite(a).all() if finite else True
    print("%-14s shape=%-12s finite=%s  min=% .4f  max=% .4f" %
          (name, str(a.shape), ok, np.nanmin(a), np.nanmax(a)))
    if finite:
        assert ok, name + " has NaN/Inf"
    return a


ensure_formulas()
init_layers()
d = SeriesData()

chk("geo terms", d.n_geo ** 0.6)
g = np.cumsum(0.6 ** d.n_geo)
assert abs(g[-1] - 1.0 / (1.0 - 0.6)) < 1e-9
print("  geometric S60=%.6f  1/(1-r)=%.6f" % (g[-1], 1 / 0.4))

chk("p grid zeta", d.zeta)
zi = np.interp(2.0, d.pgrid, d.zeta)
assert abs(zi - np.pi ** 2 / 6.0) < 3e-3, (zi, np.pi ** 2 / 6)
print("  zeta(2)~%.6f  pi^2/6=%.6f" % (zi, np.pi ** 2 / 6))

chk("harmonic", d.H)
assert d.H[-1] > d.lnH[-1] - 0.01 and d.H[-1] < d.lnH[-1] + 0.01
print("  H400=%.6f  ln400+gamma=%.6f" % (d.H[-1], d.lnH[-1]))

chk("alternating", d.A)
assert abs(d.A[-1] - np.log(2.0)) < 0.01
print("  S400=%.6f  ln2=%.6f" % (d.A[-1], np.log(2.0)))

chk("ratio terms", d.a_r)
r = d.r_r[-1]
assert abs(r - 0.5) < 0.02
assert np.all(np.diff(d.r_r) < 0)
print("  a_{n+1}/a_n at n=80: %.6f (-> 0.5)" % r)

chk("integral terms", d.a_i)
approx = float(np.sum(d.a_i))
assert approx < 2.0
print("  sum 1/n^2 (n=1..20) = %.6f  < 2" % approx)

chk("condensed terms", d.b_c)
assert d.b_c[-1] > 0.1 and d.a_c[-1] < d.b_c[-1]
print("  b_8=%.6f  a_120=%.6f" % (d.b_c[-1], d.a_c[-1]))

chk("fourier S_N", d.S_f, finite=True)
over = float(np.max(d.S_f[40]))
assert 1.15 < over < 1.25
print("  Gibbs overshoot N=40: %.6f (expected ~1.179)" % over)

# a few frames must all render without exceptions
for idx in (0, 300, 900, 1500, 2099):
    im = render_frame(d, idx)
    assert im.size == (W, H)
print("frame renders OK at 0/300/900/1500/2099")
print("time=%.1fs frames=%d size=%dx%d" % (NFRAMES / FPS, NFRAMES, W, H))
assert NFRAMES == 2100
print("PRECHECK PASS")

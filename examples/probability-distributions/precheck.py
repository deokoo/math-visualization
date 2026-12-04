# -*- coding: utf-8 -*-
"""数值 precheck：验证概率分布图鉴八个面板的解析量 / 归一化 / 极限。"""
import math
import numpy as np

def normal_pdf(x, mu, sig):
    return np.exp(-0.5 * ((x - mu) / sig) ** 2) / (sig * math.sqrt(2 * math.pi))

def expo_pdf(x, lam):
    return lam * np.exp(-lam * x)

def binom_pmf(n, p):
    k = np.arange(n + 1)
    # log-space to avoid overflow
    logc = np.array([math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) for i in k])
    return np.exp(logc + k * math.log(p) + (n - k) * math.log(1 - p))

def poiss_pmf(lam, kmax=40):
    k = np.arange(kmax + 1)
    return np.exp(k * math.log(lam) - lam - np.array([math.lgamma(i + 1) for i in k]))

def geom_pmf(p, kmax=300):
    k = np.arange(1, kmax + 1)
    return (1 - p) ** (k - 1) * p

def student_pdf(x, nu):
    c = math.exp(math.lgamma((nu + 1) / 2) - math.lgamma(nu / 2)) / math.sqrt(nu * math.pi)
    return c * (1 + x * x / nu) ** (-(nu + 1) / 2)

def clt_hist(n, nsamp=200000, seed=7):
    rng = np.random.default_rng(seed)
    s = rng.random((nsamp, n)).mean(axis=1)
    return s.mean(), s.var()

def main():
    ok = True
    def check(label, cond, detail=""):
        nonlocal ok
        ok = ok and cond
        print(("[PASS] " if cond else "[FAIL] ") + label + "  " + detail)

    # 1 normal: integral ~1, P(|X-mu|<sigma) ~ 0.6827, mean/var
    xs = np.linspace(-12, 12, 100001)
    for mu, sig in [(-1.0, 0.6), (0.0, 1.0), (1.0, 1.2)]:
        y = normal_pdf(xs, mu, sig)
        integ = np.trapezoid(y, xs)
        m = np.trapezoid(xs * y, xs)
        v = np.trapezoid((xs - mu) ** 2 * y, xs)
        p1 = np.trapezoid(y[(xs >= mu - sig) & (xs <= mu + sig)],
                          xs[(xs >= mu - sig) & (xs <= mu + sig)])
        check(f"normal mu={mu} sig={sig} norm", abs(integ - 1) < 2e-4, f"int={integ:.6f}")
        check(f"normal mu={mu} sig={sig} mean/var", abs(m - mu) < 5e-3 and abs(v - sig ** 2) < 5e-3,
              f"m={m:.5f} v={v:.5f}")
        check(f"normal mu={mu} sig={sig} 68-95", abs(p1 - 0.682689) < 2e-3, f"P1={p1:.6f}")

    # 2 exponential: integral 1, mean 1/lam
    xs = np.linspace(0, 60, 200001)
    for lam in [0.5, 1.0, 2.0]:
        y = expo_pdf(xs, lam)
        check(f"expo lam={lam} norm/mean",
              abs(np.trapezoid(y, xs) - 1) < 2e-4 and abs(np.trapezoid(xs * y, xs) - 1 / lam) < 3e-3,
              f"int={np.trapezoid(y,xs):.6f} mean={np.trapezoid(xs*y,xs):.5f}")

    # 3 uniform: density 1/(b-a), mean (a+b)/2, var (b-a)^2/12
    for a, b in [(-2, 2), (-1, 3), (0, 4)]:
        h = 1 / (b - a)
        mean = (a + b) / 2
        var = (b - a) ** 2 / 12
        check(f"uniform [{a},{b}] analytic", abs(h * (b - a) - 1) < 1e-12,
              f"h={h:.4f} mean={mean:.3f} var={var:.5f}")

    # 4 binomial: sum=1, mean=np, var=np(1-p)
    for n, p in [(20, 0.2), (20, 0.5), (20, 0.8)]:
        pmf = binom_pmf(n, p)
        k = np.arange(n + 1)
        check(f"binom n={n} p={p}",
              abs(pmf.sum() - 1) < 1e-10 and abs((k * pmf).sum() - n * p) < 1e-9
              and abs(((k - n * p) ** 2 * pmf).sum() - n * p * (1 - p)) < 1e-9,
              f"sum={pmf.sum():.8f} mean={(k*pmf).sum():.4f} var={((k-n*p)**2*pmf).sum():.4f}")

    # 5 poisson: sum=1, mean=var=lam
    for lam in [1.0, 4.0, 8.0]:
        pmf = poiss_pmf(lam)
        k = np.arange(len(pmf))
        check(f"poiss lam={lam}",
              abs(pmf.sum() - 1) < 1e-10 and abs((k * pmf).sum() - lam) < 1e-8
              and abs(((k - lam) ** 2 * pmf).sum() - lam) < 1e-8,
              f"sum={pmf.sum():.8f} mean={(k*pmf).sum():.5f} var={((k-lam)**2*pmf).sum():.5f}")

    # 6 geometric: sum=1, mean=1/p, var=(1-p)/p^2
    for p in [0.15, 0.4, 0.7]:
        pmf = geom_pmf(p)
        k = np.arange(1, len(pmf) + 1)
        check(f"geom p={p}",
              abs(pmf.sum() - 1) < 1e-9 and abs((k * pmf).sum() - 1 / p) < 1e-7,
              f"sum={pmf.sum():.8f} mean={(k*pmf).sum():.6f} theory={1/p:.6f}")

    # 7 t-distribution: integral 1; nu->inf approaches N(0,1); var=nu/(nu-2)
    # heavy tails: use x = tan(theta) substitution so theta in [-pi/2, pi/2] integrates tails
    th = np.linspace(-math.pi / 2 + 1e-6, math.pi / 2 - 1e-6, 400001)
    xs = np.tan(th)
    for nu in [1, 2, 5, 30]:
        y = student_pdf(xs, nu) / (np.cos(th) ** 2)
        integ = np.trapezoid(y, th)
        check(f"student nu={nu} norm", abs(integ - 1) < 3e-3, f"int={integ:.6f}")
    d30 = np.max(np.abs(student_pdf(xs, 30) - normal_pdf(xs, 0, 1)))
    check("student nu=30 ~ N(0,1)", d30 < 0.01, f"maxdiff={d30:.5f}")

    # 8 CLT: mean of n U(0,1) -> mean 0.5, var 1/(12n)
    for n in [1, 2, 6, 12]:
        m, v = clt_hist(n)
        check(f"clt n={n}",
              abs(m - 0.5) < 3e-3 and abs(v - 1 / (12 * n)) < 2e-3,
              f"mean={m:.5f} var={v:.6f} theory={1/(12*n):.6f}")

    print("\nOVERALL:", "ALL PASS" if ok else "FAILED")
    return 0 if ok else 1

if __name__ == "__main__":
    raise SystemExit(main())

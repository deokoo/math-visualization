# -*- coding: utf-8 -*-
"""等价无穷小与重要极限 —— 数值预检（纯 Taylor 高精度，避免抵消误差）"""
import math

E = math.e
CHECKS = 0
FAILED = []


def ok(name, cond, info=""):
    global CHECKS
    CHECKS += 1
    if not cond:
        FAILED.append((name, info))
        print("FAIL", name, info)


def tsin(x):
    s, term = 0.0, x
    for k in range(1, 30):
        s += term
        term *= -x * x / ((2 * k) * (2 * k + 1))
    return s


def tcos(x):
    s, term = 1.0, 1.0
    for k in range(1, 30):
        term *= -x * x / ((2 * k - 1) * (2 * k))
        s += term
    return s


def ttan(x):
    return tsin(x) / tcos(x)


def texpm1(x):
    s, term = x, x
    for k in range(1, 40):
        term *= x / (k + 1)
        s += term
    return s


def tlog1p(x):
    s, term = x, x
    for k in range(1, 40):
        term *= -x
        s += term / (k + 1)
    return s


def tarcsin(x):
    s, term = x, x
    for k in range(1, 30):
        term *= x * x * (2 * k - 1) ** 2 / ((2 * k) * (2 * k + 1))
        s += term
    return s


def tarctan(x):
    s, term = x, x
    for k in range(1, 30):
        term *= -x * x
        s += term / (2 * k + 1)
    return s


def tminus_sin(x):
    """x - sin x = x^3/6 - x^5/120 + ... 直接级数，无抵消"""
    s, term = x ** 3 / 6.0, x ** 3 / 6.0
    for k in range(1, 20):
        term *= -x * x / ((2 * k + 2) * (2 * k + 3))
        s += term
    return s


def ttan_minus_x(x):
    """tan x - x = x^3/3 + 2x^5/15 + ... 用 sin/cos 差再除，x<=0.3 时精度足"""
    return ttan(x) - x


def one_minus_cos(x):
    """1 - cos x 直接级数，无抵消"""
    s, term = 0.0, x * x / 2.0
    for k in range(0, 25):
        s += ((-1) ** k) * term
        term *= x * x / ((2 * k + 3) * (2 * k + 4))
    return s


# 1. 定义：alpha ~ beta <=> alpha/beta -> 1
for x in (0.6, 0.3, 0.15, 0.08, 0.04, 0.02, 0.01):
    ok("def sin/x->1 x=%.3f" % x, abs(tsin(x) / x - 1) < x * x / 6 + 1e-9)
    ok("def sin/x monotone x=%.3f" % x, tsin(x) / x < tsin(x / 2) / (x / 2))

# 2. 夹逼：sin x <= x <= tan x
for x in (0.05, 0.2, 0.4, 0.6, 0.8, 1.0):
    ok("squeeze x=%.2f" % x, tsin(x) <= x <= ttan(x) + 1e-12)

# 3. 第二重要极限：(1+1/n)^n -> e 单调上升
prev = 0.0
for n in (1, 2, 3, 5, 8, 12, 20, 30, 50, 80, 120, 200):
    v = (1 + 1.0 / n) ** n
    ok("e-seq incr n=%d" % n, v > prev and v < E)
    ok("e-seq err n=%d" % n, E - v < 2.0 / n)
    prev = v
ok("e-seq near e", abs((1 + 1 / 200.0) ** 200 - E) < 0.014)

# 4. 七大等价无穷小家族 f(x)/x -> 1
FAMILY = {
    "sin": lambda x: tsin(x) / x,
    "tan": lambda x: ttan(x) / x,
    "arcsin": lambda x: tarcsin(x) / x,
    "arctan": lambda x: tarctan(x) / x,
    "ln(1+x)": lambda x: tlog1p(x) / x,
    "e^x-1": lambda x: texpm1(x) / x,
    "(1+x)^a-1/ax": lambda x: texpm1(0.5 * tlog1p(x)) / (0.5 * x),
}
for name, fn in FAMILY.items():
    for x in (0.05, 0.1, 0.2, 0.4):
        ok("family %s x=%.2f" % (name, x), abs(fn(x) - 1) < 0.6 * x + 1e-9)
    v_far, v_near = fn(0.4), fn(0.1)
    ok("family converge %s" % name, abs(v_near - 1) < abs(v_far - 1))

# 5. 二阶 / 三阶等价
for x in (0.02, 0.05, 0.1, 0.2, 0.4):
    ok("1-cos~x2/2 x=%.2f" % x, abs(one_minus_cos(x) / (x * x / 2) - 1) < 0.042)
    ok("x-sin~x3/6 x=%.2f" % x, abs(tminus_sin(x) / (x ** 3 / 6) - 1) < 0.045)
    ok("tan-x~x3/3 x=%.2f" % x, abs(ttan_minus_x(x) / (x ** 3 / 3) - 1) < 0.075)
    ok("tan-sin~x3/2 x=%.2f" % x,
       abs((ttan(x) - tsin(x)) / (x ** 3 / 2) - 1) < 0.08)

# 6. 加减陷阱：tan x - sin x = x^3/2 + ...
for x in (0.02, 0.05, 0.1, 0.2):
    naive = abs(x - x)          # 粗暴替换得 0
    val = (ttan(x) - tsin(x)) / (x ** 3)
    ok("trap x=%.2f" % x, abs(val - 0.5) < 0.06 and naive == 0.0)

# 7. 复合替换链极限 = 6
def composite(x):
    num = tsin(3 * x * x) * tlog1p(2 * x)
    den = texpm1(x * x) * x
    return num / den


for x in (0.2, 0.1, 0.05, 0.02):
    ok("composite x=%.2f" % x, abs(composite(x) - 6) < 6.5 * x + 0.005)
    ok("composite conv x=%.2f" % x, abs(composite(x / 2) - 6) < abs(composite(x) - 6))

# 8. 阶数阶梯：x=0.1 时三阶大小
x = 0.1
ok("order1 val", abs(x - 0.1) < 1e-12)
ok("order2 val", abs(one_minus_cos(x) - 0.0049958347) < 2e-7)
ok("order3 val", abs(tminus_sin(x) - 0.000166583) < 2e-8)
ok("order ratio 2/1", one_minus_cos(x) / x < 0.06)
ok("order ratio 3/2", tminus_sin(x) / one_minus_cos(x) < 0.04)

# 9. 传递性 alpha~beta, beta~gamma => alpha~gamma
for x in (0.02, 0.05, 0.1):
    a, b, c = tsin(x), x, tlog1p(x)
    ok("transitive x=%.2f" % x, abs(a / b - 1) < 0.006 and abs(b / c - 1) < 0.12
       and abs(a / c - 1) < 0.12)

print("PRECHECK %d/%d passed" % (CHECKS - len(FAILED), CHECKS))
if FAILED:
    raise SystemExit(1)

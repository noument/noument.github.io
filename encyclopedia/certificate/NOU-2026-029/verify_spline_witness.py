#!/usr/bin/env python3
"""Exact verifier for the spline witness of Section 4.4: sup_D Q > 1260899/10^7.

Python standard library only. Integers and fractions are exact; logarithms come from decimal's
correctly rounded ln with an explicit error bound. Input: spline-witness.json beside this file.

Witness: Phi(r) = W1*(M1 * M1~)(r) + W2*(M2 * M2~)(r), M_j hat splines with integer coefficients on
step h = 1/m1; h3(x) = -Phi'(|x|)/(2 pi |x|) on R^3.
  (i)   3D Fourier transform of h3 = 1D Fourier transform of Phi = W1|M1^|^2 + W2|M2^|^2 >= 0 (identity).
  (ii)  h3 <= 0 for |x| >= 1  <=>  Phi'(r) >= 0 for r >= 1: per cell a quadratic in exact integers.
  (iii) Q = int h3 / int |x|^-2 h3, with int h3 = int Phi and W = -2 int_0^inf Phi'(r)/r dr.
"""
import json
import sys
import time
from decimal import Decimal, Context, getcontext, ROUND_HALF_EVEN
from fractions import Fraction
from pathlib import Path

if not __debug__:
    raise SystemExit("Verification requires assertions: run without -O/-OO and without PYTHONOPTIMIZE.")

getcontext().prec = 400  # every product and sum below is exact or far below the stated error
LN = Context(prec=100, rounding=ROUND_HALF_EVEN)
LN_ERR = Decimal(10) ** -99  # ln((k+1)/k) <= ln 2 < 1, so one unit in the 100th digit is <= 1e-99

src = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "spline-witness.json"
data = json.loads(src.read_text())
t0 = time.time()

m1 = int(data["m1"])
R1 = int(round(data["R0"]))
N1 = R1 * m1
N2 = N1 + m1
W1 = int(data["W1"])
W2 = int(data["W2"])
X = [int(v) for v in data["X"]]
assert (m1, R1, W1, W2) == (800, 6, 10**4, 146), "constants differ from Section 4.4"
assert len(X) == N1 - 1
Y = [8 * N1 * R1 if i < m1 else -(N2 - i) for i in range(1, N2)]
print("m1", m1, "R1", R1, "len X", len(X), "len Y", len(Y), "W1", W1, "W2", W2, "max|X|", max(abs(v) for v in X))


def autocorr(v):
    """Direct exact integer autocorrelation, no packing."""
    n = len(v)
    return [sum(v[j + d] * v[j] for j in range(n - d)) for d in range(n)]


a1 = autocorr(X)
a2 = autocorr(Y)
a = [W1 * (a1[d] if d < len(a1) else 0) + W2 * a2[d] for d in range(len(a2))]
print("autocorrelations done", round(time.time() - t0, 1), "s; max |a| has", len(str(max(abs(v) for v in a))), "digits")


def ga(seq, d):
    d = abs(d)
    return seq[d] if d < len(seq) else 0


def quad_coef(seq, k):
    """2*Phi'((k+t)h) = A + B t + C t^2, from the cubic B-spline derivative on [k, k+1] (own derivation)."""
    p, q, r, s = ga(seq, k - 1), ga(seq, k), ga(seq, k + 1), ga(seq, k + 2)
    return (r - p, 2 * p - 4 * q + 2 * r, -p + 3 * q - 3 * r + s)


def nonneg_on_unit(A, B, C):
    if A < 0 or A + B + C < 0:
        return False
    if C > 0 and B < 0 and -B < 2 * C:  # interior minimum
        return 4 * A * C - B * B >= 0
    return True


def exterior_bad(seq):
    return [k for k in range(m1, len(seq) + 3) if not nonneg_on_unit(*quad_coef(seq, k))]


bad = exterior_bad(a)
print("exterior cells checked:", len(a) + 3 - m1, "failing:", len(bad))
assert not bad, bad[:5]
assert quad_coef(a, len(a) + 2) == (0, 0, 0)  # past the support everything is zero

assert exterior_bad(a1), "control: unrepaired X passed"
Xbad = X[: m1 - 1] + [-v for v in X[m1 - 1:]]
abad1 = autocorr(Xbad)
abad = [W1 * (abad1[d] if d < len(abad1) else 0) + W2 * a2[d] for d in range(len(a2))]
assert exterior_bad(abad), "control: full witness with reversed tail passed"
print("negative controls fail as they must")


def W_enclosure(seq):
    """(lo, hi) enclosing W = -sum_k int_0^1 (A+Bt+Ct^2)/(k+t) dt.
    int_0^1 (A+Bt+Ct^2)/(k+t) dt = C/2 + (B - kC) + (A - kB + k^2 C) ln((k+1)/k); for k = 0, A = 0."""
    A0, B0, C0 = quad_coef(seq, 0)
    assert A0 == 0
    rat = -(Fraction(B0) + Fraction(C0, 2))
    logpart = Decimal(0)
    err = Decimal(0)
    for k in range(1, len(seq) + 3):
        A, B, C = quad_coef(seq, k)
        if (A, B, C) == (0, 0, 0):
            continue
        rat -= Fraction(C, 2) + (B - k * C)
        c = A - k * B + k * k * C
        ln = LN.ln(LN.divide(Decimal(k + 1), Decimal(k)))
        logpart -= Decimal(c) * ln
        # rounded quotient moves ln by <= 2e-99; ln rounding adds <= 1e-99
        err += abs(Decimal(c)) * 3 * LN_ERR
    ratd = Decimal(rat.numerator) / Decimal(rat.denominator)
    err += Decimal(10) ** -300 * (abs(ratd) + abs(logpart) + 1)
    mid = ratd + logpart
    return mid - err, mid + err


I_exact = Fraction(W1 * sum(X) ** 2 + W2 * sum(Y) ** 2, m1 * m1)
Wlo, Whi = W_enclosure(a)
assert Wlo > 0
Id = Decimal(I_exact.numerator) / Decimal(I_exact.denominator)
Qlo = Id / Whi * (1 - Decimal(10) ** -300)
Qhi = Id / Wlo * (1 + Decimal(10) ** -300)
assert (Whi - Wlo) / Wlo < Decimal(10) ** -94
print("W enclosure relative width", float((Whi - Wlo) / Wlo))
print("Q in [%s, %s]" % (str(Qlo)[:45], str(Qhi)[:45]))
claim = Decimal(1260899) / Decimal(10000000)
assert Qlo > claim, "claimed lower bound not reached"
print("Q_lo - 1/8 =", str(Qlo - Decimal(1) / 8)[:30])

# positive control: truncated to the unit ball the witness lies in the Turan cone, so Q <= 1/8
Xc = X[: m1 - 1]
ac = autocorr(Xc)
assert not exterior_bad(ac)
Wclo, Wchi = W_enclosure(ac)
Qchi = Decimal(sum(Xc) ** 2) / Decimal(m1 * m1) / Wclo * (1 + Decimal(10) ** -300)
print("Turan control Q <=", str(Qchi)[:40])
assert Qchi < Decimal(1) / 8

# formula check against the definition: Phi(r) = sum_j W_j int M_j(t) M_j(t+r) dt in exact fractions.
# Between consecutive breakpoints the integrand is a quadratic, so Simpson's rule is exact.
h = Fraction(1, m1)


def hat_spline(coefs, t):
    s = t / h
    i = s.numerator // s.denominator
    f = s - i
    lo = coefs[i - 1] if 1 <= i <= len(coefs) else 0
    hi = coefs[i] if 1 <= i + 1 <= len(coefs) else 0
    return lo * (1 - f) + hi * f


def phi_exact(r):
    tot = Fraction(0)
    for coefs, wgt in ((X, W1), (Y, W2)):
        end = (len(coefs) + 1) * h
        pts = [j * h for j in range(0, len(coefs) + 2)]
        cuts = sorted(set(pts) | set(p - r for p in pts if 0 <= p - r <= end))
        acc = Fraction(0)
        for u, v in zip(cuts, cuts[1:]):
            g = lambda t: hat_spline(coefs, t) * hat_spline(coefs, t + r)
            acc += (v - u) / 6 * (g(u) + 4 * g((u + v) / 2) + g(v))
        tot += wgt * acc
    return tot


for k, t in ((m1 + 3, Fraction(3, 10)), (2 * m1 + 1, Fraction(3, 4)), (N1 + 5, Fraction(1, 2))):
    r = (k + t) * h
    eps = h / 64
    A, B, C = quad_coef(a, k)
    num = (phi_exact(r + eps) - phi_exact(r - eps)) / (2 * eps)
    # Phi is a cubic on the cell with third derivative C/h^2, so the central difference is
    # Phi prime plus (C/h^2) * eps^2 / 6, exactly.
    formula = Fraction(A + B * t + C * t * t, 2) + Fraction(C) / (h * h) * eps * eps / 6
    print("Phi' from the definition equals the cell formula at r =", float(r), ":", num == formula)
    assert num == formula

print("PASS: sup_D Q > 1260899/10000000;", round(time.time() - t0, 1), "s")

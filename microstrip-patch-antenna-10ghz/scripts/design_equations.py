"""Closed-form first estimate of the patch and feed-line dimensions.

Transmission-line model of a rectangular microstrip patch (Hammerstad
formulas, as given for example in Balanis, "Antenna Theory", ch. 14).
These are starting values; the final geometry was tuned in the EM solver.
"""

from __future__ import annotations

from math import exp, log, pi, sqrt

from ansoft import design_parameters

C = 299_792_458.0
F0 = 10e9            # Hz
ER = 2.33            # Arlon DiClad 870
H = 1.524e-3         # m


def effective_permittivity(width: float, er: float = ER, h: float = H) -> float:
    """Quasi-static value, valid for width/h >= 1."""
    return (er + 1) / 2 + (er - 1) / 2 / sqrt(1 + 12 * h / width)


def patch(f0: float = F0, er: float = ER, h: float = H) -> dict[str, float]:
    width = C / (2 * f0) * sqrt(2 / (er + 1))
    eeff = effective_permittivity(width, er, h)
    u = width / h
    delta = 0.412 * h * (eeff + 0.3) * (u + 0.264) / ((eeff - 0.258) * (u + 0.8))
    length = C / (2 * f0 * sqrt(eeff)) - 2 * delta
    return {"W": width, "L": length, "eps_eff": eeff, "delta_L": delta}


def feed_width(z0: float = 50.0, er: float = ER, h: float = H) -> float:
    """Microstrip synthesis formula for a target characteristic impedance."""
    a = z0 / 60 * sqrt((er + 1) / 2) + (er - 1) / (er + 1) * (0.23 + 0.11 / er)
    ratio = 8 * exp(a) / (exp(2 * a) - 2)
    if ratio > 2:
        b = 377 * pi / (2 * z0 * sqrt(er))
        ratio = 2 / pi * (b - 1 - log(2 * b - 1)
                          + (er - 1) / (2 * er) * (log(b - 1) + 0.39 - 0.61 / er))
    return ratio * h


def main():
    estimate = patch()
    final = design_parameters()
    wf = feed_width()
    guided = C / (F0 * sqrt(effective_permittivity(final["Wf"] * 1e-3)))
    print(f"f0 = {F0 / 1e9:g} GHz, er = {ER}, h = {H * 1e3} mm")
    print(f"eps_eff = {estimate['eps_eff']:.3f}, delta_L = {estimate['delta_L'] * 1e3:.3f} mm")
    print(f"{'dimension':<26}{'analytic':>10}{'final':>10}")
    for label, analytic, tuned in (
        ("patch width W (mm)", estimate["W"] * 1e3, final["W"]),
        ("patch length L (mm)", estimate["L"] * 1e3, final["L"]),
        ("50 ohm feed width (mm)", wf * 1e3, final["Wf"]),
        ("guided wavelength / Lf", guided * 1e3, final["Lf"]),
    ):
        print(f"{label:<26}{analytic:>10.2f}{tuned:>10.2f}")


if __name__ == "__main__":
    main()

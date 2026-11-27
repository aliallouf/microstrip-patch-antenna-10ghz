"""Figures of merit computed from a discrete S11 sweep."""

from __future__ import annotations

import numpy as np

from ansoft import Solution


def db(value):
    return 20 * np.log10(np.abs(value))


def band_edges(frequency: np.ndarray, level_db: np.ndarray, limit: float = -10.0):
    """Edges of the band below ``limit`` that contains the minimum.

    Edges are linearly interpolated (in dB) between neighbouring sweep points.
    Returns ``(None, None)`` if the band is not closed inside the sweep.
    """
    low = high = int(np.argmin(level_db))
    if level_db[low] >= limit:
        return None, None
    while low > 0 and level_db[low - 1] < limit:
        low -= 1
    while high < len(level_db) - 1 and level_db[high + 1] < limit:
        high += 1
    if low == 0 or high == len(level_db) - 1:
        return None, None

    def cross(outside: int, inside: int) -> float:
        weight = (limit - level_db[outside]) / (level_db[inside] - level_db[outside])
        return frequency[outside] + weight * (frequency[inside] - frequency[outside])

    return cross(low - 1, low), cross(high + 1, high)


def summarise(solution: Solution, target: float = 10e9) -> dict:
    f = solution.frequency
    port = db(solution.s11_port)
    ref50 = db(solution.s11(50.0))
    at = int(np.argmin(np.abs(f - target)))
    low, high = band_edges(f, port)
    magnitude = abs(solution.s11(50.0)[at])
    row = {"run": solution.run}
    row.update({f"{k}_mm": v for k, v in solution.parameters.items()})
    row.update({
        "f_min_GHz": round(f[np.argmin(port)] / 1e9, 4),
        "s11_10GHz_port_ref_dB": round(float(port[at]), 2),
        "s11_10GHz_50ohm_dB": round(float(ref50[at]), 2),
        "vswr_10GHz_50ohm": round(float((1 + magnitude) / (1 - magnitude)), 3),
        "zin_10GHz_real_ohm": round(float(solution.zin[at].real), 2),
        "zin_10GHz_imag_ohm": round(float(solution.zin[at].imag), 2),
        "z0_10GHz_real_ohm": round(float(solution.z0[at].real), 2),
        "band_low_GHz": round(float(low) / 1e9, 3),
        "band_high_GHz": round(float(high) / 1e9, 3),
        "bandwidth_MHz": round(float(high - low) / 1e6, 1),
        "fractional_bandwidth_pct": round(float((high - low) / target) * 100, 2),
    })
    return row

"""Regenerate the figures under figures/ from the project and solution files."""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon

from ansoft import FINAL_RUN, ROOT, all_solutions, design_parameters
from metrics import band_edges, db

FIGURES = ROOT / "figures"
BLUE, ORANGE = "#2a6fbb", "#d9701e"


def save(fig, name):
    fig.savefig(FIGURES / name, dpi=180, bbox_inches="tight")
    plt.close(fig)


def geometry():
    p = design_parameters()
    L, W, Lf, Wf, Ls, Ws = (p[k] for k in ("L", "W", "Lf", "Wf", "Ls", "Ws"))
    x0, x1, inset = -L / 2, L / 2, L / 2 - Ls
    gap = Wf / 2 + Ws
    # patch outline with the inset notch, then the feed line
    outline = [(x0, -W / 2), (x1, -W / 2), (x1, -gap), (inset, -gap),
               (inset, gap), (x1, gap), (x1, W / 2), (x0, W / 2)]
    feed = [(inset, -Wf / 2), (inset + Lf, -Wf / 2),
            (inset + Lf, Wf / 2), (inset, Wf / 2)]
    fig, ax = plt.subplots(figsize=(9, 5))
    for shape in (outline, feed):
        ax.add_patch(Polygon(shape, closed=True, facecolor="#d99a4e", edgecolor="none"))

    def dimension(a, b, label, offset=(0, 0)):
        ax.annotate("", xy=a, xytext=b,
                    arrowprops=dict(arrowstyle="<->", color="black", lw=0.9))
        ax.text((a[0] + b[0]) / 2 + offset[0], (a[1] + b[1]) / 2 + offset[1],
                label, ha="center", va="center", fontsize=9,
                bbox=dict(facecolor="white", edgecolor="none", pad=1.5))

    dimension((x0, W / 2 + 1.2), (x1, W / 2 + 1.2), f"L = {L} mm", (0, 0.8))
    dimension((x0 - 1.2, -W / 2), (x0 - 1.2, W / 2), f"W = {W} mm", (-2.4, 0))
    dimension((inset, -W / 2 - 1.2), (x1, -W / 2 - 1.2), f"Ls = {Ls} mm", (0, -0.8))
    dimension((inset, -Wf / 2 - 3.6 - W / 4), (inset + Lf, -Wf / 2 - 3.6 - W / 4),
              f"Lf = {Lf} mm", (0, -0.8))
    end = inset + Lf
    dimension((end + 1.2, -Wf / 2), (end + 1.2, Wf / 2), f"Wf = {Wf} mm", (2.8, 0))
    ax.annotate(f"Ws = {Ws} mm\n(each side)", xy=((inset + x1) / 2, Wf / 2 + Ws / 2),
                xytext=(x1 + 4, W / 2 + 0.5), fontsize=9,
                arrowprops=dict(arrowstyle="->", lw=0.9))
    ax.plot([end, end], [-Wf / 2, Wf / 2], color=BLUE, lw=3)
    ax.text(end, -Wf / 2 - 0.9, "Port 1", color=BLUE, ha="center", fontsize=9)
    ax.set_xlim(x0 - 6, end + 6.5)
    ax.set_ylim(-W / 2 - 6, W / 2 + 3.5)
    ax.set_aspect("equal")
    ax.set_xlabel("x (mm)")
    ax.set_ylabel("y (mm)")
    ax.set_title("Top-layer geometry (drawn from the project variables)")
    save(fig, "geometry.png")


def finish(ax, ylabel, title):
    ax.set_xlabel("Frequency (GHz)")
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.set_xlim(9, 11)
    ax.grid(alpha=0.3)
    ax.legend(frameon=False)


def s11(final):
    f = final.frequency / 1e9
    level = db(final.s11_port)
    low, high = band_edges(f, level)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(f, level, color=BLUE, lw=2, label="referenced to port impedance (as in report)")
    ax.plot(f, db(final.s11(50)), color=ORANGE, lw=1.5, ls="--",
            label="renormalised to 50 Ω")
    ax.axhline(-10, color="grey", lw=1, ls=":")
    ax.axvspan(low, high, color=BLUE, alpha=0.08)
    ax.text((low + high) / 2, -3, f"{low:.2f}–{high:.2f} GHz", ha="center", fontsize=9)
    finish(ax, "|S11| (dB)", "Return loss, final design")
    ax.set_ylim(-42, 0)
    ax.legend(frameon=False, loc="lower left")
    save(fig, "s11.png")


def impedance(final, values, name, title):
    f = final.frequency / 1e9
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(f, values.real, color=BLUE, lw=2, label="real")
    ax.plot(f, values.imag, color=ORANGE, lw=2, ls="--", label="imaginary")
    ax.axvline(10, color="grey", lw=1, ls=":")
    finish(ax, "Impedance (Ω)", title)
    save(fig, name)


def comparison(solutions):
    fig, ax = plt.subplots(figsize=(8, 4.5))
    styles = ((":", "#8a8a8a"), ("-.", "#5a9e6f"), ("--", ORANGE), ("-", BLUE))
    for solution, (style, colour) in zip(solutions, styles):
        p = solution.parameters
        ax.plot(solution.frequency / 1e9, db(solution.s11_port), ls=style,
                color=colour, lw=1.8, label=f"L = {p['L']}, W = {p['W']} mm")
    finish(ax, "|S11| (dB), port reference", "Last four tuning runs")
    ax.set_xlim(9.7, 10.3)
    ax.set_ylim(-35, -5)
    save(fig, "s11_last_runs.png")


def main():
    FIGURES.mkdir(exist_ok=True)
    solutions = all_solutions()
    final = next(s for s in solutions if s.run == FINAL_RUN)
    geometry()
    s11(final)
    impedance(final, final.zin, "input_impedance.png", "Input impedance, final design")
    impedance(final, final.z0, "port_impedance.png",
              "Port (feed-line) characteristic impedance")
    comparison(solutions)
    print("figures written")


if __name__ == "__main__":
    main()

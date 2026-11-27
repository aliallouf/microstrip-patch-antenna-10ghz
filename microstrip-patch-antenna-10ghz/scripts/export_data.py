"""Convert the solver files into Touchstone and CSV files under data/."""

from __future__ import annotations

import csv

from ansoft import FINAL_RUN, ROOT, all_solutions, tuning_history
from metrics import db, summarise

DATA = ROOT / "data"


def write_csv(path, rows):
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_touchstone(path, solution):
    geometry = " ".join(f"{k}={v}mm" for k, v in solution.parameters.items())
    lines = [
        f"! {solution.run}: {geometry}",
        "! Renormalised to 50 ohm from the port-impedance-referenced solver data",
        "# GHz S RI R 50",
    ]
    for f, s in zip(solution.frequency, solution.s11(50.0)):
        lines.append(f"{f / 1e9:.9f} {s.real:.12f} {s.imag:.12f}")
    path.write_text("\n".join(lines) + "\n")


def sweep_rows(solution):
    for f, s, s50, z0, zin in zip(solution.frequency, solution.s11_port,
                                  solution.s11(50.0), solution.z0, solution.zin):
        yield {
            "frequency_GHz": f"{f / 1e9:.9f}",
            "s11_port_ref_real": f"{s.real:.12f}",
            "s11_port_ref_imag": f"{s.imag:.12f}",
            "s11_port_ref_dB": f"{db(s):.4f}",
            "s11_50ohm_dB": f"{db(s50):.4f}",
            "z0_real_ohm": f"{z0.real:.5f}",
            "z0_imag_ohm": f"{z0.imag:.5f}",
            "zin_real_ohm": f"{zin.real:.5f}",
            "zin_imag_ohm": f"{zin.imag:.5f}",
        }


def main():
    DATA.mkdir(exist_ok=True)
    solutions = all_solutions()
    for solution in solutions:
        write_touchstone(DATA / f"{solution.run}.s1p", solution)
        write_csv(DATA / f"{solution.run}.csv", list(sweep_rows(solution)))
    write_csv(DATA / "summary.csv", [summarise(s) for s in solutions])
    history = tuning_history()
    write_csv(DATA / "tuning_history.csv", history)
    print(f"{len(solutions)} sweeps, {len(history)} logged runs, final = {FINAL_RUN}")


if __name__ == "__main__":
    main()

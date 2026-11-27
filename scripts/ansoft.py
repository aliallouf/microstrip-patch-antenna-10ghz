"""Minimal reader for the text files written by Ansoft Designer (Planar EM).

The project (.adsn), solution index (.asol) and solution (.planar) files are
nested ``$begin 'name'`` / ``$end 'name'`` blocks. Only the parts needed by
this repository are read.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
PROJECT = ROOT / "design" / "final_project.adsn"
SOLUTION_INDEX = ROOT / "design" / "final_project.adsnresults" / "PlanarEM1.asol"
RESULTS_DIR = SOLUTION_INDEX.with_name("PlanarEM1.results")
FINAL_RUN = "DV88_S19_V84"
PARAMETERS = ("L", "W", "Lf", "Wf", "Ls", "Ws")


@dataclass
class Block:
    name: str
    lines: list[str] = field(default_factory=list)
    children: list["Block"] = field(default_factory=list)

    def child(self, name: str) -> "Block":
        for block in self.children:
            if block.name == name:
                return block
        raise KeyError(f"no block {name!r} inside {self.name!r}")

    def value(self, key: str) -> str:
        prefix = key + "="
        for line in self.lines:
            if line.startswith(prefix):
                return line[len(prefix):].strip("'")
        raise KeyError(f"no key {key!r} inside {self.name!r}")


def parse(path: Path) -> Block:
    root = Block("<root>")
    stack = [root]
    for raw in path.read_text(encoding="latin-1").splitlines():
        line = raw.strip()
        if line.startswith("$begin "):
            block = Block(line[len("$begin "):].strip("'"))
            stack[-1].children.append(block)
            stack.append(block)
        elif line.startswith("$end "):
            name = line[len("$end "):].strip("'")
            if stack[-1].name != name:
                raise ValueError(f"{path.name}: unbalanced block {name!r}")
            stack.pop()
        elif line:
            stack[-1].lines.append(line)
    if len(stack) != 1:
        raise ValueError(f"{path.name}: unterminated block {stack[-1].name!r}")
    return root


def _parameters(text: str) -> dict[str, float]:
    """Extract ``$L=...mm`` style assignments (backslash escapes allowed)."""
    found = re.findall(r"\$(\w+)=[\\']*([\d.]+)mm", text)
    return {name: float(value) for name, value in found}


def design_parameters(path: Path = PROJECT) -> dict[str, float]:
    """Global design variables of the saved project, in millimetres."""
    variables = parse(path).child("AnsoftProject").child("GlobalVariables")
    pattern = re.compile(r"VariableProp\('\$(\w+)', 'UD', '', '([\d.]+)mm'\)")
    return {m[1]: float(m[2]) for m in map(pattern.match, variables.lines) if m}


@dataclass
class Solution:
    run: str
    parameters: dict[str, float]  # millimetres
    frequency: np.ndarray         # Hz
    s11_port: np.ndarray          # referenced to the port impedance z0
    z0: np.ndarray                # port characteristic impedance, ohm

    @property
    def zin(self) -> np.ndarray:
        """Input impedance in ohm."""
        return self.z0 * (1 + self.s11_port) / (1 - self.s11_port)

    def s11(self, reference: float = 50.0) -> np.ndarray:
        """S11 renormalised to a real reference impedance."""
        return (self.zin - reference) / (self.zin + reference)


def _complex(block: Block) -> complex:
    match = re.match(r"c\(([^,]+),\s*([^)]+)\)", block.child("r0").lines[0])
    return complex(float(match[1]), float(match[2]))


def read_solution(path: Path) -> Solution:
    solution = parse(path).child("Solution")
    sweep = solution.child("NetworkDataSolution").child("Frequencies")
    points = sweep.children
    return Solution(
        run=path.stem,
        parameters=_parameters(solution.value("UniqueId")),
        frequency=np.array([float(p.value("Frequency")) for p in points]),
        s11_port=np.array([_complex(p.child("SMatrix")) for p in points]),
        z0=np.array([_complex(p.child("PortImpedance")) for p in points]),
    )


def all_solutions() -> list[Solution]:
    return [read_solution(p) for p in sorted(RESULTS_DIR.glob("*.planar"))]


def tuning_history(path: Path = SOLUTION_INDEX) -> list[dict]:
    """Every solver run logged in the solution index, oldest first.

    The index keeps geometry, start time and mesh size for all runs, but
    S-parameter files exist only for the runs listed in ``RESULTS_DIR``.
    """
    root = parse(path)
    blocks = {block.name: block for block in root.children}
    keys: dict[tuple, dict[int, str]] = {}
    for line in blocks["BlockMapName"].lines:
        match = re.match(r"'SolutionKey\(SimSetup=\d+, Instance=(.*), "
                         r"Solution=(-?\d+), VersionID=\d+\)'='(\w+)'", line)
        if not match or "$L=" not in match[1]:
            continue
        geometry = tuple(_parameters(match[1])[p] for p in PARAMETERS)
        keys.setdefault(geometry, {})[int(match[2])] = match[3]

    rows = []
    for geometry, entries in keys.items():
        saved = (blocks[entries[19]].value("File").removesuffix(".planar")
                 if 19 in entries else "")
        # one ProfileGroup per run; a geometry can have been solved repeatedly
        runs = [c for c in blocks[entries[-2]].children if c.name == "ProfileGroup"]
        for number, profile in enumerate(runs, start=1):
            text = "\n".join(profile.lines)
            start = re.search(r"StartInfo='([^;]+);", text)[1]
            mesh = re.findall(
                r"ProfileTask\('[\d.]+'.*?'(\d+) Unknowns; (\d+) Triangles'", text)
            row = {"start": datetime.strptime(start, "%m/%d/%Y %I:%M:%S %p")}
            row.update({f"{p}_mm": v for p, v in zip(PARAMETERS, geometry)})
            row["frequency_points"] = len(mesh)
            row["unknowns"] = int(mesh[-1][0]) if mesh else ""
            row["triangles"] = int(mesh[-1][1]) if mesh else ""
            row["saved_solution"] = saved if number == len(runs) else ""
            rows.append(row)
    rows.sort(key=lambda r: r["start"])
    return rows

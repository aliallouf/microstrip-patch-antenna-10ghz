# 10 GHz Inset-Fed Microstrip Patch Antenna

Design and full-wave simulation of a single rectangular microstrip patch antenna
with an inset microstrip feed, done in Ansoft Designer (Planar EM) for the
*Antenna and Wave Propagation* course of the Telecommunication Engineering MSc,
Università della Calabria, 2024/2025.

![Return loss of the final design](figures/s11.png)

## Results (simulation)

| Quantity | Value |
|---|---|
| Frequency of minimum S11 | 10.00 GHz (sweep step 45 MHz) |
| S11 at 10 GHz, port-impedance reference | −29.4 dB |
| S11 at 10 GHz, renormalised to 50 Ω | −31.5 dB |
| VSWR at 10 GHz (50 Ω) | 1.05 |
| −10 dB band (port reference, interpolated) | 9.80 – 10.20 GHz |
| −10 dB bandwidth | 399 MHz (4.0 %) |
| Input impedance at 10 GHz | 52.7 − j0.6 Ω |
| Feed-line characteristic impedance at 10 GHz (real part) | 50.2 Ω |

The report quotes 9.79 – 10.2 GHz (4.1 %), read from the solver plot; the values
above are interpolated from the exported sweep.

## Design

| Substrate | Value |
|---|---|
| Material | Arlon DiClad 870 |
| Relative permittivity | 2.33 |
| Loss tangent | 0.0013 |
| Thickness | 1.524 mm |
| Metal | copper, 5.8 × 10⁷ S/m, zero drawn thickness |

![Antenna geometry](figures/geometry.png)

| Variable | Meaning | Final value (mm) |
|---|---|---|
| `$L` | patch length (along the feed) | 9.74 |
| `$W` | patch width | 9.71 |
| `$Lf` | feed-line length, from the end of the inset to the port | 21.38 |
| `$Wf` | feed-line width | 4.46 |
| `$Ls` | inset depth | 3.30 |
| `$Ws` | gap on each side of the feed inside the inset | 1.10 |

### Analytic estimate and tuned geometry

| Dimension (mm) | Closed-form estimate | Final |
|---|---|---|
| Patch width | 11.62 | 9.71 |
| Patch length | 8.86 | 9.74 |
| 50 Ω feed width | 4.53 | 4.46 |

The estimates come from the transmission-line model
([`scripts/design_equations.py`](scripts/design_equations.py)). The feed width
agrees closely; the patch dimensions moved considerably during tuning. The feed
length is close to one guided wavelength at 10 GHz (21.42 mm).

### Tuning history

The solver index records 63 runs on 56 distinct geometries, all on 7 January
2025: see [`data/tuning_history.csv`](data/tuning_history.csv). It holds the
geometry, start time and mesh size of each run. S-parameters survive only for
the last four:

![S11 of the last four runs](figures/s11_last_runs.png)

| Run | L (mm) | W (mm) | S11 at 10 GHz, port ref. (dB) | S11 at 10 GHz, 50 Ω (dB) |
|---|---|---|---|---|
| DV85 | 9.76 | 9.72 | −27.6 | −32.8 |
| DV86 | 9.75 | 9.72 | −28.7 | −33.6 |
| DV87 | 9.74 | 9.72 | −30.1 | −33.5 |
| **DV88 (final)** | 9.74 | 9.71 | −29.4 | −31.5 |

All four are well matched. Their differences at 10 GHz are small, and which one
ranks best depends on the reference impedance.

## Impedance

| Input impedance | Port (feed-line) impedance |
|---|---|
| ![Input impedance](figures/input_impedance.png) | ![Port impedance](figures/port_impedance.png) |

The solver files store S11 relative to the frequency-dependent port impedance
Z₀. The input impedance is Zin = Z₀(1 + S11) / (1 − S11). The Touchstone files
in `data/` are renormalised to a constant 50 Ω.

## Repository layout

```
design/     Ansoft Designer project, solution index and the four saved sweeps
docs/       course report (student ID numbers removed)
scripts/    parser for the solver files, data export, plots, design equations
data/       generated .s1p and .csv files
figures/    generated plots
tests/      checks on the headline numbers
```

## Reproduce the data and figures

Python 3.10 or newer. Ansoft Designer is not needed for this part.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python scripts/build_all.py
pytest
```

## Open the design

Open `design/final_project.adsn` in Ansoft Designer. The design is `PlanarEM1`,
with a discrete sweep of 45 points from 9 to 11 GHz. The results folder next to
the project was rebuilt from the individual solver files and has not been tested
in Designer; if the saved results do not load, run *Analyze* again.

## Limitations

- Simulation only: no antenna was fabricated or measured as part of these files.
- Only port data (S11 and impedances) are included. There are no radiation
  pattern, gain or efficiency results.
- Adaptive mesh refinement was off and there is no mesh convergence study
  (final run: 378 triangles, 537 unknowns).
- The ground plane is a continuous layer; a finite ground plane and substrate
  were not modelled.

## Notes on the report

- Equation (4) uses √εr. The usual transmission-line formula is
  L = c / (2f₀√ε_eff) − 2ΔL, and the expression for ΔL is not given. The
  script here uses the usual formula.
- The bandwidth line mixes units: 10.2 − 9.79 = 0.41 GHz is the absolute
  bandwidth; dividing by 10 GHz gives the fractional value, 0.041.
- The 50.23 Ω figure is the characteristic impedance of the feed line at the
  port. The match to the antenna is shown by S11 and the input impedance.
- The plotted S11 (about −29 dB) is relative to the port impedance, not to 50 Ω.

## Authors

Ali Amer Allouf and Layal Deeb. Course instructor: Prof. Sandra Costanzo.

# DFN reference discharges of the LG M50 cell from 0 to 50 °C

Scripts and data for the paper

> Kuntal, Y.; Popli, V.; Ghosh, A. *Multi-Cycle Modeling and Mitigation of Oxygen-Release-Driven Surface Reconstruction in
> NMC811 Cathodes for Tropical Operation.* Unpublished manuscript, 2026.

The paper fits a single-particle model to 12 constant-current discharges of an LG M50 cell (NMC811 / graphite–SiOₓ, 5 Ah).
These discharges are simulated, not measured. They were computed in [PyBaMM](https://www.pybamm.org) [1] with the
Doyle–Fuller–Newman (DFN) model and the parameters of O'Regan et al. [2].

This repository contains

- the 12 discharges used in the paper,
- the script that computes them,
- the script that draws them and compares them with the curves published by O'Regan et al.

The single-particle model of the paper is not part of this repository.

![Comparison with O'Regan et al.](figures/comparison_with_ORegan2022.png)

*Lines: this repository. Circles: simulated curves read from Figures 15 and 16 of O'Regan et al. [2].*

## How to run the scripts

Python 3.11 was used. The package versions are given in `requirements.txt`.

```
# Windows
python -m venv .venv
.venv\Scripts\activate

# Linux or macOS
python3 -m venv .venv
source .venv/bin/activate

# all systems
pip install -r requirements.txt
python run_dfn_discharges.py --jobs 4
python make_figures.py
```

| Script | What it does |
|---|---|
| `run_dfn_discharges.py` | Computes the 12 discharges, writes them to `results`, and compares them with the stored curves. `--jobs 4` computes four discharges at the same time. |
| `make_figures.py` | Draws the two figures in `figures` and prints the differences to the published curves. It needs only the stored curves. Use `--curves results` for newly computed ones. |

**Test.** One discharge takes less than a minute on a current PC. In a fresh Python environment, the script reproduced the
stored curves to within 0.05 mV (root mean square). The stored curves are the ones used in the paper. They were computed in
November 2026 with an earlier version of this script. Both versions have the same settings and gave identical results when run
on the same computer.

## Settings of the simulations

All 12 cases use the same script and differ only in the current and the ambient temperature.

| Setting | Value |
|---|---|
| Model | DFN with a lumped thermal model |
| Parameter set | `ORegan2022` of PyBaMM 26.10.1.1 |
| Changed parameter | Heat-transfer coefficient: 15 W m⁻² K⁻¹, as in the paper of O'Regan et al.; the parameter set contains 10 W m⁻² K⁻¹ |
| Current | 2.5 A (0.5C) and 5 A (1C) |
| Ambient temperature | 0, 10, 25, 35, 45, and 50 °C; the cell starts at this temperature |
| Initial state (full charge) | Initial concentrations of the parameter set: 28 866 mol m⁻³ (negative) and 13 975 mol m⁻³ (positive electrode); open-circuit voltage 4.18 V |
| Protocol | Discharge to 2.5 V, then 2 h rest |
| Mesh | 30 points in each electrode and in the separator; 150 points in each particle, exponentially refined toward the surface with a stretch of 2.0 (default of PyBaMM: 2.3) |
| Solver | Default of PyBaMM for this model (`IDAKLUSolver`, relative tolerance 10⁻⁴, absolute tolerance 10⁻⁶) |
| Stored points | Every 10 s |

The stretch sets how closely the points in the particles are packed near the surface. O'Regan et al. also used an exponential
mesh with 30 and 150 points, but their paper does not give this value. With the default of 2.3, the voltage changes by at most
0.2 mV (root mean square).

O'Regan et al. compared this model with experiments at 0, 10, and 25 °C. Above 25 °C, the curves are an extension with the
same model and the same parameters. They were not compared with experiments.

## Data files

**`data/dfn_reference`**: 12 files, `DFN_<C-rate>C_<ambient temperature>degC.csv`

| Column | Meaning |
|---|---|
| `time_s` | Time since the start of the discharge (s) |
| `current_A` | Applied current (A), positive on charge as in the paper; 0 during the rest |
| `voltage_V` | Cell voltage (V) |
| `cell_temperature_K` | Cell temperature (K) |
| `discharged_charge_Ah` | Charge delivered since the start (A h) |

The fit in the paper uses only the discharge, that is, the rows with a current.

**`data/published_curves`**: 4 files, `ORegan2022_<figure>_<C-rate>C_<ambient temperature>degC.csv`, with the columns `time_s`
and `voltage_V`. These are simulated voltage curves (solid black lines) of Figures 15 and 16 of O'Regan et al., read from
the figures. One pixel corresponds to about 3.4 mV and 19–25 s.

## Agreement with the published curves

Root-mean-square difference of the cell voltage above 3 V. Below 3 V, the curves are too steep to be read from a figure.

| C-rate | Ambient temperature | Figure of O'Regan et al. | Difference |
|---|---|---|---|
| 0.5C | 25 °C | 15 | 4.1 mV |
| 1C | 25 °C | 15 | 4.0 mV |
| 1C | 10 °C | 16 | 6.6 mV |
| 1C | 0 °C | 16 | 13.7 mV |

## Citation and license

If you use this repository, please cite it (see `CITATION.cff`). If you use the DFN curves, please also cite
O'Regan et al. [2] and PyBaMM [1].

The scripts are under the MIT license (`LICENSE`). The DFN curves and the figures are under CC BY 4.0. The points read from
the figures of O'Regan et al. are not covered by this license (`LICENSE-DATA.md`).



## References

1. Sulzer, V.; Marquis, S. G.; Timms, R.; Robinson, M.; Chapman, S. J. Python Battery Mathematical Modelling (PyBaMM).
   *Journal of Open Research Software* **2021**, *9*, 14. <https://doi.org/10.5334/jors.309>
2. O'Regan, K.; Brosa Planella, F.; Widanage, W. D.; Kendrick, E. Thermal-Electrochemical Parameters of a High Energy
   Lithium-Ion Cylindrical Battery. *Electrochimica Acta* **2022**, *425*, 140700.
   <https://doi.org/10.1016/j.electacta.2022.140700>

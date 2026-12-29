"""
Compute the 12 reference discharges of the paper with PyBaMM.

Model:      Doyle-Fuller-Newman (DFN) model with a lumped thermal model
Cell:       LG M50 (NMC811 / graphite-SiOx, 5 Ah)
Parameters: O'Regan et al., Electrochim. Acta 2022, 425, 140700 (parameter set "ORegan2022" of PyBaMM)
Cases:      constant-current discharge to 2.5 V at 0.5C and 1C, at ambient temperatures of
            0, 10, 25, 35, 45, and 50 degC, each followed by a rest of 2 h

Usage
    python run_dfn_discharges.py             all 12 discharges, one after the other
    python run_dfn_discharges.py --jobs 4    four discharges at the same time

The new curves are written to the folder "results". The script then compares them with the stored curves
in data/dfn_reference, which were used in the paper.
"""

import argparse
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ["PYBAMM_DISABLE_TELEMETRY"] = "true"  # PyBaMM sends no usage data

import numpy as np
import pandas as pd
import pybamm

HERE = Path(__file__).resolve().parent
STORED = HERE / "data" / "dfn_reference"
RESULTS = HERE / "results"

# ------------------------------------------------------------------ settings, the same for all cases
C_RATES = [0.5, 1]  # 1C = 5 A
AMBIENT_DEGC = [0, 10, 25, 35, 45, 50]  # ambient temperature = temperature at the start
CURRENT_1C = 5.0  # A
CUTOFF_V = 2.5  # V, end of the discharge
REST_H = 2  # h, rest after the discharge
PERIOD_S = 10  # s, interval of the stored points
HEAT_TRANSFER = 15.0  # W m-2 K-1, value of O'Regan et al.; "ORegan2022" contains 10
POINTS_X = 30  # mesh points in each electrode and in the separator
POINTS_R = 150  # mesh points in each particle, finer near the surface
STRETCH = 2.0  # how strongly these points are packed toward the surface; the default of PyBaMM is 2.3
LIMIT_MV = 0.1  # mV, largest accepted RMS difference to the stored curves

COLUMNS = ["time_s", "current_A", "voltage_V", "cell_temperature_K", "discharged_charge_Ah"]


def file_name(c_rate, ambient_degc):
    return f"DFN_{c_rate:g}C_{ambient_degc:g}degC.csv"


def run_discharge(c_rate, ambient_degc):
    """Simulate one discharge and the following rest. The current is positive on charge, as in the paper."""
    current = CURRENT_1C * c_rate
    ambient = 273.15 + ambient_degc

    model = pybamm.lithium_ion.DFN(options={"thermal": "lumped"})
    parameters = pybamm.ParameterValues("ORegan2022")
    parameters.update(
        {
            "Ambient temperature [K]": ambient,
            "Initial temperature [K]": ambient,
            "Total heat transfer coefficient [W.m-2.K-1]": HEAT_TRANSFER,
        }
    )
    points = {"x_n": POINTS_X, "x_s": POINTS_X, "x_p": POINTS_X, "r_n": POINTS_R, "r_p": POINTS_R}
    meshes = dict(model.default_submesh_types)
    for particle in ("negative particle", "positive particle"):
        meshes[particle] = pybamm.MeshGenerator(
            pybamm.Exponential1DSubMesh, submesh_params={"side": "right", "stretch": STRETCH}
        )
    experiment = pybamm.Experiment(
        [(f"Discharge at {current:g} A until {CUTOFF_V:g} V", f"Rest for {REST_H} hours")],
        period=f"{PERIOD_S} seconds",
    )
    simulation = pybamm.Simulation(
        model, parameter_values=parameters, experiment=experiment, var_pts=points, submesh_types=meshes
    )
    discharge, rest = simulation.solve().cycles[0].steps

    parts, charge = [], 0.0
    for step, applied in ((discharge, -current), (rest, 0.0)):
        time = step["Time [s]"].entries
        discharged = charge - applied * (time - time[0]) / 3600
        charge = discharged[-1]
        parts.append(
            np.column_stack(
                [
                    time,
                    np.full(len(time), applied),
                    step["Voltage [V]"].entries,
                    step["Volume-averaged cell temperature [K]"].entries,
                    discharged,
                ]
            )
        )
    table = pd.DataFrame(np.vstack(parts), columns=COLUMNS)
    RESULTS.mkdir(exist_ok=True)
    table.to_csv(RESULTS / file_name(c_rate, ambient_degc), index=False, float_format="%.7g")


def compare_with_stored(c_rate, ambient_degc):
    """Differences between the new curve and the stored one during the discharge."""
    new = pd.read_csv(RESULTS / file_name(c_rate, ambient_degc)).query("current_A != 0")
    old = pd.read_csv(STORED / file_name(c_rate, ambient_degc)).query("current_A != 0")
    common = old[old.time_s <= new.time_s.iloc[-1]]
    voltage = np.interp(common.time_s, new.time_s, new.voltage_V) - common.voltage_V
    temperature = np.interp(common.time_s, new.time_s, new.cell_temperature_K) - common.cell_temperature_K
    return {
        "C-rate": f"{c_rate:g}C",
        "ambient (degC)": ambient_degc,
        "discharge time (s)": round(new.time_s.iloc[-1], 1),
        "stored (s)": round(old.time_s.iloc[-1], 1),
        "voltage, RMS difference (mV)": round(1000 * np.sqrt(np.mean(voltage**2)), 3),
        "temperature, RMS difference (mK)": round(1000 * np.sqrt(np.mean(temperature**2)), 3),
    }


def main():
    parser = argparse.ArgumentParser(description="Compute the 12 DFN reference discharges with PyBaMM.")
    parser.add_argument("--jobs", type=int, default=1, help="number of discharges computed at the same time")
    jobs = parser.parse_args().jobs

    cases = [(c, t) for c in C_RATES for t in AMBIENT_DEGC]
    print(f"PyBaMM {pybamm.__version__}: {len(cases)} discharges, {jobs} at the same time")
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for case, _ in zip(cases, pool.map(run_discharge, *zip(*cases))):
            print(f"  {case[0]:g}C, {case[1]:g} degC: done", flush=True)

    comparison = pd.DataFrame([compare_with_stored(*case) for case in cases])
    print("\nNew curves compared with the stored ones (data/dfn_reference):")
    print(comparison.to_string(index=False))
    largest = comparison["voltage, RMS difference (mV)"].max()
    if largest < LIMIT_MV:
        print(f"\nThe stored curves are reproduced; the largest RMS difference is {largest:.2f} mV.")
    else:
        print(f"\nLargest RMS difference: {largest:.2f} mV. Check the package versions in requirements.txt.")


if __name__ == "__main__":
    main()

"""
Draw the DFN reference curves and compare them with the curves published by O'Regan et al. (2022).

Usage
    python make_figures.py                     uses the stored curves in data/dfn_reference
    python make_figures.py --curves results    uses the curves computed by run_dfn_discharges.py

Output (folder "figures")
    dfn_reference_curves.png          voltage and temperature rise of the 12 discharges
    comparison_with_ORegan2022.png    the conditions of their Figures 15 and 16 that are used in the paper
The root-mean-square differences to the published curves are printed.
"""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
PUBLISHED = HERE / "data" / "published_curves"
FIGURES = HERE / "figures"
AMBIENT_DEGC = [0, 10, 25, 35, 45, 50]

# published simulated curves (Figures 15 and 16 of O'Regan et al.) and the matching cases of this repository
MATCHES = [("Fig15", 0.5, 25), ("Fig15", 1, 25), ("Fig16", 1, 10), ("Fig16", 1, 0)]
LOWEST_V = 3.0  # V; below this voltage, the curves are too steep to be read from a figure

plt.rcParams.update(
    {"font.family": "sans-serif", "font.sans-serif": ["Arial", "DejaVu Sans"], "font.size": 9, "axes.linewidth": 0.8}
)


def color_of(ambient_degc):
    return plt.get_cmap("plasma")(0.86 * AMBIENT_DEGC.index(ambient_degc) / (len(AMBIENT_DEGC) - 1))


def load_curve(folder, c_rate, ambient_degc):
    """One DFN discharge without the rest that follows it."""
    table = pd.read_csv(folder / f"DFN_{c_rate:g}C_{ambient_degc:g}degC.csv")
    return table[table.current_A != 0]


def load_published(figure, c_rate, ambient_degc):
    return pd.read_csv(PUBLISHED / f"ORegan2022_{figure}_{c_rate:g}C_{ambient_degc:g}degC.csv")


def finish(axis, letter, xlabel, ylabel):
    axis.set_xlabel(xlabel)
    axis.set_ylabel(ylabel)
    axis.set_title(letter, loc="left", fontweight="bold", fontsize=9)
    axis.tick_params(direction="in", top=True, right=True)


def draw_reference_curves(folder):
    figure, axes = plt.subplots(2, 2, figsize=(7, 5.4), layout="constrained")
    for column, c_rate in enumerate((0.5, 1)):
        for ambient in AMBIENT_DEGC:
            curve = load_curve(folder, c_rate, ambient)
            style = {"color": color_of(ambient), "linewidth": 1.4, "label": f"{ambient} °C"}
            axes[0, column].plot(curve.time_s / 60, curve.voltage_V, **style)
            axes[1, column].plot(curve.time_s / 60, curve.cell_temperature_K - 273.15 - ambient, **style)
        axes[0, column].set_ylim(2.42, 4.25)
        finish(axes[0, column], f"({'ab'[column]}) {c_rate:g}C", "Time (min)", "Cell voltage (V)")
        finish(axes[1, column], f"({'cd'[column]}) {c_rate:g}C", "Time (min)", "Cell minus ambient temperature (K)")
    axes[0, 1].legend(title="Ambient temperature", frameon=False, fontsize=8, title_fontsize=8, loc="lower left")
    figure.savefig(FIGURES / "dfn_reference_curves.png", dpi=300)


def draw_comparison(folder):
    figure, axes = plt.subplots(1, 2, figsize=(7, 3.1), layout="constrained", sharey=True)
    panels = [
        (
            "(a) 25 °C, as in their Figure 15",
            [("Fig15", 0.5, 25, "#1f4e9c", "0.5C"), ("Fig15", 1, 25, "#c04a1a", "1C")],
        ),
        (
            "(b) 1C, as in their Figure 16",
            [(f, 1, t, color_of(t), f"{t} °C") for f, t in (("Fig15", 25), ("Fig16", 10), ("Fig16", 0))],
        ),
    ]
    for axis, (title, curves) in zip(axes, panels):
        for source, c_rate, ambient, color, label in curves:
            curve, published = load_curve(folder, c_rate, ambient), load_published(source, c_rate, ambient)
            axis.plot(curve.time_s / 60, curve.voltage_V, color=color, linewidth=1.3, label=label)
            points = published.iloc[::12]
            axis.plot(
                points.time_s / 60,
                points.voltage_V,
                "o",
                color=color,
                markersize=3.6,
                markerfacecolor="white",
                markeredgewidth=0.9,
            )
        axis.plot([], [], "-", color="0.35", linewidth=1.3, label="this repository")
        axis.plot([], [], "o", color="0.35", markersize=3.6, markerfacecolor="white", label="O'Regan et al. (2022)")
        axis.legend(frameon=False, fontsize=8, loc="lower left")
        finish(axis, title, "Time (min)", "Cell voltage (V)")
    axes[1].set_ylabel("")
    figure.savefig(FIGURES / "comparison_with_ORegan2022.png", dpi=300)


def print_differences(folder):
    print(f"Voltage difference to the published curves above {LOWEST_V:g} V (this repository minus O'Regan et al.)")
    print(f"{'figure':8s} {'C-rate':>6s} {'ambient':>8s} {'points':>7s} {'RMS (mV)':>9s}")
    for source, c_rate, ambient in MATCHES:
        curve, published = load_curve(folder, c_rate, ambient), load_published(source, c_rate, ambient)
        points = published[(published.voltage_V >= LOWEST_V) & (published.time_s <= curve.time_s.iloc[-1])]
        difference = np.interp(points.time_s, curve.time_s, curve.voltage_V) - points.voltage_V
        rms = 1000 * np.sqrt(np.mean(difference**2))
        print(f"{source:8s} {c_rate:>5g}C {ambient:>3d} degC {len(points):7d} {rms:9.1f}")


def main():
    parser = argparse.ArgumentParser(description="Draw the DFN reference curves and compare them with O'Regan et al.")
    parser.add_argument("--curves", default="data/dfn_reference", help="folder with the DFN curves")
    folder = HERE / parser.parse_args().curves
    FIGURES.mkdir(exist_ok=True)
    draw_reference_curves(folder)
    draw_comparison(folder)
    print_differences(folder)


if __name__ == "__main__":
    main()

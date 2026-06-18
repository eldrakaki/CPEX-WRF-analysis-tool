import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import argparse
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import matplotlib.colors as mcolors

from config.cases import (
    MODEL_CASES,
    DROPSONDE_FLIGHT_CASES,
)
from config.paths import FIG_DIR, DROPSONDE_OUTPUT_DIR

# =========================================================
# ARGUMENTS
# =========================================================
parser = argparse.ArgumentParser()
parser.add_argument(
    "--flight_name",
    default="CPEX_20220909",
    help="Key in DROPSONDE_FLIGHT_CASES (config/cases.py)",
)
args = parser.parse_args()

FLIGHT_NAME = args.flight_name
FLIGHT = DROPSONDE_FLIGHT_CASES[FLIGHT_NAME]

DATE = FLIGHT["date"]
DATE_LABEL = FLIGHT["date_label"]
MODEL_NAMES = FLIGHT["model_cases"]

OUTDIR = FIG_DIR / "dropsondes" / FLIGHT_NAME
OUTDIR.mkdir(parents=True, exist_ok=True)

# =========================================================
# FONT SIZES
# =========================================================
FONTSIZE_TITLE = 18
FONTSIZE_LABEL = 16
FONTSIZE_TICKS = 14
FONTSIZE_LEGEND = 13

# =========================================================
# VARIABLE CONFIG
# =========================================================
# Each entry: obs/model column base name, display label, units,
# x-axis limits (for profile plots), and colormap/vmin/vmax (for curtains)
VARIABLES = {
    "tk": {
        "label": "Temperature",
        "units": "degC",
        "xlim": (-90, 30),
        "cmap": "coolwarm",
        "vmin": -90,
        "vmax": 30,
        "center": 0,
    },
    "rh": {
        "label": "Relative Humidity",
        "units": "%",
        "xlim": (0, 100),
        "cmap": "jet",
        "vmin": 0,
        "vmax": 100,
    },
    "theta": {
        "label": "Theta",
        "units": "K",
        "xlim": (280, 420),
        "cmap": "viridis",
        "vmin": 280,
        "vmax": 420,
    },
    "theta_e": {
        "label": "Theta-e",
        "units": "K",
        "xlim": (280, 420),
        "cmap": "viridis",
        "vmin": 280,
        "vmax": 420,
    },
    "u": {
        "label": "U wind",
        "units": "m s-1",
        "xlim": (-40, 40),
        "cmap": "coolwarm",
        "vmin": -40,
        "vmax": 40,
        "center": 0,
    },
    "v": {
        "label": "V wind",
        "units": "m s-1",
        "xlim": (-40, 40),
        "cmap": "coolwarm",
        "vmin": -40,
        "vmax": 40,
        "center": 0,
    },
}

# Diff (model - obs) colormap config, shared layout for all variables
DIFF_CMAP = "RdBu_r"


def load_model_csv(model_name):
    model = MODEL_CASES[model_name]
    case_label = model["label"]

    csv_file = (
        DROPSONDE_OUTPUT_DIR
        / DATE_LABEL
        / case_label
        / f"dropsonde_collocated_{DATE_LABEL}_{case_label}.csv"
    )

    if not csv_file.exists():
        raise FileNotFoundError(f"Collocated dropsonde CSV not found: {csv_file}")

    df = pd.read_csv(csv_file, parse_dates=["time_obs", "time_model"])

    return case_label, df


def add_wind_speed(df):
    df = df.copy()
    df["obs_wind_speed"] = np.sqrt(df["obs_u"] ** 2 + df["obs_v"] ** 2)
    df["model_wind_speed_nearest"] = np.sqrt(
        df["model_u_nearest"] ** 2 + df["model_v_nearest"] ** 2
    )
    df["model_wind_speed_avg_3x3"] = np.sqrt(
        df["model_u_avg_3x3"] ** 2 + df["model_v_avg_3x3"] ** 2
    )
    return df


def compute_stats(obs_values, mod_values):
    obs_values = np.asarray(obs_values, dtype="float64")
    mod_values = np.asarray(mod_values, dtype="float64")

    mask = np.isfinite(obs_values) & np.isfinite(mod_values)

    obs_valid = obs_values[mask]
    mod_valid = mod_values[mask]

    if obs_valid.size == 0:
        return {
            "N": 0,
            "MBE": np.nan,
            "MAE": np.nan,
            "RMSE": np.nan,
            "R": np.nan,
            "Mean_obs": np.nan,
            "Median_obs": np.nan,
            "Mean_model": np.nan,
            "Median_model": np.nan,
        }

    mbe = np.mean(mod_valid - obs_valid)
    mae = np.mean(np.abs(mod_valid - obs_valid))
    rmse = np.sqrt(np.mean((mod_valid - obs_valid) ** 2))

    r = np.corrcoef(obs_valid, mod_valid)[0, 1] if obs_valid.size > 1 else np.nan

    return {
        "N": obs_valid.size,
        "MBE": mbe,
        "MAE": mae,
        "RMSE": rmse,
        "R": r,
        "Mean_obs": np.mean(obs_valid),
        "Median_obs": np.median(obs_valid),
        "Mean_model": np.mean(mod_valid),
        "Median_model": np.median(mod_valid),
    }


# =========================================================
# MEAN PROFILE PLOTS
# =========================================================
def plot_mean_profile(df, varname, cfg, case_label):

    obs_col = f"obs_{varname}"
    mod_col = f"model_{varname}_avg_3x3"
    std_col = f"model_{varname}_std_3x3"

    grouped = df.groupby("height")

    obs_mean = grouped[obs_col].mean()
    obs_std = grouped[obs_col].std()

    mod_mean = grouped[mod_col].mean()

    if std_col in df.columns:
        mod_std = grouped[std_col].mean()  # mean of per-dropsonde 3x3 std
    else:
        # Derived variables (e.g. wind_speed) have no precomputed 3x3 std;
        # fall back to the inter-dropsonde std of the avg_3x3 values.
        mod_std = grouped[mod_col].std()

    height_km = obs_mean.index.values / 1000.0

    fig, ax = plt.subplots(figsize=(6, 10))

    ax.plot(
        obs_mean.values,
        height_km,
        color="black",
        linewidth=2.5,
        label="Dropsonde obs",
    )
    ax.fill_betweenx(
        height_km,
        obs_mean.values - obs_std.values,
        obs_mean.values + obs_std.values,
        color="black",
        alpha=0.2,
    )

    ax.plot(
        mod_mean.values,
        height_km,
        linewidth=2.0,
        color="tab:orange",
        label=f"{case_label} (3x3 avg)",
    )
    ax.fill_betweenx(
        height_km,
        mod_mean.values - mod_std.values,
        mod_mean.values + mod_std.values,
        color="tab:orange",
        alpha=0.18,
    )

    ax.set_xlabel(f"{cfg['label']} [{cfg['units']}]", fontsize=FONTSIZE_LABEL)
    ax.set_ylabel("Altitude [km]", fontsize=FONTSIZE_LABEL)
    ax.set_title(
        f"{cfg['label']} mean profile | {case_label} | {DATE}",
        fontsize=FONTSIZE_TITLE,
    )
    ax.set_xlim(*cfg["xlim"])
    ax.grid(True)
    ax.tick_params(axis="both", labelsize=FONTSIZE_TICKS)
    ax.legend(fontsize=FONTSIZE_LEGEND)

    fig.tight_layout()

    outfile = OUTDIR / f"{varname}_mean_profile_{case_label}_{DATE}.png"
    fig.savefig(outfile, dpi=300)
    plt.close(fig)

    print(f"Saved plot: {outfile}")


def plot_all_models_profile(dfs_by_model, varname, cfg):
    """
    Overlay mean profile plot: one obs curve (computed once, from any
    model's DataFrame since obs values are identical across models)
    plus one model_avg_3x3 curve per model, all on the same axes.
    """

    obs_col = f"obs_{varname}"
    mod_col = f"model_{varname}_avg_3x3"

    fig, ax = plt.subplots(figsize=(7, 10))

    # obs: take from the first model's df (same dropsondes/obs for all models)
    first_df = next(iter(dfs_by_model.values()))
    obs_grouped = first_df.groupby("height")[obs_col]
    obs_mean = obs_grouped.mean()
    obs_std = obs_grouped.std()

    height_km = obs_mean.index.values / 1000.0

    ax.plot(
        obs_mean.values,
        height_km,
        color="black",
        linewidth=2.5,
        label="Dropsonde obs",
    )
    ax.fill_betweenx(
        height_km,
        obs_mean.values - obs_std.values,
        obs_mean.values + obs_std.values,
        color="black",
        alpha=0.15,
    )

    color_cycle = plt.cm.tab10.colors

    for idx, (case_label, df) in enumerate(dfs_by_model.items()):

        if mod_col not in df.columns:
            print(f"Skipping {case_label} for {varname}: column not found")
            continue

        mod_grouped = df.groupby("height")[mod_col]
        mod_mean = mod_grouped.mean()

        color = color_cycle[idx % len(color_cycle)]

        ax.plot(
            mod_mean.values,
            mod_mean.index.values / 1000.0,
            linewidth=2.0,
            color=color,
            label=case_label,
        )

    ax.set_xlabel(f"{cfg['label']} [{cfg['units']}]", fontsize=FONTSIZE_LABEL)
    ax.set_ylabel("Altitude [km]", fontsize=FONTSIZE_LABEL)
    ax.set_title(
        f"{cfg['label']} mean profile | All models | {DATE}",
        fontsize=FONTSIZE_TITLE,
    )
    ax.set_xlim(*cfg["xlim"])
    ax.grid(True)
    ax.tick_params(axis="both", labelsize=FONTSIZE_TICKS)
    ax.legend(fontsize=FONTSIZE_LEGEND)

    fig.tight_layout()

    outfile = OUTDIR / f"{varname}_mean_profile_ALL_MODELS_{DATE}.png"
    fig.savefig(outfile, dpi=300)
    plt.close(fig)

    print(f"Saved plot: {outfile}")


# =========================================================
# STATISTICS
# =========================================================
def compute_variable_stats(df, varname, case_label):

    obs_col = f"obs_{varname}"
    mod_col = f"model_{varname}_avg_3x3"

    rows = []

    # Per height-level stats
    for height, group in df.groupby("height"):
        stats = compute_stats(group[obs_col], group[mod_col])
        stats.update(
            {
                "Date": DATE,
                "Case": case_label,
                "Variable": varname,
                "Height": height,
            }
        )
        rows.append(stats)

    # Whole-flight (all heights, all dropsondes combined)
    stats_all = compute_stats(df[obs_col], df[mod_col])
    stats_all.update(
        {
            "Date": DATE,
            "Case": case_label,
            "Variable": varname,
            "Height": "ALL",
        }
    )
    rows.append(stats_all)

    return rows


# =========================================================
# CURTAIN PLOTS (time x height, obs | model | diff)
# =========================================================
def plot_curtain(df, varname, cfg, case_label):

    obs_col = f"obs_{varname}"
    mod_col = f"model_{varname}_avg_3x3"

    pivot_obs = df.pivot_table(index="height", columns="time_obs", values=obs_col)
    pivot_mod = df.pivot_table(index="height", columns="time_obs", values=mod_col)

    pivot_obs, pivot_mod = pivot_obs.align(pivot_mod, join="outer")

    times = pivot_obs.columns.values
    heights = pivot_obs.index.values / 1000.0

    time_num = mdates.date2num(times)

    time_2d = np.tile(time_num[None, :], (len(heights), 1))
    height_2d = np.tile(heights[:, None], (1, len(times)))

    diff = pivot_mod.values - pivot_obs.values

    fig, axes = plt.subplots(1, 3, figsize=(20, 8), sharey=True)

    norm = mcolors.Normalize(vmin=cfg["vmin"], vmax=cfg["vmax"])

    pcm0 = axes[0].pcolormesh(
        time_2d, height_2d, pivot_obs.values,
        shading="auto", cmap=cfg["cmap"], norm=norm,
    )
    axes[0].set_title("Dropsonde obs", fontsize=FONTSIZE_TITLE)

    pcm1 = axes[1].pcolormesh(
        time_2d, height_2d, pivot_mod.values,
        shading="auto", cmap=cfg["cmap"], norm=norm,
    )
    axes[1].set_title(f"{case_label} (3x3 avg)", fontsize=FONTSIZE_TITLE)

    diff_abs_max = np.nanmax(np.abs(diff)) if np.any(np.isfinite(diff)) else 1.0
    diff_norm = mcolors.TwoSlopeNorm(vmin=-diff_abs_max, vcenter=0, vmax=diff_abs_max)

    pcm2 = axes[2].pcolormesh(
        time_2d, height_2d, diff,
        shading="auto", cmap=DIFF_CMAP, norm=diff_norm,
    )
    axes[2].set_title("Model - Obs", fontsize=FONTSIZE_TITLE)

    for ax in axes:
        ax.set_xlabel("Time", fontsize=FONTSIZE_LABEL)
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha="right")
        ax.tick_params(axis="both", labelsize=FONTSIZE_TICKS)

    axes[0].set_ylabel("Altitude [km]", fontsize=FONTSIZE_LABEL)

    cbar0 = fig.colorbar(pcm1, ax=axes[:2], orientation="horizontal", fraction=0.05, pad=0.12)
    cbar0.set_label(f"{cfg['label']} [{cfg['units']}]", fontsize=FONTSIZE_LABEL)

    cbar2 = fig.colorbar(pcm2, ax=axes[2], orientation="horizontal", fraction=0.05, pad=0.12)
    cbar2.set_label(f"Difference [{cfg['units']}]", fontsize=FONTSIZE_LABEL)

    fig.suptitle(f"{cfg['label']} | {case_label} | {DATE}", fontsize=FONTSIZE_TITLE)

    outfile = OUTDIR / f"{varname}_curtain_{case_label}_{DATE}.png"
    fig.savefig(outfile, dpi=200, bbox_inches="tight")
    plt.close(fig)

    print(f"Saved plot: {outfile}")


# =========================================================
# MAIN
# =========================================================
def main():
    print(f"Flight: {FLIGHT_NAME}")
    print(f"Date: {DATE}")
    print(f"Models: {MODEL_NAMES}")

    all_stats = []
    dfs_by_model = {}

    for model_name in MODEL_NAMES:

        print(f"\n=== Loading {model_name} ===")
        case_label, df = load_model_csv(model_name)
        df = add_wind_speed(df)

        dfs_by_model[case_label] = df

        for varname, cfg in VARIABLES.items():

            obs_col = f"obs_{varname}"
            mod_col = f"model_{varname}_avg_3x3"

            if obs_col not in df.columns or mod_col not in df.columns:
                print(f"Skipping {varname}: columns not found")
                continue

            print(f"Processing {varname} | {case_label}")

            plot_mean_profile(df, varname, cfg, case_label)
            plot_curtain(df, varname, cfg, case_label)

            all_stats.extend(compute_variable_stats(df, varname, case_label))

    print("\n=== All-models overlay profiles ===")
    for varname, cfg in VARIABLES.items():
        plot_all_models_profile(dfs_by_model, varname, cfg)

    stats_df = pd.DataFrame(all_stats)
    stats_csv = OUTDIR / f"dropsonde_statistics_{DATE}.csv"
    stats_df.to_csv(stats_csv, index=False)

    print(f"\nSaved combined statistics: {stats_csv}")


if __name__ == "__main__":
    main()

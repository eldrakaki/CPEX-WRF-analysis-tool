import sys
from pathlib import Path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import argparse
import numpy as np
import pandas as pd
import xarray as xr
import matplotlib.pyplot as plt
from config.paths import FIG_DIR
from config.cases import FLIGHT_CASES, PROFILE_ANALYSIS_CASES

parser = argparse.ArgumentParser()
parser.add_argument(
    "--analysis_name",
    default="CPEX_20220909_ALL_MODELS",
    help="Key in PROFILE_ANALYSIS_CASES (config/cases.py)",
)
parser.add_argument(
    "--z_min",
    type=float,
    default=None,
    help=(
        "Optional minimum altitude (m) applied as an extra floor on the "
        "EXT_SPH/EXT_NONSPH model extinction profiles before comparison. "
        "Has no effect on obs (already masked at 1000 m in the obs Zarr) "
        "or on RHI/RHW."
    ),
)
args = parser.parse_args()
ANALYSIS_NAME = args.analysis_name
Z_MIN = args.z_min
ANALYSIS = PROFILE_ANALYSIS_CASES[ANALYSIS_NAME]
FLIGHT = FLIGHT_CASES[ANALYSIS["flight_case"]]

DATE = FLIGHT["date"]
DATE_LABEL = FLIGHT["date_label"]
OBS_ZARR = FLIGHT["obs_zarr"]
REGIONS = FLIGHT["regions"]
MODEL_ZARRS = ANALYSIS["models"]

OUTDIR = FIG_DIR / "profiles" / ANALYSIS_NAME / DATE
OUTDIR.mkdir(parents=True, exist_ok=True)

# =========================================================
# FONT SIZES (profile plots)
# =========================================================
FONTSIZE_TITLE = 18
FONTSIZE_LABEL = 18
FONTSIZE_TICKS = 16
FONTSIZE_LEGEND = 15


def open_data():
    obs = xr.open_zarr(OBS_ZARR)

    models = {}
    for label, path in MODEL_ZARRS.items():
        print(f"Opening model case: {label} -> {path}")
        models[label] = xr.open_zarr(path)

    return obs, models


def select_region(ds, start, end):
    return ds.sel(time=slice(np.datetime64(start), np.datetime64(end)))


def select_height_band(da, zmin=None, zmax=None):
    height = da["height"]

    mask = xr.ones_like(height, dtype=bool)

    if zmin is not None:
        mask = mask & (height >= zmin)

    if zmax is not None:
        mask = mask & (height <= zmax)

    return da.where(mask, drop=True)


def compute_stats(obs_da, mod_da):
    obs_values = obs_da.values.ravel()
    mod_values = mod_da.values.ravel()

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

    if obs_valid.size > 1:
        r = np.corrcoef(obs_valid, mod_valid)[0, 1]
    else:
        r = np.nan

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


def mean_std_profile(da):
    mean = da.mean(dim="time", skipna=True).compute()
    std = da.std(dim="time", skipna=True).compute()
    return mean, std


def plot_mean_profiles(
    obs_mean,
    obs_std,
    model_profiles,
    variable_label,
    region_name,
    units="%",
    xlim=(0, 160),
):
    fig, ax = plt.subplots(figsize=(6, 10))

    height_km = obs_mean["height"].values / 1000.0

    ax.plot(
        obs_mean.values,
        height_km,
        color="black",
        linewidth=2.5,
        label="HALO lidar",
    )

    ax.fill_betweenx(
        height_km,
        obs_mean.values - obs_std.values,
        obs_mean.values + obs_std.values,
        color="black",
        alpha=0.2,
    )

    for label, profile in model_profiles.items():
        mean = profile["mean"]
        std = profile["std"]

        ax.plot(
            mean.values,
            mean["height"].values / 1000.0,
            linewidth=2.0,
            label=label,
        )

        ax.fill_betweenx(
            mean["height"].values / 1000.0,
            mean.values - std.values,
            mean.values + std.values,
            alpha=0.18,
        )

    ax.set_xlabel(f"{variable_label} [{units}]", fontsize=FONTSIZE_LABEL)
    ax.set_ylabel("Altitude [km]", fontsize=FONTSIZE_LABEL)
    ax.set_title(
        f"{variable_label} mean profile | {region_name} | {DATE}",
        fontsize=FONTSIZE_TITLE,
    )
    ax.set_xlim(*xlim)
    ax.grid(True)

    ax.tick_params(axis="both", labelsize=FONTSIZE_TICKS)

    ax.legend(fontsize=FONTSIZE_LEGEND)

    fig.tight_layout()

    outfile = OUTDIR / f"{variable_label}_mean_profile_{region_name}_{DATE}.png"
    fig.savefig(outfile, dpi=300)
    plt.close(fig)

    print(f"Saved plot: {outfile}")


def analyze_variable(
    obs,
    models,
    obs_var,
    model_var,
    variable_label,
    units="%",
    xlim=(0, 160),
    band_zmin=None,
    band_zmax=5000,
    band_label="0-5km",
    apply_model_zmin=False,
):
    all_stats = []

    # "ALL" pseudo-region: whole flight, no time slicing, run first
    region_items = [("ALL", None)] + list(REGIONS.items())

    for region_name, region_bounds in region_items:

        print(f"\nProcessing {variable_label} | {region_name}")

        if region_bounds is None:
            obs_region = obs
        else:
            start, end = region_bounds
            obs_region = select_region(obs, start, end)

        obs_da = obs_region[obs_var]

        obs_mean, obs_std = mean_std_profile(obs_da)

        model_profiles = {}

        for model_label, model_ds in models.items():

            if region_bounds is None:
                model_region = model_ds
            else:
                start, end = region_bounds
                model_region = select_region(model_ds, start, end)

            mod_da = model_region[model_var]

            if apply_model_zmin and Z_MIN is not None:
                mod_da = mod_da.where(mod_da["height"] >= Z_MIN)

            mod_mean, mod_std = mean_std_profile(mod_da)

            model_profiles[model_label] = {
                "mean": mod_mean,
                "std": mod_std,
            }

            stats_full = compute_stats(obs_da, mod_da)
            stats_full.update(
                {
                    "Date": DATE,
                    "Region": region_name,
                    "Variable": variable_label,
                    "Height_band": "full",
                    "Case": model_label,
                }
            )
            all_stats.append(stats_full)

            obs_band = select_height_band(obs_da, band_zmin, band_zmax)
            mod_band = select_height_band(mod_da, band_zmin, band_zmax)

            stats_band = compute_stats(obs_band, mod_band)
            stats_band.update(
                {
                    "Date": DATE,
                    "Region": region_name,
                    "Variable": variable_label,
                    "Height_band": band_label,
                    "Case": model_label,
                }
            )
            all_stats.append(stats_band)

        plot_mean_profiles(
            obs_mean=obs_mean,
            obs_std=obs_std,
            model_profiles=model_profiles,
            variable_label=variable_label,
            region_name=region_name,
            units=units,
            xlim=xlim,
        )

    stats_df = pd.DataFrame(all_stats)

    csv_file = OUTDIR / f"{variable_label}_statistics_{DATE}.csv"
    stats_df.to_csv(csv_file, index=False)

    print(f"Saved stats: {csv_file}")


def main():
    print(f"Analysis: {ANALYSIS_NAME}")
    print(f"Date: {DATE}")
    print(f"OBS: {OBS_ZARR}")

    obs, models = open_data()

    analyze_variable(
        obs=obs,
        models=models,
        obs_var="RHI_obs",
        model_var="RHI_MORR",
        variable_label="RHI",
        units="%",
        xlim=(0, 160),
        band_zmin=5000,
        band_zmax=10000,
        band_label="5-10km",
    )

    analyze_variable(
        obs=obs,
        models=models,
        obs_var="RHW_obs",
        model_var="RHW_MORR",
        variable_label="RHW",
        units="%",
        xlim=(0, 160),
        band_zmin=None,
        band_zmax=5000,
        band_label="0-5km",
    )

    analyze_variable(
        obs=obs,
        models=models,
        obs_var="extinction_obs",
        model_var="EXT_SPH",
        variable_label="EXT_SPH",
        units="km-1",
        xlim=(-0.5, 0.5),
        band_zmin=None,
        band_zmax=5000,
        band_label="0-5km",
        apply_model_zmin=True,
    )

    analyze_variable(
        obs=obs,
        models=models,
        obs_var="extinction_obs",
        model_var="EXT_NONSPH",
        variable_label="EXT_NONSPH",
        units="km-1",
        xlim=(-0.5, 0.5),
        band_zmin=None,
        band_zmax=5000,
        band_label="0-5km",
        apply_model_zmin=True,
    )


if __name__ == "__main__":
    main()

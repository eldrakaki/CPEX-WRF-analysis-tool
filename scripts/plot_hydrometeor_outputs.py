import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import numpy as np
import xarray as xr
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import matplotlib.colors as mcolors

from config.paths import ZARR_DIR, FIG_DIR
from config.cases import FLIGHT_CASES


# =========================================================
# VARIABLE CONFIG
# =========================================================
# log = True  -> LogNorm color scale, negative/zero values clipped
#                to a small positive epsilon before plotting
# vmin/vmax   -> fixed across ALL models for comparability
# =========================================================
VARIABLES = {
    "QCLOUD": {"units": "g m-3", "cmap": "Blues", "log": True, "vmin": 1e-3, "vmax": 1.0,"extend_max": "cyan"},
    "QRAIN": {"units": "g m-3", "cmap": "Blues", "log": True, "vmin": 1e-3, "vmax": 1.0,"extend_max": "cyan"},
    "QICE": {"units": "mg m-3", "cmap": "Blues", "log": True, "vmin": 1e-3, "vmax": 100.0, "scale": 1000.0, "extend_max": "cyan"},
    "QSNOW": {"units": "mg m-3", "cmap": "Blues", "log": True, "vmin": 1e-3, "vmax": 100.0, "scale": 1000.0, "extend_max": "cyan"},
    "QGRAUP": {"units": "mg m-3", "cmap": "Blues", "log": True, "vmin": 1e-3, "vmax": 100.0, "scale": 1000.0, "extend_max": "cyan"},
    "QNICE": {"units": "# m-3", "cmap": "viridis", "vmin": 0, "vmax": 5e5},
    "QNRAIN": {"units": "# m-3", "cmap": "viridis", "vmin": 0, "vmax": 5e5},
    "QNSNOW": {"units": "# m-3", "cmap": "viridis", "vmin": 0, "vmax": 5e5},
    "QNGRAUPEL": {"units": "# m-3", "cmap": "viridis", "vmin": 0, "vmax": 5e5},
    "NICE_CONT_MORR": {"units": "# m-3", "cmap": "magma", "vmin": 0, "vmax": 1e5},
    "NICE_DEP_MORR": {"units": "# m-3", "cmap": "magma", "vmin": 0, "vmax": 1e5},
    "NICE_IMC_MORR": {"units": "# m-3", "cmap": "magma", "vmin": 0, "vmax": 1e5},
    "NICE_IMM_MORR": {"units": "# m-3", "cmap": "magma", "vmin": 0, "vmax": 1e5},
    "RHI_MORR": {"units": "%", "cmap": "jet", "vmin": 0, "vmax": 130},
    "RHW_MORR": {"units": "%", "cmap": "jet", "vmin": 0, "vmax": 100},
    "RHO": {"units": "kg m-3", "cmap": "viridis", "vmin": 0.2, "vmax": 1.3},
    "T": {"units": "degC", "cmap": "coolwarm", "vmin": -80, "vmax": 30, "center": 0},
    "EXT_SPH": {"units": "km-1", "cmap": "Blues", "log": True, "vmin": 1e-3, "vmax": 1.0, "extend_max": "cyan"},
    "EXT_NONSPH": {"units": "km-1", "cmap": "Blues", "log": True, "vmin": 1e-3, "vmax": 1.0, "extend_max": "cyan"},
}

# Mapping from model variable -> observation variable, for the
# single shared-colorbar obs comparison plot.
OBS_VAR_MAP = {
    "RHI_MORR": "RHI_obs",
    "RHW_MORR": "RHW_obs",
    "EXT_SPH": "extinction_obs",
    "EXT_NONSPH": "extinction_obs",
}

LOG_EPS_GM3 = 1e-4   # floor for g/m3 variables (QCLOUD, QRAIN)
LOG_EPS_MGM3 = 1e-1  # floor for mg/m3 variables (QICE, QSNOW, QGRAUP)


def _get_time(ds):
    if "time_datetime" in ds:
        time = ds["time_datetime"].values
    elif "time" in ds.coords:
        time = ds["time"].values
    else:
        print("No time coordinate found; using index as x-axis")
        time = np.arange(ds.sizes["time"])

    if np.issubdtype(np.asarray(time).dtype, np.datetime64):
        time_num = mdates.date2num(time)
        use_datetime_axis = True
    else:
        time_num = time
        use_datetime_axis = False

    return time_num, use_datetime_axis


def _get_height(ds):
    if "height" in ds.coords:
        height = ds["height"].values
    elif "z_lidar" in ds:
        height = ds["z_lidar"].values
        if height.ndim == 2:
            height = height[0, :]
    else:
        raise KeyError("No height/z_lidar coordinate found in Zarr file")
    return height


def _build_grids(time_num, height, arr_shape):
    time_2d = np.tile(time_num[:, None], (1, arr_shape[1]))

    if height.ndim == 1:
        height_2d = np.tile(height[None, :] / 1000.0, (arr_shape[0], 1))
    else:
        height_2d = height / 1000.0

    return time_2d, height_2d


def _make_norm(cfg):
    vmin = cfg.get("vmin", None)
    vmax = cfg.get("vmax", None)

    if cfg.get("log", False):
        return mcolors.LogNorm(vmin=vmin, vmax=vmax)

    if "center" in cfg:
        return mcolors.TwoSlopeNorm(vmin=vmin, vcenter=cfg["center"], vmax=vmax)

    return mcolors.Normalize(vmin=vmin, vmax=vmax)


def _plot_curtain(
    time_num,
    height,
    arr,
    cfg,
    varname,
    title,
    outfile,
    use_datetime_axis,
):
    arr = arr.copy()

    if "scale" in cfg:
        arr = arr * cfg["scale"]

    if cfg.get("log", False):
        # No negative/zero values on a log scale: clip to a small
        # positive floor instead of letting LogNorm mask them out.
        eps = LOG_EPS_MGM3 if cfg.get("units") == "mg m-3" else LOG_EPS_GM3
        arr = np.where(np.isfinite(arr) & (arr > 0), arr, np.nan)
        arr = np.where(np.isfinite(arr), np.maximum(arr, eps), arr)

    time_2d, height_2d = _build_grids(time_num, height, arr.shape)

    fig, ax = plt.subplots(figsize=(14, 6))

    norm = _make_norm(cfg)

    cmap = plt.get_cmap(cfg.get("cmap", "viridis")).copy()
    extend = "neither"

    if "extend_max" in cfg:
        cmap.set_over(cfg["extend_max"])
        extend = "max"

    if "extend_min" in cfg:
        cmap.set_under(cfg["extend_min"])
        extend = "both" if extend == "max" else "min"

    pcm = ax.pcolormesh(
        time_2d,
        height_2d,
        arr,
        shading="auto",
        cmap=cmap,
        norm=norm,
    )

    cbar = fig.colorbar(pcm, ax=ax, extend=extend)
    cbar.set_label(f"{varname} [{cfg.get('units', '')}]")

    ax.set_title(title)
    ax.set_ylabel("Altitude [km]")

    if use_datetime_axis:
        ax.set_xlabel("Time")
        ax.xaxis.set_major_locator(mdates.MinuteLocator(interval=30))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
    else:
        ax.set_xlabel("HALO profile index")

    plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha="right")

    ax.set_ylim(0, 14)

    fig.tight_layout()
    fig.savefig(outfile, dpi=200)
    plt.close(fig)

    print(f"Saved {outfile}")


def plot_models():

    zarr_files = sorted(ZARR_DIR.glob("*.zarr"))

    if not zarr_files:
        raise FileNotFoundError(f"No Zarr files found in {ZARR_DIR}")

    print(f"Found {len(zarr_files)} Zarr files")

    for zarr_file in zarr_files:

        print(f"\nReading {zarr_file}")

        ds = xr.open_zarr(zarr_file)

        outdir = FIG_DIR / zarr_file.stem
        outdir.mkdir(parents=True, exist_ok=True)

        time_num, use_datetime_axis = _get_time(ds)
        height = _get_height(ds)

        for varname, cfg in VARIABLES.items():

            if varname not in ds:
                print(f"Skipping {varname}: not found")
                continue

            print(f"Plotting {varname}")

            arr = ds[varname].values

            _plot_curtain(
                time_num=time_num,
                height=height,
                arr=arr,
                cfg=cfg,
                varname=varname,
                title=f"{varname} - {zarr_file.stem}",
                outfile=outdir / f"{varname}_{zarr_file.stem}.png",
                use_datetime_axis=use_datetime_axis,
            )


def plot_obs():
    """
    Produce a single curtain plot per obs variable (RHI_obs, RHW_obs),
    using the SAME vmin/vmax/cmap as the corresponding model variable
    so that obs and model plots are visually comparable.
    """

    # Find any flight case that defines an obs_zarr path.
    obs_zarr_paths = {
        flight["obs_zarr"]
        for flight in FLIGHT_CASES.values()
        if "obs_zarr" in flight
    }

    if not obs_zarr_paths:
        print("No obs_zarr found in FLIGHT_CASES; skipping obs plots.")
        return

    outdir = FIG_DIR / "observations"
    outdir.mkdir(parents=True, exist_ok=True)

    for obs_zarr_path in obs_zarr_paths:

        print(f"\nReading OBS {obs_zarr_path}")

        ds = xr.open_zarr(obs_zarr_path)

        time_num, use_datetime_axis = _get_time(ds)
        height = _get_height(ds)

        for model_var, obs_var in OBS_VAR_MAP.items():

            if obs_var not in ds:
                print(f"Skipping {obs_var}: not found in obs")
                continue

            cfg = VARIABLES[model_var]

            print(f"Plotting {obs_var} (scaled as {model_var})")

            arr = ds[obs_var].values

            _plot_curtain(
                time_num=time_num,
                height=height,
                arr=arr,
                cfg=cfg,
                varname=obs_var,
                title=f"{obs_var} - HALO observations ({model_var} scale)",
                outfile=outdir / f"{obs_var}_HALO_{model_var}_scale.png",
                use_datetime_axis=use_datetime_axis,
            )


def main():
    plot_models()
    plot_obs()


if __name__ == "__main__":
    main()

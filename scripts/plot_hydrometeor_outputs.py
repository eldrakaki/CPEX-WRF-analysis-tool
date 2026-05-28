import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import numpy as np
import xarray as xr
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

from config.paths import ZARR_DIR, FIG_DIR


VARIABLES = {
    "QCLOUD": {"units": "g m-3", "cmap": "Blues"},
    "QRAIN": {"units": "g m-3", "cmap": "Greens"},
    "QICE": {"units": "g m-3", "cmap": "Purples"},
    "QSNOW": {"units": "g m-3", "cmap": "Greys"},
    "QGRAUP": {"units": "g m-3", "cmap": "Oranges"},
    "QNICE": {"units": "# m-3", "cmap": "viridis"},
    "QNRAIN": {"units": "# m-3", "cmap": "viridis"},
    "QNSNOW": {"units": "# m-3", "cmap": "viridis"},
    "QNGRAUPEL": {"units": "# m-3", "cmap": "viridis"},
    "NICE_CONT_MORR": {"units": "# m-3", "cmap": "magma"},
    "NICE_DEP_MORR": {"units": "# m-3", "cmap": "magma"},
    "NICE_IMC_MORR": {"units": "# m-3", "cmap": "magma"},
    "NICE_IMM_MORR": {"units": "# m-3", "cmap": "magma"},
    "RHI_MORR": {"units": "%", "cmap": "coolwarm", "vmin": 0, "vmax": 100},
    "RHW_MORR": {"units": "%", "cmap": "coolwarm", "vmin": 0, "vmax": 100},
    "RHO": {"units": "kg m-3", "cmap": "viridis"},
    "T": {"units": "degC", "cmap": "coolwarm"},
}


def main():

    zarr_files = sorted(ZARR_DIR.glob("*.zarr"))

    if not zarr_files:
        raise FileNotFoundError(f"No Zarr files found in {ZARR_DIR}")

    print(f"Found {len(zarr_files)} Zarr files")

    for zarr_file in zarr_files:

        print(f"\nReading {zarr_file}")

        ds = xr.open_zarr(zarr_file)

        print(ds)

        outdir = FIG_DIR / zarr_file.stem
        outdir.mkdir(parents=True, exist_ok=True)

        if "time_datetime" in ds:
            time = ds["time_datetime"].values
        elif "time" in ds.coords:
            time = ds["time"].values
        else:
            print("No time coordinate found; using index as x-axis")
            time = np.arange(ds.sizes["time"])
        if "height" in ds.coords:
            height = ds["height"].values
        elif "z_lidar" in ds:
            height = ds["z_lidar"].values
            if height.ndim == 2:
                height = height[0, :]
        else:
            raise KeyError("No height/z_lidar coordinate found in Zarr file")

        for varname, cfg in VARIABLES.items():

            if varname not in ds:
                print(f"Skipping {varname}: not found")
                continue

            print(f"Plotting {varname}")

            arr = ds[varname].values

            #time_num = mdates.date2num(time)
            if np.issubdtype(np.asarray(time).dtype, np.datetime64):
               time_num = mdates.date2num(time)
               use_datetime_axis = True
            else:
               time_num = time
               use_datetime_axis = False

            time_2d = np.tile(
                time_num[:, None],
                (1, arr.shape[1])
            )

            if height.ndim == 1:
                height_2d = np.tile(
                    height[None, :] / 1000.0,
                    (arr.shape[0], 1)
                )
            else:
                height_2d = height / 1000.0

            fig, ax = plt.subplots(figsize=(14, 6))

            pcm = ax.pcolormesh(
                time_2d,
                height_2d,
                arr,
                shading="auto",
                cmap=cfg.get("cmap", "viridis"),
                vmin=cfg.get("vmin", None),
                vmax=cfg.get("vmax", None),
            )

            cbar = fig.colorbar(pcm, ax=ax)
            cbar.set_label(f"{varname} [{cfg.get('units', '')}]")

            ax.set_title(f"{varname} - {zarr_file.stem}")
            ax.set_xlabel("Time")
            ax.set_ylabel("Altitude [km]")
            
            if use_datetime_axis:
               ax.xaxis.set_major_locator(mdates.MinuteLocator(interval=30))
               ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
            else:
               ax.set_xlabel("HALO profile index")
            plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha="right")

            ax.set_ylim(0, 14)

            fig.tight_layout()

            outfile = outdir / f"{varname}_{zarr_file.stem}.png"

            fig.savefig(outfile, dpi=200)
            plt.close(fig)

            print(f"Saved {outfile}")


if __name__ == "__main__":
    main()

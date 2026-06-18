import sys
from pathlib import Path
from datetime import datetime, timedelta
import re

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import h5py
import numpy as np
import xarray as xr

from config.paths import HALO_DIR, ZARR_DIR


def extract_date_from_filename(filename):
    match = re.search(r"\d{8}", str(filename))
    if not match:
        raise ValueError(f"No YYYYMMDD date found in {filename}")
    tag = match.group(0)
    run_date = f"{tag[:4]}-{tag[4:6]}-{tag[6:8]}"
    return run_date, tag


def create_obs_zarr(halofile):
    run_date, date_tag = extract_date_from_filename(halofile)
    output_file = ZARR_DIR / f"obs_{run_date}.zarr"

    reference_date = datetime.strptime(
        f"{run_date} 00:00:00",
        "%Y-%m-%d %H:%M:%S"
    )

    print(f"Reading HALO file: {halofile}")
    print(f"Date detected: {run_date}")

    with h5py.File(halofile, "r") as f:
        time_seconds = f["time"][:]
        lat = f["lat"][:]
        lon = f["lon"][:]
        aircraft_alt = f["Nav_Data"]["gps_alt"][:, 0]
        height = f["z"][:]
        rhi = f["RHi_v"][:]
        rhw = f["RHw_v"][:]
        extinction = f["532_ext"][:]                  # km-1
        extinction_unc = f["532_ext_unc"][:]           # km-1
        dust_mixing_ratio = f["Dust_Mixing_Ratio"][:]

    height_mask = height > 0
    height = height[height_mask]
    rhi = rhi[:, height_mask]
    rhw = rhw[:, height_mask]
    extinction = extinction[:, height_mask]
    extinction_unc = extinction_unc[:, height_mask]
    dust_mixing_ratio = dust_mixing_ratio[:, height_mask]

    # "Clean" extinction product: masked for sea-surface artifacts
    # (below 1000 m), non-dust-dominated layers (dust_mixing_ratio < 0.8),
    # and negative extinction values.
    # dust_mixing_ratio itself is stored UNMASKED so it can be used
    # freely downstream for custom filtering in plotting/analysis.
    extinction_masked = extinction.copy()
    extinction_masked[:, height < 1000] = np.nan
    extinction_masked = np.where(dust_mixing_ratio < 0.8, np.nan, extinction_masked)
    extinction_masked = np.where(extinction_masked < 0, np.nan, extinction_masked)

    time_datetime = np.array(
        [
            reference_date + timedelta(seconds=float(sec))
            for sec in time_seconds
        ],
        dtype="datetime64[ns]"
    )

    ds = xr.Dataset(
        coords={
            "time": ("time", time_datetime),
            "height": ("height", height.astype("float32")),
        },
        data_vars={
            "RHI_obs": (("time", "height"), rhi.astype("float32")),
            "RHW_obs": (("time", "height"), rhw.astype("float32")),
            "extinction_obs": (("time", "height"), extinction_masked.astype("float32")),
            "extinction_uncertainty_obs": (("time", "height"), extinction_unc.astype("float32")),
            "dust_mixing_ratio_obs": (("time", "height"), dust_mixing_ratio.astype("float32")),
            "lat": ("time", lat.astype("float32")),
            "lon": ("time", lon.astype("float32")),
            "aircraft_alt": ("time", aircraft_alt.astype("float32")),
            "time_seconds": ("time", time_seconds.astype("float64")),
        },
        attrs={
            "source_file": str(halofile),
            "date": run_date,
            "date_tag": date_tag,
            "description": "HALO observation curtain converted from HDF5 to Zarr",
        },
    )

    ds["RHI_obs"].attrs["units"] = "%"
    ds["RHW_obs"].attrs["units"] = "%"
    ds["extinction_obs"].attrs["units"] = "km-1"
    ds["extinction_obs"].attrs["description"] = (
        "532 nm extinction coefficient, masked below 1000 m altitude, "
        "for dust_mixing_ratio < 0.8, and for negative values"
    )
    ds["extinction_uncertainty_obs"].attrs["units"] = "km-1"
    ds["dust_mixing_ratio_obs"].attrs["description"] = "unmasked dust mixing ratio"
    ds["height"].attrs["units"] = "m"
    ds["aircraft_alt"].attrs["units"] = "m"

    ds.to_zarr(output_file, mode="w")

    print(f"Saved OBS Zarr: {output_file}")


def main():
    halofiles = sorted(HALO_DIR.glob("*.h5"))

    if not halofiles:
        raise FileNotFoundError(f"No HALO files found in {HALO_DIR}")

    print(f"Found {len(halofiles)} HALO files")

    for halofile in halofiles:
        create_obs_zarr(halofile)


if __name__ == "__main__":
    main()

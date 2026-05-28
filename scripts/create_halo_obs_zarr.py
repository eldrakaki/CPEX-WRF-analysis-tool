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

    height_mask = height > 0

    height = height[height_mask]
    rhi = rhi[:, height_mask]
    rhw = rhw[:, height_mask]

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

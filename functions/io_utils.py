import numpy as np
import xarray as xr

# =========================================================
# SAVE NPZ
# =========================================================

def save_npz(filepath, data_dict):

    np.savez(filepath, **data_dict)


# =========================================================
# SAVE ZARR
# =========================================================

def save_zarr(filepath, data_dict):

    ds = xr.Dataset()

    for key, value in data_dict.items():

        if key == "time_datetime":
            continue

        if isinstance(value, np.ndarray):

            if value.ndim == 2:

                ds[key] = (
                    ("time", "height"),
                    value
                )

    ds.to_zarr(filepath, mode='w')

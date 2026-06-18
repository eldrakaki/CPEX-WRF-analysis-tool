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

    import numpy as np
    import xarray as xr

    time = np.asarray(data_dict["time_datetime"], dtype="datetime64[ns]")
    time_timestamp = np.asarray(data_dict["time_timestamp"], dtype="float64")

    z_lidar = np.asarray(data_dict["z_lidar"])
    height = z_lidar[0, :] if z_lidar.ndim == 2 else z_lidar

    ds = xr.Dataset(
        coords={
            "time": ("time", time),
            "height": ("height", height),
        }
    )

    ds["time_timestamp"] = (
        ("time",),
        time_timestamp
    )

    for key, value in data_dict.items():

        if key in ["time_datetime", "time_timestamp"]:
            continue

        value = np.asarray(value)

        if value.ndim == 2:
            ds[key] = (
                ("time", "height"),
                value.astype("float32")
            )

    ds.to_zarr(filepath, mode="w")
"""

def save_zarr(filepath, data_dict):
    import numpy as np
    import xarray as xr

    time = np.asarray(data_dict["time_datetime"], dtype="datetime64[ns]")
    time_timestamp = np.asarray(data_dict["time_timestamp"], dtype="float64")
    z_lidar = np.asarray(data_dict["z_lidar"])
    height = z_lidar[0, :] if z_lidar.ndim == 2 else z_lidar

    ds = xr.Dataset(
        coords={
            "time": ("time", time),
            "height": ("height", height),
        }
    )
    ds["time_timestamp"] = (("time",), time_timestamp)

    for key, value in data_dict.items():
        if key in ["time_datetime", "time_timestamp"]:
            continue
        value = np.asarray(value)
        print(f"DEBUG: {key} -> shape={value.shape}, ndim={value.ndim}, dtype={value.dtype}")  # <-- DEBUG
        if value.ndim == 2:
            ds[key] = (("time", "height"), value.astype("float32"))
        else:
            print(f"  -> SKIPPED {key} (ndim={value.ndim})")  # <-- DEBUG

    ds.to_zarr(filepath, mode="w")

"""

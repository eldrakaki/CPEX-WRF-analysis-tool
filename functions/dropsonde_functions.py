import glob
import gc
from pathlib import Path
from datetime import datetime, timedelta

import numpy as np
import pandas as pd
from netCDF4 import Dataset
from wrf import getvar, ll_to_xy


TARGET_HEIGHTS = np.r_[
    np.arange(100, 3000, 100),
    np.arange(3000, 12000, 250),
    np.arange(12000, 18001, 500),
]


def interp_to_height(z_profile, var_profile, target_height):
    if np.all(np.isnan(var_profile)):
        return np.nan

    return np.interp(
        target_height,
        z_profile,
        var_profile,
        left=np.nan,
        right=np.nan,
    )

def parse_wrf_times(wrf_folder, domain="d01"):
    wrf_files = sorted(Path(wrf_folder).glob(f"wrfout_{domain}_*"))
    if not wrf_files:
        raise FileNotFoundError(f"No WRF files found in {wrf_folder} for domain {domain}")
    wrf_time_map = {}
    for f in wrf_files:
        tstr = f.name.split(f"{domain}_")[-1]
        wrf_time_map[datetime.strptime(tstr, "%Y-%m-%d_%H_%M_%S")] = f
    return wrf_time_map

#def parse_wrf_times(wrf_folder):
#    wrf_files = sorted(Path(wrf_folder).glob("wrfout_d01_*"))
#
#    if not wrf_files:
#        raise FileNotFoundError(f"No WRF files found in {wrf_folder}")
#
#    wrf_time_map = {}
#
#    for f in wrf_files:
#        tstr = f.name.split("d01_")[-1]
#        wrf_time_map[datetime.strptime(tstr, "%Y-%m-%d_%H_%M_%S")] = f
#
#    return wrf_time_map


def read_dropsonde(dropsonde_file):
    ds = Dataset(dropsonde_file)

    lat = ds.variables["lat"][:].filled(np.nan)
    lon = ds.variables["lon"][:].filled(np.nan)
    alt = ds.variables["alt"][:].filled(np.nan)

    obs_vars_raw = {
        "tk": ds.variables["tdry"][:].filled(np.nan),
        "rh": ds.variables["rh"][:].filled(np.nan),
        "theta": ds.variables["theta"][:].filled(np.nan),
        "theta_e": ds.variables["theta_e"][:].filled(np.nan),
        "u": ds.variables["u_wind"][:].filled(np.nan),
        "v": ds.variables["v_wind"][:].filled(np.nan),
    }

    base_str = (
        ds.variables["launch_time"]
        .units.split("since")[1]
        .strip()
        .replace(" UTC", "")
    )

    base_datetime = datetime.strptime(base_str, "%Y-%m-%d %H:%M:%S")
    launch_seconds = int(ds.variables["launch_time"][:])
    launch_datetime = base_datetime + timedelta(seconds=launch_seconds)

    time_profile = ds.variables["time"][:]

    time_obs = np.array(
        [launch_datetime + timedelta(seconds=float(t)) for t in time_profile]
    )

    ds.close()

    valid = ~np.isnan(lat) & ~np.isnan(lon) & ~np.isnan(alt)

    lat = lat[valid]
    lon = lon[valid]
    alt = alt[valid]
    time_obs = time_obs[valid]

    for key in obs_vars_raw:
        obs_vars_raw[key] = obs_vars_raw[key][valid]

    if alt.size < 2:
        return None

    if np.nanmax(alt) < 500:
        return None

    order = np.argsort(alt)

    alt = alt[order]
    lat = lat[order]
    lon = lon[order]
    time_obs = time_obs[order]

    for key in obs_vars_raw:
        obs_vars_raw[key] = obs_vars_raw[key][order]

    obs_interp = {}

    for varname, values in obs_vars_raw.items():
        obs_interp[varname] = np.interp(
            TARGET_HEIGHTS,
            alt,
            values,
            left=np.nan,
            right=np.nan,
        )

    return {
        "launch_datetime": launch_datetime,
        "lat_mean": np.nanmean(lat),
        "lon_mean": np.nanmean(lon),
        "obs_interp": obs_interp,
    }


def collocate_dropsonde_wrf_target_heights(
    dropsonde_file,
    wrf_folder,
    domain="d01",
    model_vars=("tk", "rh", "u", "v", "theta", "theta_e"),
):
    print("\n===================================================")
    print("[INFO] Dropsonde:", Path(dropsonde_file).name)
    print("===================================================")

    dropsonde = read_dropsonde(dropsonde_file)

    if dropsonde is None:
        print("[WARNING] Skipping invalid/shallow dropsonde")
        return pd.DataFrame()

    launch_datetime = dropsonde["launch_datetime"]
    lat_mean = dropsonde["lat_mean"]
    lon_mean = dropsonde["lon_mean"]
    obs_interp = dropsonde["obs_interp"]

    wrf_time_map = parse_wrf_times(wrf_folder, domain=domain)

    time_model = min(
        wrf_time_map,
        key=lambda x: abs(x - launch_datetime),
    )

    dt_minutes = (time_model - launch_datetime).total_seconds() / 60.0
    wrf_file = wrf_time_map[time_model]

    print("[INFO] Launch time:", launch_datetime)
    print("[INFO] Model time :", time_model)
    print("[INFO] dt minutes :", dt_minutes)
    print("[INFO] WRF file   :", wrf_file)

    rows = []

    with Dataset(str(wrf_file)) as wrf:
        i, j = map(int, ll_to_xy(wrf, lat_mean, lon_mean))

        z = getvar(wrf, "z", timeidx=0)

        model_data = {}
        uvmet = None

        for varname in model_vars:
            if varname in ["u", "v"]:
                if uvmet is None:
                    uvmet = getvar(wrf, "uvmet", timeidx=0)
                model_data["u"] = uvmet[0]
                model_data["v"] = uvmet[1]
            else:
                model_data[varname] = getvar(wrf, varname, timeidx=0)

        z_nearest = z[:, j, i].values

        for h_idx, height in enumerate(TARGET_HEIGHTS):
            row = {
                "time_obs": launch_datetime,
                "time_model": time_model,
                "dt_minutes": dt_minutes,
                "lat_obs": lat_mean,
                "lon_obs": lon_mean,
                "height": height,
            }

            for varname in model_vars:
                row[f"obs_{varname}"] = obs_interp[varname][h_idx]

                var3d = model_data[varname]

                v_nearest = var3d[:, j, i].values

                row[f"model_{varname}_nearest"] = interp_to_height(
                    z_nearest,
                    v_nearest,
                    height,
                )

                interp_values = []

                for jj in range(j - 1, j + 2):
                    for ii in range(i - 1, i + 2):
                        if (
                            jj < 0
                            or jj >= var3d.shape[1]
                            or ii < 0
                            or ii >= var3d.shape[2]
                        ):
                            continue

                        val = interp_to_height(
                            z[:, jj, ii].values,
                            var3d[:, jj, ii].values,
                            height,
                        )

                        if np.isfinite(val):
                            interp_values.append(val)

                interp_values = np.asarray(interp_values)

                row[f"model_{varname}_avg_3x3"] = np.nanmean(interp_values)
                row[f"model_{varname}_std_3x3"] = np.nanstd(interp_values)

            rows.append(row)

    gc.collect()

    df = pd.DataFrame(rows)

    return df

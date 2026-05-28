import os
import re
import h5py
import numpy as np

from datetime import datetime, timedelta
from pathlib import Path
from netCDF4 import Dataset
from wrf import (
    getvar,
    ll_to_xy,
    xy_to_ll,
    interp1d
)

# =========================================================
# DATE UTILITIES
# =========================================================

def extract_and_format_date(filename):

    match = re.search(r'\d{8}', filename)

    if match:

        date = match.group(0)

        formatted_date = f"{date[6:8]}-{date[4:6]}-{date[:4]}"

        reference_date_str = (
            f"{date[:4]}-{date[4:6]}-{date[6:8]} 00:00:00"
        )

        return formatted_date, reference_date_str

    return None, None



# =========================================================
# TIME ROUNDING
# =========================================================

def round_to_model_hour(dt):

    if dt.minute >= 30:

        return (
            dt.replace(minute=0, second=0, microsecond=0)
            + timedelta(hours=1)
        )

    else:

        return dt.replace(
            minute=0,
            second=0,
            microsecond=0
        )


# =========================================================
# MASKING
# =========================================================

def mask_above_alt(data, aircraft_alt, z_lidar, model_surface_alt):

    data = data.copy()

    data[z_lidar <= model_surface_alt] = np.nan
    data[z_lidar > aircraft_alt] = np.nan

    return data


# =========================================================
# HALO READER
# =========================================================

def read_halo_file(halofilepath, reference_date_str):

    f = h5py.File(halofilepath, 'r')

    time_raw = f['time'][:]

    reference_date = datetime.strptime(
        reference_date_str,
        "%Y-%m-%d %H:%M:%S"
    )

    converted_dates = [
        reference_date + timedelta(seconds=float(sec))
        for sec in time_raw
    ]

    lat = f['lat'][:]
    lon = f['lon'][:]

    alt = f['Nav_Data']['gps_alt'][:, 0]

    z_lidar = f['z'][:]
    z_lidar = z_lidar[z_lidar > 0]

    return {
        "time": converted_dates,
        "lat": lat,
        "lon": lon,
        "alt": alt,
        "z_lidar": z_lidar
    }


# =========================================================
# MAIN COLLOCATION ENGINE
# =========================================================
def collocate_variables(
    halofilepath,
    modeldir,
    reference_date_str,
    wrf_variables,
    run_date=None,
):
    halo = read_halo_file(halofilepath, reference_date_str)

    lat = halo["lat"]
    lon = halo["lon"]
    alt = halo["alt"]
    converted_dates = halo["time"]
    z_lidar = halo["z_lidar"]

    modeltime = [
        round_to_model_hour(t)
        for t in converted_dates
    ]

    output = {var: [] for var in wrf_variables}
    output["time_datetime"] = []
    output["time_timestamp"] = []
    output["lat"] = []
    output["lon"] = []
    output["z_lidar"] = []

    # group observation indices by WRF model hour
    unique_times = sorted(set(modeltime))

    for wrf_time in unique_times:

        if run_date is None:
               wrf_date = wrf_time.strftime("%Y-%m-%d")
        else:
               wrf_date = run_date

        wrf_file = (
            Path(modeldir)
            / f"wrfout_d01_{wrf_date}_{wrf_time.strftime('%H_%M_%S')}"
        )

        print("Opening WRF file once:", wrf_file)

        ncfile = Dataset(str(wrf_file))

        z_all = getvar(ncfile, "z")

        # optional cache variables once per wrfout
        var_cache = {}
        for var in wrf_variables:
            var_cache[var] = getvar(ncfile, var)

        indices = [
            i for i, t in enumerate(modeltime)
            if t == wrf_time
        ]


        halo_times_for_file = [
            converted_dates[i].strftime("%Y-%m-%d %H:%M:%S")
        for i in indices
        ]

        print("----------------------------------------")
        print(f"WRF file: {wrf_file}")
        print(f"Number of HALO points: {len(indices)}")
        print(f"HALO time range: {halo_times_for_file[0]} → {halo_times_for_file[-1]}")
        print("----------------------------------------")

        for i in indices:

            lati = lat[i]
            loni = lon[i]
            alti = alt[i]
            obs_time = converted_dates[i]

            xy = ll_to_xy(
                ncfile,
                lati,
                loni,
                as_int=True
            )

            mcoordinates = xy_to_ll(
                ncfile,
                xy[0],
                xy[1]
            )

            z_model = z_all[:, xy[1], xy[0]].values

            for var in wrf_variables:

                wrf_column = var_cache[var][:, xy[1], xy[0]]

                interp_data = interp1d(
                    wrf_column,
                    z_model,
                    z_lidar
                )
                # Convert RH fractions to %
                if var in ["RHI_MORR", "RHW_MORR"]:
                  interp_data = interp_data * 100.0         
                
                ice_number_vars = [
                    "NICE_IMC_MORR",
                    "NICE_IMM_MORR",
                    "NICE_DEP_MORR",
                    "NICE_CONT_MORR",
                    "QNICE",
                    "QNRAIN",
                    "QNSNOW"
                    "QNGRAUPEL"
                ]
                if var in ice_number_vars:
                   interp_data = interp_data * rho # #/m3

                hydro_vars = [
                     "QCLOUD",
                     "QRAIN",
                     "QICE",
                     "QSNOW",
                     "QGRAUP",
                     "QHAIL",
                ]
                if var in hydro_vars:
                   interp_data = interp_data * rho * 1000 # g/m3
                interp_data = mask_above_alt(
                    interp_data,
                    alti,
                    z_lidar,
                    z_model[0]
                )

                output[var].append(interp_data)

            output["time_datetime"].append(obs_time)
            output["time_timestamp"].append(obs_time.timestamp())
            output["lat"].append(
                np.full_like(z_lidar, float(mcoordinates[0]))
            )

            output["lon"].append(
                np.full_like(z_lidar, float(mcoordinates[1]))
            )

            output["z_lidar"].append(z_lidar)

        ncfile.close()

    for key in output:
        if key == "time_datetime":
            output[key] = np.array(output[key], dtype="datetime64[ns]")
        elif key == "time_timestamp":
            output[key] = np.array(output[key], dtype="float64")
        else:
            output[key] = np.array(output[key])
    return output

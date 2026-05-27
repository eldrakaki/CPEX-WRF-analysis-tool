import os
import re
import h5py
import numpy as np

from datetime import datetime, timedelta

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
    wrf_start_date
):

    halo = read_halo_file(
        halofilepath,
        reference_date_str
    )

    lat = halo["lat"]
    lon = halo["lon"]
    alt = halo["alt"]

    converted_dates = halo["time"]
    z_lidar = halo["z_lidar"]

    modeltime = [
        round_to_model_hour(t)
        for t in converted_dates
    ]

    output = {}

    for var in wrf_variables:

        output[var] = []

    output["time_datetime"] = []
    output["lat"] = []
    output["lon"] = []
    output["z_lidar"] = []

    for lati, loni, alti, wrf_time, obs_time in zip(
        lat,
        lon,
        alt,
        modeltime,
        converted_dates
    ):

        wrf_timestamp = (
            f"{wrf_start_date}_"
            f"{wrf_time.strftime('%H_%M_%S')}"
        )

        wrf_file = (
            f"{modeldir}/wrfout_d01_{wrf_timestamp}"
        )
        print("Looking for:", wrf_file)
        ncfile = Dataset(wrf_file)

        xy = ll_to_xy(
            ncfile,
            lati,
            loni,
            as_int=True
        )

        z_model = getvar(
            ncfile,
            "z"
        )[:, xy[1], xy[0]].values

        for var in wrf_variables:

            wrf_data = getvar(
                ncfile,
                var
            )[:, xy[1], xy[0]]

            interp_data = interp1d(
                wrf_data,
                z_model,
                z_lidar
            )

            interp_data = mask_above_alt(
                interp_data,
                alti,
                z_lidar,
                z_model[0]
            )

            output[var].append(interp_data)

        output["time_datetime"].append(obs_time)

        output["lat"].append(
            np.full_like(z_lidar, lati)
        )

        output["lon"].append(
            np.full_like(z_lidar, loni)
        )

        output["z_lidar"].append(z_lidar)

        ncfile.close()

    for key in output:

        if key != "time_datetime":

            output[key] = np.array(output[key])

    return output

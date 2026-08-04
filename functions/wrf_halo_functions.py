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
    default_fill
)
FILL_VALUE = default_fill(np.float64) 
def _mask_fill(arr, fill=FILL_VALUE, rtol=1e-3):
    """wrf.interp1d δεν κάνει extrapolation -- επιστρέφει fill_value
    (~9.97e36) για σημεία εκτός του εύρους του z_model. Αν δεν
    μετατραπεί σε NaN πριν από οποιονδήποτε πολλαπλασιασμό, το
    fill_value^2 (π.χ. interp_data * rho_interp) υπερχειλίζει."""
    arr = arr.copy()
    arr[np.isclose(arr, fill, rtol=rtol)] = np.nan
    return arr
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
# VARIABLE GROUPS FOR UNIT CONVERSIONS
# =========================================================

ICE_NUMBER_VARS = [
    "NICE_IMC_MORR",
    "NICE_IMM_MORR",
    "NICE_DEP_MORR",
    "NICE_CONT_MORR",
    "QNICE",
    "QNRAIN",
    "QNSNOW",
    "QNGRAUPEL",
]

HYDRO_VARS = [
    "QCLOUD",
    "QRAIN",
    "QICE",
    "QSNOW",
    "QGRAUP",
    "QHAIL",
]

RH_VARS = ["RHI_MORR", "RHW_MORR"]

DUST_VARS = ["DUST_1", "DUST_2", "DUST_3", "DUST_4", "DUST_5"]

# Extinction coefficient (EC) constants per dust bin: EC = sum_i (3 * dust_i * rho * C_i) / (4 * r_eff_i * rho_particle_i)
# C_i, r_eff_i (um), rho_particle_i (kg/m3) per bin, spherical (SPH) vs non-spherical (NONSPH) assumption
EC_SPH_COEFFS = [
    (2.55, 0.51, 2500),
    (2.22, 1.85, 2650),
    (2.12, 5.0, 2650),
    (2.07, 12.9, 2650),
    (2.04, 28.6, 2650),
]

EC_NONSPH_COEFFS = [
    (3.764661325, 0.51, 2500),
    (2.858284521, 1.85, 2650),
    (2.765756443, 5.0, 2650),
    (2.720358049, 12.9, 2650),
    (2.700040421, 28.6, 2650),
]


def compute_extinction_coefficient(dust_profiles, rho_profile, coeffs):
    """
    dust_profiles: list of 5 arrays (DUST_1..DUST_5), same shape as rho_profile
    rho_profile: air density array (kg/m3), same shape
    coeffs: list of 5 tuples (C_i, r_eff_i_um, rho_particle_i_kgm3)
    Returns extinction coefficient in km-1.
    """
    ec = np.zeros_like(rho_profile, dtype="float64")
    for dust_i, (c_i, r_eff_i, rho_particle_i) in zip(dust_profiles, coeffs):
        ec = ec + (3.0 * dust_i * c_i) / (4.0 * r_eff_i * rho_particle_i)
    return ec


# =========================================================
# MAIN COLLOCATION ENGINE
# =========================================================
def collocate_variables(
    halofilepath,
    modeldir,
    reference_date_str,
    wrf_variables,
    run_date=None,
    domain="d01",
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
    output["EXT_SPH"] = []
    output["EXT_NONSPH"] = []

    # group observation indices by WRF model hour
    unique_times = sorted(set(modeltime))

    for wrf_time in unique_times:

        if run_date is None:
            wrf_date = wrf_time.strftime("%Y-%m-%d")
        else:
            wrf_date = run_date

        wrf_file = (
            Path(modeldir)
            / f"wrfout_{domain}_{wrf_date}_{wrf_time.strftime('%H_%M_%S')}"
        )

        print("Opening WRF file once:", wrf_file)

        ncfile = Dataset(str(wrf_file))

        z_all = getvar(ncfile, "z")
        rho_all = getvar(ncfile, "RHO")

        # cache requested variables once per wrfout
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

        # cache per grid-cell: z_model, mcoordinates,
        # and interpolated profiles per variable
        cell_cache = {}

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

            cell_key = (int(xy[0]), int(xy[1]))

            if cell_key not in cell_cache:

                mcoordinates = xy_to_ll(
                    ncfile,
                    xy[0],
                    xy[1]
                )

                z_model = z_all[:, xy[1], xy[0]].values
                rho_column = rho_all[:, xy[1], xy[0]].values

                rho_interp = np.asarray(interp1d(
                    rho_column,
                    z_model,
                    z_lidar
                ))
                rho_interp = _mask_fill(rho_interp)
                var_interp = {}
                for var in wrf_variables:

                    wrf_column = var_cache[var][:, xy[1], xy[0]].values

                    interp_data = np.asarray(interp1d(
                        wrf_column,
                        z_model,
                        z_lidar
                    ))
                    interp_data = _mask_fill(interp_data)
                    if var in RH_VARS:
                        interp_data = interp_data * 100.0

                    if var in ICE_NUMBER_VARS:
                        interp_data = interp_data * rho_interp  # #/m3

                    if var in HYDRO_VARS:
                        interp_data = interp_data * rho_interp * 1000.0  # g/m3

                    var_interp[var] = interp_data

                ext_sph = None
                ext_nonsph = None
                if all(v in var_interp for v in DUST_VARS):
                    dust_profiles = [var_interp[v] for v in DUST_VARS]
                    ext_sph = compute_extinction_coefficient(
                        dust_profiles, rho_interp, EC_SPH_COEFFS
                    )
                    ext_nonsph = compute_extinction_coefficient(
                        dust_profiles, rho_interp, EC_NONSPH_COEFFS
                    )

                cell_cache[cell_key] = {
                    "mcoordinates": mcoordinates,
                    "z_model": z_model,
                    "var_interp": var_interp,
                    "ext_sph": ext_sph,
                    "ext_nonsph": ext_nonsph,
                }

            cached = cell_cache[cell_key]
            mcoordinates = cached["mcoordinates"]
            z_model = cached["z_model"]
            var_interp = cached["var_interp"]
            ext_sph = cached["ext_sph"]
            ext_nonsph = cached["ext_nonsph"]

            for var in wrf_variables:
                interp_data = mask_above_alt(
                    var_interp[var],
                    alti,
                    z_lidar,
                    z_model[0]
                )
                output[var].append(interp_data)

            if ext_sph is not None:
                output["EXT_SPH"].append(
                    mask_above_alt(ext_sph, alti, z_lidar, z_model[0])
                )
                output["EXT_NONSPH"].append(
                    mask_above_alt(ext_nonsph, alti, z_lidar, z_model[0])
                )
            else:
                output["EXT_SPH"].append(np.full_like(z_lidar, np.nan))
                output["EXT_NONSPH"].append(np.full_like(z_lidar, np.nan))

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

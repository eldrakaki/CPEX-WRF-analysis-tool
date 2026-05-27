import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import glob
import os

from functions.wrf_halo_functions import (
    extract_and_format_date,
    collocate_variables
)

from functions.io_utils import (
    save_npz,
    save_zarr
)

from config.cases import CASES
CASE_NAME = "020922"

CASE = CASES[CASE_NAME]

MODEL_DIR = CASE["model_dir"]

WRF_START_DATE = CASE["wrf_start_date"]

# =========================================================
# PATHS
# =========================================================
from config.paths import (
    MODEL_DIR,
    HALO_DIR,
    NPZ_DIR,
    ZARR_DIR
)
# =========================================================
# VARIABLES
# =========================================================

WRF_VARIABLES = [

    "QCLOUD",
    "QRAIN",
    "QICE",
    "QSNOW",
    "QGRAUP",

    "QNICE",
    "QNRAIN",
    "QNSNOW",
    "QNGRAUPEL",

    "NICE_CONT_MORR",
    "NICE_DEP_MORR",
    "NICE_IMC_MORR",
    "NICE_IMM_MORR",

    "RHI_MORR",
    "RHW_MORR",

    "RHO",
    "T"
]

# =========================================================
# MAIN LOOP
# =========================================================

halofiles = sorted(
    glob.glob(f"{HALO_DIR}/*.h5")
)

for halofile in halofiles:

    print(f"\nProcessing {halofile}")

    date, ref_date = extract_and_format_date(
        halofile
    )

    result = collocate_variables(
        halofilepath=halofile,
        modeldir=MODEL_DIR,
        reference_date_str=ref_date,
        wrf_variables=WRF_VARIABLES,
        wrf_start_date=WRF_START_DATE
    )    

    npz_file = (
    f"{NPZ_DIR}/hydro_{date}.npz"
	)
    zarr_file = (
    f"{ZARR_DIR}/hydro_{date}.zarr"
    )

    save_npz(npz_file, result)

    save_zarr(zarr_file, result)

    print(f"Saved NPZ : {npz_file}")
    print(f"Saved ZARR: {zarr_file}")

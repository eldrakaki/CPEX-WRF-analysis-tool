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

# =========================================================
# PATHS
# =========================================================
from config.paths import (
    HALO_DIR,
    NPZ_DIR,
    ZARR_DIR
)


CASE_NAME = "CPEX_20220909_BIGGS"
CASE = CASES[CASE_NAME]

RUN_DATE = CASE["date"]          # 2022-09-09
RUN_DATE_TAG = CASE["date_tag"]  # 20220909
CASE_LABEL = CASE["case_label"]
MODEL_DIR = CASE["model_dir"]

print("CASE =", CASE_NAME)
print("MODEL_DIR =", MODEL_DIR)
print("RUN_DATE =", RUN_DATE)
print("HALO_DIR =", HALO_DIR)
print("NPZ_DIR =", NPZ_DIR)
print("ZARR_DIR =", ZARR_DIR)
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

halofiles = sorted(HALO_DIR.glob(f"*{RUN_DATE_TAG}*.h5"))

if not halofiles:
    raise FileNotFoundError(f"No HALO files found for {RUN_DATE_TAG} in {HALO_DIR}")

for halofile in halofiles:

    print(f"\nProcessing {halofile}")

    date, ref_date = extract_and_format_date(
        str(halofile)
    )



    result = collocate_variables(
         halofilepath=str(halofile),
         modeldir=MODEL_DIR,
         reference_date_str=f"{RUN_DATE} 00:00:00",
         wrf_variables=WRF_VARIABLES,
         run_date=RUN_DATE,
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

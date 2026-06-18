import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import argparse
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
#==============================================
#     CASES / PATHS                                    
#==============================================
from config.cases import MODEL_CASES, FLIGHT_CASES
from config.paths import HALO_DIR, NPZ_DIR, ZARR_DIR

# =========================================================
# ARGUMENTS
# =========================================================
parser = argparse.ArgumentParser()
parser.add_argument("--flight_name", required=True, help="e.g. CPEX_20220909")
parser.add_argument("--model_name", required=True, help="e.g. BIGGS_SN")
parser.add_argument(
    "--domain",
    default="d01",
    choices=["d01", "d02", "d03"],
    help="WRF domain to use (default: d01)",
)
args = parser.parse_args()

FLIGHT_NAME = args.flight_name
MODEL_NAME = args.model_name
DOMAIN = args.domain

FLIGHT = FLIGHT_CASES[FLIGHT_NAME]
MODEL = MODEL_CASES[MODEL_NAME]

RUN_DATE = FLIGHT["date"]
RUN_DATE_TAG = FLIGHT["date_tag"]
DATE_LABEL = FLIGHT["date_label"]

CASE_LABEL = MODEL["label"]
MODEL_DIR = MODEL["model_dir"]

print("FLIGHT =", FLIGHT_NAME)
print("MODEL =", MODEL_NAME)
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

    "DUST_1",
    "DUST_2",
    "DUST_3",
    "DUST_4",
    "DUST_5",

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
         modeldir=MODEL_DIR,domain=DOMAIN,
         reference_date_str=f"{RUN_DATE} 00:00:00",
         wrf_variables=WRF_VARIABLES,
         run_date=RUN_DATE,
    )

    npz_file = NPZ_DIR / f"hydro_{DATE_LABEL}_{CASE_LABEL}.npz"
    zarr_file = ZARR_DIR / f"hydro_{DATE_LABEL}_{CASE_LABEL}.zarr"

    #save_npz(npz_file, result)

    save_zarr(zarr_file, result)

    #print(f"Saved NPZ : {npz_file}")
    print(f"Saved ZARR: {zarr_file}")

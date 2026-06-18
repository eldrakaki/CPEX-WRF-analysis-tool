import sys
from pathlib import Path
import gc
"""
Author: Eleni Drakaki 2026, NOA
exection: python scripts/run_dropsonde_collocation.py
environment: xWRF
"""

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import pandas as pd
import argparse
from config.cases import (
    MODEL_CASES,
    DROPSONDE_FLIGHT_CASES,
)

from config.paths import (
    DROPSONDE_DIR,
    DROPSONDE_OUTPUT_DIR,
)

from functions.dropsonde_functions import (
    collocate_dropsonde_wrf_target_heights,
)

# =========================================================
# ARGUMENTS
# =========================================================
parser = argparse.ArgumentParser()
parser.add_argument(
    "--flight_name",
    default="CPEX_20220909",
    help="Key in DROPSONDE_FLIGHT_CASES (config/cases.py)",
)
args = parser.parse_args()
 
FLIGHT_NAME = args.flight_name

FLIGHT = DROPSONDE_FLIGHT_CASES[FLIGHT_NAME]

DATE_TAG = FLIGHT["date_tag"]
DATE_LABEL = FLIGHT["date_label"]
MODEL_NAMES = FLIGHT["model_cases"]

DROPS_FILES = sorted(
    DROPSONDE_DIR.glob(f"*{DATE_TAG}*.nc")
)


def main():

    print("FLIGHT =", FLIGHT_NAME)
    print("DATE =", DATE_LABEL)
    print("MODEL CASES =", MODEL_NAMES)
    print("DROPSONDE_DIR =", DROPSONDE_DIR)
    print("Number of dropsondes =", len(DROPS_FILES))

    if not DROPS_FILES:
        raise FileNotFoundError(
            f"No dropsonde files found for {DATE_TAG} in {DROPSONDE_DIR}"
        )

    for model_name in MODEL_NAMES:

        if model_name not in MODEL_CASES:
            raise KeyError(
                f"Model case {model_name} is listed in DROPSONDE_FLIGHT_CASES "
                f"but not defined in MODEL_CASES."
            )

        model = MODEL_CASES[model_name]

        case_label = model["label"]
        wrf_folder = model["model_dir"]

        outdir = DROPSONDE_OUTPUT_DIR / DATE_LABEL / case_label
        outdir.mkdir(parents=True, exist_ok=True)

        print("\n=================================================")
        print("MODEL CASE =", model_name)
        print("WRF_FOLDER =", wrf_folder)
        print("OUTDIR =", outdir)
        print("=================================================")

        df_all = pd.DataFrame()
        skipped = []

        for drops_file in DROPS_FILES:

            print(f"\nProcessing dropsonde file: {drops_file.name}")

            df = collocate_dropsonde_wrf_target_heights(
                dropsonde_file=str(drops_file),
                wrf_folder=str(wrf_folder),
                domain=model.get("domain","d01")
            )

            if df.empty:
                skipped.append(str(drops_file))
                print(f"[INFO] Skipped empty result: {drops_file.name}")
                continue

            df["model_case"] = case_label
            df["flight_case"] = FLIGHT_NAME
            df["date"] = FLIGHT["date"]
            df["dropsonde_file"] = drops_file.name

            # WRF tk is Kelvin; dropsonde tdry is usually Celsius.
            df["model_tk_nearest"] = df["model_tk_nearest"] - 273.15
            df["model_tk_avg_3x3"] = df["model_tk_avg_3x3"] - 273.15

            df_all = pd.concat([df_all, df], ignore_index=True)

            del df
            gc.collect()

        csv_file = outdir / f"dropsonde_collocated_{DATE_LABEL}_{case_label}.csv"
        df_all.to_csv(csv_file, index=False)

        print(f"\nSaved collocated CSV: {csv_file}")

        if skipped:
            skipped_csv = outdir / f"skipped_dropsondes_{DATE_LABEL}_{case_label}.csv"
            pd.DataFrame({"file": skipped}).to_csv(skipped_csv, index=False)
            print(f"Saved skipped list: {skipped_csv}")


if __name__ == "__main__":
    main()

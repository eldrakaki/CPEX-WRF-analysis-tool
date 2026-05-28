from pathlib import Path

# =========================================================
# BASE PATHS
# =========================================================

MODEL_ROOT = Path(
    "/mnt/nas2/PSD_ON_SOURCE/IN_PARAM/POST_PROC/data/MODEL"
)

PROJECT_ROOT = Path(
    "/mnt/nas2/PSD_ON_SOURCE/IN_PARAM/POST_PROC/codes/CPEX_WRF_ANALYSIS"
)

ZARR_DIR = PROJECT_ROOT / "outputs" / "zarr"

# =========================================================
# MODEL CASES
# Used by run_hydrometeor_analysis.py
# =========================================================

MODEL_CASES = {
    "BIGGS": {
        "label": "BIGGS",
        "model_dir": MODEL_ROOT
        / "36h_forecast_b3h_spec_nudging"
        / "biggs"
        / "ANALYSIS_REDUCED",
    },

    "DM15_U17": {
        "label": "DM15_U17",
        "model_dir": MODEL_ROOT
        / "36h_forecast_b3h_spec_nudging"
        / "DM15_U17"
        / "ANALYSIS_REDUCED",
    },

    "MRS_DM15_U17": {
        "label": "MRS_DM15_U17",
        "model_dir": MODEL_ROOT
        / "36h_forecast_b3h_spec_nudging"
        / "MRS_DM15_U17"
        / "ANALYSIS_REDUCED",
    },
}

# =========================================================
# FLIGHT / DATE CASES
# Used by both model-zarr creation and profile analysis
# =========================================================

FLIGHT_CASES = {
    "CPEX_20220909": {
        "date": "2022-09-09",
        "date_label": "09-09-2022",
        "date_tag": "20220909",

        "obs_zarr": ZARR_DIR / "obs_2022-09-09.zarr",

        "regions": {
            "area1": ("2022-09-09 14:30:00", "2022-09-09 16:00:00"),
            "area2": ("2022-09-09 16:00:00", "2022-09-09 17:30:00"),
            "area3": ("2022-09-09 17:30:00", "2022-09-09 19:30:00"),
        },
    },
}

# =========================================================
# ANALYSIS CASES
# Used by analyze_profiles_from_zarr.py
# =========================================================

PROFILE_ANALYSIS_CASES = {
    "CPEX_20220909_ALL_MODELS": {
        "flight_case": "CPEX_20220909",

        "models": {
            "BIGGS": ZARR_DIR / "hydro_09-09-2022_BIGGS.zarr",
            "DM15_U17": ZARR_DIR / "hydro_09-09-2022_DM15_U17.zarr",
            "MRS_DM15_U17": ZARR_DIR / "hydro_09-09-2022_MRS_DM15_U17.zarr",
        },
    },
}

from config.paths import (
    DATA_ROOT,
    ZARR_DIR,
)

# =========================================================
# MODEL ROOT
# =========================================================

MODEL_ROOT = DATA_ROOT / "MODEL"

# =========================================================
# MODEL CASES
# =========================================================

MODEL_CASES = {

    "BIGGS_SN": {
        "label": "BIGGS_SN",
        "model_dir": (
            MODEL_ROOT
            / "36h_forecast_b3h_spec_nudging"
            / "biggs"
            / "ANALYSIS_REDUCED"
        ),
        "domain": "d01",
    },

    "BIGGS_SN_3km": {
        "label": "BIGGS_SN_3km",
        "model_dir": (
            MODEL_ROOT
            / "36h_forecast_b3h_spec_nudging"
            / "biggs"
            / "ANALYSIS_REDUCED"
            /"D02"
        ),
        "domain": "d02",
    },

    "BIGGS_96h": {
        "label": "BIGGS_96h",
        "model_dir": (
            MODEL_ROOT
            / "biggs"
            / "SEPTEMBER1_16"
        ),
        "domain": "d01",
    },

    "BIGGS_D": {
        "label": "BIGGS_D",
        "model_dir": (
            MODEL_ROOT
            / "36h_forecast"
            / "biggs"
            / "ANALYSIS"
        ),
        "domain": "d01",
    },


    "DM15_U17_96h": {
        "label": "DM15_U17_96h",
        "model_dir": (
            MODEL_ROOT
            / "nocont_immDM15_depU17"
            / "SEPTEMBER1_16"
        ),
        "domain": "d01",
    },

    "MRS_DM15_U17_96h": {
        "label": "MRS_DM15_U17_96h",
        "model_dir": (
            MODEL_ROOT
            / "contMey_immD15_depU17"
            / "SEPTEMBER1_16"
        ),
        "domain": "d01",
    },

}

# =========================================================
# FLIGHT CASES
# Used by HALO + Dropsondes + Profiles
# =========================================================

FLIGHT_CASES = {

    "CPEX_20220909": {

        "date": "2022-09-09",
        "date_label": "09-09-2022",
        "date_tag": "20220909",

        "obs_zarr": (
            ZARR_DIR
            / "obs_2022-09-09.zarr"
        ),

        "model_cases": [
            "BIGGS_96h",
            "BIGGS_SN",
            "BIGGS_SN_3km",
            "DM15_U17_96h",
            "MRS_DM15_U17_96h",
        ],

        "regions": {

            "ALL": (
                "2022-09-09 14:30:00",
                "2022-09-09 19:30:00",
            ),

            "area1": (
                "2022-09-09 14:30:00",
                "2022-09-09 16:00:00",
            ),

            "area2": (
                "2022-09-09 16:00:00",
                "2022-09-09 17:30:00",
            ),

            "area3": (
                "2022-09-09 17:30:00",
                "2022-09-09 19:30:00",
            ),

        },
    },
}

# =========================================================
# PROFILE ANALYSIS CASES
# =========================================================

PROFILE_ANALYSIS_CASES = {

    "CPEX_20220909_ALL_MODELS": {

        "flight_case": "CPEX_20220909",

        "models": {

            "BIGGS_96h":
                ZARR_DIR
                / "hydro_09-09-2022_BIGGS_96h.zarr",

            "BIGGS_D":
                ZARR_DIR
                / "hydro_09-09-2022_BIGGS_D.zarr",

            "BIGGS_SN":
                ZARR_DIR
                / "hydro_09-09-2022_BIGGS_SN.zarr",

            "BIGGS_SN_3km":
                ZARR_DIR
                / "hydro_09-09-2022_BIGGS_SN_3km.zarr",

            "DM15_U17_96h":
                ZARR_DIR
                / "hydro_09-09-2022_DM15_U17_96h.zarr",

            "MRS_DM15_U17_96h":
                ZARR_DIR
                / "hydro_09-09-2022_MRS_DM15_U17_96h.zarr",

        },
    },
    "CPEX_20220909_CONFIGURATION": {

        "flight_case": "CPEX_20220909",

        "models": {

            "BIGGS_96h":
                ZARR_DIR
                / "hydro_09-09-2022_BIGGS_96h.zarr",

            "BIGGS_D":
                ZARR_DIR
                / "hydro_09-09-2022_BIGGS_D.zarr",

            "BIGGS_SN":
                ZARR_DIR
                / "hydro_09-09-2022_BIGGS_SN.zarr",

            "BIGGS_SN_3km":
                ZARR_DIR
                / "hydro_09-09-2022_BIGGS_SN_3km.zarr",

        },
    },

    "CPEX_20220909_IN_PARAM": {

        "flight_case": "CPEX_20220909",

        "models": {

            "DEFAULT":
                ZARR_DIR
                / "hydro_09-09-2022_BIGGS_96h.zarr",

            "DM15_U17":
                ZARR_DIR
                / "hydro_09-09-2022_DM15_U17_96h.zarr",

            "MRS_DM15_U17":
                ZARR_DIR
                / "hydro_09-09-2022_MRS_DM15_U17_96h.zarr",

        },
    },

    "CPEX_20220909_MRS_DM15_U17_96": {

        "flight_case": "CPEX_20220909",

        "models": {


            "MRS_DM15_U17":
                ZARR_DIR
                / "hydro_09-09-2022_MRS_DM15_U17_96h.zarr",


        },
    },
}

# =========================================================
# DROPSONDE FLIGHT CASES
# =========================================================

DROPSONDE_FLIGHT_CASES = {

    "CPEX_20220909": {

        "date": "2022-09-09",
        "date_label": "09-09-2022",
        "date_tag": "20220909",

        "model_cases": [
            "BIGGS_96h",
            "BIGGS_SN",
            "BIGGS_SN_3km",
            "DM15_U17_96h",
            "MRS_DM15_U17_96h",
        ],

    },
}

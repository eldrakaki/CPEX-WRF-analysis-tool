from pathlib import Path

# =========================================================
# PROJECT ROOT
# =========================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

# =========================================================
# DATA ROOT
# =========================================================

DATA_ROOT = Path(
    "/mnt/nas2/PSD_ON_SOURCE/IN_PARAM/POST_PROC/data"
)

HALO_DIR = DATA_ROOT / "HALO"

DROPSONDE_DIR = DATA_ROOT / "DROPSONDES"
# =========================================================
# OUTPUTS
# =========================================================

OUTPUT_DIR = PROJECT_ROOT / "outputs"

NPZ_DIR = OUTPUT_DIR / "npz"

ZARR_DIR = OUTPUT_DIR / "zarr"

FIG_DIR = OUTPUT_DIR / "figures"

LOG_DIR = PROJECT_ROOT / "logs"

DROPSONDE_OUTPUT_DIR = OUTPUT_DIR / "dropsondes"
# =========================================================
# CREATE DIRECTORIES
# =========================================================
for directory in [
    OUTPUT_DIR,
    NPZ_DIR,
    ZARR_DIR,
    FIG_DIR,
    DROPSONDE_OUTPUT_DIR,
    LOG_DIR,
]:
    directory.mkdir(
        parents=True,
        exist_ok=True
    )

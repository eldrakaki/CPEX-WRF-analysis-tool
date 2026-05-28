from pathlib import Path

# =========================================================
# PROJECT ROOT
# =========================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

# =========================================================
# INPUT DATA
# =========================================================

HALO_DIR = Path(
    "/mnt/nas2/PSD_ON_SOURCE/IN_PARAM/POST_PROC/data/HALO"
)

# =========================================================
# OUTPUTS
# =========================================================

OUTPUT_DIR = PROJECT_ROOT / "outputs"

NPZ_DIR = OUTPUT_DIR / "npz"

ZARR_DIR = OUTPUT_DIR / "zarr"

FIG_DIR = OUTPUT_DIR / "figures"

LOG_DIR = PROJECT_ROOT / "logs"

# =========================================================
# CREATE DIRECTORIES
# =========================================================

for directory in [
    OUTPUT_DIR,
    NPZ_DIR,
    ZARR_DIR,
    FIG_DIR,
    LOG_DIR,
]:
    directory.mkdir(
        parents=True,
        exist_ok=True
    )

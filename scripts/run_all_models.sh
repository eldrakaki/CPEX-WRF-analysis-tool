#!/bin/bash
# =========================================================
# Run collocate_WRF_to_HALO.py for ALL MODEL_CASES
# for a given flight.
#
# Usage:
#   ./run_all_models.sh CPEX_20220909
# =========================================================

set -euo pipefail

FLIGHT_NAME="${1:?Usage: $0 <flight_name>}"

# List of model case names (must match keys in config/cases.py -> MODEL_CASES)
MODEL_NAMES=(
    "BIGGS_SN_3km"
#   "BIGGS_96h"
#    "BIGGS_D"
#    "DM15_U17_96h"
#    "MRS_DM15_U17_96h"
    # add more model case names here
)

for MODEL_NAME in "${MODEL_NAMES[@]}"; do
    echo "=========================================="
    echo "Running FLIGHT=${FLIGHT_NAME}  MODEL=${MODEL_NAME}"
    echo "=========================================="

    python collocate_WRF_to_HALO.py \
        --flight_name "${FLIGHT_NAME}" \
        --model_name "${MODEL_NAME}"

    echo "Finished MODEL=${MODEL_NAME}"
    echo
done

echo "All models done for flight ${FLIGHT_NAME}."

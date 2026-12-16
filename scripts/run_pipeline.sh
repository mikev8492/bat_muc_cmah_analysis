#!/bin/bash
#SBATCH --job-name=bat_muc_cmah
#SBATCH --partition=Orion
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=02:00:00
#SBATCH --output=logs/pipeline-%j.out
#
# Run one pipeline step. Paths and cluster settings: config/paths.sh.
# Run from the repo root:
#
#   bash scripts/run_pipeline.sh inventory       # 01: genome list + species metadata
#   bash scripts/run_pipeline.sh extract CMAH    # 02, then submits 03 (array, one task
#                                                #   per genome) and 04 (after the array)
#   bash scripts/run_pipeline.sh extract MUC2
#   sbatch scripts/run_pipeline.sh collect CMAH  # 04 alone (extract submits it for you)
#
# The query for GENE is config/queries/<GENE>.faa.

set -eo pipefail

# Under sbatch the script runs from a copy: go back to the repo root.
cd "${SLURM_SUBMIT_DIR:-.}"
cd "$(git rev-parse --show-toplevel)"
REPO=$PWD

source config/paths.sh
source scripts/activate_env.sh

# Run with bash: copy everything printed to a log too (sbatch logs on its own).
mkdir -p logs
if [ -z "$SLURM_JOB_ID" ]; then
    exec > >(tee "logs/pipeline-$(date +%Y%m%d-%H%M%S).out") 2>&1
fi
echo "$(date) | commit $(git rev-parse --short HEAD) | $(python3 --version) | step: $*"

STEP=${1:?usage: run_pipeline.sh <inventory|extract|collect> [GENE]}
GENE=$2
RUN_DIR=$EXTRACT_DIR/$GENE
if [[ $STEP != inventory && -z $GENE ]]; then
    echo "Step '$STEP' needs a gene, e.g.: run_pipeline.sh $STEP CMAH" >&2
    exit 1
fi

case $STEP in
    inventory)
        python3 scripts/aim1/01_genome_inventory.py "$GENOME_DIR" "$DIET_TABLE" "$INVENTORY"
        ;;

    extract)
        python3 scripts/aim1/02_prepare_extraction.py "$INVENTORY" "$QUERY_DIR/$GENE.faa" "$RUN_DIR"
        N=$(( $(wc -l < "$RUN_DIR/manifest.tsv") - 1 ))

        ARRAY_JOB=$(sbatch --parsable --chdir="$REPO" \
            --job-name="extract_$GENE" --partition="$PARTITION" \
            --cpus-per-task="$EXTRACT_THREADS" \
            --array="1-${N}%${EXTRACT_MAX_CONCURRENT}" \
            --output="logs/extract_${GENE}_%A_%a.out" \
            scripts/aim1/03_extract_gene.sh "$RUN_DIR" "$GENE")
        ARRAY_JOB=${ARRAY_JOB%%;*}

        # afterany: collect even if some genomes fail, so they show as "incomplete"
        COLLECT_JOB=$(sbatch --parsable --chdir="$REPO" \
            --job-name="collect_$GENE" --dependency="afterany:$ARRAY_JOB" \
            --output="logs/collect_${GENE}_%j.out" \
            scripts/run_pipeline.sh collect "$GENE")

        echo "$GENE: $N genome tasks (job $ARRAY_JOB), collection job $COLLECT_JOB"
        echo "Per-genome files: $RUN_DIR"
        ;;

    collect)
        python3 scripts/aim1/04_collect_extraction.py "$RUN_DIR" "$GENE" "$EXTRACT_TABLES"
        ;;

    *)
        echo "Unknown step: $STEP" >&2
        exit 1
        ;;
esac

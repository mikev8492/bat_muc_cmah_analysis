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
#   TASKS=1-2 bash scripts/run_pipeline.sh extract CMAH
#                                                # test run: first 2 genomes only
#   bash scripts/run_pipeline.sh retry CMAH      # resubmit genomes with no .done file
#                                                #   (failed, or skipped by a test run)
#   sbatch scripts/run_pipeline.sh collect CMAH  # 04 alone (extract and retry submit it)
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

STEP=${1:?usage: run_pipeline.sh <inventory|extract|retry|collect> [GENE]}
GENE=$2
RUN_DIR=$EXTRACT_DIR/$GENE

# --- helpers ------------------------------------------------------------------

stop() { echo "ERROR: $*" >&2; exit 1; }

# Stop early if config/paths.sh still points somewhere that does not exist.
check_paths() {
    [[ -d $GENOME_DIR ]] || stop "GENOME_DIR not found: $GENOME_DIR (set it in config/paths.sh)"
    mkdir -p "$WORK_DIR" "$INDEX_DIR" "$EXTRACT_DIR" \
        || stop "cannot create WORK_DIR: $WORK_DIR (set it in config/paths.sh)"
}

# Array task ids (comma-separated) of genomes whose 03 task never finished.
# Task N handles manifest row N + 1 (row 1 is the header).
unfinished_tasks() {
    local task=0 genome label index_name missing=()
    while IFS=$'\t' read -r genome label index_name; do
        task=$((task + 1))
        [[ -e $RUN_DIR/extractions/${label}_${GENE}.done ]] || missing+=("$task")
    done < <(tail -n +2 "$RUN_DIR/manifest.tsv")
    (IFS=,; echo "${missing[*]}")
}

# Submit 03 for the given array tasks, then 04 once they have all ended.
# afterany: 04 runs even if some genomes fail, so they show as "incomplete".
submit_extraction() {
    local tasks=$1 array_job collect_job
    array_job=$(sbatch --parsable --chdir="$REPO" \
        --job-name="extract_$GENE" --partition="$PARTITION" \
        --cpus-per-task="$EXTRACT_THREADS" \
        --array="${tasks}%${EXTRACT_MAX_CONCURRENT}" \
        --output="logs/extract_${GENE}_%A_%a.out" \
        scripts/aim1/03_extract_gene.sh "$RUN_DIR" "$GENE")
    array_job=${array_job%%;*}

    collect_job=$(sbatch --parsable --chdir="$REPO" \
        --job-name="collect_$GENE" --partition="$PARTITION" \
        --dependency="afterany:$array_job" \
        --output="logs/collect_${GENE}_%j.out" \
        scripts/run_pipeline.sh collect "$GENE")
    collect_job=${collect_job%%;*}

    echo "$GENE: array tasks $tasks (job $array_job), collection job $collect_job"
    echo "Per-genome files: $RUN_DIR"
}

# --- steps --------------------------------------------------------------------

if [[ $STEP != inventory && -z $GENE ]]; then
    stop "step '$STEP' needs a gene, e.g.: run_pipeline.sh $STEP CMAH"
fi

case $STEP in
    inventory)
        check_paths
        python3 scripts/aim1/01_genome_inventory.py "$GENOME_DIR" "$DIET_TABLE" "$INVENTORY"
        ;;

    extract)
        check_paths
        python3 scripts/aim1/02_prepare_extraction.py "$INVENTORY" "$QUERY_DIR/$GENE.faa" "$RUN_DIR"
        N=$(( $(wc -l < "$RUN_DIR/manifest.tsv") - 1 ))
        submit_extraction "${TASKS:-1-$N}"
        if [[ -n $TASKS ]]; then
            echo "Test run of $TASKS of $N genomes. If it looks right: run_pipeline.sh retry $GENE"
        fi
        ;;

    retry)
        [[ -f $RUN_DIR/manifest.tsv ]] || stop "no run for $GENE yet: use 'extract $GENE' first"
        if [[ -n $(squeue -h -u "$USER" -n "extract_$GENE") ]]; then
            stop "extract_$GENE jobs are still queued or running; retry once they end"
        fi
        MISSING=$(unfinished_tasks)
        if [[ -z $MISSING ]]; then
            echo "Every genome for $GENE already finished; nothing to retry."
            exit 0
        fi
        submit_extraction "$MISSING"
        ;;

    collect)
        python3 scripts/aim1/04_collect_extraction.py "$RUN_DIR" "$GENE" "$EXTRACT_TABLES"
        ;;

    *)
        stop "unknown step: $STEP"
        ;;
esac

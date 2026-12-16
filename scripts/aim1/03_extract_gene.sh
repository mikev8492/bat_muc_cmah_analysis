#!/bin/bash
#SBATCH --job-name=extract
#SBATCH --mem-per-cpu=8G
#SBATCH --time=08:00:00
#
# Align one query protein to ONE genome (one SLURM array task per genome) with
# miniprot, then cut out the candidate CDS and protein with gffread.
# Adapted from the --extract mode of protein_extractor/submit.sh.
#
# Submitted by `run_pipeline.sh extract <GENE>`; not run by hand:
#   sbatch --array=1-N scripts/aim1/03_extract_gene.sh RUN_DIR GENE
#
# Writes extractions/<label>_<GENE>.{miniprot.txt,gff3,cds.fna,protein.faa,done}.
# The .done file marks a task that finished, so a genome with no hit can be
# told apart from one whose task failed.

set -eo pipefail

RUN_DIR=$1
GENE=$2
THREADS=${SLURM_CPUS_PER_TASK:-4}

source config/paths.sh            # run_pipeline.sh submits with --chdir=<repo root>
source scripts/activate_env.sh

# --- 1. this task's genome: row (task id + 1) of the manifest; row 1 is the header
IFS=$'\t' read -r GENOME LABEL INDEX_NAME < <(
    sed -n "$((SLURM_ARRAY_TASK_ID + 1))p" "$RUN_DIR/manifest.tsv"
)
PREFIX=$RUN_DIR/extractions/${LABEL}_${GENE}
INDEX=$INDEX_DIR/$INDEX_NAME
echo "$(date) | task $SLURM_ARRAY_TASK_ID | $LABEL | $(miniprot --version)"

# --- 2. genome index: built once, shared by every gene; the lock stops two
#        tasks building the same index at the same time
mkdir -p "$INDEX_DIR"
(
    flock 9
    if [[ ! -s $INDEX ]]; then
        miniprot -t "$THREADS" -d "$INDEX.tmp" "$GENOME"
        mv "$INDEX.tmp" "$INDEX"
    fi
) 9>"$INDEX.lock"

# --- 3. align the query: up to 3 candidate loci, with alignment detail kept
miniprot -t "$THREADS" -I --outn=3 --outs=0.8 --gff --aln --trans \
    "$INDEX" "$RUN_DIR/query.faa" > "$PREFIX.miniprot.txt"

# --- 4. plain GFF3: drop miniprot's alignment-detail lines
sed -E '/^##(PAF|ATN|ATA|AAS|AQA|STA)([[:space:]]|$)/d' \
    "$PREFIX.miniprot.txt" > "$PREFIX.gff3"

# --- 5. candidate CDS and protein (empty files when there is no hit)
if grep -q $'\tmRNA\t' "$PREFIX.gff3"; then
    gffread "$PREFIX.gff3" -g "$GENOME" -x "$PREFIX.cds.fna" -y "$PREFIX.protein.faa" -S
else
    : > "$PREFIX.cds.fna"
    : > "$PREFIX.protein.faa"
fi

touch "$PREFIX.done"

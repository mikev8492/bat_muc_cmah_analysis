# Load conda and activate the pipeline environment.
# Sourced (not run) after config/paths.sh, by run_pipeline.sh and by Slurm jobs.
module load "$CONDA_MODULE"
eval "$(conda shell.bash hook)"
conda activate "$CONDA_ENV"

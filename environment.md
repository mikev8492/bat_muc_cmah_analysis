# Environment

Record the **exact version** of every tool used. `run_pipeline.sh` and
`03_extract_gene.sh` print versions into each log; copy them here.

## Conda environment

Created once, on the login node:

```
module load miniforge/25.9
conda env create -f envs/bat_muc_cmah.yml
```

| Tool | Version | Used for |
| --- | --- | --- |
| Python | | All Python scripts |
| miniprot | | 03: align query proteins to genomes |
| gffread | | 03: extract candidate CDS and protein |

## Cluster

| | |
| --- | --- |
| Scheduler | SLURM, partition `Orion` |
| Conda module | `miniforge/25.9` |

## Data

| Data | Path | Source |
| --- | --- | --- |
| Bat genomes | `GENOME_DIR` in `config/paths.sh` | NCBI, downloaded with `mikev8492/genome_downloader` |
| Query proteins | `config/queries/` | see `config/queries/README.md` |

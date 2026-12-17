# MUC2 and CMAH evolution across Chiroptera

**Author:** Michael Villarreal · **Mentor:** Dr. Laurel Yohe · M.S. Bioinformatics, UNC Charlotte

**Aim 1:** Across ~100 bat genome assemblies, is CMAH intact or pseudogenized,
how conserved are the MUC2 domains, and does either track diet or lineage?

**Aim 2:** In bat distal colon, what do MUC2 transcripts look like, and what
happens to CMAH transcripts in species with contrasting predicted CMAH status
(Oxford Nanopore direct RNA)?

---

## How to run this

### 1. Set the paths

Edit `config/paths.sh` on the cluster: `GENOME_DIR` (the existing genome
collection), `WORK_DIR` (scratch space for large outputs) and `INDEX_DIR`.
Fill in `config/diet_family.tsv` (one row per `Genus_species`) and put one
query protein per gene in `config/queries/` (`CMAH.faa`, `MUC2.faa`).

### 2. Environment

```
module load miniforge/25.9
conda env create -f envs/bat_muc_cmah.yml     # once
```

Versions are in `environment.md`.

### 3. Run

From the repo root on the cluster:

```
bash scripts/run_pipeline.sh inventory
TASKS=1-2 bash scripts/run_pipeline.sh extract CMAH   # test on 2 genomes
bash scripts/run_pipeline.sh retry CMAH               # then the rest
bash scripts/run_pipeline.sh extract MUC2
```

`scripts/README.md` lists every step, script and output. Logs go to `logs/`.

---

## What is in here

| Path | What it holds |
| --- | --- |
| `config/` | Paths, diet/family table, query proteins |
| `envs/` | Conda environment files |
| `scripts/` | Everything run, numbered in order, under `aim1/` and `aim2/`; `run_pipeline.sh` runs them |
| `notebook/` | Dated log, one file per working session (`TEMPLATE.md`) |
| `results/tables/<analysis>/` | Small summary tables |
| `results/figures/<analysis>/` | Figures |
| `results/<analysis>_report.md` | One write-up per analysis |
| `environment.md` | Tool versions, cluster, data sources |

No data is in this repository, by design (see `.gitignore`). Genomes stay in
`GENOME_DIR`; indexes and per-genome outputs go to `WORK_DIR`.

---

## Results summary

_Added as each analysis is finished._

## Known limitations

_Added as they come up._

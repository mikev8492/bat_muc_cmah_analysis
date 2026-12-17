# Scripts

Everything is run through `run_pipeline.sh` from the repo root. Paths and
cluster settings are set once in `config/paths.sh`.

## Aim 1: comparative genomics

| Step | Script | Reads | Writes |
| --- | --- | --- | --- |
| `inventory` | `aim1/01_genome_inventory.py` | `GENOME_DIR`, `config/diet_family.tsv` | `results/tables/genomes/species_metadata.tsv`; prints species with no diet |
| `extract GENE` | `aim1/02_prepare_extraction.py` | inventory, `config/queries/GENE.faa` | `WORK_DIR/extract/GENE/manifest.tsv`, `query.faa` |
| (submitted by `extract`) | `aim1/03_extract_gene.sh` | one manifest row per array task | `WORK_DIR/extract/GENE/extractions/<label>_GENE.*`, indexes in `INDEX_DIR` |
| `retry GENE` | (resubmits 03, then 04) | manifest, `.done` files | same as 03 and 04, for genomes whose task never finished |
| `collect GENE` (submitted by `extract` and `retry`) | `aim1/04_collect_extraction.py` | manifest, extractions | `results/tables/extraction/summary_GENE.tsv`, `loci_GENE.tsv`; `all_proteins_GENE.faa`, `all_cds_GENE.fna` in the run folder |

### Running an extraction

Test on two genomes first, then send the rest with `retry`:

```
TASKS=1-2 bash scripts/run_pipeline.sh extract CMAH
# check logs/extract_CMAH_* and results/tables/extraction/summary_CMAH.tsv
bash scripts/run_pipeline.sh retry CMAH
```

`retry` resubmits every genome without a `.done` file: tasks that failed or
timed out, or were left out of a test run. It refuses while `extract_GENE`
jobs are still queued or running, so nothing runs twice. Leave `TASKS` unset to
run every genome at once.

Coming next: 05 ortholog selection, 06 CMAH status, 07 read validation,
08 MUC2 domains, 09 codon alignment, 10 species tree, 11 HyPhy selection,
12 diet regression, 13 Aim 2 species selection.

## Aim 2: direct RNA

Not started.

## Shared

- `activate_env.sh`: loads conda and activates `CONDA_ENV`; sourced by
  `run_pipeline.sh` and by Slurm jobs.




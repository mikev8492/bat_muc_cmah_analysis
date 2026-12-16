# Scripts

Everything is run through `run_pipeline.sh` from the repo root. Paths and
cluster settings are set once in `config/paths.sh`.

## Aim 1: comparative genomics

| Step | Script | Reads | Writes |
| --- | --- | --- | --- |
| `inventory` | `aim1/01_genome_inventory.py` | `GENOME_DIR`, `config/diet_family.tsv` | `results/tables/genomes/species_metadata.tsv` |
| `extract GENE` | `aim1/02_prepare_extraction.py` | inventory, `config/queries/GENE.faa` | `WORK_DIR/extract/GENE/manifest.tsv`, `query.faa` |
| (submitted by `extract`) | `aim1/03_extract_gene.sh` | one manifest row per array task | `WORK_DIR/extract/GENE/extractions/<label>_GENE.*`, indexes in `INDEX_DIR` |
| `collect GENE` (submitted by `extract`) | `aim1/04_collect_extraction.py` | manifest, extractions | `results/tables/extraction/summary_GENE.tsv`, `loci_GENE.tsv`; `all_proteins_GENE.faa`, `all_cds_GENE.fna` in the run folder |

Coming next: 05 ortholog selection, 06 CMAH status, 07 read validation,
08 MUC2 domains, 09 codon alignment, 10 species tree, 11 HyPhy selection,
12 diet regression, 13 Aim 2 species selection.

## Aim 2: direct RNA

Not started.

## Shared

- `activate_env.sh`: loads conda and activates `CONDA_ENV`; sourced by
  `run_pipeline.sh` and by Slurm jobs.

## Where these came from

Steps 02–04 are adapted from `mikev8492/protein_extractor` (`src/prepare.py`,
the `--extract` mode of `submit.sh`, `src/collect.py`). The genome collection in
`GENOME_DIR` was built with `mikev8492/genome_downloader`. Miniprot index names
use the same scheme as `protein_extractor`, so pointing `INDEX_DIR` at its
`output/indexes` reuses the indexes it already built.

Changes from `protein_extractor`:
- genomes come from the inventory table, not a folder scan
- the query must hold exactly one protein (checked)
- `04` writes `loci_GENE.tsv`, every candidate locus with location, identity,
  frameshifts and stop codons (the old `collect.py` built this list but never
  wrote it)

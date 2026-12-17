# Every path and cluster setting the pipeline uses, set once.
# Sourced by scripts/run_pipeline.sh and scripts/aim1/03_extract_gene.sh.

# --- inputs -------------------------------------------------------------------
# Existing genome collection: Genus/Genus_species_accession.fna
GENOME_DIR=/projects/yohe_lab/genome_downloads/bats/Chiroptera

# Existing per-genome BLAST databases (used for exon searches)
BLAST_DB_DIR=/projects/yohe_lab/genome_downloads/bats/blast_db/Chiroptera                  
# TODO: set on the cluster
DIET_TABLE=config/diet_family.tsv
QUERY_DIR=config/queries                                   # <GENE>.faa, one protein each

# --- large outputs, outside the repo ------------------------------------------
WORK_DIR=/projects/yohe_lab/$USER                      # TODO: set on the cluster
# Point this at protein_extractor/output/indexes to reuse indexes already built
INDEX_DIR=$WORK_DIR/indexes
EXTRACT_DIR=$WORK_DIR/extract                              # one folder per gene

# --- small outputs, committed --------------------------------------------------
INVENTORY=results/tables/genomes/species_metadata.tsv
EXTRACT_TABLES=results/tables/extraction

# --- cluster ------------------------------------------------------------------
PARTITION=Orion
CONDA_MODULE=miniforge/25.9
CONDA_ENV=bat_muc_cmah
EXTRACT_THREADS=4          # CPUs per genome (8 GB each)
EXTRACT_MAX_CONCURRENT=4   # genomes running at once

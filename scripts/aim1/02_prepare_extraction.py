#!/usr/bin/env python3
"""Set up one gene's extraction run: run folder, query copy and task manifest.

The manifest has one row per genome; SLURM array task N reads row N
(03_extract_gene.sh). Adapted from protein_extractor/src/prepare.py.

Usage: python3 02_prepare_extraction.py INVENTORY_TSV QUERY_FAA RUN_DIR
"""

import argparse
import csv
import hashlib
import shutil
from pathlib import Path

MANIFEST_FIELDS = ["genome", "label", "index_name"]   # order matters: 03 reads by position


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("inventory", type=Path)
    parser.add_argument("query", type=Path)
    parser.add_argument("run_dir", type=Path)
    return parser.parse_args()


def read_inventory(path: Path) -> list[dict]:
    """Genome rows written by 01_genome_inventory.py."""
    with path.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file, delimiter="\t"))
    if not rows:
        raise SystemExit(f"No genomes in {path}")
    return rows


def check_query(query: Path) -> None:
    """Stop unless the query FASTA holds exactly one protein."""
    if not query.is_file():
        raise SystemExit(f"Query not found: {query}")
    with query.open(encoding="utf-8") as file:
        n = sum(1 for line in file if line.startswith(">"))
    if n != 1:
        raise SystemExit(f"{query} holds {n} sequences; it must hold exactly one")


def create_run_dir(run_dir: Path, query: Path) -> None:
    """Make the run folder and keep a copy of the exact query used."""
    if run_dir.exists():
        raise SystemExit(f"Run folder already exists: {run_dir}\n"
                         "Delete it to rerun this gene.")
    (run_dir / "extractions").mkdir(parents=True)
    shutil.copy(query, run_dir / "query.faa")


def make_index_name(genome: Path) -> str:
    """Name for a reusable miniprot index: hash of the genome's path, size and time.

    Same scheme as protein_extractor, so indexes it already built are reused.
    """
    stat = genome.stat()
    key = f"{genome}:{stat.st_size}:{stat.st_mtime_ns}"
    return hashlib.sha256(key.encode()).hexdigest()[:16] + ".mpi"


def build_manifest(inventory: list[dict]) -> list[dict]:
    return [{"genome": row["genome"], "label": row["label"],
             "index_name": make_index_name(Path(row["genome"]))}
            for row in inventory]


def write_manifest(rows: list[dict], path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, MANIFEST_FIELDS, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def report(rows: list[dict], run_dir: Path) -> None:
    print(f"{len(rows)} genomes in {run_dir / 'manifest.tsv'}")


def main() -> None:
    args = parse_args()
    inventory = read_inventory(args.inventory)
    check_query(args.query)
    create_run_dir(args.run_dir, args.query)
    manifest = build_manifest(inventory)
    write_manifest(manifest, args.run_dir / "manifest.tsv")
    report(manifest, args.run_dir)


if __name__ == "__main__":
    main()

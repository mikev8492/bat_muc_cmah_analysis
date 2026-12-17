#!/usr/bin/env python3
"""List every genome in the collection with its species, family and diet.

Genome files are named Genus_species_accession.fna (as genome_downloader
writes them). Family and diet come from a curated table keyed by Genus_species.
Species missing from that table are printed at the end, to add to it later.

Usage: python3 01_genome_inventory.py GENOME_DIR DIET_TABLE OUTPUT_TSV
"""

import argparse
import csv
import re
from collections import Counter
from pathlib import Path

FASTA_EXTENSIONS = {".fa", ".fna", ".fasta"}
FILENAME_PATTERN = re.compile(r"^(?P<genus>[^_]+)_(?P<species>.+)_(?P<accession>GC[AF]_\d+\.\d+)$")
FIELDS = ["label", "genus", "species", "accession", "family", "diet",
          "assemblies_for_species", "genome"]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("genome_dir", type=Path)
    parser.add_argument("diet_table", type=Path)
    parser.add_argument("output", type=Path)
    return parser.parse_args()


def find_genomes(folder: Path) -> list[Path]:
    """Return every FASTA under the folder, in sorted order, as absolute paths.

    Paths are built the way protein_extractor built them (the folder resolved,
    files not), so its cached index names still match.
    """
    folder = folder.expanduser().resolve()
    if not folder.is_dir():
        raise SystemExit(f"Genome folder not found: {folder}")
    genomes = sorted(p for p in folder.rglob("*")
                     if p.is_file() and p.suffix.lower() in FASTA_EXTENSIONS)
    if not genomes:
        raise SystemExit(f"No .fa, .fna or .fasta files in {folder}")
    return genomes


def make_label(genome: Path) -> str:
    """Filesystem-safe name for a genome's output files."""
    return re.sub(r"[^A-Za-z0-9_.-]", "_", genome.stem)


def parse_filename(genome: Path) -> dict:
    """Split Genus_species_accession into its parts (blank if it does not match)."""
    match = FILENAME_PATTERN.match(genome.stem)
    if match is None:
        print(f"WARNING: name is not Genus_species_accession: {genome.name}")
        return {"genus": genome.parent.name, "species": "", "accession": ""}
    return match.groupdict()


def read_diet_table(path: Path) -> dict[str, dict]:
    """Family and diet for each species, keyed by Genus_species."""
    with path.open(newline="", encoding="utf-8") as file:
        return {row["species"]: row for row in csv.DictReader(file, delimiter="\t")}


def make_row(genome: Path, diet: dict[str, dict]) -> dict:
    """One inventory row: names from the filename, traits from the diet table."""
    names = parse_filename(genome)
    traits = diet.get(f"{names['genus']}_{names['species']}", {})
    return {"label": make_label(genome), **names,
            "family": traits.get("family", ""), "diet": traits.get("diet", ""),
            "genome": str(genome)}


def build_inventory(genomes: list[Path], diet: dict[str, dict]) -> list[dict]:
    return [make_row(genome, diet) for genome in genomes]


def count_assemblies(rows: list[dict]) -> None:
    """Record how many genomes each species has (more than one needs a choice later)."""
    counts = Counter((row["genus"], row["species"]) for row in rows)
    for row in rows:
        row["assemblies_for_species"] = counts[(row["genus"], row["species"])]


def check_unique_labels(rows: list[dict]) -> None:
    """Stop if two genomes would write to the same output files."""
    repeated = [label for label, n in Counter(r["label"] for r in rows).items() if n > 1]
    if repeated:
        raise SystemExit(f"Genomes share an output label: {', '.join(repeated)}")


def write_tsv(rows: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, FIELDS, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def report(rows: list[dict], path: Path) -> None:
    species = {(r["genus"], r["species"]) for r in rows}
    repeats = sum(1 for r in rows if r["assemblies_for_species"] > 1)
    print(f"{len(rows)} genomes, {len(species)} species -> {path}")
    print(f"{repeats} genomes belong to a species with more than one assembly")


def print_missing_diet(rows: list[dict]) -> None:
    """List species with no diet yet, one Genus_species per line, to add to the diet table."""
    missing = sorted({f"{r['genus']}_{r['species']}" for r in rows
                      if r["species"] and not r["diet"]})
    print(f"{len(missing)} species have no diet in the diet table:")
    print("\n".join(missing))


def main() -> None:
    args = parse_args()
    genomes = find_genomes(args.genome_dir)
    diet = read_diet_table(args.diet_table)
    rows = build_inventory(genomes, diet)
    count_assemblies(rows)
    check_unique_labels(rows)
    write_tsv(rows, args.output)
    report(rows, args.output)
    print_missing_diet(rows)


if __name__ == "__main__":
    main()

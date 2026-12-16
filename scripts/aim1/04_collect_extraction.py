#!/usr/bin/env python3
"""Combine one gene's extraction results across genomes and summarize them.

Writes, in RUN_DIR:   all_proteins_<GENE>.faa, all_cds_<GENE>.fna
       in TABLES_DIR: summary_<GENE>.tsv (one row per genome, best locus)
                      loci_<GENE>.tsv    (one row per candidate locus)

Status per genome: extracted, no_hit, no_translation, or incomplete (the
array task never finished). These are run checks, not ortholog calls.
Adapted from protein_extractor/src/collect.py.

Usage: python3 04_collect_extraction.py RUN_DIR GENE TABLES_DIR
"""

import argparse
import csv
from pathlib import Path
from typing import TextIO

LOCUS_FIELDS = ["label", "locus_id", "rank", "location", "identity_pct",
                "frameshifts", "stop_codons"]
SUMMARY_FIELDS = ["label", "status", "candidate_loci", "protein_sequences",
                  "location", "identity_pct", "frameshifts", "stop_codons", "genome"]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("gene")
    parser.add_argument("tables_dir", type=Path)
    return parser.parse_args()


def read_manifest(run_dir: Path) -> list[dict]:
    with (run_dir / "manifest.tsv").open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file, delimiter="\t"))


def read_loci(gff: Path, label: str) -> list[dict]:
    """One row per miniprot mRNA (candidate locus), best rank first."""
    with gff.open(encoding="utf-8") as file:
        lines = file.read().splitlines()
    loci = []
    for line in lines:
        fields = line.split("\t")
        if len(fields) < 9 or fields[2] != "mRNA":
            continue
        attrs = dict(part.split("=", 1) for part in fields[8].split(";") if "=" in part)
        identity = attrs.get("Identity", "")
        loci.append({
            "label": label,
            "locus_id": attrs.get("ID", ""),
            "rank": int(attrs.get("Rank", 0)),
            "location": f"{fields[0]}:{fields[3]}-{fields[4]}({fields[6]})",
            "identity_pct": f"{100 * float(identity):.2f}" if identity else "",
            "frameshifts": attrs.get("Frameshift", "0"),
            "stop_codons": attrs.get("StopCodon", "0"),
        })
    return sorted(loci, key=lambda locus: locus["rank"])


def append_fasta(source: Path, destination: TextIO, label: str) -> int:
    """Copy FASTA records, prefixing each header with the genome label; return the count."""
    count = 0
    with source.open(encoding="utf-8") as file:
        for line in file:
            if line.startswith(">"):
                line = f">{label}|{line[1:]}"
                count += 1
            destination.write(line)
    return count


def get_status(loci: list[dict], protein_count: int) -> str:
    if not loci:
        return "no_hit"
    return "extracted" if protein_count else "no_translation"


def summarize_genome(item: dict, loci: list[dict], protein_count: int) -> dict:
    """Summary row for one genome, reporting its best-ranked locus."""
    best = loci[0] if loci else {}
    return {
        "label": item["label"], "genome": item["genome"],
        "status": get_status(loci, protein_count),
        "candidate_loci": len(loci), "protein_sequences": protein_count,
        **{field: best.get(field, "") for field in
           ["location", "identity_pct", "frameshifts", "stop_codons"]},
    }


def incomplete_row(item: dict) -> dict:
    return {"label": item["label"], "genome": item["genome"], "status": "incomplete",
            "candidate_loci": 0, "protein_sequences": 0}


def collect_genome(item: dict, run_dir: Path, gene: str,
                   proteins: TextIO, cds: TextIO) -> tuple[dict, list[dict]]:
    """Add one genome's sequences to the combined FASTAs; return its summary and loci."""
    prefix = f"{run_dir}/extractions/{item['label']}_{gene}"
    if not Path(f"{prefix}.done").exists():
        return incomplete_row(item), []
    loci = read_loci(Path(f"{prefix}.gff3"), item["label"])
    protein_count = append_fasta(Path(f"{prefix}.protein.faa"), proteins, item["label"])
    append_fasta(Path(f"{prefix}.cds.fna"), cds, item["label"])
    return summarize_genome(item, loci, protein_count), loci


def collect_all(manifest: list[dict], run_dir: Path, gene: str) -> tuple[list[dict], list[dict]]:
    """Run collect_genome over every genome, writing the combined FASTAs as it goes."""
    summary, all_loci = [], []
    with (run_dir / f"all_proteins_{gene}.faa").open("w", encoding="utf-8") as proteins, \
         (run_dir / f"all_cds_{gene}.fna").open("w", encoding="utf-8") as cds:
        for item in manifest:
            row, loci = collect_genome(item, run_dir, gene, proteins, cds)
            summary.append(row)
            all_loci.extend(loci)
    return summary, all_loci


def write_tsv(rows: list[dict], fields: list[str], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fields, restval="", delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def report(summary: list[dict], gene: str, tables_dir: Path) -> None:
    statuses = [row["status"] for row in summary]
    counts = ", ".join(f"{s} {statuses.count(s)}" for s in sorted(set(statuses)))
    print(f"{gene}: {len(summary)} genomes ({counts})")
    print(f"Tables: {tables_dir}")


def main() -> None:
    args = parse_args()
    manifest = read_manifest(args.run_dir)
    summary, loci = collect_all(manifest, args.run_dir, args.gene)
    write_tsv(summary, SUMMARY_FIELDS, args.tables_dir / f"summary_{args.gene}.tsv")
    write_tsv(loci, LOCUS_FIELDS, args.tables_dir / f"loci_{args.gene}.tsv")
    report(summary, args.gene, args.tables_dir)


if __name__ == "__main__":
    main()

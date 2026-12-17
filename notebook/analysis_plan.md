# Analysis plan

**Written:** 2026-12-17 · 

**Goal:** Build one reproducible pipeline that goes from ~100 bat genome
assemblies (all 21 families, Morales et al. 2026) to (1) CMAH status and MUC2
domain conservation and selection across Chiroptera, tested against diet and
lineage, and (2) native MUC2 and CMAH transcripts from distal colon of species
with contrasting CMAH status.


---

## Questions

1. Is CMAH intact, pseudogenized or missing in each bat species, and where on
   the species tree were function losses?
2. Does CMAH loss track diet once phylogeny is accounted for?
3. How conserved are the MUC2 VWD and CK domains, and is selection on MUC2 or
   CMAH different between lineages or diet groups?
4. In colon tissue, what do full-length MUC2 transcripts look like, and are
   CMAH transcripts still made (and how) in species predicted to have lost it?

## Inputs

| Input | Where | Notes |
| --- | --- | --- |
| Genome assemblies | `GENOME_DIR` on the cluster | Downloaded already with genome_downloader; `Genus_species_accession.fna` |
| Diet and family | `config/diet_family.tsv` | Phyllostomidae drafted; rest to fill from the species list step 01 prints; needs a citable source |
| Query proteins | `config/queries/CMAH.faa`, `MUC2.faa` | Functional mammalian references (not human CMAH, which is a pseudogene) |
| Species tree | Morales et al. 2026 | Pruned to the species analysed |
| Raw reads | NCBI SRA, per assembly | Only for loci that need checking (step 07) |
| Colon tissue | Yohe lab | Replicates already collected (Table 1 of the research statement) |

---

## Aim 1: comparative genomics

Steps 01–04 are written; nothing has run on the real cluster yet. Later steps
are planned and their tools may change.

| # | Step | What it does | Main tools | Output |
| --- | --- | --- | --- | --- |
| 01 | Genome inventory | One row per assembly with species, family, diet; prints species with no diet | Python | `results/tables/genomes/species_metadata.tsv` |
| 02–04 | Gene extraction | Protein-to-genome alignment of each query in every genome (SLURM array, one task per genome), then collects loci, proteins and CDS | miniprot, gffread | `results/tables/extraction/summary_GENE.tsv`, `loci_GENE.tsv`; FASTA in `WORK_DIR` |
| 05 | Ortholog choice | Pick one locus per species; flag paralogs, split hits and species with several assemblies | Python; BLAST back to the reference if hits are close | one CDS per species per gene |
| 06 | CMAH status | Call each species intact, pseudogene, partial or not found from frameshifts, premature stops, missing exons and assembly gaps (runs of N) in the locus | Python | `cmah_status.tsv` with the evidence for each call |
| 07 | Read check | For every disrupting mutation, map the species' raw reads to the locus and check the mutation is in the reads, not an assembly error | minimap2, samtools | status confirmed, changed or left uncertain |
| 08 | MUC2 domains | Find VWD and CK (cysteine knot) domains and cut them out; measure the PTS region (length, repeat content) as a check on assembly quality | HMMER with Pfam models | domain sequences; PTS table next to assembly contiguity |
| 09 | Codon alignment | Frameshift-aware codon alignments of CMAH and of the MUC2 domains; trim badly aligned columns | MACSE | alignments for 10–11 |
| 10 | Species tree | Prune the Morales et al. 2026 tree to the species analysed; build gene trees to compare | IQ-TREE | tree files |
| 11 | Selection | Gene-wide, branch and site tests; relaxed selection in CMAH-loss lineages and by diet group | HyPhy: BUSTED, aBSREL, RELAX, FEL, MEME | selection tables per gene |
| 12 | Diet association | CMAH intact (1) vs not (0) against diet, on the species tree | R `phylolm::phyloglm` (Ives & Garland 2010) | model table and figure |
| 13 | Aim 2 species choice | Match species with tissue available, good RNA and contrasting CMAH status | Python | short list for sequencing |

### Decisions to make along the way

- **Several assemblies per species** (01 reports how many): keep the more
  contiguous one, or use both as a check.
- **What counts as "pseudogene"**: how many disrupting mutations, and whether
  a single frameshift confirmed by reads is enough. Write the rule down before
  calling the full set.
- **Diet coding** for step 12: five or six categories, or a binary contrast
  (for example animal-based vs plant-based). Agree with Dr. Yohe and pick a
  source (EltonTraits or similar).
- **MUC2 query**: full-length MUC2 may give fragmented hits through the PTS
  repeats. If so, search with the VWD and CK regions separately.
- **Partial or gap-hit loci** are reported as uncertain, never as losses.

### Checks

- After 04: how many genomes have a hit for each gene; look at every
  `no_hit` and `incomplete` before moving on.
- After 06–07: compare calls with families already reported (Peri et al.
  2018; Christmas et al. 2023), e.g. Pteropodidae present,
  Vespertilionidae lost/undetected.
- Before 11: alignments checked by eye for the reference and a few species
  per family.

---

## Aim 2: ONT direct RNA of distal colon

Planned; scripts go in `scripts/aim2/`.

| # | Step | What it does | Main tools |
| --- | --- | --- | --- |
| 01 | Basecalling and read QC | Basecall direct RNA reads, check read lengths and quality per sample | Dorado, NanoPlot |
| 02 | Alignment | Spliced alignment of reads to each species' own genome | minimap2 (`-ax splice -uf -k14`) |
| 03 | Transcript models | Build MUC2 and CMAH transcript models from long reads; compare with the miniprot models from Aim 1 | IsoQuant or StringTie2 (`-L`) |
| 04 | CMAH transcriptional fate | Is CMAH expressed, which isoforms, are disrupting mutations in the reads, signs of decay or intron retention | samtools, IGV |
| 05 | MUC2 transcript architecture | Full-length reads across the PTS region; exon structure and PTS length vs the assembly | Python, IGV |

Wet lab (RNA extraction, RNA quality, library prep and sequencing) happens
between Aim 1 step 13 and Aim 2 step 01. Record sample IDs and RNA quality in
a table in `config/` when it starts.

---



## Deliverables

- Curated table of CMAH status and MUC2 domain conservation for every
  species, with the evidence for each call.
- Selection and diet-association results with figures in `results/`.
- MUC2 and CMAH transcript models from direct RNA.
- Written report 

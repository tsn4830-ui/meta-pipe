# Search plan

Project: pregnancy-thyroid-nma · Written 2026-12-19 · Scope decisions confirmed by the user 2026-12-19.

## Scope

| Parameter | Decision | Reason |
|---|---|---|
| Date range | **No limit** | Early trials (Negro 2006 onward) carry most of the selenium evidence and a large share of the levothyroxine evidence. A date floor would thin the network. |
| Language | **No limit** | The field has Iranian, Chinese and Italian trials. An English-only limit would drop a material share of the evidence. Reports that cannot be translated or read are recorded as awaiting classification, not dropped silently. |
| Publication status | Published and unpublished | Registry records with posted results are eligible; abstracts without extractable data go to awaiting classification. |
| Study design filter | **None applied in the search string** | Design filters miss trials. Design is decided at screening, not by the search. |

## Databases

Minimum required by the pipeline: **PubMed and Scopus**. This review also searches:

| Source | Route | Notes |
|---|---|---|
| PubMed / MEDLINE | `pubmed_fetch.py` (E-utilities) | API key set in the environment |
| Scopus | `scopus_fetch.py` | **Needs `SCOPUS_API_KEY`** — not yet set; can go in the platform's secure form (host `api.elsevier.com`, header `X-ELS-APIKey`) |
| Embase | Elsevier API or institutional interface | Needs an Embase entitlement; if unavailable, record the gap in the Methods |
| Cochrane CENTRAL | Cochrane Library | Essential here: CENTRAL indexes older and non-English trials that PubMed misses |
| ClinicalTrials.gov | API v2 | Completed trials with posted results |
| WHO ICTRP | Portal export | Reaches Iranian (IRCT) and Chinese (ChiCTR) registries, which matter for this topic |

Backward and forward citation chasing on the six key trials and on the 27 PROSPERO-registered
pairwise reviews found by the competitor scan: those reviews' reference lists are the most
efficient route to older levothyroxine trials.

## Search concepts

Three concept blocks, combined with AND. Within each block, terms are ORed, and controlled
vocabulary is paired with free text per database.

**1. Condition**
`subclinical hypothyroidism`, `hypothyroxinemia`, `hypothyroxinaemia`, `thyroid autoimmunity`,
`autoimmune thyroid disease`, `thyroid peroxidase antibod*`, `TPOAb`, `anti-TPO`,
`antithyroid antibod*`, `thyroid dysfunction`, `maternal thyroid`, `euthyroid`
MeSH: `Hypothyroidism`, `Thyroiditis, Autoimmune`, `Autoantibodies`, `Iodide Peroxidase`

**2. Intervention**
`levothyroxine`, `thyroxine`, `L-thyroxine`, `LT4`, `thyroid hormone`, `selenium`,
`selenomethionine`, `sodium selenite`, `iodine`, `potassium iodide`, `supplementation`
MeSH: `Thyroxine`, `Selenium`, `Iodine`, `Dietary Supplements`

**3. Pregnancy**
`pregnan*`, `gestation*`, `maternal`, `preconception`, `periconception`, `before conception`,
`antenatal`, `obstetric`, `miscarriage`, `abortion, spontaneous`, `pregnancy loss`,
`recurrent miscarriage`, `preterm birth`, `live birth`, `postpartum`
MeSH: `Pregnancy`, `Pregnancy Complications`, `Abortion, Spontaneous`, `Premature Birth`,
`Preconception Care`

Block 3 is **required**: without it the search returns the much larger Hashimoto and non-pregnant
literature. The competitor scan's PROSPERO query without an intervention block returned 448 records
for condition and pregnancy alone, which is the right order of magnitude to expect.

## Record keeping

- One `round-01` folder per database; raw exports are never overwritten. Later rounds get their own
  folders.
- Every query string, the database, the interface, the date run and the number of hits are logged
  for the PRISMA 2020 search appendix.
- Deduplication with the pipeline's dedupe step; the duplicate count is reported in the PRISMA flow.

## Before the search runs

The pipeline requires prospective registration. **Register the protocol on PROSPERO before running
Stage 02**, and record the CRD number in `pico.yaml` under `registration`. The competitor-scan
output in `01_protocol/competitor-scan/` supplies the registration's background and the evidence
that no network meta-analysis exists.

## Known gaps in this environment

- `SCOPUS_API_KEY` is not set. Scopus is a required minimum, so this must be resolved first.
- The network policy currently allows `eutils.ncbi.nlm.nih.gov` for PubMed, plus the three registry
  hosts. Scopus (`api.elsevier.com`), Unpaywall, Europe PMC, ClinicalTrials.gov and the Cochrane
  Library will each need to be allowed when their step runs.

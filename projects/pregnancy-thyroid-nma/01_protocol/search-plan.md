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
| Europe PMC | REST API (`www.ebi.ac.uk/europepmc/webservices/rest/search`), no key needed | **Added 2026-12-19 at the user's request.** See the note below: the pipeline has no search route for it yet |

**Europe PMC.** It contains every PubMed record, so most of what it returns is removed at
de-duplication. What it adds for this review is preprints (medRxiv, Research Square and others) and
content outside MEDLINE. Two rules keep it useful rather than noisy:

- The query is restricted to title and abstract (`TITLE_ABS:`). Europe PMC searches full text by
  default, which would return every paper that mentions these terms in passing and multiply the
  screening load without adding eligible trials.
- Preprints are screened like any other report and labelled as not peer-reviewed at extraction.

**Not yet runnable.** The pipeline uses Europe PMC only for full-text retrieval (Stage 04). There is
no `europepmc_fetch.py`, and `search_audit.py` does not list `europepmc` among its audited sources,
so a result file would fail the Stage 02 audit. Both need adding before this search can count.

The hosts `www.ebi.ac.uk` (API) and `europepmc.org` (website) were allowed in the cloud environment
on 2026-12-19. A connectivity probe that day, using a shortened title/abstract query, returned 561
hits; of the first 100, 90 were MEDLINE records, 9 preprints and 1 PMC-only record. This is a
scoping count, declared as such in field 5 of the PROSPERO draft, not the search.

## Sources beyond the databases

Records found by these routes enter the PRISMA 2020 flow diagram under **"Identification of studies
via other methods"**, never under the database arm, and are counted separately there.

| Route | Use | Notes |
|---|---|---|
| Citation chasing | Backward and forward on the six key trials and on the 27 PROSPERO-registered pairwise reviews found by the competitor scan | Those reviews' reference lists are the most efficient route to older levothyroxine trials |
| Reference lists of included studies | Screened once the included set is fixed | |
| OpenEvidence | **Supplementary only** — consulted to surface trials the database searches may have missed | See the rules below |

### OpenEvidence (decided 2026-12-19, at the user's request)

OpenEvidence is an **LLM-based clinical evidence tool, not a bibliographic database**. It is used in
this review as a supplementary source only. It does **not** count towards the PubMed + Scopus
minimum and does **not** appear in the database row of the PRISMA flow, because a systematic search
has to be reproducible: a written query string, run on a named database, on a named date, returning
a stated number of records that another reviewer can re-run and obtain the same set. OpenEvidence
returns a synthesised answer with selected citations, so none of that holds.

Rules for its use, all mandatory:

1. **Supplement, never replace.** Every database search in the table above is run in full regardless
   of what OpenEvidence returns.
2. **Verify every record before it enters the library.** Each citation it produces must be located in
   PubMed by PMID or DOI and the title, journal, year and design confirmed against the source record.
   LLM tools can fabricate or mis-attribute references; an unverifiable citation is discarded and
   logged, not chased further.
3. **Cite the trial, never OpenEvidence.** It is a finding aid, not a reference.
4. **Log it.** Record the date consulted, the questions asked, and the number of additional eligible
   records it contributed, in `02_search/search_audit.json` notes and in the Methods.
5. **Disclose it.** Because it runs outside this repository, it is not written to
   `00_overview/ai_use_log.jsonl` automatically. The entry must be added by hand before
   `ai_disclosure.py` runs, so the RAISE disclosure is complete.

Expected yield for *this* review is low: the gaps here are older and non-English trials (Iranian,
Chinese, Italian), which is where OpenEvidence is weakest. CENTRAL, WHO ICTRP (IRCT, ChiCTR) and the
reference lists of the 27 pairwise reviews remain the higher-yield supplementary routes.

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

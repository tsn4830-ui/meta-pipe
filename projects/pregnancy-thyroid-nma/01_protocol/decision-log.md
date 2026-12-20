# Decision log

Project: pregnancy-thyroid-nma · Opened 2026-12-19.

## 2026-12-19 — Topic chosen and competitor scan passed

Topic **NMA-057** of the `novel_medical_nma_topics_300` candidate list, after **NMA-054**
(immunotherapies for beta-cell preservation in new-onset type 1 diabetes) was rejected.

### Why NMA-054 was rejected

The candidate list marked it as having no competing network meta-analysis. That was wrong. PubMed
on 2026-12-19 showed two published NMAs answering the same question:

- **PMID 40598585**, BMC Med 2025-07 — 60 trials, 4,597 patients, 42 interventions in the network,
  C-peptide at 12 months, newly diagnosed stage 3 type 1 diabetes. Search to 2024-07-31.
- **PMID 41493044**, Diabetes Metab Res Rev 2026-01 — Bayesian NMA, 68 studies, 4,779 patients,
  15 non-insulin interventions. Search to 2025-03-01.

Twelve ongoing PROSPERO registrations also overlapped. Note for later topic selection: the second
NMA was **missed by the pipeline's own title-level matching**, because its title names no
intervention ("Novel Therapeutic Approach..."). Title matching alone is not enough; a separate
PubMed query for generically titled NMAs is now run before any candidate goes to the full scan.

### Why NMA-057 passed

Decision **GO**, recorded in `competitor-scan/` (scan.json, report.md, opportunities.csv,
candidates.yaml). Registry positive controls all passed: PROSPERO `CRD420251083802`,
INPLASY `INPLASY202030017`, OSF `OSF:apwef`.

- **No network meta-analysis exists.** Checked from four angles: condition x pregnancy;
  levothyroxine x pregnancy; thyroid x pregnancy loss or preterm birth; selenium x thyroid. All
  returned 0 network meta-analyses. The three selenium NMAs that exist are in Hashimoto
  thyroiditis in non-pregnant adults (PMIDs 39698034, 39247354) — different population.
- **27 PROSPERO records and 6 recent PubMed reviews overlap, and all were adjudicated as
  `different`.** Each verdict and its reason is in `competitor-scan/candidates.yaml`. In summary:
  4 are exposure or prognosis questions (phthalates, retinopathy of prematurity, offspring autism,
  iodine status), 22 are pairwise levothyroxine-only reviews including one umbrella review and one
  IPD meta-analysis, and 1 covers selenium alone as a two-arm comparison. None compares the three
  supplementation strategies.
- **The clinical question is unsettled**: TABLET and T4LIFE found no benefit of levothyroxine in
  TPOAb-positive women, and 2026 reviews still disagree about whom to treat.

### First scan returned UNKNOWN

The first run of NMA-054 returned `UNKNOWN` because a PROSPERO query retrieved 500 of 589 records
and was marked truncated. Re-run with `--max-records 1500` (NMA-057 used 2000). A truncated search
is never read as "no competitors"; this is the fail-closed rule working as intended.

## 2026-12-19 — Manual gates

| Gate | Verdict | Basis |
|---|---|---|
| Connected RCT network | **true** | All nodes connect through the common placebo / no-supplementation comparator. |
| Transitivity | **true, conditional** | Defensible only with the eligibility restriction that trials must enrol women selected for subclinical hypothyroidism, hypothyroxinemia or TPOAb positivity. Baseline iodine status is the main effect modifier and is a pre-specified subgroup. |
| Substantive novelty | **true** | First synthesis comparing levothyroxine, selenium and iodine; all 33 competing records are pairwise. |

### Structural limitation accepted with the topic

PubMed shows **no randomised head-to-head comparison** of these interventions in this population.
The network will be a **star** centred on placebo: no closed loops, so statistical inconsistency
cannot be tested and node-splitting is impossible. The review contributes one coherent comparison
and a ranking, not loop-closing indirect evidence. Recorded in `pico.yaml` under `network_shape`,
and to be stated in the Methods, the Limitations, and as a downgrade consideration in CINeMA.

This was put to the user on 2026-12-19 against the alternative NMA-055 (Paget disease of bone),
which has a genuine head-to-head trial (zoledronate vs risedronate, NEJM 2005, PMID 16135834) and
no existing NMA, but whose evidence stops around 2017 and which already has a 2017 Cochrane
pairwise review. The user chose NMA-057.

## 2026-12-19 — Scope decisions (user)

| Decision | Choice | Reason |
|---|---|---|
| Publication date range | No limit | Early trials carry most of the selenium evidence. |
| Language | No limit | Iranian, Chinese and Italian trials matter here. |
| Iodine node | Keep, with strict eligibility | Only trials enrolling women selected for thyroid dysfunction or TPOAb positivity. If the node holds 0-1 trials after screening, drop it at the Stage 03b gate and run levothyroxine versus selenium. |
| Quasi-randomised trials | Exclude from the main analysis | Counted at screening, listed with reasons, discussed if they carry material evidence. |
| Analysis type (preliminary) | `nma_candidate` | Four interventions plus a common comparator; confirmation required at Stage 03b because the iodine node may not survive. |
| OpenEvidence as a source | **Supplementary only** | The user asked to use OpenEvidence to find articles. Accepted as a supplementary source feeding the PRISMA 2020 "other methods" arm, not as a database search: it is an LLM tool, so its output is not a reproducible record set (no query string, no named database, no stated record count another reviewer can re-run). It does not count towards the PubMed + Scopus minimum. Every citation it returns must be verified in PubMed by PMID or DOI before entering the library, because LLM tools can fabricate or mis-attribute references; the trial is cited, never OpenEvidence. Its use, date consulted and the number of additional eligible records it contributed go in the Methods, and the RAISE entry must be added to `00_overview/ai_use_log.jsonl` by hand because it runs outside this repository. Rules written into `search-plan.md` (section "Sources beyond the databases"). Expected yield here is low — the gaps are older and non-English trials, OpenEvidence's weakest ground. |

## 2026-12-19 — Europe PMC added to the search (user)

The user asked to search Europe PMC as well. Added to `search-plan.md` and to field 15 of the
PROSPERO draft. It overlaps PubMed completely for indexed articles, so its contribution is
preprints and non-MEDLINE content; the query is restricted to title and abstract because Europe
PMC searches full text by default. **The pipeline cannot run this search yet**: there is no
`europepmc_fetch.py` and `search_audit.py` has no `europepmc` source, so both must be added (a
framework change, not a project change) before Stage 02.

Later the same day the user asked whether the Europe PMC website was down, and approved allowing
`europepmc.org` and `www.ebi.ac.uk` in the cloud environment. Probe at 14:21 UTC: the REST API
answered 10 of 10 identical minimal queries, in 0.45 to 5.2 seconds (median 1.5 s; a PubMed
E-utilities control took 0.18 s), so the service was up but slow and uneven. The website itself
returned a Cloudflare challenge page to automated requests, so its pages and sign-in could not be
observed from here. A shortened title/abstract query returned 561 hits. Because that query touched
Europe PMC before registration, field 5 of the PROSPERO draft now names Europe PMC among the
scoping searches; no records were screened.

## 2026-12-20 — Europe PMC search route built

The user approved writing the search script. `europepmc_fetch.py` now exists and `search_audit.py`,
`db_counts.py`, `search_report.py`, `run_multi_db_search.py` (`--europepmc`) and `build_queries.py`
know the source, so the statement above that the pipeline cannot run this search no longer holds.
A live end-to-end test used an unrelated topic (teplizumab in type 1 diabetes: 224 records counted,
224 exported, audit status `complete`), so no further search of this review's question was run.
The scoping count of 2026-12-19 remains the only contact with Europe PMC on this topic.

The Europe PMC search string is drafted in `search-plan.md` and passes the script's query check. It
has not been run. `build_queries.py` cannot produce it: this project's `pico.yaml` describes the
PICO in sentences, and the builder turns those sentences into search phrases for every database.
The strings for all databases therefore come from the concept blocks in `search-plan.md`.

De-duplication changed with this work: `multi_db_dedupe.py` now matches records on DOI and PMID
together. Before, a record with a DOI in one database and only a PMID in another was counted twice.
In a 400-record comparison of PubMed and Europe PMC copies of the same articles, 2 (0.5%) were
affected.

## 2026-12-20 — PubMed and CENTRAL search strings written (user)

The user asked for the PubMed and Cochrane strings. Both are in `search-plan.md` under "Search
strings", next to the Europe PMC string, and carry the same 13 MeSH headings and 38 free-text terms
as the concept blocks.

**PubMed** was piloted the same day through E-utilities, counts only: 5,460 hits, no errors or
warnings, and all 13 known trials found (the six key trials plus seven others, PMIDs confirmed by
title). No records were downloaded or screened. Field 5 of the PROSPERO draft now declares this
pilot. A search string cannot be checked without running it, which is why this one was run for a
count while the Stage 02 retrieval still waits for registration.

**Design filter.** The pilot also counted the string with the Cochrane trial filter. That question
was put to the user and is settled in the next entry.

**CENTRAL** is written in Cochrane Library Search Manager syntax and has not been run or tested.
A reviewer has to run it in the browser, because the Cochrane Library's terms bar automated access.
Its records are imported as `ai_use = restricted`.

## 2026-12-20 — Trial filter added to the PubMed search (user)

Shown the pilot counts (5,460 PubMed records without a design filter, 1,730 with one, all 13 known
trials in both), the user chose to add the filter. This replaces the scope decision of 2026-12-19
that no design filter be applied.

- **Filter**: the Cochrane Highly Sensitive Search Strategy for identifying randomized trials in
  MEDLINE, sensitivity-maximizing version (2008 revision), PubMed format, used term for term. The
  final string was piloted again: 1,730 hits, no errors or warnings, 13 of 13 known trials.
- **Why**: two people screen every record by hand, and the filter removes about two thirds of the
  PubMed records.
- **Cost**: a trial whose PubMed record has no trial publication type and none of the filter's
  words in its title or abstract is missed there. CENTRAL, the trial registries and citation
  chasing remain as routes to it.
- **CENTRAL**: unchanged. It holds trial records only.
- **Europe PMC**: its string now ends in `NOT SRC:MED`. This follows from the user's decision and
  was not asked for separately. Europe PMC contains every PubMed record, so an unrestricted search
  would have returned the records the filter removed and undone the decision. The user's reason
  for adding Europe PMC, preprints and other content outside MEDLINE, is kept in full.
- **Scopus and Embase**: their strings are not written. They need a matching limit when they are,
  or the same records return through them.
- Changed in `search-plan.md` (scope table, PubMed and Europe PMC strings) and in field 15 of the
  PROSPERO draft.

## 2026-12-19 — PROSPERO registration decisions (user)

| Field | Decision | Note |
|---|---|---|
| 3. Start date | 19 December 2026 (actual) | The date scoping and protocol work began; consistent with field 5. The earlier, actual date is the conservative choice for a prospective registration. |
| 4. Completion date | 31 December 2027 | User's choice (about 12 months). |
| 10. Second reviewer | **Human co-author** | User's choice. Screening, extraction and risk-of-bias decisions are made by two human reviewers; kappa is computed between the two humans only. If the team has no third member, field 25's third-reviewer clause must be replaced by the consensus wording given in the draft. |
| 11. Funding | None | User's statement. |
| 12. Conflicts of interest | None declared | User's statement. |
| 25. AI use | Disclosed as support only | AI runs and logs searches, de-duplicates, may pre-populate extraction forms; never counts as a reviewer. Draft wording awaits the user's confirmation. |
| 36. Review status | Ongoing | Changed from "not yet started" so that fields 3, 5 and 36 agree. |
| Personal data | Not stored in the repository | The fork is public; entered directly in the PROSPERO form. |

## Open items

1. **Minimal important difference is unset.** No published MID exists for miscarriage or preterm
   birth in this population, and none of the key trials states one. Rather than invent a threshold,
   `pico.yaml` records `mid: none` with a reason, and conclusions are framed on the absolute scale
   (risk per 1,000 pregnancies) under Core GRADE. **A clinician-set or guideline-panel anchor
   should replace this before Stage 06.** This is a judgement for the user, not for the pipeline.
2. **PROSPERO registration is drafted but not submitted.** Required before the Stage 02 search in
   strict mode. The draft in `01_protocol/prospero_registration.md` is complete except for personal
   data, which is deliberately not stored in this public repository: named contact, email, address,
   affiliation, team members' names and country are entered directly in the PROSPERO web form
   (marked `〔表單直填〕`). Three passages carry defaults the user still has to confirm: field 13
   (collaborators: none), field 33 (dissemination, including a commitment to share data and code)
   and the AI-use statement in field 25. The draft declares at field 5 that scoping searches were
   run on 2026-12-19 and that no records have been screened, which is what keeps the registration
   prospective. Record the CRD number in `pico.yaml` under `registration` once it is issued.
   `generate_prospero_protocol.py` was run first but expects a different `pico.yaml` field layout
   and produced only an empty skeleton with a garbled review question; its output was not used.
3. **`SCOPUS_API_KEY` is not set.** Scopus is a required minimum database.
4. **Network hosts** for Scopus, Cochrane, ClinicalTrials.gov and Unpaywall are not yet allowed in
   this environment; each will need approval when its step runs. Europe PMC's hosts were allowed
   on 2026-12-19.
5. **Only the protocol is backed up.** `projects/` and `topic-scans/` are in `.gitignore`. The
   `01_protocol/` files, `.ma_meta.json`, `TOPIC.txt` and the OpenEvidence query file were
   force-added and pushed to `claude/keen-keller-imtaon`; everything else in the project folder
   exists only in the cloud container, which is wiped when the session ends.

## Assumptions

- Trial-count estimates per node come from PubMed hit counts, which include non-randomised records.
  Real counts will be lower and are confirmed at Stage 02 and 03.
- The expectation that no head-to-head trial exists rests on a PubMed search; CENTRAL and ICTRP may
  yet turn one up, which would close a loop and improve the analysis.

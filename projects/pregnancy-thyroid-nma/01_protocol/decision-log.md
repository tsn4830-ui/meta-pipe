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

## Open items

1. **Minimal important difference is unset.** No published MID exists for miscarriage or preterm
   birth in this population, and none of the key trials states one. Rather than invent a threshold,
   `pico.yaml` records `mid: none` with a reason, and conclusions are framed on the absolute scale
   (risk per 1,000 pregnancies) under Core GRADE. **A clinician-set or guideline-panel anchor
   should replace this before Stage 06.** This is a judgement for the user, not for the pipeline.
2. **PROSPERO registration is pending.** Required before the Stage 02 search in strict mode. A
   complete draft is in `01_protocol/prospero_registration.md`, written 2026-12-19. The fields only
   the review team can supply — contact details, start and completion dates, team members, funding,
   conflicts of interest, country, dissemination plans — are marked and still open. The draft
   declares at field 5 that scoping searches were run on 2026-12-19 and that no records have been
   screened, which is what keeps the registration prospective. Record the CRD number in `pico.yaml`
   under `registration` once it is issued.
   `generate_prospero_protocol.py` was run first but expects a different `pico.yaml` field layout
   and produced only an empty skeleton with a garbled review question; its output was not used.
3. **`SCOPUS_API_KEY` is not set.** Scopus is a required minimum database.
4. **Network hosts** for Scopus, Cochrane, ClinicalTrials.gov, Unpaywall and Europe PMC are not yet
   allowed in this environment; each will need approval when its step runs.
5. **Nothing is backed up.** `projects/` and `topic-scans/` are both in `.gitignore`, and this
   cloud container is wiped when the session ends.

## Assumptions

- Trial-count estimates per node come from PubMed hit counts, which include non-randomised records.
  Real counts will be lower and are confirmed at Stage 02 and 03.
- The expectation that no head-to-head trial exists rests on a PubMed search; CENTRAL and ICTRP may
  yet turn one up, which would close a loop and improve the analysis.

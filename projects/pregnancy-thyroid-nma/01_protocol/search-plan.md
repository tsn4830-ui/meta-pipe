# Search plan

Project: pregnancy-thyroid-nma · Written 2026-12-19 · Scope decisions confirmed by the user 2026-12-19.

## Scope

| Parameter | Decision | Reason |
|---|---|---|
| Date range | **No limit** | Early trials (Negro 2006 onward) carry most of the selenium evidence and a large share of the levothyroxine evidence. A date floor would thin the network. |
| Language | **No limit** | The field has Iranian, Chinese and Italian trials. An English-only limit would drop a material share of the evidence. Reports that cannot be translated or read are recorded as awaiting classification, not dropped silently. |
| Publication status | Published and unpublished | Registry records with posted results are eligible; abstracts without extractable data go to awaiting classification. |
| Study design filter | **PubMed: Cochrane sensitivity-maximising trial filter** (changed by the user 2026-12-20; before that, none) | The pilot counted 5,460 PubMed records without a filter and 1,730 with it; both sets hold all 13 known trials. Two people screen every record by hand, so the user chose the filter. CENTRAL holds trial records only and needs none. Europe PMC is limited to records outside MEDLINE, so the records the filter removes do not come back through it. The Scopus and Embase strings need a matching limit when they are written. |

## Databases

Minimum required by the pipeline: **PubMed and Scopus**. This review also searches:

| Source | Route | Notes |
|---|---|---|
| PubMed / MEDLINE | `pubmed_fetch.py` (E-utilities) | API key set in the environment. String written and piloted 2026-12-20 (see Search strings) |
| Scopus | `scopus_fetch.py` | **Needs `SCOPUS_API_KEY`** — not yet set; can go in the platform's secure form (host `api.elsevier.com`, header `X-ELS-APIKey`) |
| Embase | Elsevier API or institutional interface | Needs an Embase entitlement; if unavailable, record the gap in the Methods |
| Cochrane CENTRAL | Cochrane Library, searched in the browser by a reviewer; the RIS export is loaded with `import_export.py` | Essential here: CENTRAL indexes older and non-English trials that PubMed misses. String written 2026-12-20, not yet run (see Search strings) |
| ClinicalTrials.gov | API v2 | Completed trials with posted results |
| WHO ICTRP | Portal export | Reaches Iranian (IRCT) and Chinese (ChiCTR) registries, which matter for this topic |
| Europe PMC | `europepmc_fetch.py` (REST API at `www.ebi.ac.uk`), no key needed | **Added 2026-12-19 at the user's request.** Searched for records outside MEDLINE, mainly preprints; see the note below |

**Europe PMC.** It contains every PubMed record. What it adds for this review is preprints (medRxiv,
Research Square and others) and other content outside MEDLINE. Three rules keep it useful rather
than noisy:

- The search excludes MEDLINE records (`NOT SRC:MED`, added 2026-12-20). MEDLINE is searched through
  PubMed with the trial filter. Without this limit, Europe PMC would return the records that filter
  removed, and the screening load would be back where it started.
- The query is restricted to title and abstract (`TITLE_ABS:`). Europe PMC searches full text by
  default, which would return every paper that mentions these terms in passing and multiply the
  screening load without adding eligible trials.
- Preprints are screened like any other report and labelled as not peer-reviewed at extraction.

**Runnable since 2026-12-20.** `ma-search-bibliography/scripts/europepmc_fetch.py` runs this search
and writes the log the Stage 02 audit checks; `run_multi_db_search.py --europepmc` runs it with the
other databases. It refuses a query Europe PMC would misread without an error (an unbalanced quote
or bracket, a wildcard inside a quoted phrase), and the search counts only when its log says
`complete: true`. The script was tested against the live API on an unrelated topic, so writing it
added no search of this review's question.

The search string is under Search strings below.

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

## Search strings

The exact strings for three of the databases. Each one is the three concept blocks above, block for
block: the same 13 MeSH headings and 38 free-text terms (Europe PMC writes two of them out as
singular and plural), with no date or language limit. PubMed adds a trial filter. At Stage 02
they are copied into `02_search/round-01/queries.txt`; `build_queries.py` cannot produce them for
this project (see the decision log, 2026-12-20). The Scopus and Embase strings are not written yet.

### PubMed

Written and piloted 2026-12-20. Goes under `[pubmed]`. The first three lines are the concept blocks.
The fourth is the Cochrane Highly Sensitive Search Strategy for identifying randomized trials in
MEDLINE, sensitivity-maximizing version (2008 revision), PubMed format, term for term.

```text
("Hypothyroidism"[Mesh] OR "Thyroiditis, Autoimmune"[Mesh] OR "Autoantibodies"[Mesh] OR "Iodide Peroxidase"[Mesh] OR "subclinical hypothyroidism"[tiab] OR hypothyroxinemia[tiab] OR hypothyroxinaemia[tiab] OR "thyroid autoimmunity"[tiab] OR "autoimmune thyroid disease"[tiab] OR "thyroid peroxidase antibod*"[tiab] OR TPOAb[tiab] OR "anti-TPO"[tiab] OR "antithyroid antibod*"[tiab] OR "thyroid dysfunction"[tiab] OR "maternal thyroid"[tiab] OR euthyroid[tiab])
AND ("Thyroxine"[Mesh] OR "Selenium"[Mesh] OR "Iodine"[Mesh] OR "Dietary Supplements"[Mesh] OR levothyroxine[tiab] OR thyroxine[tiab] OR "L-thyroxine"[tiab] OR LT4[tiab] OR "thyroid hormone"[tiab] OR selenium[tiab] OR selenomethionine[tiab] OR "sodium selenite"[tiab] OR iodine[tiab] OR "potassium iodide"[tiab] OR supplementation[tiab])
AND ("Pregnancy"[Mesh] OR "Pregnancy Complications"[Mesh] OR "Abortion, Spontaneous"[Mesh] OR "Premature Birth"[Mesh] OR "Preconception Care"[Mesh] OR pregnan*[tiab] OR gestation*[tiab] OR maternal[tiab] OR preconception[tiab] OR periconception[tiab] OR "before conception"[tiab] OR antenatal[tiab] OR obstetric[tiab] OR miscarriage[tiab] OR "spontaneous abortion"[tiab] OR "pregnancy loss"[tiab] OR "recurrent miscarriage"[tiab] OR "preterm birth"[tiab] OR "live birth"[tiab] OR postpartum[tiab])
AND ((randomized controlled trial[pt] OR controlled clinical trial[pt] OR randomized[tiab] OR placebo[tiab] OR drug therapy[sh] OR randomly[tiab] OR trial[tiab] OR groups[tiab]) NOT (animals[mh] NOT humans[mh]))
```

Pilot on 2026-12-20. Counts only: no records were downloaded or screened.

| Check | Result |
|---|---|
| Hits | 1,730 |
| Errors or warnings from PubMed | None. All 13 MeSH headings, both truncated phrases and every filter term were accepted as written |
| Known trials found | 13 of 13: the six key trials in `TOPIC.txt`, plus Negro 2006, Negro 2007, Negro 2010, Lazarus 2012, Nazarpour 2017, Nazarpour 2018 and Mao 2016 (PMIDs confirmed by title) |
| The three concept blocks without the filter | 5,460 hits; 13 of 13 known trials |

The known trials are well indexed, so finding all of them shows the string is not broken. It does
not show the string finds every trial. A trial whose record has no trial publication type and none
of the filter's words in its title or abstract is missed in PubMed; CENTRAL, the trial registries
and citation chasing are the routes that can still find it.

### Cochrane CENTRAL

Written 2026-12-20. **Not run and not tested**: a reviewer searches the Cochrane Library in the
browser, because its terms bar automated access (see the licence note in
`ma-search-bibliography/SKILL.md`). The syntax follows the Search Manager conventions and was not
checked against the live interface.

Enter these ten lines in Advanced Search, Search Manager, one line each:

```text
#1  [mh Hypothyroidism] OR [mh "Thyroiditis, Autoimmune"] OR [mh Autoantibodies] OR [mh "Iodide Peroxidase"]
#2  ("subclinical hypothyroidism" OR hypothyroxinemia OR hypothyroxinaemia OR "thyroid autoimmunity" OR "autoimmune thyroid disease" OR (thyroid NEXT peroxidase NEXT antibod*) OR TPOAb OR "anti-TPO" OR (antithyroid NEXT antibod*) OR "thyroid dysfunction" OR "maternal thyroid" OR euthyroid):ti,ab,kw
#3  #1 OR #2
#4  [mh Thyroxine] OR [mh Selenium] OR [mh Iodine] OR [mh "Dietary Supplements"]
#5  (levothyroxine OR thyroxine OR "L-thyroxine" OR LT4 OR "thyroid hormone" OR selenium OR selenomethionine OR "sodium selenite" OR iodine OR "potassium iodide" OR supplementation):ti,ab,kw
#6  #4 OR #5
#7  [mh Pregnancy] OR [mh "Pregnancy Complications"] OR [mh "Abortion, Spontaneous"] OR [mh "Premature Birth"] OR [mh "Preconception Care"]
#8  (pregnan* OR gestation* OR maternal OR preconception OR periconception OR "before conception" OR antenatal OR obstetric OR miscarriage OR "spontaneous abortion" OR "pregnancy loss" OR "recurrent miscarriage" OR "preterm birth" OR "live birth" OR postpartum):ti,ab,kw
#9  #7 OR #8
#10  #3 AND #6 AND #9
```

It has no trial filter: CENTRAL holds trial records only. Other differences from the PubMed string
are syntax:

- `[mh ...]` is a MeSH heading with its narrower headings, as `[Mesh]` is in PubMed.
- `:ti,ab,kw` searches title, abstract and keywords.
- A wildcard does not work inside quotation marks in the Cochrane Library, so the two truncated
  phrases use `NEXT`: `thyroid NEXT peroxidase NEXT antibod*`.

When running it:

1. Note the count beside every line. A line with no hits, or a syntax error, means a term needs
   fixing; log the fix as a change to this plan.
2. Open the results of `#10` and take the **Trials** tab. That is CENTRAL. Record its count and the
   date.
3. Export all Trials records as RIS, with abstracts.
4. Load the file with `import_export.py --source central --expected <count> --search-date <date>`.

The import marks these records `ai_use = restricted`, so no AI step reads them. The two reviewers
screen them, which is what the protocol already says for every record.

`queries.txt` needs the same strategy as one expression under `[central]`, because the pipeline
reads a line that starts with `#` as a comment. This is lines 1 to 10 with the line references
filled in:

```text
(([mh Hypothyroidism] OR [mh "Thyroiditis, Autoimmune"] OR [mh Autoantibodies] OR [mh "Iodide Peroxidase"]) OR (("subclinical hypothyroidism" OR hypothyroxinemia OR hypothyroxinaemia OR "thyroid autoimmunity" OR "autoimmune thyroid disease" OR (thyroid NEXT peroxidase NEXT antibod*) OR TPOAb OR "anti-TPO" OR (antithyroid NEXT antibod*) OR "thyroid dysfunction" OR "maternal thyroid" OR euthyroid):ti,ab,kw)) AND (([mh Thyroxine] OR [mh Selenium] OR [mh Iodine] OR [mh "Dietary Supplements"]) OR ((levothyroxine OR thyroxine OR "L-thyroxine" OR LT4 OR "thyroid hormone" OR selenium OR selenomethionine OR "sodium selenite" OR iodine OR "potassium iodide" OR supplementation):ti,ab,kw)) AND (([mh Pregnancy] OR [mh "Pregnancy Complications"] OR [mh "Abortion, Spontaneous"] OR [mh "Premature Birth"] OR [mh "Preconception Care"]) OR ((pregnan* OR gestation* OR maternal OR preconception OR periconception OR "before conception" OR antenatal OR obstetric OR miscarriage OR "spontaneous abortion" OR "pregnancy loss" OR "recurrent miscarriage" OR "preterm birth" OR "live birth" OR postpartum):ti,ab,kw))
```

### Europe PMC

Drafted 2026-12-20. **Not yet run.** Goes under `[europepmc]`.

```text
(TITLE_ABS:"subclinical hypothyroidism" OR TITLE_ABS:hypothyroxinemia OR TITLE_ABS:hypothyroxinaemia OR TITLE_ABS:"thyroid autoimmunity" OR TITLE_ABS:"autoimmune thyroid disease" OR TITLE_ABS:"thyroid peroxidase antibody" OR TITLE_ABS:"thyroid peroxidase antibodies" OR TITLE_ABS:TPOAb OR TITLE_ABS:"anti-TPO" OR TITLE_ABS:"antithyroid antibody" OR TITLE_ABS:"antithyroid antibodies" OR TITLE_ABS:"thyroid dysfunction" OR TITLE_ABS:"maternal thyroid" OR TITLE_ABS:euthyroid OR KW:"Hypothyroidism" OR KW:"Thyroiditis, Autoimmune" OR KW:"Autoantibodies" OR KW:"Iodide Peroxidase")
AND (TITLE_ABS:levothyroxine OR TITLE_ABS:thyroxine OR TITLE_ABS:"L-thyroxine" OR TITLE_ABS:LT4 OR TITLE_ABS:"thyroid hormone" OR TITLE_ABS:selenium OR TITLE_ABS:selenomethionine OR TITLE_ABS:"sodium selenite" OR TITLE_ABS:iodine OR TITLE_ABS:"potassium iodide" OR TITLE_ABS:supplementation OR KW:"Thyroxine" OR KW:"Selenium" OR KW:"Iodine" OR KW:"Dietary Supplements")
AND (TITLE_ABS:pregnan* OR TITLE_ABS:gestation* OR TITLE_ABS:maternal OR TITLE_ABS:preconception OR TITLE_ABS:periconception OR TITLE_ABS:"before conception" OR TITLE_ABS:antenatal OR TITLE_ABS:obstetric OR TITLE_ABS:miscarriage OR TITLE_ABS:"spontaneous abortion" OR TITLE_ABS:"pregnancy loss" OR TITLE_ABS:"recurrent miscarriage" OR TITLE_ABS:"preterm birth" OR TITLE_ABS:"live birth" OR TITLE_ABS:postpartum OR KW:"Pregnancy" OR KW:"Pregnancy Complications" OR KW:"Abortion, Spontaneous" OR KW:"Premature Birth" OR KW:"Preconception Care")
NOT SRC:MED
```

Differences from the PubMed strategy:

- `thyroid peroxidase antibod*` and `antithyroid antibod*` are written out as singular and plural,
  because Europe PMC returns nothing for a wildcard inside a phrase.
- MeSH headings use `KW:` (keywords and MeSH). Preprints carry no MeSH, so the free-text terms are
  what finds them.
- `abortion, spontaneous` as free text becomes `"spontaneous abortion"`; the MeSH heading keeps its
  inverted form.
- Synonym expansion stays off, so the string runs as written.
- `NOT SRC:MED` leaves out MEDLINE records, which PubMed covers. There is no trial filter: the
  Cochrane filter is validated for MEDLINE only. What is left is expected to be small (in the
  2026-12-19 probe about one record in ten was outside MEDLINE); the count is recorded when the
  search runs.

The fetcher's query check passes this string with no warnings. Each construct in it (a wildcard on a
fielded word, a hyphenated phrase, a MeSH heading with a comma, the MEDLINE exclusion) was confirmed
on an unrelated topic; there the excluded and the kept records added up to the unrestricted count.
The string itself has not been sent to Europe PMC; its hit count is recorded when Stage 02 runs.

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
  hosts, plus `www.ebi.ac.uk` and `europepmc.org` for Europe PMC. Scopus (`api.elsevier.com`),
  Unpaywall, ClinicalTrials.gov and the Cochrane Library will each need to be allowed when their
  step runs.

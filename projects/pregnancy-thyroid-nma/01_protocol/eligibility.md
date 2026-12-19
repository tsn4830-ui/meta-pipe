# Eligibility criteria

Project: pregnancy-thyroid-nma · Written 2026-12-19 · Decisions confirmed by the user on 2026-12-19.

## Population

**Include** pregnant women, or women trying to conceive who are followed into pregnancy, selected
at enrolment for at least one of:

- **Subclinical hypothyroidism** — TSH above the trial's upper reference limit (or above a stated
  pregnancy-specific threshold such as 2.5 or 4.0 mIU/L) with a normal free T4. The trial's own
  threshold is recorded; thresholds are not harmonised retrospectively, and the baseline TSH
  stratum is a pre-specified effect modifier.
- **Isolated hypothyroxinemia** — normal TSH with free T4 below the trial's reference range.
- **Euthyroid thyroid autoimmunity** — TPOAb positive by the trial's assay cut-off, with normal
  TSH and free T4.

**Exclude**

- Overt hypothyroidism (raised TSH with low free T4) and women already on thyroid hormone
  replacement at enrolment, unless an eligible subgroup is reported separately.
- Hyperthyroidism, Graves disease, thyroidectomy, thyroid cancer, or treatment with
  antithyroid drugs.
- Populations unselected for thyroid status. This is the criterion that excludes the large body of
  **iodine supplementation trials in iodine-deficient regions** that enrol pregnant women with
  normal thyroid function: they answer a different question (correcting population iodine
  deficiency), and pooling them with the levothyroxine trials would break transitivity.

Women conceiving through assisted reproduction are **eligible** (POSTAL is a key trial) and flagged
with the `assisted_reproduction_only` restriction column. Women with recurrent pregnancy loss are
**eligible** (T4LIFE) and flagged with `recurrent_pregnancy_loss_only`.

## Interventions (network nodes)

| Node | Includes | Expected trials |
|---|---|---|
| Levothyroxine | Any dose, fixed or TSH-titrated, started preconception or in pregnancy | Many (TABLET, POSTAL, Casey, T4LIFE, Nazarpour and others) |
| Selenium | Selenomethionine or sodium selenite, any dose | About 3 (SERENA 2019, Negro 2007, Mao 2016) |
| Iodine | Potassium iodide or an iodine supplement, in women selected for thyroid dysfunction or TPOAb positivity | Few; node may not survive screening |
| Levothyroxine + selenium | Both agents in the same arm | Possibly none |
| **Reference** | Placebo, no supplementation, or usual antenatal care | Common comparator |

Myo-inositol is **not** a node: a PubMed search on 2026-12-19 returned no randomised trial of
inositol in this population.

Co-interventions given equally to all arms (routine antenatal vitamins, folic acid) do not affect
eligibility and are recorded. A trial whose arms differ by more than the node assignment — for
example levothyroxine plus aspirin versus placebo alone — is excluded, because the contrast would
not isolate the supplement.

Dose is recorded but nodes are **not** split by dose. Splitting would leave single-trial nodes;
dose is examined as a sensitivity analysis if the data allow.

## Comparator

Placebo, no supplementation, or usual care. Trials comparing two eligible interventions directly
(none expected) would be included and would close a loop.

## Study design

**Include** randomised controlled trials, parallel group, individually or cluster randomised.

**Exclude** quasi-randomised trials (allocation by date of birth, hospital record number or
alternation), non-randomised comparative studies, observational cohorts, single-arm studies, case
reports, and modelling or cost-effectiveness studies.

Quasi-randomised trials are **counted at screening and listed in the excluded-studies table with
their reason**, so a reader can see how much evidence the restriction sets aside. Decided
2026-12-19: they stay out of the main analysis; if screening finds that they carry a material part
of the selenium or iodine evidence, that is reported in the Discussion rather than analysed.

Conference abstracts and trial-registry records without a full report are screened and listed, and
are eligible only if the outcome data needed for analysis are available; otherwise they are
recorded as awaiting classification under PRISMA 2020.

## Timeframe, language and publication status

- **No publication date limit.** Decided 2026-12-19.
- **No language restriction.** Decided 2026-12-19. Non-English reports are translated well enough to
  screen and extract; a report that cannot be translated or whose data cannot be read is recorded
  as awaiting classification, not silently dropped.
- Published and unpublished trials both eligible; registry entries are searched for completed
  trials with posted results.

## Outcomes

A trial must report at least one outcome in `outcomes.md`. A trial that reports only biochemical
outcomes (TSH, free T4, antibody titre) and no clinical outcome is **excluded from the analysis**
but recorded, because thyroid function alone does not answer the review question.

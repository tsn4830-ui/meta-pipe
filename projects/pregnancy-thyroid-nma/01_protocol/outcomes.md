# Outcomes

Project: pregnancy-thyroid-nma · Written 2026-12-19.

Effect measures, the estimand and the methods contract are in `pico.yaml`. This file defines each
outcome, its denominator and how competing definitions are handled.

## Primary outcome

### Miscarriage or pregnancy loss

- **Definition**: pregnancy loss before 24 completed weeks of gestation, as defined by the trial.
  Where a trial uses a different cut-off (20 weeks is common), the trial's own definition is used
  and the cut-off recorded; a sensitivity analysis restricted to trials using <24 weeks is run if
  at least three trials differ.
- **Denominator**: women randomised, or for preconception trials, women who conceived. Which
  denominator each trial uses is recorded, because it changes the risk substantially in
  preconception trials such as TABLET.
- **Measure**: risk ratio, with absolute risk per 1,000 pregnancies alongside.
- **Why primary**: it is the outcome the key trials were designed around and the one that drives
  the clinical argument about whom to treat.

Stillbirth (loss at or after 24 weeks) is **not** pooled into this outcome; it is recorded
separately and reported descriptively, since trials vary in whether they count it.

## Secondary outcomes

| Outcome | Definition | Denominator | Measure |
|---|---|---|---|
| Preterm birth | Birth before 37 completed weeks | Women with a birth beyond 24 weeks | RR |
| Live birth | A liveborn infant, trial definition | Women randomised | RR |
| Gestational hypertension or pre-eclampsia | Either condition as defined by the trial; the composite is used when both are reported, with each also recorded | Women randomised | RR |
| Postpartum thyroid dysfunction | New thyroid dysfunction or thyroiditis within 12 months of delivery | Women followed to that point | RR |
| Child neurodevelopment | IQ or developmental score at the assessment closest to age 3 years, with age and instrument reported | Children assessed | MD per scale |

Child neurodevelopment is **not pooled across different instruments**. Bayley, WPPSI and ASQ scores
are reported per instrument; a standardised mean difference across instruments is reported only if
at least three trials use comparable constructs, and is labelled as exploratory.

## Harms

Reported for every node, and required by the methods contract:

- Maternal iatrogenic hyperthyroidism or suppressed TSH during the trial
- Any serious adverse event as reported by the trial
- Withdrawal due to adverse events

Harms in this literature are reported sparsely and inconsistently. Where a trial is silent, that is
recorded as not reported rather than as zero events, and the gap is stated in the Results and in
the certainty assessment.

## Not included as outcomes

Biochemical response (TSH, free T4, TPOAb titre, selenium or iodine concentration) is extracted as
a **study characteristic**, not as a review outcome. It describes whether the intervention did what
it was meant to do biologically, and supports the transitivity assessment, but the review question
is about clinical outcomes.

## Time points

Per `analysis_plan.timepoints` in `pico.yaml`, no repeated-assessment window rule applies: the
pregnancy outcomes are single events. The two outcomes assessed after delivery carry the explicit
rules stated in the table above.

# Analysis Type Decision Log

**Project**: pregnancy-thyroid-nma
**Created**: 2026-12-19
**Last Updated**: 2026-12-19

---

## Stage 1: Preliminary Assessment (Protocol Phase)

**Decision**: `nma_candidate`
**Date**: 2026-12-19
**Basis**: Treatment count from TOPIC.txt / PICO

| Criterion | Value | Notes |
|-----------|-------|-------|
| Distinct treatments | 4 | levothyroxine, selenium, iodine, levothyroxine + selenium |
| Common comparator exists | Yes | Placebo / no supplementation / usual antenatal care |
| Head-to-head trials expected | **No** | PubMed on 2026-12-19 shows no randomised head-to-head comparison in this population. Expect a star network with no closed loops. |
| Initial recommendation | nma_candidate | |

**Rationale**: Four interventions share one common comparator, so the network connects and a network
meta-analysis is the right frame. Confirmation at Stage 03b is genuinely open, not a formality: the
iodine node may hold 0-1 eligible trials once the strict population criterion is applied (trials
must enrol women selected for thyroid dysfunction or TPOAb positivity, which excludes the large
iodine-deficiency literature), and the selenium node is expected to hold only about 3 trials.

> **Note**: If `nma_candidate`, this must be confirmed after screening (Stage 2 below).

---

## Stage 2: Confirmation Gate (Post-Screening / Post-Extraction)

**Triggered at**: `03_screening`
**Date**: not yet reached — complete after title/abstract and full-text screening

> **What to watch at this gate (set 2026-12-19).** Two things decide whether this stays an NMA:
>
> 1. **Does the iodine node survive?** Eligibility requires trials to enrol women selected for
>    subclinical hypothyroidism, hypothyroxinemia or TPOAb positivity. Iodine trials in
>    iodine-deficient regions enrolling women with normal thyroid function are excluded, and that
>    may leave 0-1 iodine trials. With 0, drop the node; the review becomes levothyroxine versus
>    selenium versus control, still a network.
> 2. **Did any head-to-head trial turn up?** None is expected from PubMed, but CENTRAL and ICTRP
>    may find one. A single head-to-head trial would close a loop and materially improve the
>    analysis — if one appears, record it here, because inconsistency testing then becomes possible.
>
> The decision matrix below has a "≥2 studies per key comparison" row that the selenium and iodine
> arms may fail. Failing it does not by itself kill the NMA, but it must be reported, and the
> ranking read with the width of its credible intervals, not as a league table.

### 2a. Study Design Profile

| Study Design | Count | % of Total |
|-------------|-------|------------|
| RCT (head-to-head) | | |
| RCT (vs placebo/control) | | |
| Single-arm trial | | |
| Observational (comparative) | | |
| Observational (single-arm) | | |
| **Total** | | 100% |

**Comparative study proportion**: [X]% (target: >70% for NMA)

### 2b. Network Connectivity

- [ ] Common comparator identified: [name]
- [ ] Network is connected (no isolated nodes)
- [ ] ≥2 studies per comparison (for key comparisons)
- [ ] Network geometry sketch:

```
Treatment A ---[N studies]--- Placebo ---[N studies]--- Treatment B
                                |
                           [N studies]
                                |
                           Treatment C
```

### 2c. Transitivity Assessment

Transitivity requires that study populations across different comparisons are similar enough that patients could, in principle, have been randomized to any of the treatments.

| Factor | Comparison 1 vs 2 | Comparison 1 vs 3 | Comparison 2 vs 3 | Concern |
|--------|-------------------|-------------------|-------------------|---------|
| Age range | | | | Low/Mod/High |
| Disease stage | | | | Low/Mod/High |
| Line of therapy | | | | Low/Mod/High |
| ECOG/PS | | | | Low/Mod/High |
| Prior treatments | | | | Low/Mod/High |
| Biomarker status | | | | Low/Mod/High |
| Geographic region | | | | Low/Mod/High |

**Overall transitivity**: Plausible / Uncertain / Implausible

### 2c-bis. CNMA Suitability (If Combination Treatments Exist)

> Complete this section only if the network includes combination therapies (e.g., "ACEI+ARB", "Chemo+Immuno"). Skip if all treatments are single-component.

| Criterion | Value | Notes |
|-----------|-------|-------|
| Combination treatments present in network | Yes/No | List: [e.g., ACEI+ARB, Chemo+Immuno] |
| Components identifiable from treatment labels | Yes/No | Can each treatment be decomposed into named components? |
| Additivity assumption clinically plausible | Yes/No/Uncertain | Are component effects likely independent? |
| Disconnected network that CNMA could reconnect | Yes/No | Does standard NMA fail due to disconnection? |
| ≥3 studies involving combination treatments | Yes/No | Sufficient data for component estimation? |

**CNMA recommendation**: Run nma_11_cnma.R / Skip CNMA

**Rationale**: [1-2 sentences on whether CNMA adds value for this network]

---

### 2d. Decision Matrix

| Criterion | Threshold | Actual | Pass? |
|-----------|-----------|--------|-------|
| Comparative study proportion | >70% | [X]% | Y/N |
| Network connected | Yes | | Y/N |
| ≥2 studies per key comparison | Yes | | Y/N |
| Transitivity plausible | Yes/Uncertain | | Y/N |
| Total included studies | ≥10 for NMA | [N] | Y/N |

**Pass count**: [X]/5

### 2e. Confirmed Decision

| Criteria Met | Decision | Action |
|-------------|----------|--------|
| 5/5 | **NMA confirmed** | Proceed with `ma-network-meta-analysis` |
| 4/5 (transitivity uncertain) | **NMA with sensitivity** | NMA + pairwise sensitivity analysis |
| 3/5 | **Downgrade to pairwise** | Use direct comparisons only |
| ≤2/5 or mostly single-arm | **Alternative analysis** | See options below |

**Final decision**: `nma` | `pairwise` | `pooled_proportion` | `narrative`

**Rationale**: [2-3 sentences explaining the confirmation or change]

---

## Alternative Analysis Options (if NMA not feasible)

| Scenario | Recommended Approach |
|----------|---------------------|
| Mostly single-arm, no comparators | Pooled proportion meta-analysis (event rates, response rates) |
| Some comparative + some single-arm | Pairwise MA (comparative subset) + pooled proportions (single-arm) |
| Comparative but disconnected network | Separate pairwise MAs per connected component |
| Comparative but transitivity violated | Pairwise MA + narrative comparison across treatments |
| Sparse network (<2 studies/comparison) | Pairwise MA for well-represented comparisons |
| Sufficient data, transitivity uncertain | NMA with MAIC/STC adjustment as sensitivity analysis |

---

## Change Log

| Date | Stage | Previous | New | Reason |
|------|-------|----------|-----|--------|
| 2026-12-19 | Preliminary | — | `nma_candidate` | Four interventions plus a common placebo comparator, per TOPIC.txt and pico.yaml |
| [date] | Confirmation | `nma_candidate` | [confirmed] | [reason for change or confirmation] |

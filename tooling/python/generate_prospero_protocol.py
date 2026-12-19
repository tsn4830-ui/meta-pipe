#!/usr/bin/env python3
"""Generate a PROSPERO registration draft from a project's 01_protocol/pico.yaml.

The document follows the field order of the PROSPERO registration form. Every field
that the protocol can answer is filled from `pico.yaml`; every field that no protocol
file can know (contact details, dates, funding, conflicts, country, dissemination) is
emitted as a clearly marked `[To be completed]` placeholder, and listed in a summary
at the end of the document so the author can see at a glance what is left to fill.

Schema: `ma-topic-intake/references/pico-template.yaml` is the current layout and the
first place every field is looked up. Protocols written to earlier layouts are still
read: each field has a list of fallback paths (see FIELD PATHS below), so an older
`pico.yaml` fills the same sections it used to. Where a value is genuinely absent the
section says so rather than guessing.

The review question is never composed by gluing prose fragments together. It comes
from `research_question` when the protocol states one; otherwise the PICO parts are
listed as structured bullets under a placeholder, for the author to turn into a
sentence. A wrong sentence is worse than an obvious blank.

Usage:
    uv run tooling/python/generate_prospero_protocol.py \
        --pico projects/<project>/01_protocol/pico.yaml \
        --out projects/<project>/01_protocol/prospero_registration.md
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import Any

import yaml

TODO = "[To be completed]"
ASSIGNED = "[To be assigned by PROSPERO]"
# Footer of every document this script writes; also how --out recognises its own output.
GENERATED_BY = "`tooling/python/generate_prospero_protocol.py`.*"

# Published domain sets of the risk-of-bias tools the pipeline supports, so that a
# protocol naming only `certainty.rob_tool` still fills the risk-of-bias section.
# Kept in step with ma-peer-review/scripts/init_rob2_assessment.py and
# init_robins_i_assessment.py; tools not listed here get the tool name only.
ROB_TOOLS: dict[str, dict[str, Any]] = {
    "rob 2": {
        "label": "Cochrane Risk of Bias 2 (RoB 2) for randomized trials",
        "domains": [
            "Bias arising from the randomization process",
            "Bias due to deviations from intended interventions",
            "Bias due to missing outcome data",
            "Bias in measurement of the outcome",
            "Bias in selection of the reported result",
        ],
        "judgments": "Low / Some concerns / High",
    },
    "robins-i": {
        "label": "ROBINS-I V2 for non-randomized studies of interventions",
        "domains": [
            "Confounding",
            "Selection of participants into the study",
            "Classification of interventions",
            "Deviations from intended interventions",
            "Missing data",
            "Measurement of outcomes",
            "Selection of the reported result",
        ],
        "judgments": "Low / Moderate / Serious / Critical / No information",
    },
    "robins-e": {
        "label": "ROBINS-E for non-randomized studies of exposures",
        "domains": [
            "Confounding",
            "Measurement of the exposure",
            "Selection of participants into the study",
            "Post-exposure interventions",
            "Missing data",
            "Measurement of the outcome",
            "Selection of the reported result",
        ],
        "judgments": "Low / Some concerns / High / Very high",
    },
}

ROB_TOOL_ALIASES = {
    "rob2": "rob 2",
    "rob-2": "rob 2",
    "rob 2.0": "rob 2",
    "cochrane rob 2": "rob 2",
    "risk of bias 2": "rob 2",
    "robins i": "robins-i",
    "robinsi": "robins-i",
    "robins-i v2": "robins-i",
    "robins e": "robins-e",
}


# Where each PICO element lives, in template order then older layouts. The bare key
# (`population:` holding a string, not a mapping) is last: first_scalar() skips the
# mapping form, so listing it costs nothing for protocols on the template.
POPULATION = ("population.description", "population.condition", "population")
INTERVENTION = ("intervention.description", "intervention")
COMPARATOR = (
    "comparison.description",
    "comparator.description",
    "comparison",
    "comparator",
)


# --------------------------------------------------------------------- value access
def dig(data: Any, path: str) -> Any:
    """Walk a dotted path through nested mappings. Missing key -> None."""
    node = data
    for key in path.split("."):
        if not isinstance(node, dict):
            return None
        node = node.get(key)
    return node


def is_empty(value: Any) -> bool:
    """True for None, blank/placeholder strings, and empty containers."""
    if value is None:
        return True
    if isinstance(value, str):
        stripped = value.strip()
        return not stripped or stripped.upper() in {"TBD", "TBA", "N/A", "NA"}
    if isinstance(value, (list, tuple, dict, set)):
        return not value
    return False


def first(data: Any, *paths: str) -> Any:
    """First non-empty value among the given dotted paths."""
    for path in paths:
        value = dig(data, path)
        if not is_empty(value):
            return value
    return None


def first_scalar(data: Any, *paths: str) -> Any:
    """First non-empty value that is not a mapping.

    A fallback path often names the parent of the field wanted (`funding.source`, then
    `funding`), and in a protocol that fills a sibling key instead the parent resolves
    to a whole mapping. Rendering that would print the raw dict into the document, so a
    mapping is skipped and the next path tried.
    """
    for path in paths:
        value = dig(data, path)
        if not is_empty(value) and not isinstance(value, dict):
            return value
    return None


def text(data: Any, *paths: str, default: str = TODO) -> str:
    """First non-empty scalar among the paths, as a single-line string."""
    value = first_scalar(data, *paths)
    if value is None:
        return default
    if isinstance(value, (list, tuple)):
        value = "; ".join(str(v).strip() for v in value if not is_empty(v))
    return re.sub(r"\s+", " ", str(value)).strip() or default


def block(data: Any, *paths: str, default: str = TODO) -> str:
    """First non-empty value, keeping paragraph breaks (for prose fields)."""
    value = first_scalar(data, *paths)
    if value is None:
        return default
    return str(value).strip() or default


def bullets(value: Any, prefix: str = "") -> list[str]:
    """Flatten a string / list / dict-of-lists / list-of-dicts into bullet lines.

    Protocols nest eligibility criteria in different ways: a flat list of strings,
    a mapping of themes to lists (`inclusion_criteria.disease`, `.stage`, ...), or a
    list of `{name: ..., description: ...}` records. All three land as bullets, with
    mapping keys kept as sub-headings so the grouping survives.
    """
    lines: list[str] = []
    if is_empty(value):
        return lines
    if isinstance(value, str):
        lines.append(f"{prefix}- {value.strip()}")
    elif isinstance(value, (list, tuple)):
        for item in value:
            if isinstance(item, dict):
                lines.extend(_dict_bullet(item, prefix))
            elif not is_empty(item):
                lines.append(f"{prefix}- {str(item).strip()}")
    elif isinstance(value, dict):
        for key, sub in value.items():
            if is_empty(sub):
                continue
            if isinstance(sub, (list, tuple, dict)):
                lines.append(f"{prefix}- **{humanize(key)}**")
                lines.extend(bullets(sub, prefix + "  "))
            else:
                lines.append(f"{prefix}- **{humanize(key)}**: {str(sub).strip()}")
    return lines


def _dict_bullet(item: dict, prefix: str) -> list[str]:
    """Render one list-of-dicts entry: a headline plus its remaining fields."""
    head = next(
        (item[k] for k in ("name", "title", "label", "trial_name") if not is_empty(item.get(k))),
        None,
    )
    rest = {k: v for k, v in item.items() if k not in {"name", "title", "label", "trial_name"}}
    if head is None:
        return bullets(rest, prefix)
    lines = [f"{prefix}- **{str(head).strip()}**"]
    for key, value in rest.items():
        if is_empty(value):
            continue
        if isinstance(value, (list, tuple, dict)):
            lines.append(f"{prefix}  - {humanize(key)}:")
            lines.extend(bullets(value, prefix + "    "))
        else:
            lines.append(f"{prefix}  - {humanize(key)}: {str(value).strip()}")
    return lines


def humanize(key: str) -> str:
    return str(key).replace("_", " ").strip().capitalize()


def flat(value: Any) -> list[str]:
    """Every scalar in a nested structure, as a flat list of strings."""
    out: list[str] = []
    if is_empty(value):
        return out
    if isinstance(value, (list, tuple)):
        for item in value:
            out.extend(flat(item))
    elif isinstance(value, dict):
        for item in value.values():
            out.extend(flat(item))
    else:
        out.append(str(value).strip())
    return out


def names(value: Any) -> list[str]:
    """Labels only, from entries that may be strings or `{name: ..., url: ...}` records.

    Database and registry lists carry a `platform:` or `url:` alongside the name; a
    plain flatten would print those as if they were databases of their own.
    """
    if is_empty(value):
        return []
    if isinstance(value, dict):
        label = next(
            (value[k] for k in ("name", "title", "label") if not is_empty(value.get(k))), None
        )
        if label is not None:
            return [str(label).strip()]
        return [n for sub in value.values() for n in names(sub)]
    if isinstance(value, (list, tuple)):
        return [n for item in value for n in names(item)]
    return [str(value).strip()]


def as_records(value: Any) -> list[dict]:
    """Outcome/subgroup blocks as a list of mappings, however they are nested.

    Accepts a list of mappings, a mapping of category -> list (the `outcomes.secondary`
    `survival:` / `safety:` grouping), or a list of bare strings.
    """
    records: list[dict] = []
    if is_empty(value):
        return records
    if isinstance(value, dict):
        for key, sub in value.items():
            for rec in as_records(sub):
                rec.setdefault("category", humanize(key))
                records.append(rec)
    elif isinstance(value, (list, tuple)):
        for item in value:
            if isinstance(item, dict):
                records.append(dict(item))
            elif isinstance(item, (list, tuple)):
                records.extend(as_records(item))
            elif not is_empty(item):
                records.append({"name": str(item).strip()})
    elif isinstance(value, str):
        records.append({"name": value.strip()})
    return records


# ------------------------------------------------------------------- doc assembly
class Doc:
    """Markdown accumulator that remembers which sections were left to the author."""

    def __init__(self) -> None:
        self.lines: list[str] = []
        self.todo: list[str] = []
        self._section = ""

    def section(self, number: int, title: str) -> None:
        self._section = f"{number}. {title}"
        self.lines += ["---", "", f"## {self._section}", ""]

    def add(self, *lines: str) -> None:
        self.lines.extend(lines)

    def para(self, value: str) -> None:
        self.add(value, "")
        if TODO in value or ASSIGNED in value:
            self.note_todo()

    def field(self, label: str, value: str) -> None:
        self.add(f"**{label}**: {value}", "")
        if TODO in value or ASSIGNED in value:
            self.note_todo()

    def items(self, lines: list[str], empty: str) -> None:
        """Bullet list, or a marked placeholder when the protocol has nothing."""
        if lines:
            while lines and not lines[-1].strip():
                lines = lines[:-1]
            self.add(*lines, "")
        else:
            self.add(f"{TODO} — {empty}", "")
            self.note_todo()

    def note_todo(self) -> None:
        if self._section and self._section not in self.todo:
            self.todo.append(self._section)

    def render(self) -> str:
        return "\n".join(self.lines)


# ------------------------------------------------------------------------ sections
def review_question(doc: Doc, pico: dict) -> None:
    """Section 14. A stated question, or the PICO parts under a placeholder.

    Never glued together from `population.description` + `intervention.description`:
    those are full sentences, and concatenating them produces an ungrammatical,
    duplicated line that has to be rewritten by hand anyway.
    """
    stated = block(
        pico,
        "research_question",
        "metadata.research_question",
        "meta.research_question",
        "review_question",
        default="",
    )
    if stated:
        doc.para(stated)
        return

    doc.add(
        f"{TODO} — state the review question as one sentence. "
        "The protocol records these PICO elements to build it from:",
        "",
    )
    doc.note_todo()
    parts = [
        ("Population", text(pico, *POPULATION, default="")),
        ("Intervention", text(pico, *INTERVENTION, default="")),
        ("Comparator", text(pico, *COMPARATOR, default="")),
        (
            "Outcomes",
            ", ".join(
                str(rec.get("name", "")).strip()
                for rec in as_records(first(pico, "outcomes.primary"))
                if not is_empty(rec.get("name"))
            ),
        ),
    ]
    for label, value in parts:
        doc.add(f"- **{label}**: {value or TODO}")
    doc.add("")


def searches(doc: Doc, pico: dict) -> None:
    """Section 15. Databases, registries, grey literature, dates, language."""
    dbs = names(
        first(
            pico,
            "search.databases.primary",
            "search_strategy.databases",
            "search.databases",
            "databases",
        )
    )
    if dbs:
        doc.field("Databases", ", ".join(dbs))
    else:
        doc.field(
            "Databases",
            f"{TODO} — PubMed and Scopus are the pipeline's mandatory minimum; "
            "add Embase and Cochrane CENTRAL if they will be searched",
        )

    registries = names(first(pico, "search.databases.trial_registries", "search.trial_registries"))
    if registries:
        doc.field("Trial registries", ", ".join(registries))
    grey = names(first(pico, "search.databases.grey_literature", "search.grey_literature"))
    if grey:
        doc.field("Grey literature", ", ".join(grey))

    date_from = text(pico, "search.date_range.from", "date_limits.from", "date_range.start", default="")
    date_to = text(pico, "search.date_range.to", "date_limits.to", "date_range.end", default="")
    stated_dates = text(pico, "date_limits", "date_range", default="")
    timeframe = text(pico, "setting.timeframe", default="")
    if date_from or date_to:
        doc.field("Date limits", f"{date_from or TODO} to {date_to or 'present'}")
    elif stated_dates or timeframe:
        doc.field("Date limits", stated_dates or timeframe)
    else:
        doc.field("Date limits", f"{TODO} — give the start date and end date of the search")

    doc.field(
        "Language restrictions",
        text(pico, "search.language.restriction", "language", "languages", default="None"),
    )
    geography = text(pico, "setting.geography", default="")
    if geography:
        doc.field("Geographic scope", geography)


def participants(doc: Doc, pico: dict) -> None:
    """Section 18. Population description plus inclusion / exclusion criteria."""
    doc.para(block(pico, *POPULATION, default=TODO))
    stated = [
        f"- **{label}**: {value}"
        for label, value in (
            ("Age range", text(pico, "population.age_range", default="")),
            ("Condition", text(pico, "population.condition", default="")),
            ("Setting", text(pico, "setting.geography", default="")),
        )
        if value
    ]
    if stated:
        doc.add(*stated, "")

    for label, paths, empty in (
        (
            "Inclusion criteria",
            ("population.inclusion_criteria", "population.include", "eligibility.inclusion"),
            (
                "copy the participant inclusion criteria from `01_protocol/eligibility.md`, "
                "or list them in `pico.yaml` under `population.inclusion_criteria`"
            ),
        ),
        (
            "Exclusion criteria",
            ("population.exclusion_criteria", "population.exclude", "eligibility.exclusion"),
            (
                "copy the participant exclusion criteria from `01_protocol/eligibility.md`, "
                "or list them in `pico.yaml` under `population.exclusion_criteria`"
            ),
        ),
    ):
        doc.add(f"### {label}", "")
        doc.items(bullets(first(pico, *paths)), empty)


def interventions(doc: Doc, pico: dict) -> None:
    """Section 19. Intervention description plus agents / regimens / categories."""
    doc.para(block(pico, *INTERVENTION, default=TODO))
    detail: list[str] = []
    for path in (
        "intervention.treatment_categories",
        "intervention.immunotherapy.agents",
        "intervention.agents",
        "intervention.regimens",
        "intervention.chemotherapy.regimens",
        "intervention.terms",
    ):
        detail.extend(bullets(dig(pico, path)))
    if detail:
        doc.add("**Detail recorded in the protocol:**", "", *detail, "")


def comparators(doc: Doc, pico: dict) -> None:
    """Section 20. Comparator description plus the network reference, if any."""
    doc.para(block(pico, *COMPARATOR, default=TODO))
    detail: list[str] = []
    for path in (
        "comparator.control_type",
        "comparator.direct_comparisons",
        "comparator.standard_of_care",
        "comparison.terms",
        "comparator.terms",
    ):
        detail.extend(bullets(dig(pico, path)))
    reference = text(pico, "analysis_plan.reference", default="")
    if reference:
        detail.append(f"- **Reference treatment of the network**: {reference}")
    if detail:
        doc.add(*detail, "")


def study_types(doc: Doc, pico: dict) -> None:
    """Section 21. Eligible and excluded study designs."""
    included = bullets(
        first(
            pico,
            "study_types.include",
            "study_design.eligibility.required",
            "study_design.eligible_designs",
            "study_designs",
            "study_design",
        )
    )
    doc.items(included, "list the eligible study designs")
    excluded = bullets(
        first(
            pico,
            "study_types.exclude",
            "study_design.eligibility.excluded",
            "study_design.exclusion_criteria",
        )
    )
    if excluded:
        doc.add("### Excluded study designs", "", *excluded, "")


def mid_phrase(value: Any, source: Any, reason: Any) -> str:
    """How a minimal important difference reads in the document.

    `mid: none` is a decision with a reason behind it, not a value. Printing a bare
    "none" next to "Minimal important difference" reads on a registration form as a
    stated threshold, so the reason is carried with it.
    """
    if is_empty(value):
        return ""
    if str(value).strip().lower() == "none":
        why = reason if not is_empty(reason) else source
        return f"none prespecified{f' — {str(why).strip()}' if not is_empty(why) else ''}"
    return f"{value}{f' ({str(source).strip()})' if not is_empty(source) else ''}"


def outcome_lines(records: list[dict], plan: dict[str, dict]) -> list[str]:
    """One block per outcome, with the analysis_plan measure and MID merged in."""
    lines: list[str] = []
    for rec in records:
        name = str(rec.get("name", "")).strip()
        if not name:
            continue
        heading = f"**{name}**" + (f" _({rec['category']})_" if rec.get("category") else "")
        fields = [
            ("Definition", rec.get("definition") or rec.get("description")),
            ("Type", rec.get("type")),
            ("Timing", rec.get("timing") or rec.get("timepoint")),
            ("Measurement", rec.get("measurement") or rec.get("measure") or rec.get("instrument")),
        ]
        entry = plan.get(name.strip().lower(), {})
        effect = rec.get("effect_measure") or rec.get("unit") or entry.get("measure")
        fields.append(("Effect measure", effect))
        fields.append(
            (
                "Minimal important difference",
                mid_phrase(entry.get("mid"), entry.get("mid_source"), entry.get("mid_reason")),
            )
        )
        detail: list[str] = []
        for label, value in fields:
            if is_empty(value):
                continue
            if isinstance(value, (list, tuple, dict)):
                detail.append(f"- {label}:")
                detail.extend(bullets(value, "  "))
            else:
                detail.append(f"- {label}: {str(value).strip()}")
        if detail:
            lines += [heading, "", *detail, ""]
        else:
            # A protocol that names an outcome and nothing else: one bullet, not a
            # heading over an empty block.
            lines.append(f"- {heading}")
    if lines and lines[-1].startswith("- **"):
        lines.append("")
    return lines


def plan_outcomes(pico: dict) -> dict[str, dict]:
    """analysis_plan.outcomes keyed by lower-cased name, for merging into §22-23."""
    entries: dict[str, dict] = {}
    for rec in as_records(dig(pico, "analysis_plan.outcomes")):
        name = str(rec.get("name", "")).strip().lower()
        if name:
            entries[name] = rec
    return entries


def estimand(doc: Doc, pico: dict) -> None:
    """The prespecified estimand, appended to the primary-outcome section."""
    est = dig(pico, "estimand")
    if not isinstance(est, dict) or is_empty(est):
        return
    rows = [
        ("Target population", est.get("target_population")),
        ("Summary measure", est.get("summary_measure") or est.get("effect_measure")),
        ("Intercurrent events (ICH E9(R1))", est.get("intercurrent_events")),
        ("Scale of interpretation", est.get("scale_of_interpretation")),
    ]
    mid = est.get("mid")
    if isinstance(mid, dict):
        rows.append(
            (
                "Minimal important difference",
                mid_phrase(
                    mid.get("value"),
                    mid.get("source"),
                    mid.get("mid_reason") or mid.get("reason") or est.get("mid_reason"),
                ),
            )
        )
    stated = [f"- {label}: {str(value).strip()}" for label, value in rows if not is_empty(value)]
    if stated:
        doc.add("**Prespecified estimand:**", "", *stated, "")


def risk_of_bias(doc: Doc, pico: dict) -> None:
    """Section 26. Tool, domains, judgment categories, ROB-ME, review process."""
    tool = text(pico, "certainty.rob_tool", "risk_of_bias.tool", "rob.tool", default="")
    known = ROB_TOOLS.get(normalize_tool(tool)) if tool else None
    doc.field("Tool", (known or {}).get("label", tool) if tool else f"{TODO} — name the risk-of-bias tool (e.g. RoB 2, ROBINS-I V2)")

    domains = bullets(first(pico, "risk_of_bias.domains", "rob.domains"))
    if not domains and known:
        domains = [f"- {d}" for d in known["domains"]]
    doc.add("**Domains assessed:**", "")
    doc.items(domains, "list the domains of the named tool")

    judgments = text(
        pico,
        "risk_of_bias.judgement.categories",
        "risk_of_bias.assessment_levels",
        default="",
    ) or (known or {}).get("judgments", "")
    if judgments:
        doc.field("Judgment categories", judgments)

    rob_me = dig(pico, "certainty.rob_me")
    if rob_me is True:
        doc.field(
            "Missing evidence",
            "ROB-ME (ROB-MEN for the network) will be used to assess risk of bias "
            "due to missing evidence across studies",
        )
    elif rob_me is False:
        doc.field("Missing evidence", "ROB-ME not applied")

    process = flat(first(pico, "risk_of_bias.process", "risk_of_bias.reviewers", "rob.reviewers"))
    doc.add(
        "**Process**: "
        + (
            "; ".join(process)
            if process
            else "Two reviewers will assess each study independently; disagreements "
            "will be resolved by consensus or a third reviewer"
        ),
        "",
    )


def normalize_tool(tool: str) -> str:
    key = re.sub(r"\s+", " ", tool.strip().lower())
    key = re.split(r"[(,]", key)[0].strip()
    key = ROB_TOOL_ALIASES.get(key, key)
    if key in ROB_TOOLS:
        return key
    for candidate in ROB_TOOLS:
        if candidate in key:
            return candidate
    return key


def synthesis(doc: Doc, pico: dict) -> None:
    """Section 28. Analysis type, model, heterogeneity, time points, software."""
    kind = text(pico, "analysis_type.confirmed", "analysis_type.preliminary", default="")
    labels = {
        "nma": "Network meta-analysis",
        "nma_candidate": "Network meta-analysis (candidate; to be confirmed after screening)",
        "pairwise": "Pairwise meta-analysis",
        "pooled_proportion": "Pooled proportions (single-arm synthesis)",
        "narrative": "Narrative synthesis",
    }
    if kind:
        doc.field("Analysis type", labels.get(kind.strip().lower(), kind))
        rationale = text(pico, "analysis_type.rationale", default="")
        if rationale:
            doc.field("Rationale", rationale)
    else:
        doc.field("Analysis type", f"{TODO} — pairwise, network, pooled proportion or narrative")

    reference = text(pico, "analysis_plan.reference", default="")
    if reference:
        doc.field("Reference treatment", reference)

    measures = [
        f"- {rec.get('name')}: {rec.get('measure')}"
        for rec in as_records(dig(pico, "analysis_plan.outcomes"))
        if not is_empty(rec.get("name")) and not is_empty(rec.get("measure"))
    ]
    if measures:
        doc.add("**Effect measures:**", "", *measures, "")

    model = text(
        pico,
        "statistics.meta_analysis_model.primary",
        "data_synthesis.primary_analysis",
        "data_synthesis.statistical_methods.approach",
        default="",
    )
    if model:
        doc.field("Model", model)

    het = flat(
        first(
            pico,
            "statistics.heterogeneity.measures",
            "data_synthesis.heterogeneity.measures",
        )
    )
    if het:
        doc.field("Heterogeneity", ", ".join(het))

    bias = flat(first(pico, "statistics.publication_bias.methods"))
    if bias:
        doc.field("Small-study effects", ", ".join(bias))

    timepoints(doc, pico)
    network_shape(doc, pico)

    software = text(
        pico, "analysis_plan.software", "statistics.software.primary", default=""
    )
    doc.field(
        "Software",
        software or f"{TODO} — name the packages used (exact versions go in the Methods)",
    )

    harms = flat(dig(pico, "analysis_plan.harms_outcomes"))
    if harms and not (len(harms) == 1 and harms[0].strip().lower() == "none"):
        doc.field("Harms reported", "; ".join(harms))
    elif harms:
        reason = text(pico, "analysis_plan.harms_reason", default="")
        doc.field("Harms reported", f"none{f' — {reason}' if reason else ''}")

    restrictions = flat(dig(pico, "analysis_plan.restrictions"))
    if restrictions:
        doc.field(
            "Restricted populations tracked",
            "; ".join(restrictions) + " (study-level columns, reported as applicability limits)",
        )

    sens = bullets(first(pico, "sensitivity_analyses", "data_synthesis.sensitivity_analyses"))
    if sens:
        doc.add("**Sensitivity analyses:**", "", *sens, "")


def network_shape(doc: Doc, pico: dict) -> None:
    """A network's known geometry, reported under section 27.

    A star network has no closed loops, so inconsistency cannot be tested at all. That
    is a structural limit on what the review can conclude, and PROSPERO is where it is
    declared rather than disclosed later in the manuscript, so it must survive a
    regeneration of the draft.
    """
    shape = dig(pico, "network_shape")
    if not isinstance(shape, dict) or is_empty(shape):
        return
    geometry = text(pico, "network_shape.geometry", default="")
    head_to_head = text(pico, "network_shape.head_to_head_trials_expected", default="")
    note = block(pico, "network_shape.note", default="")
    doc.add("**Expected network geometry:**", "")
    if geometry:
        line = f"- Geometry: {geometry}"
        if geometry.strip().lower() == "star":
            line += (
                " — no closed loops, so statistical inconsistency (node-splitting, "
                "design-by-treatment interaction) cannot be assessed"
            )
        doc.add(line)
    if head_to_head:
        doc.add(f"- Head-to-head trials expected: {head_to_head}")
    doc.add("")
    if note:
        doc.add(note, "")


def timepoints(doc: Doc, pico: dict) -> None:
    """The time-point selection rule from the methods contract."""
    tp = dig(pico, "analysis_plan.timepoints")
    if not isinstance(tp, dict) or is_empty(tp):
        return
    if tp.get("applicable", True) is False:
        reason = text(pico, "analysis_plan.timepoints.reason", default="")
        doc.field("Time points", f"single assessment{f' — {reason}' if reason else ''}")
        return
    windows = flat(tp.get("windows"))
    rule = text(pico, "analysis_plan.timepoints.rule", default="closest")
    doc.field(
        "Time points",
        (f"windows {', '.join(windows)} (weeks); " if windows else "")
        + f"the {rule} assessment to each window target is analysed",
    )
    alt = flat(tp.get("sensitivity_rules"))
    if alt:
        doc.field("Time-point sensitivity", f"repeated with the {', '.join(alt)} rule")


def subgroups(doc: Doc, pico: dict) -> None:
    """Section 29. Effect modifiers from the estimand plus planned subgroups."""
    lines = bullets(
        first(
            pico,
            "subgroup_analyses",
            "subgroups.planned",
            "subgroups",
            "data_synthesis.subgroup_analyses",
        )
    )
    modifiers = flat(dig(pico, "estimand.pre_specified_effect_modifiers"))
    if modifiers:
        lines = [
            "**Prespecified effect modifiers** (exchangeability plot and meta-regression):",
            "",
            *[f"- {m}" for m in modifiers],
            "",
        ] + (["**Planned subgroup analyses:**", ""] + lines if lines else [])
    doc.items(lines, "list the subgroups or state that none are planned")


def certainty(doc: Doc, pico: dict) -> None:
    """Certainty of evidence, reported under section 27 (strategy for data synthesis)."""
    doc.add("### Certainty of evidence", "")
    framework = text(pico, "certainty.framework", "grade.tool", "grade_assessment.tool", default="")
    if not framework and not is_empty(first(pico, "grade", "grade_assessment")):
        # An older protocol carries a `grade:` block with its domains and certainty
        # levels but never names the framework; the block itself is the answer.
        framework = "GRADE"
    doc.field(
        "Framework",
        framework or f"{TODO} — e.g. Core GRADE (BMJ 2025), GRADE, or CINeMA for a network",
    )
    nma_conclusions = text(pico, "certainty.nma_conclusions", default="")
    if nma_conclusions:
        doc.field(
            "Network conclusions",
            f"{nma_conclusions} — treatments are grouped into categories against the "
            "reference, not ranked by SUCRA alone",
        )
    domains = bullets(first(pico, "grade.domains", "grade_assessment.domains"))
    if domains:
        doc.add("**Domains:**", "", *domains, "")
    levels = flat(first(pico, "grade.certainty_levels", "grade_assessment.certainty_levels"))
    if levels:
        doc.add("**Certainty levels:**", "", *[f"- {level}" for level in levels], "")


def registration(doc: Doc, pico: dict) -> None:
    """Section 32. Prospective registration recorded in the protocol."""
    status = text(pico, "registration.status", default="")
    registry = text(pico, "registration.registry", default="")
    reg_id = text(
        pico, "registration.id", "metadata.prospero_id", "meta.prospero_id", default=""
    )
    date = text(pico, "registration.date", "metadata.registration_date", default="")
    if not any((status, registry, reg_id, date)):
        doc.para(f"{TODO} — this registration")
        return
    for label, value in (
        ("Status", status),
        ("Registry", registry),
        ("Registration ID", reg_id or ASSIGNED),
        ("Registration date", date or ASSIGNED),
    ):
        if value:
            doc.field(label, value)


def build_prospero(pico: dict) -> str:
    """Render the whole registration draft from a parsed pico.yaml."""
    if not isinstance(pico, dict):
        pico = {}
    doc = Doc()
    title = text(pico, "metadata.title", "meta.title", "title", default=TODO)
    plan = plan_outcomes(pico)

    doc.add(
        "# PROSPERO Registration Draft",
        "",
        f"**Registration number**: {ASSIGNED}  ",
        f"**Registration date**: {ASSIGNED}  ",
        "**Protocol version**: "
        + text(pico, "metadata.version", "meta.version", default=TODO)
        + "  ",
        "**Protocol date**: "
        + text(pico, "metadata.protocol_date", "meta.date_created", "metadata.last_updated", default=TODO),
        "",
        "Generated from `01_protocol/pico.yaml`. Every field the protocol answers is "
        f"filled from it; the rest are marked `{TODO}` and listed in a summary at the "
        "end. Review the whole document before submitting it to PROSPERO.",
        "",
    )

    doc.section(1, "Review title")
    doc.para(title)

    doc.section(2, "Original language title")
    doc.para(
        text(pico, "metadata.title_chinese", "metadata.original_language_title", default="")
        or title
    )

    doc.section(3, "Anticipated or actual start date")
    doc.para(
        text(
            pico,
            "timeline.start_date",
            "metadata.protocol_date",
            "meta.date_created",
            default=TODO,
        )
    )

    doc.section(4, "Anticipated completion date")
    completion = text(
        pico, "timeline.expected_submission_date", "timeline.completion_date", default=""
    )
    duration = text(pico, "timeline.total_duration", default="")
    doc.para(
        f"{completion}{f' ({duration})' if duration else ''}"
        if completion
        else (duration or TODO)
    )

    doc.section(5, "Stage of review at time of registration")
    doc.add(
        "- [ ] Preliminary searches",
        "- [ ] Piloting of the study selection process",
        "- [ ] Formal screening of search results against eligibility criteria",
        "- [ ] Data extraction",
        "- [ ] Risk of bias (quality) assessment",
        "- [ ] Data analysis",
        "",
        f"{TODO} — tick the stages already done at the time of registration.",
        "",
    )
    doc.note_todo()

    doc.section(6, "Named contact")
    doc.para(text(pico, "contact.lead_investigator", "contact.name", default=TODO))

    doc.section(7, "Named contact email")
    doc.para(text(pico, "contact.email", default=TODO))

    doc.section(8, "Named contact address")
    doc.para(text(pico, "contact.address", default=TODO))

    doc.section(9, "Named contact affiliation")
    doc.para(text(pico, "contact.affiliation", default=TODO))

    doc.section(10, "Review team members and their affiliations")
    team = bullets(first(pico, "team.members", "contact.team_members"))
    if team:
        doc.add(*team, "")
    else:
        roles = flat(dig(pico, "team.roles"))
        doc.add("| Name | Affiliation | Role |", "|------|-------------|------|")
        for role in roles or ["Lead investigator"]:
            doc.add(f"| {TODO} | {TODO} | {role} |")
        doc.add("")
        doc.note_todo()

    doc.section(11, "Funding sources/sponsors")
    doc.para(text(pico, "funding.source", "funding", default=TODO))

    doc.section(12, "Conflicts of interest")
    doc.para(
        text(pico, "funding.conflicts_of_interest", "conflicts_of_interest", default=TODO)
    )

    doc.section(13, "Collaborators")
    doc.para(text(pico, "team.collaborators", "collaborators", default=TODO))

    doc.section(14, "Review question")
    review_question(doc, pico)

    doc.section(15, "Searches")
    searches(doc, pico)

    doc.section(16, "URL to search strategy")
    doc.para(
        "The full, database-specific strategies are in `02_search/` and will be "
        "supplied as a supplementary file."
    )

    doc.section(17, "Condition or domain being studied")
    doc.para(
        block(pico, "population.condition", "population.description", "population", default=TODO)
    )

    doc.section(18, "Participants/population")
    participants(doc, pico)

    doc.section(19, "Intervention(s), exposure(s)")
    interventions(doc, pico)

    doc.section(20, "Comparator(s)/control")
    comparators(doc, pico)

    doc.section(21, "Types of study to be included")
    study_types(doc, pico)

    doc.section(22, "Context")
    doc.para(
        block(
            pico,
            "differentiation.our_approach.rationale",
            "context",
            default=f"{TODO} — the setting and the gap this review fills",
        )
    )

    doc.section(23, "Main outcome(s)")
    primary = outcome_lines(as_records(first(pico, "outcomes.primary")), plan)
    doc.items(primary, "list the primary outcome(s) with definition and effect measure")
    estimand(doc, pico)

    doc.section(24, "Additional outcome(s)")
    secondary = outcome_lines(as_records(first(pico, "outcomes.secondary")), plan)
    doc.items(secondary, "list the secondary outcomes, or state that there are none")

    doc.section(25, "Data extraction (selection and coding)")
    doc.para(
        "Records will be screened on title and abstract by two reviewers "
        "independently, then on full text against the eligibility criteria above, "
        "with agreement reported as Cohen's kappa. Data will be extracted "
        "independently by two reviewers onto a piloted form, and disagreements "
        "resolved by consensus or a third reviewer."
    )

    doc.section(26, "Risk of bias (quality) assessment")
    risk_of_bias(doc, pico)

    doc.section(27, "Strategy for data synthesis")
    synthesis(doc, pico)
    certainty(doc, pico)

    doc.section(28, "Analysis of subgroups or subsets")
    subgroups(doc, pico)

    doc.section(29, "Type and method of review")
    doc.para(
        text(
            pico,
            "metadata.study_type",
            "meta.study_type",
            default="Systematic review and meta-analysis of intervention studies",
        )
    )

    doc.section(30, "Language")
    doc.para(text(pico, "search.language.restriction", "language", default="English"))

    doc.section(31, "Country")
    doc.para(text(pico, "contact.country", default=TODO))

    doc.section(32, "Other registration details")
    registration(doc, pico)

    doc.section(33, "Reference/URL for published protocol")
    doc.para(text(pico, "metadata.protocol_url", default=TODO))

    doc.section(34, "Dissemination plans")
    doc.para(text(pico, "dissemination", default=TODO))

    doc.section(35, "Keywords")
    keywords = flat(first(pico, "metadata.keywords", "keywords"))
    doc.para(", ".join(keywords) if keywords else TODO)

    doc.section(36, "Details of existing reviews of same topic")
    existing = bullets(first(pico, "differentiation.competitor", "existing_reviews"))
    doc.items(
        existing,
        "list any overlapping review found by the competitor scan "
        "(`01_protocol/competitor-scan/report.md`), or state that none was found",
    )

    doc.section(37, "Current review status")
    status = text(pico, "registration.status", default="")
    doc.para(f"Protocol registration: {status}" if status else TODO)

    doc.section(38, "Any additional information")
    guidelines = flat(first(pico, "reporting.guidelines", "reporting_guidelines"))
    kind = text(pico, "analysis_type.confirmed", "analysis_type.preliminary", default="")
    doc.field(
        "Reporting guideline",
        ", ".join(guidelines)
        if guidelines
        else "PRISMA 2020" + (" and PRISMA-NMA" if "nma" in kind.lower() else ""),
    )

    doc.section(39, "Details of final report/publication")
    doc.para(TODO)

    doc.add("---", "")
    if doc.todo:
        doc.add(
            "## Placeholders still to be filled",
            "",
            f"These sections carry a `{TODO}` or `{ASSIGNED}` marker, either because no "
            "protocol file can supply them (contact, dates, funding, conflicts, country, "
            "dissemination) or because `pico.yaml` does not yet record the field:",
            "",
            *[f"- {item}" for item in doc.todo],
            "",
        )
    else:
        doc.add(
            "Every section was filled from the protocol. Review the wording before submitting.",
            "",
        )
    doc.add(f"*Generated from `01_protocol/pico.yaml` by {GENERATED_BY}", "")
    return doc.render()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate a PROSPERO registration document from pico.yaml."
    )
    parser.add_argument("--pico", required=True, help="Path to pico.yaml")
    parser.add_argument(
        "--out",
        required=True,
        help="Output markdown path (e.g., 01_protocol/prospero_registration.md)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite the output even if it was not written by this script",
    )
    args = parser.parse_args()

    pico_path = Path(args.pico)
    if not pico_path.exists():
        raise SystemExit(f"pico.yaml not found: {pico_path}")

    pico = yaml.safe_load(pico_path.read_text(encoding="utf-8"))
    doc = build_prospero(pico if isinstance(pico, dict) else {})

    out_path = Path(args.out)
    # Re-running over an earlier draft is the normal case; a registration someone wrote
    # or finished by hand is not, and the author's work would be lost without warning.
    if out_path.exists() and not args.force:
        existing = out_path.read_text(encoding="utf-8", errors="replace")
        if GENERATED_BY not in existing:
            raise SystemExit(
                f"{out_path} exists and was not written by this script — it looks "
                "hand-written or hand-finished, and would be overwritten.\n"
                "Write the draft elsewhere with --out, or pass --force to replace it."
            )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(doc, encoding="utf-8")

    remaining = doc.count(TODO)
    print(f"PROSPERO registration draft written to {out_path}")
    if remaining:
        print(f"{remaining} field(s) marked {TODO} — see the summary at the end of the document")


if __name__ == "__main__":
    main()

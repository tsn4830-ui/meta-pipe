"""Tests for generate_prospero_protocol.py.

The generator's field mapping drifted out of step with the pico.yaml layout that
ma-topic-intake produces, so a current protocol rendered a nearly empty skeleton.
These tests pin the mapping to the template: `fixtures/protocol/pico_template.yaml`
is a protocol written to `ma-topic-intake/references/pico-template.yaml`, and the key
sections must come out filled. They also pin the two rules that made the old output
unusable: no "TBD" where the file has data, and no review question glued together
from prose fragments.
"""

from __future__ import annotations

import importlib.util
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[3]
SCRIPT = REPO / "tooling" / "python" / "generate_prospero_protocol.py"
TEMPLATE = REPO / "ma-topic-intake" / "references" / "pico-template.yaml"
FIXTURE = Path(__file__).parent / "fixtures" / "protocol" / "pico_template.yaml"


def _load():
    spec = importlib.util.spec_from_file_location("generate_prospero_protocol", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


gpp = _load()


@pytest.fixture(scope="module")
def pico() -> dict:
    return yaml.safe_load(FIXTURE.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def doc(pico: dict) -> str:
    return gpp.build_prospero(pico)


def section(doc: str, number: int) -> str:
    """The body of one numbered section, without its heading."""
    match = re.search(
        rf"^## {number}\. .*?$(.*?)(?=^---$\n\n^## |\Z)", doc, re.M | re.S
    )
    assert match, f"section {number} missing from the document"
    return match.group(1).strip()


# ------------------------------------------------------------------ the fixture
def test_fixture_only_uses_keys_the_template_defines(pico):
    """The fixture must stay a faithful instance of the current template."""
    template = yaml.safe_load(TEMPLATE.read_text(encoding="utf-8"))
    extra = set(pico) - set(template)
    assert not extra, f"fixture uses top-level keys the template does not define: {extra}"


# ------------------------------------- every section the protocol can fill is filled
FILLED_SECTIONS = {
    1: "Review title",
    14: "Review question",
    17: "Condition or domain",
    18: "Participants/population",
    19: "Intervention(s)",
    20: "Comparator(s)",
    21: "Types of study",
    23: "Main outcome(s)",
    24: "Additional outcome(s)",
    26: "Risk of bias",
    27: "Strategy for data synthesis",
    28: "Analysis of subgroups",
}


@pytest.mark.parametrize("number", sorted(FILLED_SECTIONS))
def test_protocol_backed_sections_are_filled(doc, number):
    """A section the protocol answers carries content, not a placeholder."""
    body = section(doc, number)
    assert body, f"section {number} ({FILLED_SECTIONS[number]}) is empty"
    assert gpp.TODO not in body.splitlines()[0], (
        f"section {number} ({FILLED_SECTIONS[number]}) opens with a placeholder "
        f"although pico.yaml carries the data:\n{body[:200]}"
    )


def test_no_bare_tbd_anywhere(doc):
    """The old script emitted bare `TBD`; placeholders are now marked and explained."""
    assert not re.search(r"\bTBD\b", doc)


def test_header_and_sections_follow_the_prospero_form(doc):
    numbers = [int(n) for n in re.findall(r"^## (\d+)\. ", doc, re.M)]
    assert numbers == list(range(1, 40)), "sections must run 1-39 in order"


# ------------------------------------------------------------- the review question
def test_review_question_is_the_stated_sentence(doc, pico):
    """§14 copies `metadata.research_question` verbatim."""
    assert section(doc, 14) == pico["metadata"]["research_question"].strip()


def test_review_question_is_never_glued_from_prose(pico):
    """The old frame spliced lower-cased descriptions into one broken sentence.

    Checked on both paths: with a stated question and without one. The fixture has no
    `comparator:` key (the template calls it `comparison:`), which is what produced the
    old output's stray "vs tbd".
    """
    stated = section(gpp.build_prospero(pico), 14)
    blank = section(gpp.build_prospero({k: v for k, v in pico.items() if k != "metadata"}), 14)
    for question in (stated, blank):
        assert "comparative efficacy and safety of" not in question
        assert "vs tbd" not in question.lower()
        # the intervention description ends in a word the old frame lower-cased away
        assert "levothyroxine started during pregnancy, at any dose," not in question.lower()


def test_review_question_falls_back_to_a_marked_placeholder(pico):
    """With no stated question, §14 is an obvious blank plus the PICO parts."""
    stripped = {k: v for k, v in pico.items() if k != "metadata"}
    body = section(gpp.build_prospero(stripped), 14)
    assert gpp.TODO in body
    assert "state the review question as one sentence" in body
    # the raw material is listed for the author, as bullets, not as a sentence
    assert f"- **Intervention**: {stripped['intervention']['description']}" in body
    assert not re.search(r"what is the comparative", body)


# ------------------------------------------- sections added with the newer template
def test_certainty_populates_risk_of_bias(doc):
    """`certainty.rob_tool` and `certainty.rob_me` fill §26, not `risk_of_bias.tool`."""
    body = section(doc, 26)
    assert "RoB 2" in body
    assert "Bias arising from the randomization process" in body
    assert "Bias in selection of the reported result" in body
    assert "ROB-ME" in body
    assert "Low / Some concerns / High" in body


def test_rob_tool_alone_still_fills_the_domains(pico):
    """A protocol naming only the tool gets that tool's published domain set."""
    only_tool = dict(pico, certainty={"rob_tool": "ROBINS-I V2"})
    body = section(gpp.build_prospero(only_tool), 26)
    assert "ROBINS-I V2 for non-randomized studies of interventions" in body
    assert "Confounding" in body
    assert "Low / Moderate / Serious / Critical / No information" in body


def test_unknown_rob_tool_is_named_without_inventing_domains(pico):
    unknown = dict(pico, certainty={"rob_tool": "QUADAS-3"})
    body = section(gpp.build_prospero(unknown), 26)
    assert "QUADAS-3" in body
    assert "list the domains of the named tool" in body


def test_analysis_plan_populates_the_synthesis_section(doc):
    body = section(doc, 27)
    assert "Network meta-analysis" in body
    assert "**Reference treatment**: placebo" in body
    assert "preterm birth before 37 weeks: RR" in body
    assert "short:0-13:13" in body and "closest" in body
    assert "repeated with the earliest rule" in body
    assert "gemtc 1.0-2" in body
    assert "maternal hyperthyroidism" in body
    assert "tpoab_positive_only" in body
    assert "Core GRADE" in body
    assert "minimally contextualised" in body


def test_estimand_populates_the_outcome_section(doc):
    body = section(doc, 23)
    assert "Prespecified estimand" in body
    assert "RR, marginal" in body
    assert "treatment policy" in body
    assert "absolute risk per 1,000" in body


def test_analysis_plan_mid_reaches_the_outcome_blocks(doc):
    assert "Minimal important difference: 0.90 (Guideline panel threshold)" in section(doc, 23)
    assert "none prespecified" in section(doc, 24)


def test_network_geometry_is_declared_in_the_synthesis_section(doc):
    """A star network is a limit on what the review can conclude, declared at registration.

    It must survive regenerating the draft: the whole point of putting it in `pico.yaml`
    is that it is stated to PROSPERO rather than disclosed later in the manuscript.
    """
    body = section(doc, 27)
    assert "Expected network geometry" in body
    assert "Geometry: star" in body
    assert "no closed loops" in body
    assert "node-splitting" in body
    assert "Head-to-head trials expected: none" in body


def test_pairwise_review_gets_no_geometry_block(pico):
    """A protocol with no `network_shape` says nothing about network geometry."""
    pairwise = {k: v for k, v in pico.items() if k != "network_shape"}
    assert "Expected network geometry" not in section(gpp.build_prospero(pairwise), 27)


@pytest.mark.parametrize(
    ("mid", "source", "reason", "expected"),
    [
        ("0.90", "Guideline panel", None, "0.90 (Guideline panel)"),
        ("0.90", None, None, "0.90"),
        ("none", None, "no published anchor exists", "none prespecified — no published anchor exists"),
        ("none", "see decision log", None, "none prespecified — see decision log"),
        ("none", None, None, "none prespecified"),
        (None, "ignored", "ignored", ""),
        ("", None, None, ""),
    ],
)
def test_mid_phrase(mid, source, reason, expected):
    """`mid: none` is a decision with a reason, never a bare value on the form."""
    assert gpp.mid_phrase(mid, source, reason) == expected


def test_estimand_mid_none_carries_its_reason(pico):
    """estimand.mid.value "none" printed a bare "none" next to the MID label."""
    est = dict(pico["estimand"])
    est["mid"] = {"value": "none", "source": "", "mid_reason": "no published anchor in this population"}
    body = section(gpp.build_prospero(dict(pico, estimand=est)), 23)
    assert (
        "Minimal important difference: none prespecified — "
        "no published anchor in this population"
    ) in body
    assert "Minimal important difference: none\n" not in body


def test_effect_modifiers_populate_the_subgroup_section(doc):
    body = section(doc, 28)
    assert "Thyroid peroxidase antibody status" in body
    assert "Baseline TSH" in body


def test_registration_block_is_reported(doc):
    body = section(doc, 32)
    assert "**Status**: pending" in body
    assert "**Registry**: PROSPERO" in body
    assert gpp.ASSIGNED in body


# -------------------------------------------------- author-only fields and summary
AUTHOR_ONLY = (6, 7, 8, 9, 10, 11, 12, 13, 31, 33, 34, 39)


@pytest.mark.parametrize("number", AUTHOR_ONLY)
def test_author_only_fields_are_marked_placeholders(doc, number):
    assert gpp.TODO in section(doc, number)


def test_placeholder_summary_lists_every_marked_section(doc):
    summary = doc.split("## Placeholders still to be filled", 1)
    assert len(summary) == 2, "the document must end with a placeholder summary"
    listed = {int(n) for n in re.findall(r"^- (\d+)\. ", summary[1], re.M)}
    marked = {
        int(n)
        for n in re.findall(r"^## (\d+)\. ", doc, re.M)
        if gpp.TODO in section(doc, int(n)) or gpp.ASSIGNED in section(doc, int(n))
    }
    assert listed == marked
    for number in AUTHOR_ONLY:
        assert number in listed


# ------------------------------------------------------- older protocol layouts
def test_legacy_layout_still_renders(tmp_path):
    """A protocol on the pre-template layout keeps filling the same sections."""
    legacy = REPO / "projects" / "ici-breast-cancer" / "01_protocol" / "pico.yaml"
    if not legacy.is_file():
        pytest.skip("example project not present")
    body = gpp.build_prospero(yaml.safe_load(legacy.read_text(encoding="utf-8")))
    assert "Neoadjuvant Immunotherapy Plus Chemotherapy" in section(body, 1)
    # research_question at the top level, not under metadata
    assert "immune checkpoint inhibitors" in section(body, 14)
    # inclusion criteria nested as a mapping of themes, not a flat list
    assert "Histologically confirmed invasive breast cancer" in section(body, 18)
    # database records carry a `platform:`, which must not be listed as a database
    assert "Entrez" not in section(body, 15)
    assert "PubMed/MEDLINE" in section(body, 15)
    assert "Cochrane Risk of Bias 2" in section(body, 26)
    # a `grade:` block that names no tool still identifies the framework
    assert "**Framework**: GRADE" in section(body, 27)


@pytest.mark.parametrize(
    "path",
    [p for p in sorted((REPO / "projects").glob("*/01_protocol/pico.yaml"))]
    + [REPO / "tests" / "fixtures" / "01_protocol" / "pico.yaml", FIXTURE],
    ids=lambda p: p.parts[-3] if len(p.parts) > 2 else p.name,
)
def test_no_raw_python_structures_reach_the_document(path):
    """A fallback path can name the parent of the wanted field.

    `funding.source` then `funding` resolves to the whole mapping when a protocol fills
    `conflicts_of_interest` instead, and rendering it printed `{'source': '', ...}` into
    section 11. Mappings are skipped rather than stringified.
    """
    doc = gpp.build_prospero(yaml.safe_load(path.read_text(encoding="utf-8")))
    leaked = [line for line in doc.splitlines() if re.search(r"\{'|\[\{|^\s*\{", line)]
    assert not leaked, f"raw Python structure in the document: {leaked[:3]}"


def test_empty_protocol_degrades_to_placeholders():
    body = gpp.build_prospero({})
    assert body.count(gpp.TODO) > 20
    assert "## Placeholders still to be filled" in body
    assert not re.search(r"\bTBD\b", body)


# ------------------------------------------------------------------------- the CLI
def test_cli_writes_the_document(tmp_path):
    out = tmp_path / "prospero_registration.md"
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--pico", str(FIXTURE), "--out", str(out)],
        capture_output=True,
        text=True,
        check=True,
    )
    assert out.is_file()
    assert "PROSPERO registration draft written to" in result.stdout
    assert gpp.TODO in result.stdout
    assert out.read_text(encoding="utf-8").startswith("# PROSPERO Registration Draft")


def _run(*args):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args], capture_output=True, text=True, check=False
    )


def test_cli_refuses_to_overwrite_a_hand_written_registration(tmp_path):
    out = tmp_path / "prospero_registration.md"
    out.write_text("# PROSPERO Registration Document\n\nWritten by hand.\n", encoding="utf-8")
    result = _run("--pico", str(FIXTURE), "--out", str(out))
    assert result.returncode == 1
    assert "was not written by this script" in result.stderr
    assert out.read_text(encoding="utf-8") == "# PROSPERO Registration Document\n\nWritten by hand.\n"

    forced = _run("--pico", str(FIXTURE), "--out", str(out), "--force")
    assert forced.returncode == 0
    assert out.read_text(encoding="utf-8").startswith("# PROSPERO Registration Draft")


def test_cli_rewrites_its_own_output(tmp_path):
    """Re-running after editing pico.yaml is the normal case and needs no --force."""
    out = tmp_path / "prospero_registration.md"
    assert _run("--pico", str(FIXTURE), "--out", str(out)).returncode == 0
    assert _run("--pico", str(FIXTURE), "--out", str(out)).returncode == 0
    assert gpp.GENERATED_BY in out.read_text(encoding="utf-8")


def test_cli_rejects_a_missing_pico(tmp_path):
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--pico",
            str(tmp_path / "nope.yaml"),
            "--out",
            str(tmp_path / "out.md"),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert "not found" in result.stderr

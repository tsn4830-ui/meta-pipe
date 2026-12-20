"""Europe PMC as a search source: the fetcher, its audit contract, the query builder and de-duplication."""

from __future__ import annotations

import csv
import json
from pathlib import Path
import subprocess
import sys

import bibtexparser
import pytest
import requests

REPO = Path(__file__).resolve().parents[3]
SEARCH = REPO / "ma-search-bibliography/scripts"
if str(SEARCH) not in sys.path:
    sys.path.insert(0, str(SEARCH))

import europepmc_fetch as epmc  # noqa: E402
import search_audit  # noqa: E402

QUERY = 'TITLE_ABS:"subclinical hypothyroidism" AND TITLE_ABS:pregnancy'


def run(script: str, *args) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SEARCH / script), *map(str, args)], capture_output=True, text=True)


# --------------------------------------------------------------------------- records


def med(pmid: str, doi: str | None = None, title: str | None = None) -> dict:
    return {
        "id": pmid, "source": "MED", "pmid": pmid, "doi": doi,
        "title": title or f"Levothyroxine trial {pmid}.",
        "authorList": {"author": [{"fullName": "Casey BM", "lastName": "Casey", "initials": "BM"},
                                  {"collectiveName": "Maternal-Fetal Medicine Units Network"}]},
        "journalInfo": {"issue": "9", "volume": "376", "yearOfPublication": 2017,
                        "journal": {"title": "The New England journal of medicine"}},
        "pubYear": "2017", "pageInfo": "815-825", "language": "eng",
        "abstractText": "<h4>Background: </h4>Subclinical thyroid disease, TSH &gt; 4.0 mU/L.",
        "pubTypeList": {"pubType": ["Journal Article", "Randomized Controlled Trial"]},
        "keywordList": {"keyword": ["Pregnancy", "Thyroxine"]},
    }


def preprint(rid: str, doi: str, published_pmid: str | None = None) -> dict:
    record = {
        "id": rid, "source": "PPR", "doi": doi, "title": f"Selenium in pregnancy: preprint {rid}",
        "authorString": "Mao J, Pop VJ.", "pubYear": "2026",
        "bookOrReportDetails": {"publisher": "medRxiv", "yearOfPublication": 2026},
        "pubTypeList": {"pubType": ["Preprint"]},
        "abstractText": "A randomised trial of selenium.",
    }
    if published_pmid:
        record["commentCorrectionList"] = {"commentCorrection": [
            {"source": "MED", "id": published_pmid, "type": "Preprint of"}]}
    return record


def pmc_only(rid: str, doi: str | None = None, title: str | None = None) -> dict:
    return {"id": rid, "source": "PMC", "pmcid": rid, "doi": doi, "title": title or f"Meeting abstract {rid}",
            "pubYear": "2019", "journalInfo": {"journal": {"title": "Journal of the Endocrine Society"}},
            "pubTypeList": {"pubType": ["Abstract"]}}


# --------------------------------------------------------------------------- a fake Europe PMC


class Response:
    def __init__(self, payload=None, status=200, text=None):
        self.payload, self.status_code, self.text = payload, status, text

    def json(self):
        if self.text is not None:
            raise ValueError("not JSON")
        return self.payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")


class FakeEuropePMC:
    """Serves `records` page by page through cursorMark, as the API does: a short last page
    still carries a cursor, and the page after it is empty with no cursor."""

    def __init__(self, records, hit_count=None, failures=(), hit_counts=None):
        self.records = records
        self.hit_count = len(records) if hit_count is None else hit_count
        self.failures = list(failures)   # responses or exceptions served before any page
        self.hit_counts = list(hit_counts or [])   # per-page overrides of hitCount
        self.calls = []

    def post(self, url, data=None, timeout=None):
        self.calls.append({"url": url, "data": dict(data), "timeout": timeout})
        if self.failures:
            failure = self.failures.pop(0)
            if isinstance(failure, Exception):
                raise failure
            return failure
        start = 0 if data["cursorMark"] == "*" else int(data["cursorMark"])
        page = self.records[start:start + data["pageSize"]]
        payload = {"hitCount": self.hit_counts.pop(0) if self.hit_counts else self.hit_count,
                   "resultList": {"result": page}}
        if page:
            payload["nextCursorMark"] = str(start + len(page))
        return Response(payload)


def run_main(monkeypatch, tmp_path, fake, *extra, query=QUERY):
    monkeypatch.setattr(epmc.requests, "post", fake.post)
    out = tmp_path / "02_search" / "round-01"
    argv = ["europepmc_fetch.py", "--query", query, "--sleep", "0", "--backoff", "0",
            "--out-json", str(out / "europepmc.json"), "--out-bib", str(out / "europepmc.bib"),
            "--out-log", str(out / "europepmc.log"), *extra]
    monkeypatch.setattr(sys, "argv", argv)
    epmc.main()
    return out


def entries(round_dir: Path) -> list[dict]:
    return bibtexparser.loads((round_dir / "europepmc.bib").read_text()).entries


def audit(round_dir: Path, query=QUERY) -> dict:
    return search_audit.evidence_for_source(round_dir, "europepmc", query)


# --------------------------------------------------------------------------- query checks


@pytest.mark.parametrize("query, message", [
    ('TITLE_ABS:"subclinical hypothyroidism AND TITLE_ABS:pregnancy', "Unbalanced quotes"),
    ('TITLE_ABS:(levothyroxine OR selenium AND TITLE_ABS:pregnancy', "never closed"),
    ("TITLE_ABS:levothyroxine) AND TITLE_ABS:pregnancy", "no matching"),
    ('TITLE_ABS:"thyroid peroxidase antibod*" AND TITLE_ABS:pregnancy', "Wildcard inside a quoted phrase"),
    ("   ", "empty"),
])
def test_queries_europepmc_would_misread_are_refused(query, message):
    with pytest.raises(epmc.QueryError, match=message):
        epmc.check_query(query)


def test_a_bracket_or_wildcard_inside_a_phrase_is_text_not_syntax():
    assert epmc.check_query('TITLE_ABS:"free T4 (FT4)" AND TITLE_ABS:antibod*') == []


def test_unknown_field_and_unfielded_query_are_warned_about():
    assert "NOTAFIELD" in epmc.check_query("NOTAFIELD:thyroid AND TITLE:pregnancy")[0]
    assert "full text" in epmc.check_query('"subclinical hypothyroidism" AND pregnancy')[0]
    assert epmc.check_query(QUERY + " AND MESH:Pregnancy AND SRC:PPR") == []


# --------------------------------------------------------------------------- paging and retries


def test_pages_until_every_counted_record_arrives_once():
    fake = FakeEuropePMC([med(str(n)) for n in range(1, 8)])
    result = epmc.fetch_all(QUERY, 3, False, pause=0, sleep=lambda s: None, session=fake)
    assert [r["id"] for r in result.records] == [str(n) for n in range(1, 8)]
    assert (result.hit_count, result.pages, result.repeats, result.error) == (7, 3, 0, "")
    assert [c["data"]["cursorMark"] for c in fake.calls] == ["*", "3", "6"]
    assert fake.calls[0]["data"] | {"cursorMark": "*"} == {
        "query": QUERY, "format": "json", "resultType": "core", "pageSize": 3,
        "cursorMark": "*", "synonym": "false"}
    assert fake.calls[0]["url"] == epmc.EUROPEPMC_ENDPOINT


def test_a_row_served_twice_is_kept_once_and_counted():
    fake = FakeEuropePMC([med("1"), med("2"), med("2"), med("3")], hit_count=3)
    result = epmc.fetch_all(QUERY, 2, False, pause=0, sleep=lambda s: None, session=fake)
    assert [r["id"] for r in result.records] == ["1", "2", "3"]
    assert result.repeats == 1


def test_retries_then_succeeds_and_backs_off():
    fake = FakeEuropePMC([med("1")], failures=[Response(status=503), requests.exceptions.Timeout("slow"),
                                               Response(text="<html>gateway</html>")])
    waits = []
    payload = epmc.fetch_page(QUERY, "*", 10, False, retries=4, backoff=2, session=fake, sleep=waits.append)
    assert payload["hitCount"] == 1
    assert waits == [2, 4, 8]


def test_gives_up_after_the_last_retry():
    fake = FakeEuropePMC([], failures=[Response(status=500)] * 3)
    with pytest.raises(epmc.FetchFailed, match="3 attempts"):
        epmc.fetch_page(QUERY, "*", 10, False, retries=2, backoff=0, session=fake, sleep=lambda s: None)


def test_an_error_message_in_a_200_response_stops_the_run():
    fake = FakeEuropePMC([])
    fake.post = lambda url, data=None, timeout=None: Response({"errMsg": "Invalid page size provided."})
    with pytest.raises(SystemExit, match="Invalid page size"):
        epmc.fetch_all(QUERY, 10, False, session=fake, sleep=lambda s: None)


# --------------------------------------------------------------------------- export and audit


def test_complete_export_passes_the_search_audit(monkeypatch, tmp_path):
    records = [med("28249134", doi="10.1056/NEJMoa1606205"), preprint("PPR9", "10.1101/2026.01.01.1", "36814028"),
               pmc_only("PMC6550686")]
    round_dir = run_main(monkeypatch, tmp_path, FakeEuropePMC(records), "--page-size", "2")

    result = audit(round_dir)
    assert (result["status"], result["issue"]) == ("complete", "")
    assert result["endpoint"] == epmc.EUROPEPMC_ENDPOINT
    log = search_audit.parse_kv(round_dir / "europepmc.log")
    assert (log["hit_count"], log["retrieved"], log["total_available"], log["complete"]) == ("3", "3", "3", "true")
    assert log["sources"] == "MED=1, PMC=1, PPR=1"
    assert json.loads((round_dir / "europepmc.json").read_text())["records"] == records

    by_source = {e["europepmc_source"]: e for e in entries(round_dir)}
    trial = by_source["MED"]
    assert trial["ID"] == "epmcMED28249134"
    assert trial["author"] == "Casey, BM and Maternal-Fetal Medicine Units Network"
    assert (trial["journal"], trial["year"], trial["volume"], trial["number"], trial["pages"]) == (
        "The New England journal of medicine", "2017", "376", "9", "815-825")
    assert trial["abstract"] == "Background: Subclinical thyroid disease, TSH > 4.0 mU/L."
    assert trial["pubtype"] == "Journal Article; Randomized Controlled Trial"
    assert trial["note"] == "round-01;source=europepmc"
    assert by_source["PPR"]["journal"] == "medRxiv"
    assert by_source["PPR"]["preprint_of"] == "MED:36814028"
    assert by_source["PPR"]["author"] == "Mao J and Pop VJ"
    assert by_source["PMC"]["ID"] == "epmcPMC6550686" and "doi" not in by_source["PMC"]


def test_export_order_does_not_depend_on_the_order_europepmc_returns(monkeypatch, tmp_path):
    records = [med("3"), preprint("PPR2", "10.1101/b"), med("1")]
    first = run_main(monkeypatch, tmp_path / "a", FakeEuropePMC(records)) / "europepmc.bib"
    second = run_main(monkeypatch, tmp_path / "b", FakeEuropePMC(records[::-1])) / "europepmc.bib"
    assert first.read_text() == second.read_text()


def test_fewer_records_than_counted_is_incomplete_and_fails_the_audit(monkeypatch, tmp_path):
    fake = FakeEuropePMC([med(str(n)) for n in range(1, 5)], hit_count=5)
    with pytest.raises(SystemExit, match="counted 5 records and returned 4"):
        run_main(monkeypatch, tmp_path, fake)
    round_dir = tmp_path / "02_search" / "round-01"
    log = search_audit.parse_kv(round_dir / "europepmc.log")
    assert (log["retrieved"], log["total_available"], log["complete"]) == ("4", "5", "false")
    assert len(entries(round_dir)) == 4
    assert audit(round_dir)["status"] == "partial"


def test_a_hit_count_that_moves_during_retrieval_is_incomplete(monkeypatch, tmp_path):
    fake = FakeEuropePMC([med(str(n)) for n in range(1, 5)], hit_counts=[4, 5])
    with pytest.raises(SystemExit, match="hit count changed"):
        run_main(monkeypatch, tmp_path, fake, "--page-size", "2")
    assert audit(tmp_path / "02_search" / "round-01")["status"] == "partial"


def test_a_page_that_keeps_failing_leaves_a_partial_export(monkeypatch, tmp_path):
    fake = FakeEuropePMC([med("1"), med("2"), med("3")])
    real_post = fake.post

    def post(url, data=None, timeout=None):
        return real_post(url, data, timeout) if data["cursorMark"] == "*" else Response(status=503)

    fake.post = post
    with pytest.raises(SystemExit, match="Incomplete Europe PMC retrieval"):
        run_main(monkeypatch, tmp_path, fake, "--page-size", "2", "--retries", "1")
    round_dir = tmp_path / "02_search" / "round-01"
    assert len(entries(round_dir)) == 2
    assert audit(round_dir)["status"] == "partial"


def test_max_records_marks_the_export_incomplete(monkeypatch, tmp_path):
    with pytest.raises(SystemExit, match="cut the export short"):
        run_main(monkeypatch, tmp_path, FakeEuropePMC([med(str(n)) for n in range(1, 6)]), "--max-records", "2")
    assert len(entries(tmp_path / "02_search" / "round-01")) == 2


def test_two_copies_of_one_article_are_collapsed_and_logged(monkeypatch, tmp_path):
    records = [pmc_only("PMC1", doi="10.1/same", title="One abstract"),
               pmc_only("PMC2", doi="10.1/SAME", title="One Abstract.")]
    round_dir = run_main(monkeypatch, tmp_path, FakeEuropePMC(records))
    log = search_audit.parse_kv(round_dir / "europepmc.log")
    assert (log["hit_count"], log["retrieved"], log["collapsed_duplicates"]) == ("2", "1", "PMC:PMC2")
    assert audit(round_dir)["status"] == "complete"


def test_different_reports_sharing_a_doi_are_both_kept(monkeypatch, tmp_path):
    records = [pmc_only("PMC1", doi="10.1/supplement", title="Abstract on levothyroxine"),
               pmc_only("PMC2", doi="10.1/supplement", title="Abstract on selenium")]
    round_dir = run_main(monkeypatch, tmp_path, FakeEuropePMC(records))
    kept = {e["europepmc_id"]: e for e in entries(round_dir)}
    assert set(kept) == {"PMC1", "PMC2"}
    assert kept["PMC1"]["doi"] == "10.1/supplement"
    assert "doi" not in kept["PMC2"] and kept["PMC2"]["shared_doi"] == "10.1/supplement"
    assert search_audit.parse_kv(round_dir / "europepmc.log")["shared_identifier_records"] == "PMC:PMC2"
    assert audit(round_dir)["status"] == "complete"


def test_unbalanced_braces_do_not_cost_a_record(monkeypatch, tmp_path):
    """bibtexparser drops an entry whose value has an unbalanced brace, escaped or not."""
    records = [med("1", title="Dose {5 mg of levothyroxine"), med("2", title="A {balanced} title"), med("3")]
    round_dir = run_main(monkeypatch, tmp_path, FakeEuropePMC(records))
    titles = {e["pmid"]: e["title"] for e in entries(round_dir)}
    assert len(titles) == 3
    assert titles["1"] == "Dose (5 mg of levothyroxine"
    assert audit(round_dir)["status"] == "complete"


def test_a_misreadable_query_never_reaches_europepmc(monkeypatch, tmp_path):
    fake = FakeEuropePMC([med("1")])
    with pytest.raises(SystemExit, match="Wildcard inside a quoted phrase"):
        run_main(monkeypatch, tmp_path, fake, query='TITLE_ABS:"thyroid peroxidase antibod*"')
    assert fake.calls == []


def test_the_query_in_the_log_matches_the_strategy_across_line_breaks(monkeypatch, tmp_path):
    spaced = 'TITLE_ABS:"subclinical hypothyroidism"\n   AND   TITLE_ABS:pregnancy'
    round_dir = run_main(monkeypatch, tmp_path, FakeEuropePMC([med("1")]), query=spaced)
    assert audit(round_dir, query=spaced)["status"] == "complete"


# --------------------------------------------------------------------------- the rest of the search stage


def test_counts_and_report_list_europepmc(monkeypatch, tmp_path):
    round_dir = run_main(monkeypatch, tmp_path, FakeEuropePMC([med("1"), med("2")]))
    (round_dir / "queries.txt").write_text(f"[europepmc]\n{QUERY}\n")
    assert run("db_counts.py", "--root", tmp_path).returncode == 0
    assert run("search_report.py", "--root", tmp_path).returncode == 0
    with (round_dir / "db_counts.csv").open(newline="") as handle:
        counts = {row["database"]: row["retrieved"] for row in csv.DictReader(handle)}
    assert (counts["europepmc"], counts["total"]) == ("2", "2")
    with (round_dir / "search_report.csv").open(newline="") as handle:
        report = {row["database"]: row for row in csv.DictReader(handle)}
    assert (report["europepmc"]["query"], report["europepmc"]["retrieved"]) == (QUERY, "2")


def test_audit_script_accepts_europepmc_as_a_selected_source(monkeypatch, tmp_path):
    round_dir = run_main(monkeypatch, tmp_path, FakeEuropePMC([med("1"), med("2")]))
    (round_dir / "queries.txt").write_text(f"[europepmc]\n{QUERY}\n")
    result = run("search_audit.py", "--root", tmp_path, "--source", "europepmc")
    assert result.returncode == 0, result.stderr
    assert run("db_counts.py", "--root", tmp_path).returncode == 0
    assert search_audit.audit_issues(round_dir, required={"europepmc"}) == []


def test_orchestrator_will_not_overwrite_a_europepmc_export(tmp_path):
    round_dir = tmp_path / "02_search" / "round-01"
    round_dir.mkdir(parents=True)
    (round_dir / "europepmc.bib").write_text("")
    result = run("run_multi_db_search.py", "--root", tmp_path, "--email", "reviewer@example.org", "--europepmc",
                 "--allow-no-pubmed-key", "--skip-scopus", "--skip-embase", "--skip-cochrane", "--skip-zotero")
    assert result.returncode != 0
    assert "already exist" in result.stderr


def test_query_builder_writes_a_fielded_europepmc_section(tmp_path):
    pico = tmp_path / "pico.yaml"
    pico.write_text(
        "population:\n"
        "  - subclinical hypothyroidism\n"
        "  - Hypothyroidism[mesh]\n"
        "  - anti-TPO\n"
        "  - thyroid peroxidase antibod*\n"
        "intervention:\n"
        "  - levothyroxine[ti]\n"
        "  - selen*\n"
    )
    out = tmp_path / "queries.txt"
    result = run("build_queries.py", "--pico", pico, "--out", out)
    assert result.returncode == 0, result.stderr
    assert search_audit.read_query(out, "europepmc") == (
        '(TITLE_ABS:"subclinical hypothyroidism" OR KW:Hypothyroidism OR TITLE_ABS:"anti-TPO" '
        'OR TITLE_ABS:"thyroid peroxidase antibod*") AND (TITLE:levothyroxine OR TITLE_ABS:selen*)')
    assert '# Europe PMC matches nothing for a wildcard inside a phrase' in out.read_text()
    assert '"thyroid peroxidase antibod*"' in out.read_text().split("[europepmc]")[1]
    # The other databases' sections are unchanged by the new one.
    assert search_audit.read_query(out, "pubmed").startswith('("subclinical hypothyroidism"[tiab] OR Hypothyroidism[mesh]')


# --------------------------------------------------------------------------- de-duplication


def dedupe(tmp_path: Path, *bibs: str) -> tuple[list[dict], dict]:
    paths = []
    for index, text in enumerate(bibs):
        path = tmp_path / f"in{index}.bib"
        path.write_text(text)
        paths += ["--in-bib", path]
    result = run("multi_db_dedupe.py", *paths, "--out-bib", tmp_path / "dedupe.bib", "--out-log", tmp_path / "dedupe.log")
    assert result.returncode == 0, result.stderr
    kept = bibtexparser.loads((tmp_path / "dedupe.bib").read_text()).entries
    return kept, search_audit.parse_kv(tmp_path / "dedupe.log")


PUBMED_NO_DOI = "@article{pm1, title = {Levothyroxine in pregnancy}, pmid = {111}, year = {2017},}\n"
EPMC_BOTH = ("@article{epmcMED111, title = {Levothyroxine in pregnancy.}, pmid = {111}, doi = {10.1/x}, "
             "year = {2017}, abstract = {Text}, journal = {NEJM},}\n")
SCOPUS_DOI_ONLY = "@article{sc1, title = {Levothyroxine in pregnancy}, doi = {10.1/X}, year = {2017},}\n"
OTHER = "@article{pm2, title = {Selenium in pregnancy}, pmid = {222}, doi = {10.1/y}, year = {2019},}\n"


@pytest.mark.parametrize("order", [(PUBMED_NO_DOI, EPMC_BOTH), (EPMC_BOTH, PUBMED_NO_DOI)])
def test_same_pmid_is_one_record_when_only_one_copy_has_a_doi(tmp_path, order):
    kept, log = dedupe(tmp_path, *order)
    assert len(kept) == 1
    assert kept[0]["ID"] == "epmcMED111"   # the fuller copy is the one kept
    assert log["cross_identifier_matches"] == "1"


def test_a_record_with_both_identifiers_joins_two_copies_kept_apart(tmp_path):
    kept, log = dedupe(tmp_path, PUBMED_NO_DOI, SCOPUS_DOI_ONLY, EPMC_BOTH, OTHER)
    assert sorted(e["ID"] for e in kept) == ["epmcMED111", "pm2"]
    assert (log["merged_records"], log["deduped_records"], log["collisions"]) == ("4", "2", "2")


def test_different_articles_are_still_kept_apart(tmp_path):
    kept, log = dedupe(tmp_path, PUBMED_NO_DOI, OTHER, SCOPUS_DOI_ONLY.replace("10.1/X", "10.1/z"))
    assert len(kept) == 3
    assert log["cross_identifier_matches"] == "0"

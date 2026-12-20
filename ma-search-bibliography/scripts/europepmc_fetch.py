#!/usr/bin/env python3
"""Fetch Europe PMC search results and write raw JSON, BibTeX and an auditable log.

Europe PMC's REST API is public and needs no key. It holds every PubMed record plus
preprints, PMC-only articles and Agricola, so it supplements PubMed rather than
replacing it: most of what it returns is removed at de-duplication.

Europe PMC does three things without saying so. This script refuses the first two and
warns about the third, instead of passing a wrong result on:

- A query with an unbalanced quote or bracket is "repaired" and answered with
  thousands of unrelated hits.
- A wildcard inside a quoted phrase ("thyroid peroxidase antibod*") matches nothing.
- An unknown field name (NOTAFIELD:term) matches nothing.

It also searches full text unless a term is restricted to a field. Use TITLE_ABS:
(or TITLE:, KW:) unless the protocol asks for a full-text search.

Writes the log in the format search_audit.py verifies. The export is complete only
when every record Europe PMC counted was received exactly once.

Usage:
    uv run ma-search-bibliography/scripts/europepmc_fetch.py \\
        --query 'TITLE_ABS:"subclinical hypothyroidism" AND TITLE_ABS:pregnancy' \\
        --out-json 02_search/round-01/europepmc.json \\
        --out-bib 02_search/round-01/europepmc.bib \\
        --out-log 02_search/round-01/europepmc.log
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import bibtexparser
import requests

EUROPEPMC_ENDPOINT = "https://www.ebi.ac.uk/europepmc/webservices/rest/searchPOST"
MAX_PAGE_SIZE = 1000
RETRYABLE_STATUS = {429, 500, 502, 503, 504}

# Field names from https://www.ebi.ac.uk/europepmc/webservices/rest/fields (API 6.9,
# read 2026-12-20), plus MESH, which the API accepts but does not list. The list is a
# snapshot, so an unknown name is a warning and not an error.
KNOWN_FIELDS = frozenset(
    """
    ABBR ABSTRACT ACCESSION_ID ACCESSION_TYPE ACK_FUND AFF ALL_FIELDS ANNOTATION_PROVIDER
    ANNOTATION_TYPE APPENDIX ARXPR_PUBS AUTH AUTHORID AUTHORID_TYPE AUTHOR_ROLES
    AUTH_COLLECTIVE_LIST AUTH_CON AUTH_FIRST AUTH_LAST AUTH_MAN AUTH_MAN_ID BACK BACK_NOREF
    BODY BOOK_ID CASE CHEBITERM CHEBITERM_ID CHEBI_PUBS CHEM CHEMBL_PUBS CITED CITES COMP_INT
    CONCL CREATION_DATE DATA_AVAILABILITY DISCUSS DISEASE DISEASE_ID DOI ED EMBARGO_DATE
    EMBL_PUBS EMBL_ROR_ID EPMC_AUTH_MAN ESSN EXPERIMENTAL_METHOD EXPERIMENTAL_METHOD_ID EXT_ID
    E_PDATE FIG FIRST_IDATE FIRST_IDATE_D FIRST_PDATE FT_CDATE FT_CDATE_D FT_ID
    FUNDER_INITIATIVE GENE_PROTEIN GOTERM GOTERM_ID GRANT_AGENCY GRANT_AGENCY_ID GRANT_ID
    HAS_ABSTRACT HAS_ARXPR HAS_BOOK HAS_CHEBI HAS_CHEMBL HAS_DATA HAS_DOI HAS_EMBL
    HAS_FREE_FULLTEXT HAS_FT HAS_FULLTEXT HAS_FULLTEXTDATA HAS_INTACT HAS_INTERPRO
    HAS_LABSLINKS HAS_OMIM HAS_PDB HAS_PDF HAS_PREPRINT HAS_PRIDE HAS_PUBLISHED_VERSION
    HAS_REFLIST HAS_SUPPL HAS_TM HAS_UNIPROT HAS_VERSION_EVALUATIONS HAS_XREFS INDEX_DATE
    INTACT_PUBS INTERPRO_PUBS INTRO INVESTIGATOR IN_EPMC IN_PMC ISBN ISSN ISSUE JOURNAL
    KEYWORD KW LABS_PUBS LANG LICENSE MESH METHODS NIH_AUTH_MAN OMIM_PUBS OPEN_ACCESS ORGANISM
    ORGANISM_ID ORG_ID OTHER PARENT_TITLE PDB_PUBS PMCID PRIDE_PUBS PUBLISHER PUB_TYPE
    PUB_YEAR P_PDATE QN1 QN2 REF REFFED_BY RESOURCE_NAME RESULTS SERIES_NAME SHARD SRC SUPPL
    TABLE TITLE TITLE_ABS UNIPROT_PUBS UPDATE_DATE VOLUME
    """.split()
)

FIELD_RE = re.compile(r"(?<![A-Za-z0-9_])([A-Za-z_][A-Za-z0-9_]*):")
TAG_RE = re.compile(r"</?[A-Za-z][A-Za-z0-9]*(?:\s[^<>]*)?/?>")


class QueryError(ValueError):
    """The query would be answered wrongly by Europe PMC without an error."""


class FetchFailed(Exception):
    """A page could not be fetched after every retry."""


def check_query(query: str) -> List[str]:
    """Refuse a query Europe PMC would silently misread; return warnings for the rest."""
    if not query.strip():
        raise QueryError("The query is empty.")
    depth = 0
    in_quote = False
    phrase_start = 0
    outside: List[str] = []
    for index, char in enumerate(query):
        if char == '"':
            if in_quote:
                phrase = query[phrase_start:index]
                if "*" in phrase:
                    raise QueryError(
                        f'Wildcard inside a quoted phrase: "{phrase}". Europe PMC returns no hits for '
                        "it and gives no error. Spell the variants out and join them with OR."
                    )
            else:
                phrase_start = index + 1
            in_quote = not in_quote
            outside.append(" ")
        elif in_quote:
            outside.append(" ")
        else:
            if char == "(":
                depth += 1
            elif char == ")":
                depth -= 1
                if depth < 0:
                    raise QueryError("Unbalanced brackets: a ')' has no matching '('.")
            outside.append(char)
    if in_quote:
        raise QueryError("Unbalanced quotes: a '\"' is never closed.")
    if depth:
        raise QueryError(f"Unbalanced brackets: {depth} '(' never closed.")

    warnings = []
    names = [name for name in FIELD_RE.findall("".join(outside)) if name.lower() not in {"http", "https"}]
    unknown = sorted({name for name in names if name.upper() not in KNOWN_FIELDS})
    if unknown:
        warnings.append(
            "Unrecognised field name(s): " + ", ".join(unknown)
            + ". Europe PMC returns no hits for an unknown field and gives no error."
        )
    if not names:
        warnings.append(
            "No term is restricted to a field, so Europe PMC searches full text. "
            "Use TITLE_ABS: unless a full-text search is intended."
        )
    return warnings


def fetch_page(
    query: str,
    cursor: str,
    page_size: int,
    synonym: bool,
    timeout: float = 90.0,
    retries: int = 4,
    backoff: float = 5.0,
    session: Any = requests,
    sleep: Any = time.sleep,
) -> Dict[str, Any]:
    """One page, retrying timeouts, dropped connections, 429, 5xx and non-JSON bodies with backoff."""
    data = {
        "query": query,
        "format": "json",
        "resultType": "core",
        "pageSize": page_size,
        "cursorMark": cursor,
        "synonym": "true" if synonym else "false",
    }
    last_error = ""
    for attempt in range(retries + 1):
        if attempt:
            wait = backoff * 2 ** (attempt - 1)
            print(f"Europe PMC page: {last_error}; retry {attempt}/{retries} in {wait:g}s")
            sleep(wait)
        try:
            resp = session.post(EUROPEPMC_ENDPOINT, data=data, timeout=timeout)
        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as exc:
            last_error = f"{type(exc).__name__}: {exc}"
            continue
        if resp.status_code in RETRYABLE_STATUS:
            last_error = f"HTTP {resp.status_code}"
            continue
        resp.raise_for_status()
        try:
            payload = resp.json()
        except ValueError:
            last_error = "response was not JSON"
            continue
        if not isinstance(payload, dict):
            last_error = "response was not a JSON object"
            continue
        return payload
    raise FetchFailed(f"Europe PMC page failed after {retries + 1} attempts ({last_error})")


@dataclass
class Retrieval:
    records: List[Dict[str, Any]] = field(default_factory=list)
    hit_count: Optional[int] = None
    hit_counts_seen: List[int] = field(default_factory=list)
    pages: int = 0
    repeats: int = 0
    unidentified: int = 0
    cap_hit: bool = False
    error: str = ""


def fetch_all(
    query: str,
    page_size: int,
    synonym: bool,
    max_records: Optional[int] = None,
    pause: float = 0.34,
    sleep: Any = time.sleep,
    **page_options: Any,
) -> Retrieval:
    """Page through the result set with cursorMark, keeping each (source, id) once."""
    result = Retrieval()
    seen: Dict[Tuple[str, str], Dict[str, Any]] = {}
    cursor = "*"
    while True:
        try:
            payload = fetch_page(query, cursor, page_size, synonym, sleep=sleep, **page_options)
        except FetchFailed as exc:
            # Keep what was fetched and report it as incomplete, instead of writing nothing.
            result.error = str(exc)
            print(f"ERROR: {result.error}")
            break
        if payload.get("errMsg") or payload.get("errCode"):
            raise SystemExit(f"Europe PMC rejected the request: {payload.get('errMsg') or payload.get('errCode')}")
        try:
            page_hits = int(payload["hitCount"])
        except (KeyError, TypeError, ValueError):
            raise SystemExit("Europe PMC response did not contain a valid hit count") from None
        if result.hit_count is None:
            result.hit_count = page_hits
            print(f"Europe PMC reports {page_hits} total results.")
        if page_hits not in result.hit_counts_seen:
            result.hit_counts_seen.append(page_hits)
        result.pages += 1

        rows = (payload.get("resultList") or {}).get("result") or []
        for row in rows:
            key = (str(row.get("source") or "").strip(), str(row.get("id") or "").strip())
            if not all(key):
                result.unidentified += 1
            elif key in seen:
                result.repeats += 1
            else:
                seen[key] = row

        next_cursor = payload.get("nextCursorMark")
        if result.pages > page_hits // page_size + 10:
            result.error = f"pagination did not end after {result.pages} pages"
            print(f"ERROR: {result.error}")
            break
        if max_records and len(seen) >= max_records:
            result.cap_hit = len(seen) > max_records or page_hits > max_records
            break
        if not rows or not next_cursor or next_cursor == cursor or len(seen) >= page_hits:
            break
        cursor = next_cursor
        sleep(pause)

    result.records = list(seen.values())
    if max_records:
        result.records = result.records[:max_records]
    return result


def clean_text(value: Any) -> str:
    """Plain text from a Europe PMC field: no markup, entities decoded, one line."""
    if value is None:
        return ""
    text = html.unescape(TAG_RE.sub(" ", str(value)))
    return re.sub(r"\s+", " ", text).strip()


def braces_balanced(text: str) -> bool:
    depth = 0
    for char in text:
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth < 0:
                return False
    return depth == 0


def bib_escape(text: str) -> str:
    """bibtexparser counts braces whether or not they are escaped, and drops the whole
    entry when a value's braces do not balance. Unbalanced braces become brackets."""
    text = clean_text(text)
    if not braces_balanced(text):
        text = text.replace("{", "(").replace("}", ")")
    text = text.replace("{", "\\{").replace("}", "\\}")
    return text.rstrip("\\")


def format_authors(record: Dict[str, Any]) -> str:
    names = []
    for author in (record.get("authorList") or {}).get("author") or []:
        last, initials = author.get("lastName"), author.get("initials")
        if last and initials:
            names.append(f"{last}, {initials}")
        elif last or author.get("fullName") or author.get("collectiveName"):
            names.append(str(last or author.get("fullName") or author.get("collectiveName")))
    if not names and record.get("authorString"):
        names = [part.strip() for part in str(record["authorString"]).rstrip(".").split(",") if part.strip()]
    return " and ".join(names)


def extract_year(record: Dict[str, Any]) -> str:
    journal_info = record.get("journalInfo") or {}
    for value in (record.get("pubYear"), journal_info.get("yearOfPublication"),
                  record.get("firstPublicationDate"), (record.get("bookOrReportDetails") or {}).get("yearOfPublication")):
        match = re.search(r"(1[5-9]|20)\d{2}", str(value or ""))
        if match:
            return match.group(0)
    return ""


def record_key(record: Dict[str, Any]) -> str:
    source = str(record.get("source") or "").strip()
    rid = str(record.get("id") or "").strip()
    if rid.upper().startswith(source.upper()):
        rid = rid[len(source):]
    return re.sub(r"[^A-Za-z0-9]+", "", f"epmc{source}{rid}") or "epmc"


def record_fields(record: Dict[str, Any], note: str) -> Dict[str, str]:
    """BibTeX fields for one record, in the names the other fetchers use."""
    source = str(record.get("source") or "").strip()
    rid = str(record.get("id") or "").strip()
    journal_info = record.get("journalInfo") or {}
    journal = (journal_info.get("journal") or {}).get("title") or ""
    if not journal:
        # A preprint has no journal; its server (medRxiv, Research Square) stands in.
        journal = (record.get("bookOrReportDetails") or {}).get("publisher") or ""
    keywords = (record.get("keywordList") or {}).get("keyword") or []
    pub_types = (record.get("pubTypeList") or {}).get("pubType") or []
    preprint_of = [
        f"{link.get('source')}:{link.get('id')}"
        for link in (record.get("commentCorrectionList") or {}).get("commentCorrection") or []
        if link.get("type") == "Preprint of" and link.get("source") and link.get("id")
    ]
    fields = {
        "title": record.get("title"),
        "author": format_authors(record),
        "journal": journal,
        "year": extract_year(record),
        "volume": journal_info.get("volume"),
        "number": journal_info.get("issue"),
        "pages": record.get("pageInfo"),
        "doi": record.get("doi"),
        "pmid": record.get("pmid"),
        "pmcid": record.get("pmcid"),
        "abstract": record.get("abstractText"),
        "language": record.get("language"),
        "keywords": "; ".join(str(k) for k in keywords),
        "pubtype": "; ".join(str(p) for p in pub_types),
        "europepmc_source": source,
        "europepmc_id": rid,
        "preprint_of": "; ".join(preprint_of),
        "url": f"https://europepmc.org/article/{source}/{rid}" if source and rid else "",
        "note": note,
    }
    return {name: clean_text(value) for name, value in fields.items() if clean_text(value)}


def audit_identifier(fields: Dict[str, str], key: str) -> str:
    """The identifier search_audit.py reads from an entry: PMID, else DOI, else the key."""
    return (fields.get("pmid") or fields.get("doi") or key).strip().lower()


def norm_title(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()


def build_entries(records: List[Dict[str, Any]], note: str) -> Tuple[List[str], List[str], List[str]]:
    """BibTeX entries with a unique audit identifier each.

    Two records can share a DOI (two copies of one article, or the abstracts of one
    conference supplement). The same title means the same article, so the later copy is
    collapsed. A different title means a different report: it is kept, and the shared
    identifier is moved aside so that the record is still counted once.
    """
    entries: List[str] = []
    collapsed: List[str] = []
    shared: List[str] = []
    seen: Dict[str, str] = {}
    for record in sorted(records, key=lambda r: (str(r.get("source") or ""), str(r.get("id") or ""))):
        key = record_key(record)
        fields = record_fields(record, note)
        label = f"{fields.get('europepmc_source', '')}:{fields.get('europepmc_id', '')}"
        identifier = audit_identifier(fields, key)
        if identifier in seen:
            if norm_title(fields.get("title", "")) == seen[identifier]:
                collapsed.append(label)
                continue
            for name in ("pmid", "doi"):
                if fields.get(name, "").strip().lower() == identifier:
                    fields[f"shared_{name}"] = fields.pop(name)
            shared.append(label)
            identifier = audit_identifier(fields, key)
            if identifier in seen:
                collapsed.append(label)
                continue
        seen[identifier] = norm_title(fields.get("title", ""))
        lines = [f"@article{{{key},"]
        lines += [f"  {name} = {{{bib_escape(value)}}}," for name, value in fields.items()]
        lines.append("}\n")
        entries.append("\n".join(lines))
    return entries, collapsed, shared


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch Europe PMC records and write JSON + BibTeX.")
    parser.add_argument("--query", required=True, help="Europe PMC query string")
    parser.add_argument("--page-size", type=int, default=100, help=f"Records per page (max {MAX_PAGE_SIZE})")
    parser.add_argument("--sleep", type=float, default=0.34, help="Seconds between requested pages")
    parser.add_argument("--timeout", type=float, default=90.0, help="Read timeout per request, seconds")
    parser.add_argument("--retries", type=int, default=4, help="Retries per page on timeout, 429 or 5xx")
    parser.add_argument("--backoff", type=float, default=5.0, help="First retry wait, doubling each retry")
    parser.add_argument("--max-records", type=int, default=None,
                        help="Stop after this many records (for testing; the export is then incomplete)")
    parser.add_argument("--synonym", action="store_true",
                        help="Let Europe PMC add MeSH synonyms to the terms (off: the strategy as written)")
    parser.add_argument("--note", default="round-01;source=europepmc", help="Note for BibTeX")
    parser.add_argument("--out-json", required=True, help="Output JSON path")
    parser.add_argument("--out-bib", required=True, help="Output BibTeX path")
    parser.add_argument("--out-log", required=True, help="Output log path")
    args = parser.parse_args()
    if not 1 <= args.page_size <= MAX_PAGE_SIZE:
        parser.error(f"--page-size must be between 1 and {MAX_PAGE_SIZE}")
    if not 0 <= args.sleep < float("inf"):
        parser.error("--sleep must be a finite, nonnegative number")
    if args.retries < 0 or not 0 < args.timeout < float("inf") or not 0 <= args.backoff < float("inf"):
        parser.error("--retries, --timeout and --backoff must be finite and nonnegative (timeout > 0)")
    if args.max_records is not None and args.max_records < 1:
        parser.error("--max-records must be at least 1")

    query = " ".join(args.query.split())
    try:
        warnings = check_query(query)
    except QueryError as exc:
        raise SystemExit(f"Europe PMC query refused: {exc}") from None
    for warning in warnings:
        print(f"WARNING: {warning}")

    result = fetch_all(query, args.page_size, args.synonym, max_records=args.max_records, pause=args.sleep,
                       timeout=args.timeout, retries=args.retries, backoff=args.backoff)
    timestamp = dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "") + "Z"
    entries, collapsed, shared = build_entries(result.records, args.note)
    hit_count = result.hit_count
    received = len(result.records)

    problems = []
    if result.error:
        problems.append(result.error)
    if result.cap_hit:
        problems.append(f"--max-records={args.max_records} cut the export short")
    if result.unidentified:
        problems.append(f"{result.unidentified} record(s) came back without a source or id")
    if len(result.hit_counts_seen) > 1:
        problems.append("the hit count changed during retrieval ("
                        + ", ".join(str(count) for count in result.hit_counts_seen)
                        + "); the index was updated mid-run")
    if hit_count is not None and received != hit_count and not problems:
        problems.append(f"Europe PMC counted {hit_count} records and returned {received}")

    out_bib = Path(args.out_bib)
    out_bib.parent.mkdir(parents=True, exist_ok=True)
    out_bib.write_text("\n".join(entries), encoding="utf-8")
    parsed = len(bibtexparser.loads(out_bib.read_text(encoding="utf-8")).entries)
    if parsed != len(entries):
        problems.append(f"the BibTeX export holds {len(entries)} entries but parses as {parsed}")
    complete = not problems

    out_json = Path(args.out_json)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps({
        "endpoint": EUROPEPMC_ENDPOINT,
        "query": query,
        "synonym": args.synonym,
        "hit_count": hit_count,
        "retrieved": len(entries),
        "timestamp": timestamp,
        "records": result.records,
    }, indent=2), encoding="utf-8")

    by_source: Dict[str, int] = {}
    for record in result.records:
        source = str(record.get("source") or "")
        by_source[source] = by_source.get(source, 0) + 1
    log_lines = [
        f"date: {timestamp}",
        f"endpoint: {EUROPEPMC_ENDPOINT}",
        f"query: {query}",
        f"hit_count: {'' if hit_count is None else hit_count}",
        f"retrieved: {len(entries)}",
        # The audit compares this with the export. It equals the export only when every
        # counted record arrived; otherwise it stays at Europe PMC's count and the audit fails.
        f"total_available: {len(entries) if complete else ('' if hit_count is None else hit_count)}",
        f"complete: {'true' if complete else 'false'}",
        f"synonym: {'true' if args.synonym else 'false'}",
        "result_type: core",
        f"page_size: {args.page_size}",
        f"pages: {result.pages}",
        f"max_records: {args.max_records or ''}",
        "sources: " + ", ".join(f"{name}={count}" for name, count in sorted(by_source.items())),
        f"collapsed_duplicates: {', '.join(collapsed)}",
        f"shared_identifier_records: {', '.join(shared)}",
        f"repeated_rows: {result.repeats}",
    ]
    if warnings:
        log_lines.append("warnings: " + " | ".join(warnings))
    if problems:
        log_lines.append("error: " + " | ".join(problems))
    out_log = Path(args.out_log)
    out_log.parent.mkdir(parents=True, exist_ok=True)
    out_log.write_text("\n".join(log_lines) + "\n", encoding="utf-8")

    print(f"Europe PMC: hit_count={hit_count} received={received} bib={len(entries)} "
          f"collapsed={len(collapsed)} complete={complete}")
    if hit_count == 0:
        print("WARNING: the query returned no records. Check the field names and the phrases.")
    if not complete:
        raise SystemExit(
            "Incomplete Europe PMC retrieval: " + "; ".join(problems)
            + ". The partial export and log were written; run the search again."
        )


if __name__ == "__main__":
    main()

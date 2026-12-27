"""Free scholarly search fallback through Europe PMC and Crossref REST APIs."""

import html
import re

import requests

EUROPE_PMC_URL = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
CROSSREF_URL = "https://api.crossref.org/works"
USER_AGENT = "Reinicia-Studio/5.3 (open scholarly search)"


def _text(value, limit=2600):
    value = html.unescape(str(value or ""))
    value = re.sub(r"<[^>]*>", " ", value)
    return re.sub(r"\s+", " ", value).strip()[:limit]


def _authors(record, crossref=False):
    if crossref:
        rows = record.get("author", []) or []
        names = [" ".join(part for part in (row.get("given", ""), row.get("family", "")) if part).strip() for row in rows[:6]]
    else:
        rows = (record.get("authorList") or {}).get("author", [])
        if isinstance(rows, dict):
            rows = [rows]
        names = []
        for row in rows[:6]:
            name = str(row.get("fullName", "")).strip()
            if not name:
                name = " ".join(x for x in (row.get("firstName", ""), row.get("lastName", "")) if x).strip()
            names.append(name)
    return ", ".join(name for name in names if name)


def _year(record, crossref=False):
    if not crossref:
        return str(record.get("firstPublicationDate", record.get("pubYear", ""))).strip()
    for field in ("published", "published-print", "issued"):
        parts = (record.get(field) or {}).get("date-parts", [])
        if parts and parts[0]:
            return str(parts[0][0])
    return ""


def _pmc_records(query, limit, timeout=25):
    response = requests.get(
        EUROPE_PMC_URL,
        params={"query": query, "format": "json", "resultType": "core", "pageSize": limit},
        headers={"User-Agent": USER_AGENT},
        timeout=timeout,
    )
    if not response.ok:
        raise RuntimeError(f"Europe PMC respondió HTTP {response.status_code}.")
    results = response.json().get("resultList", {}).get("result", [])
    if isinstance(results, dict):
        results = [results]
    records = []
    for item in results:
        if str(item.get("source", "")).upper() == "PPR":
            continue
        title = _text(item.get("title"), 500)
        doi = str(item.get("doi", "")).strip()
        pmid = str(item.get("pmid", "")).strip()
        pmcid = str(item.get("pmcid", "")).strip()
        url = f"https://europepmc.org/article/MED/{pmid}" if pmid else f"https://europepmc.org/article/PMC/{pmcid}" if pmcid else f"https://doi.org/{doi}" if doi else ""
        if title and url:
            records.append({
                "title": title,
                "url": url,
                "authors": _authors(item),
                "journal": _text(item.get("journalTitle"), 180),
                "year": _year(item),
                "doi": doi,
                "abstract": _text(item.get("abstractText")),
                "source": "Europe PMC",
                "kind": ", ".join(str(x) for x in ((item.get("pubTypeList") or {}).get("pubType", []) if isinstance((item.get("pubTypeList") or {}).get("pubType", []), list) else [item.get("pubTypeList", {}).get("pubType", "")])[:4]),
            })
    return records


def _crossref_records(query, limit, timeout=25):
    response = requests.get(
        CROSSREF_URL,
        params={
            "query.bibliographic": query,
            "rows": limit,
            "select": "DOI,title,author,container-title,published,published-print,issued,abstract,type,URL",
        },
        headers={"User-Agent": USER_AGENT},
        timeout=timeout,
    )
    if not response.ok:
        raise RuntimeError(f"Crossref respondió HTTP {response.status_code}.")
    items = response.json().get("message", {}).get("items", [])
    records = []
    for item in items:
        if item.get("type") not in (None, "journal-article"):
            continue
        title_values = item.get("title", []) or []
        title = _text(title_values[0] if title_values else "", 500)
        doi = str(item.get("DOI", "")).strip()
        url = f"https://doi.org/{doi}" if doi else str(item.get("URL", "")).strip()
        if not title or not url:
            continue
        containers = item.get("container-title", []) or []
        records.append({
            "title": title,
            "url": url,
            "authors": _authors(item, crossref=True),
            "journal": _text(containers[0] if containers else "", 180),
            "year": _year(item, crossref=True),
            "doi": doi,
            "abstract": _text(item.get("abstract", "")),
            "source": "Crossref",
            "kind": "Artículo de revista" if item.get("type") == "journal-article" else "Tipo no informado",
        })
    return records


def search_records(tema, limite=8, *, timeout=25):
    """Return structured public metadata and provider failures separately."""
    query = re.sub(r"\s+", " ", str(tema or "")).strip()
    if not query:
        raise RuntimeError("Falta el tema para buscar artículos científicos.")
    limit = max(1, min(10, int(limite)))
    records, errors = [], []
    for label, search in (("Europe PMC", _pmc_records), ("Crossref", _crossref_records)):
        try:
            records.extend(search(query[:180], limit, timeout=timeout))
        except (requests.RequestException, ValueError, AttributeError, TypeError, RuntimeError) as exc:
            errors.append(f"{label}: {exc}")

    unique, seen = [], set()
    for item in records:
        identity = item.get("doi", "").lower() or re.sub(r"\W+", " ", item["title"].lower()).strip()
        if identity in seen:
            continue
        seen.add(identity)
        unique.append(item)
    return unique, errors


def buscar_articulos(tema, limite=8):
    """Return the legacy Markdown and link tuple."""
    unique, errors = search_records(tema, limite)
    if not unique:
        detail = " ".join(errors) or "no se hallaron resultados con título y enlace verificable"
        raise RuntimeError(f"No se encontraron registros académicos. {detail}")

    sections = [
        "## Búsqueda académica gratuita: Europe PMC + Crossref",
        "Europe PMC aporta registros biomédicos y resúmenes disponibles. Crossref amplía la búsqueda con metadatos bibliográficos de revistas; algunos registros de Crossref no tienen resumen. Un registro o resumen no sustituye la lectura del trabajo completo ni la evaluación de su método, muestra y límites.",
    ]
    sources = []
    for item in unique:
        sources.append((item["title"], item["url"]))
        summary = item["abstract"] or "Crossref no proporcionó un resumen para este registro. Revisá el artículo completo antes de usarlo como evidencia."
        sections.append(
            f"### {item['title']}\n"
            f"Base: {item['source']} | Autores: {item['authors'] or 'no informados'} | Revista: {item['journal'] or 'no informada'} | Año: {item['year'] or 'no informado'}\n"
            f"Tipo: {item['kind'] or 'no informado'} | DOI: {item['doi'] or 'no informado'}\n"
            f"Resumen: {summary}\nURL: {item['url']}"
        )
    if errors:
        sections.append("Nota de conexión: " + " | ".join(errors))
    return "\n\n".join(sections), sources

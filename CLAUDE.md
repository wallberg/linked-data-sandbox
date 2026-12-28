# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A sandbox of standalone Python scripts (rdflib-based) for harvesting Linked Data about University of Maryland (UMD) resources from various sources, serializing it to TriG, and querying it with SPARQL in a local Jena Fuseki server. There is no package, no test suite, and no build step: each script is run directly.

## Environment setup

This is a uv project (non-package: `[tool.uv] package = false`). Direct dependencies are in `pyproject.toml`, exact pins in `uv.lock`, and the Python version in `.python-version` (3.11).

```bash
uv sync                          # create .venv and install deps
uv add <pkg> / uv add --dev <pkg> # add a dependency
cd drum && uv run python drum.py  # run a script
uv run ruff check .               # lint (ruff is the only lint tool)
uv run rdfpipe ...                # rdflib's CLI, used by aspace/fetch.sh
```

## Architecture

### Per-source harvesters (one directory per source)

Each source directory has a harvester script that builds an rdflib `Dataset` with a single named graph whose identifier is the source's base URL (e.g. `https://drum.lib.umd.edu/`, `https://datadryad.org/`, `https://orcid.org/`, `https://www.wikidata.org/`, `https://archives.lib.umd.edu/`), then writes a `<source>.trig` file into the current working directory. Run them from within their directory.

- `drum/drum.py`: OAI-PMH harvest (`qdc` metadata) of DRUM (DSpace); injects `rdf:about` into each qualified-DC element and parses it as RDF/XML.
- `dryad/dryad.py`: pages the Dryad v2 search API filtered by the UMD ROR id, parsing each dataset's JSON-LD.
- `orcid/orcid.py`: searches the ORCID public API for UMD affiliates, then fetches each profile (turtle + json-ld). It caches per-iD TriG files in `~/git/linked-data-sandbox/.cache/orcid` (hard-coded path) so it can be restarted.
- `wikidata/wikidata.py`: runs a SPARQL query against query.wikidata.org and fetches each entity's `.ttl`. `stream.py` / `stream-kafka.py` consume the Wikimedia recentchange SSE stream (the Kafka variant publishes to `localhost:9092`, topic `wikidata-activitystream`).
- `aspace/`: ArchivesSpace. `aspace-fetch-resources.py` walks the public sitemap and extracts embedded JSON-LD (and de-duplicates repository `schema:address` bnodes). `aspace-fetch-objects.py` uses the ArchivesSnake API and needs `ASPACE_API_URL`, `ASPACE_API_USERNAME`, `ASPACE_API_PASSWORD`, `ASPACE_PUBLIC_URL`, loaded from `../.env`.
- `BenWallberg/`: small experiments fetching a Solid POD profile and ORCID record.

### SPARQL querying via Fuseki

`server/docker-compose.yaml` runs a locally built `jena-fuseki:latest` image (from stain/jena-docker) on port 3030. The generated `.trig` files are loaded into a dataset named `ld`. Each source directory's `query.sh` / `update.sh` run `query.rq` / `update.rq` against `http://localhost:3030/ld/query` / `/ld/update` using Jena's `s-query` / `s-update`. Queries scope to a source with `FROM <named-graph-iri>`.

### Top-level persistent-store scripts

`fetch.py`, `dump.py`, `export.py` and `config.py` are an earlier approach: `fetch.py` reads the seed IRIs and graph identifiers from `config.yaml`, parses them into a BerkeleyDB-backed `Dataset` at `./storedb`, and follows linked objects whose IRIs match the `follows` prefixes. `export.py` serializes that store to TriG. `dump.py` opens the store with the `LevelDB` plugin rather than BerkeleyDB, so it won't read what `fetch.py` writes. The `berkeleydb` backend is deliberately not a dependency (it is being replaced), so these scripts won't run as-is.

## Notes

- Generated output (`*.ttl`, `*.trig`, `*.json`, `*.xml`, `*.html`, `*.txt`, `storedb/`, `.env`, `*test.py`) is gitignored. Don't expect harvested data to be in the repo.
- Harvesters hit live public APIs and some (ORCID, ASpace sitemap, DRUM OAI) take a long time to run.

from pathlib import Path

import requests
from rdflib import Dataset, Namespace

# Wikimedia rejects generic client User-Agents (e.g. python-requests, Python-urllib)
# https://foundation.wikimedia.org/wiki/Policy:Wikimedia_Foundation_User-Agent_Policy
session = requests.Session()
session.headers["User-Agent"] = (
    "LinkedDataSandbox/0.1 (https://github.com/wallberg/linked-data-sandbox)"
)


def query_wikidata(sparql_query):
    url = "https://query.wikidata.org/sparql"
    headers = {"Accept": "application/sparql-results+json"}
    params = {"query": sparql_query}

    response = session.get(url, headers=headers, params=params)
    response.raise_for_status()

    results = response.json()
    return results


# Example usage
sparql_query = """
SELECT DISTINCT ?item ?itemLabel ?itemDescription
WHERE {
    ?item wdt:P485 wd:Q7895690. # Anything with archives at University of Maryland Libraries

    SERVICE wikibase:label { bd:serviceParam wikibase:language "en" }

}
"""

results = query_wikidata(sparql_query)
# print(json.dumps(results, indent=2))

SCHEMA = Namespace("http://schema.org/")
ASPACE = Namespace("https://archives.lib.umd.edu/")

ds = Dataset()
ds.bind("schema", SCHEMA)
ds.bind("aspace", ASPACE)

g = ds.graph("https://www.wikidata.org/")

for binding in results["results"]["bindings"]:
    item = binding.get("item", {}).get("value", "")
    entity = item.split("/")[-1]  # Extract entity ID from URL
    ttl_url = f"https://www.wikidata.org/wiki/Special:EntityData/{entity}.ttl"
    print(ttl_url)
    response = session.get(ttl_url)
    response.raise_for_status()
    g.parse(data=response.text, format="turtle", publicID=ttl_url)

ds.serialize(destination=Path("./wikidata.trig"), format="trig")

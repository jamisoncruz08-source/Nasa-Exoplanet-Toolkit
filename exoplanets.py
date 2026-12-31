"""NASA Exoplanet Archive and image library access."""

import re
from urllib.parse import urlparse

import requests

PLANET_FIELDS = ("pl_name", "hostname", "discoverymethod", "disc_year", "pl_rade",
                 "pl_bmasse", "pl_orbper", "pl_eqt", "sy_dist")
MEASUREMENTS = (("pl_bmasse", "Mass", "Earth masses"),
                ("pl_rade", "Radius", "Earth radii"),
                ("pl_orbper", "Orbital period", "days"),
                ("pl_eqt", "Equilibrium temperature", "K"))

def load_exoplanet(planet_name):

    url = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"

    safe_name = planet_name.strip().upper().replace("'", "''")
    query = f"""
    SELECT pl_name, hostname, discoverymethod, disc_year,
           pl_rade, pl_bmasse, pl_orbper, pl_eqt, sy_dist
    FROM pscomppars
    WHERE UPPER(pl_name) = '{safe_name}'
    """

    params = {
        "query": query,
        "format": "json"
    }

    response = requests.get(url, params=params, timeout=30)
    response.raise_for_status()

    data = response.json()

    if not isinstance(data, list):
        raise ValueError("Expected a list of planet records.")
    if not data:
        return None
    if not isinstance(data[0], dict) or not isinstance(data[0].get("pl_name"), str):
        raise ValueError("Invalid planet record from the archive.")

    return data[0]

def find_planet_image(name):
    """Find a NASA library image whose title identifies this planet."""
    parts = re.findall(r"[A-Za-z0-9]+", name)
    if not parts:
        return None
    pattern = re.compile(r"(?<![A-Za-z0-9])" + r"[\s-]*".join(map(re.escape, parts))
                         + r"(?![A-Za-z0-9])", re.IGNORECASE)
    # NASA often indexes designations without the space before the planet letter.
    compact = re.sub(r"\s+([a-z])$", r"\1", name.strip(), flags=re.IGNORECASE)
    queries = list(dict.fromkeys([compact, name, re.sub(r"\s+[a-z]$", "", name.strip(), flags=re.IGNORECASE)]))
    for query in queries:
        response = requests.get("https://images-api.nasa.gov/search", params={
            "q": query, "media_type": "image", "page_size": 30,
        }, timeout=20)
        response.raise_for_status()
        payload = response.json()
        items = payload.get("collection", {}).get("items", []) if isinstance(payload, dict) else []
        for item in items:
            if not isinstance(item, dict):
                continue
            data = item.get("data") or []
            if not data or not isinstance(data[0], dict):
                continue
            info = data[0]
            if not pattern.search(str(info.get("title", ""))) or not info.get("nasa_id"):
                continue
            for link in item.get("links") or []:
                url = link.get("href", "") if isinstance(link, dict) else ""
                parsed = urlparse(url)
                if parsed.scheme == "https" and parsed.hostname == "images-assets.nasa.gov":
                    return {"url": url, "title": info.get("title", ""),
                            "id": info["nasa_id"],
                            "credit": info.get("secondary_creator") or info.get("center") or "NASA Image and Video Library"}
    return None

"""Portable snapshots of exoplanet history and comparison measurements."""

import json
import math
from pathlib import Path
from tempfile import NamedTemporaryFile

from exoplanets import PLANET_FIELDS


def _record(planet):
    if not isinstance(planet, dict):
        raise ValueError("Expected a planet record.")
    name = planet.get("pl_name")
    if not isinstance(name, str) or not name.strip():
        raise ValueError("Each planet needs a name.")
    for field in PLANET_FIELDS[1:]:
        value = planet.get(field)
        if value is None:
            continue
        if field in ("hostname", "discoverymethod"):
            if not isinstance(value, str):
                raise ValueError(f"Invalid text for {field}.")
        elif type(value) not in (int, float) or not math.isfinite(value):
            raise ValueError(f"Invalid measurement for {field}.")
    return {field: planet.get(field) for field in PLANET_FIELDS}


def load_session(path):
    """Validate the entire snapshot before replacing the active session."""
    with Path(path).open(encoding="utf-8-sig") as source:
        data = json.load(source)
    if not isinstance(data, dict) or data.get("format") != "nasa-toolkit-session" or data.get("version") != 1:
        raise ValueError("Choose a NASA Toolkit session file in version 1 format.")
    if not isinstance(data.get("history"), list) or not data["history"] or "comparison" not in data:
        raise ValueError("The session is missing its planet history or comparison field.")
    history = {}
    for item in data["history"]:
        planet = _record(item)
        key = planet["pl_name"].casefold()
        if key in history:
            raise ValueError("The session contains duplicate planet names.")
        history[key] = planet
    pair = data["comparison"]
    if pair is not None:
        if not isinstance(pair, list) or len(pair) != 2:
            raise ValueError("A comparison must contain two planet records.")
        pair = tuple(_record(item) for item in pair)
        if any(item["pl_name"].casefold() not in history for item in pair):
            raise ValueError("The comparison refers to a planet missing from history.")
    return history, pair


def save_session(path, history, comparison):
    """Write beside the destination so an interrupted save preserves the old file."""
    path = Path(path)
    if not history:
        raise ValueError("Search for a planet before saving a session.")
    snapshot = {
        "format": "nasa-toolkit-session",
        "version": 1,
        "history": [_record(p) for p in history.values()],
        # A later lookup may have refreshed a measurement in the history.
        "comparison": [_record(p) for p in comparison] if comparison else None,
    }
    with NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8", delete=False) as output:
        temporary = Path(output.name)
        try:
            json.dump(snapshot, output, indent=2, ensure_ascii=False, allow_nan=False)
            output.write("\n")
            output.close()
            temporary.replace(path)
        finally:
            output.close()
            temporary.unlink(missing_ok=True)

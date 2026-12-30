"""Load Galileo UVS index metadata and download original PDS products."""

import argparse
from contextlib import suppress
import csv
from dataclasses import dataclass
from datetime import datetime
import io
from pathlib import Path
import re
import xml.etree.ElementTree as ET

import requests

UVS_INDEX_URL = (
    "https://pds-atmospheres.nmsu.edu/data_and_services/atmospheres_data/"
    "Galileo/logs/Galileo_Orbiter_UVS_Raw_Data_Index.csv"
)
PDS_PRODUCT_DIRECTORY = "https://atmos.nmsu.edu/PDS/data/PDS4/go_uvs_bundle/uvs/DAT/"
DEFAULT_DATA_DIRECTORY = Path(__file__).resolve().parent / "data" / "galileo_uv"
REQUIRED_COLUMNS = {"URN", "START_TIME", "STOP_TIME", "TARGET", "FILE_NAME", "FILE_SIZE(MB)"}


@dataclass(frozen=True)
class UVSObservation:
    """An index entry. Times retain the archive's UTC offset."""

    urn: str
    start_time: datetime
    stop_time: datetime
    target: str
    file_name: str
    file_size_mb: float


def parse_uvs_index(text, target=None):
    """Parse index CSV text, optionally filtering by an exact target name.

    Invalid rows raise ValueError with a row number rather than silently
    discarding potentially important observation metadata.
    """
    reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff"), newline=""), skipinitialspace=True)
    if not reader.fieldnames:
        raise ValueError("The UVS index is empty.")
    reader.fieldnames = [name.strip().upper() for name in reader.fieldnames]
    missing = REQUIRED_COLUMNS.difference(reader.fieldnames)
    if missing:
        raise ValueError(f"UVS index is missing columns: {', '.join(sorted(missing))}")

    wanted = target.strip().casefold() if target else None
    observations = []
    for row in reader:
        try:
            values = {key: (row[key] or "").strip() for key in REQUIRED_COLUMNS}
            if wanted and values["TARGET"].casefold() != wanted:
                continue
            if not values["URN"] or not values["FILE_NAME"] or not values["TARGET"]:
                raise ValueError("Missing observation identifier, target or filename")
            start = datetime.fromisoformat(values["START_TIME"].replace("Z", "+00:00"))
            stop = datetime.fromisoformat(values["STOP_TIME"].replace("Z", "+00:00"))
            if start.tzinfo is None or stop.tzinfo is None or stop < start:
                raise ValueError("Expected ordered, timezone-aware observation times")
            size = float(values["FILE_SIZE(MB)"])
            if not 0 <= size < float("inf"):
                raise ValueError("Invalid file size")
            observations.append(UVSObservation(values["URN"], start, stop, values["TARGET"],
                                               values["FILE_NAME"], size))
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError(f"Invalid UVS index row near line {reader.line_num}: {error}") from error
    return observations


def load_uvs_index(path=None, target=None, timeout=30):
    """Load the public index, or read a previously saved CSV from path."""
    if path is None:
        response = requests.get(UVS_INDEX_URL, timeout=timeout)
        response.raise_for_status()
        text = response.content.decode("utf-8-sig")
    else:
        with Path(path).expanduser().open(encoding="utf-8-sig", newline="") as file:
            text = file.read()
    return parse_uvs_index(text, target=target)


def product_label_url(label_name):
    """Return the archive URL for a simple UVS label filename."""
    if not re.fullmatch(r"[A-Za-z0-9_]+\.LBL", label_name, re.IGNORECASE):
        raise ValueError("Expected a UVS .LBL filename from the index.")
    return PDS_PRODUCT_DIRECTORY + label_name[:-4].upper() + ".xml"


def _fetch_bytes(url, limit, timeout):
    """Fetch a bounded response without writing partial files to disk."""
    response = requests.get(url, timeout=timeout, stream=True)
    try:
        response.raise_for_status()
        data = bytearray()
        for chunk in response.iter_content(chunk_size=65536):
            data.extend(chunk)
            if len(data) > limit:
                raise ValueError(f"Archive file exceeds the {limit // (1024 * 1024)} MiB limit.")
        if not data:
            raise ValueError("Archive returned an empty file.")
        return bytes(data)
    finally:
        response.close()


def download_observation(label_name, directory=None, timeout=30):
    """Save the PDS XML label and its referenced raw DAT file without overwriting."""
    url = product_label_url(label_name)
    xml_name = label_name[:-4].upper() + ".xml"
    expected_data_name = label_name[:-4].upper() + ".DAT"
    folder = Path(directory).expanduser() if directory is not None else DEFAULT_DATA_DIRECTORY
    paths = (folder / xml_name, folder / expected_data_name)
    if any(path.exists() for path in paths):
        raise FileExistsError("A label or data file already exists. Choose another folder.")

    label = _fetch_bytes(url, 2 * 1024 * 1024, timeout)
    try:
        root = ET.fromstring(label)
    except ET.ParseError as error:
        raise ValueError("Archive returned an invalid XML label.") from error
    if root.tag.split("}")[-1] != "Product_Observational":
        raise ValueError("Expected a PDS observational label.")
    data_name = root.findtext("./{*}File_Area_Observational/{*}File/{*}file_name", "").strip()
    if data_name.upper() != expected_data_name:
        raise ValueError("The label does not reference the expected raw data file.")
    raw = _fetch_bytes(PDS_PRODUCT_DIRECTORY + expected_data_name, 128 * 1024 * 1024, timeout)

    folder.mkdir(parents=True, exist_ok=True)
    created = []
    try:
        for path, content in zip(paths, (label, raw)):
            with path.open("xb") as file:
                created.append(path)
                file.write(content)
    except OSError:
        for path in created:
            with suppress(OSError):
                path.unlink()
        raise
    return paths


def main():
    parser = argparse.ArgumentParser(description="List Galileo UVS observation metadata.")
    parser.add_argument("--index", type=Path, help="Read a local UVS index CSV instead of the archive")
    parser.add_argument("--target", default="EUROPA", help="Exact target name (default: EUROPA)")
    parser.add_argument("--limit", type=int, default=10, help="Maximum rows to display (default: 10)")
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be positive")
    try:
        observations = load_uvs_index(args.index, target=args.target)
    except (requests.RequestException, OSError, UnicodeError, ValueError) as error:
        parser.exit(1, f"Could not load UVS index: {error}\n")
    print(f"{len(observations)} matching UVS observations for {args.target}.")
    for entry in observations[:args.limit]:
        print(f"{entry.start_time.isoformat()}  {entry.target}  {entry.file_name}  "
              f"({entry.file_size_mb:g} MB)\n  {entry.urn}")


if __name__ == "__main__":
    main()

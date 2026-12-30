"""Lightweight Rich browser for Galileo UVS observation metadata."""

import webbrowser
from datetime import timezone

import requests

from galileo_uv import download_observation, load_uvs_index, product_label_url
from station_ui import notice, render_menu, render_table, menu_choice

ARCHIVE_GUIDE = (
    "https://pds.nasa.gov"
)
PAGE_SIZE = 10


def open_source(url):
    notice(f"Source: {url}")
    try:
        if not webbrowser.open(url):
            notice("Open the source link above in your browser.", "station.warning")
    except (OSError, webbrowser.Error) as error:
        notice(f"Could not open browser: {error}", "station.warning")


def product_source(observation):
    """Return the PDS XML label URL for a safely named index entry."""
    try:
        return product_label_url(observation.file_name)
    except ValueError:
        return None


def show_instrument_info():
    render_table("Galileo UV Spectrometer", ("Instrument", "Information"), (
        ("Mission", "Galileo Orbiter"),
        ("Coverage", "113–432 nm"),
        ("G channel", "113–192 nm"),
        ("F channel", "162–323 nm"),
        ("N channel", "282–432 nm"),
        ("Research focus", "Europa and other Jovian targets"),
    ))
    notice("Observation labels and raw data files can be downloaded. Spectral decoding and calibration are outside the current scope.")


def browse_observations(cache):
    target = input("Target [EUROPA], blank uses Europa: ").strip().upper() or "EUROPA"
    if target not in cache:
        try:
            loaded = load_uvs_index(target=target)
        except (requests.RequestException, OSError, UnicodeError, ValueError) as error:
            notice(f"Could not load UVS index: {error}", "station.error")
            return
        cache[target] = loaded
    observations = cache[target]
    if not observations:
        notice(f"No UVS observations found for {target}.", "station.warning")
        return

    page = 0
    while True:
        start = page * PAGE_SIZE
        entries = observations[start:start + PAGE_SIZE]
        rows = [(str(start + i), item.start_time.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), item.file_name)
                for i, item in enumerate(entries, 1)]
        render_table(f"{target} observations · page {page + 1}", ("#", "Start", "Label"), rows)
        choice = input("Observation number, N next, P previous, B back: ").strip().lower()
        if choice == "b":
            return
        if choice == "n" and start + PAGE_SIZE < len(observations):
            page += 1
        elif choice == "p" and page > 0:
            page -= 1
        elif choice.isascii() and choice.isdecimal() and start < int(choice) <= start + len(entries):
            item = observations[int(choice) - 1]
            render_table("Observation details", ("Field", "Value"), (
                ("Target", item.target), ("Start", item.start_time.isoformat()),
                ("Stop", item.stop_time.isoformat()), ("Label", item.file_name),
                ("Reported size (MB)", item.file_size_mb), ("PDS identifier", item.urn),
            ))
            url = product_source(item)
            if url:
                notice(f"PDS label: {url}")
                notice("The raw .DAT file is binary and requires a compatible byte decoder "
                       "to read its measurements. A decoder is not included in this toolkit.", "station.warning")
                if input("Open label in browser? [y/N]: ").strip().lower() == "y":
                    open_source(url)
                if input("Download raw data and XML label? [y/N]: ").strip().lower() == "y":
                    try:
                        label_path, data_path = download_observation(item.file_name)
                        notice(f"Saved label: {label_path}\nSaved raw data: {data_path}", "station.success")
                    except (requests.RequestException, OSError, ValueError) as error:
                        notice(f"Download failed: {error}", "station.error")
        else:
            notice("Choose a listed number or an available navigation option.", "station.warning")


def galileo_menu():
    cache = {}
    while True:
        render_menu("Galileo UV research", ((1, "Instrument information"),
                    (2, "Browse observations"), (3, "Open NASA archive guide"), (0, "Back")))
        choice = menu_choice()
        if choice == "0":
            return
        if choice == "1":
            show_instrument_info()
        elif choice == "2":
            browse_observations(cache)
        elif choice == "3":
            open_source(ARCHIVE_GUIDE)
        else:
            notice("Invalid selection. Try again.", "station.warning")

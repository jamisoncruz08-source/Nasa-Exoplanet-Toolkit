
import requests
import math
import csv
import html
import re
import tempfile
import webbrowser
from pathlib import Path
from urllib.parse import quote, urlparse

from station_ui import PALETTE, menu_choice, notice, render_menu, render_table

PLANET_FIELDS = (
    "pl_name", "hostname", "discoverymethod", "disc_year", "pl_rade",
    "pl_bmasse", "pl_orbper", "pl_eqt", "sy_dist",
)
PLOT_FIELDS = (
    ("pl_bmasse", "Mass", "Earth masses"),
    ("pl_rade", "Radius", "Earth radii"),
    ("pl_orbper", "Orbital period", "Days"),
    ("pl_eqt", "Equilibrium temperature", "K"),
)


# ==========================================
# NASA EXOPLANET LOOKUP
# ==========================================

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


def display_planet(planet):

    fields = {
        "pl_name": "Planet Name",
        "hostname": "Host Star",
        "discoverymethod": "Discovery Method",
        "disc_year": "Discovery Year",
        "pl_rade": "Radius (Earth Radii)",
        "pl_bmasse": "Mass (Earth Masses)",
        "pl_orbper": "Orbital Period (Days)",
        "pl_eqt": "Equilibrium Temperature (K)",
        "sy_dist": "Distance (Parsecs)"
    }

    rows = []
    for key, label in fields.items():

        value = planet.get(key)

        if value is None:
            continue

        if isinstance(value, float) and math.isnan(value):
            continue

        rows.append((label, value))
    render_table("Exoplanet information", ("Measurement", "Value"), rows)


def retrieve_planet(name, history):
    planet = load_exoplanet(name)
    if planet:
        history[planet["pl_name"].casefold()] = planet
    return planet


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


def view_planet_images(planets):
    """Open an opt-in browser view with one or two credited images."""
    if input("View NASA imagery in your browser? [y/n]: ").strip().lower() != "y":
        return
    cards = []
    found = False
    for planet in planets:
        name = planet["pl_name"]
        try:
            image = find_planet_image(name)
        except (requests.RequestException, ValueError) as error:
            print(f"Image search failed for {name}: {error}")
            image = None
        heading = html.escape(name)
        if image:
            found = True
            source = "https://images.nasa.gov/details/" + quote(str(image["id"]), safe="")
            cards.append(f'<section><h2>{heading}</h2><img src="{html.escape(image["url"], quote=True)}" '
                         f'alt="{heading}"><p>{html.escape(str(image["title"]))}</p>'
                         f'<p>Credit: {html.escape(str(image["credit"]))} · '
                         f'<a href="{html.escape(source, quote=True)}">NASA source</a></p></section>')
        else:
            cards.append(f'<section><h2>{heading}</h2><p>No matching NASA image found.</p></section>')
    if not found:
        print("No NASA images available to display.")
        return
    page = ('<!doctype html><html lang="en"><meta charset="utf-8"><title>Planet imagery</title>'
            '<style>body{font:16px system-ui;background:#101827;color:#eef4ff;margin:2rem}'
            'main{display:flex;gap:1.5rem;flex-wrap:wrap}section{background:#202e43;padding:1rem;'
            'border-radius:12px;flex:1;min-width:250px}img{width:100%;max-width:700px;height:auto}'
            'a{color:#9dd5ff}</style><h1>NASA planet imagery</h1>'
            '<p>Images may be artist concepts or observations. See each NASA source for details.</p>'
            '<main>' + ''.join(cards) + '</main></html>')
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", suffix=".html",
                                         prefix="nasa_planets_", delete=False) as file:
            file.write(page)
            path = Path(file.name).resolve()
        if not webbrowser.open(path.as_uri()):
            print(f"Open this page in your browser: {path}")
    except (OSError, webbrowser.Error) as error:
        print(f"Could not open image viewer: {error}")


def compare_planets(history):
    print("\n--- COMPARE EXOPLANETS ---")
    first_name = input("First planet (blank to cancel): ").strip()
    if not first_name:
        return
    second_name = input("Second planet (blank to cancel): ").strip()
    if not second_name:
        return

    try:
        first = retrieve_planet(first_name, history)
        if not first:
            print(f"No matching exoplanet found for {first_name}.")
            return
        second = retrieve_planet(second_name, history)
        if not second:
            print(f"No matching exoplanet found for {second_name}.")
            return
    except (requests.RequestException, ValueError) as error:
        print("Archive lookup error:", error)
        return

    measurements = (
        ("pl_bmasse", "Mass", "Earth masses"),
        ("pl_rade", "Radius", "Earth radii"),
        ("pl_orbper", "Orbital period", "days"),
        ("pl_eqt", "Equilibrium temp.", "K"),
    )

    def measurement(value, unit):
        if value is None or (isinstance(value, float) and not math.isfinite(value)):
            return "Unavailable"
        return f"{round(value, 3) if isinstance(value, float) else value} {unit}"

    rows = [(label, measurement(first.get(key), unit), measurement(second.get(key), unit))
            for key, label, unit in measurements]
    render_table("Planet comparison", ("Measurement", first["pl_name"], second["pl_name"]), rows)
    view_planet_images([first, second])


def show_history(history):
    planets = list(history.values())
    if not planets:
        print("No planets researched this session.")
    for index, planet in enumerate(planets, 1):
        print(f"{index}. {planet['pl_name']}")
    return planets


def export_csv(history):
    if not history:
        print("Search for or compare planets first.")
        return
    path = Path(input("CSV filename [exoplanets.csv]: ").strip() or "exoplanets.csv").expanduser()
    try:
        with path.open("x", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=PLANET_FIELDS, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(history.values())
        notice(f"Saved CSV to {path.resolve()}", "station.success")
    except OSError as error:
        notice(f"Could not save CSV: {error}", "station.error")


def plot_comparison(history):
    if len(history) < 2:
        print("Search for or compare at least two distinct planets first.")
        return
    try:
        from matplotlib.figure import Figure
        from matplotlib.backends.backend_agg import FigureCanvasAgg
    except ImportError:
        print("Plotting requires Matplotlib. Install it with: python -m pip install matplotlib")
        return

    planets = show_history(history)
    try:
        choices = input("Choose two planet numbers separated by a comma: ").split(",")
        a, b = (int(choice.strip()) for choice in choices)
        if a == b or not (1 <= a <= len(planets) and 1 <= b <= len(planets)):
            raise ValueError
    except ValueError:
        print("Enter two different numbers from the list, such as 1,2.")
        return

    selected = [planets[a - 1], planets[b - 1]]
    names = [planet["pl_name"] for planet in selected]
    figure = Figure(figsize=(10, 7), layout="constrained")
    FigureCanvasAgg(figure)
    axes = figure.subplots(2, 2)
    for axis, (key, label, unit) in zip(axes.flat, PLOT_FIELDS):
        axis.set_title(label)
        axis.set_ylabel(unit)
        axis.set_xticks([0, 1], names, rotation=12)
        for index, planet in enumerate(selected):
            value = planet.get(key)
            if isinstance(value, (int, float)) and math.isfinite(value):
                axis.bar(index, value, color=(PALETTE["blue"], PALETTE["orange"])[index])
            else:
                axis.text(index, 0.05, "Unavailable", ha="center", transform=axis.get_xaxis_transform())
    figure.suptitle("Exoplanet comparison")
    path = Path(input("PNG filename [planet_comparison.png]: ").strip() or "planet_comparison.png").expanduser()
    try:
        with path.open("xb") as file:
            figure.savefig(file, format="png", dpi=150)
        notice(f"Saved plot to {path.resolve()}", "station.success")
    except OSError as error:
        notice(f"Could not save plot: {error}", "station.error")


def exoplanet_menu(history):
    while True:
        render_menu("Exoplanet research", ((1, "Search planet"), (2, "Compare two planets"),
                    (3, "Export session to CSV"), (4, "View session history"),
                    (5, "Save comparison plot"), (0, "Back to main menu")))
        choice = menu_choice()
        if choice == "0":
            break
        if choice == "2":
            compare_planets(history)
            continue
        if choice == "3":
            export_csv(history)
            continue
        if choice == "4":
            show_history(history)
            continue
        if choice == "5":
            plot_comparison(history)
            continue
        if choice != "1":
            notice("Invalid selection. Try again.", "station.warning")
            continue
        planet_name = input("Input Planet (blank to cancel): ").strip()
        if not planet_name:
            continue
        try:
            planet = retrieve_planet(planet_name, history)
            if planet:
                display_planet(planet)
                view_planet_images([planet])
            else:
                notice("No matching exoplanet found.", "station.warning")
        except requests.RequestException as error:
            notice(f"API connection error: {error}", "station.error")
        except ValueError as error:
            notice(f"Invalid archive response: {error}", "station.error")


# ==========================================
# GALILEO UV SPECTROMETER
# ==========================================

def uv_spectrometer():

    print("\n" + "=" * 45)
    print("       GALILEO UV SPECTROMETER")
    print("=" * 45)

    print(""" This IS ONLY A PREVIEW OF WHATS TO COME!!!
Instrument: Ultraviolet Spectrometer (UVS)
Mission: Galileo Orbiter

Wavelength Coverage:
113 - 432 nanometers

Detector Channels:

G Channel: 113 - 192 nm
F Channel: 162 - 323 nm
N Channel: 282 - 432 nm

These channels overlap, which is useful when understanding the instrument's coverage.

Scientific Applications:

1. Ultraviolet spectral observations
2. Planetary atmospheric studies
3. Surface reflectance measurements
4. Investigation of atmospheric emissions
5. Study of Jupiter and its moons

Research Target:
Europa

Primary Research Interest:
Atmospheric composition and UV emissions.
""")

    print("=" * 45)

    input("\nPress ENTER to return to the main menu...")


# ==========================================
# MAIN MENU
# ==========================================

def main():
    history = {}
    while True:
        render_menu("NASA Space Research Toolkit", ((1, "Exoplanet Lookup"),
                    (2, "UV Spectrometer Information"), (3, "Exit")))
        choice = menu_choice()

        if choice == "1":

            exoplanet_menu(history)

        elif choice == "2":

            uv_spectrometer()

        elif choice == "3":

            notice("Closing research toolkit...", "station.success")
            break

        else:

            notice("Invalid selection. Try again.", "station.warning")


if __name__ == "__main__":
    main()

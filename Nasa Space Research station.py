
import requests
import math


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

    print("\n" + "=" * 45)
    print("           EXOPLANET INFORMATION")
    print("=" * 45)

    for key, label in fields.items():

        value = planet.get(key)

        if value is None:
            continue

        if isinstance(value, float) and math.isnan(value):
            continue

        print(f"{label:<25}: {value}")

    print("=" * 45)


def compare_planets():
    print("\n--- COMPARE EXOPLANETS ---")
    first_name = input("First planet (blank to cancel): ").strip()
    if not first_name:
        return
    second_name = input("Second planet (blank to cancel): ").strip()
    if not second_name:
        return

    try:
        first = load_exoplanet(first_name)
        if not first:
            print(f"No matching exoplanet found for {first_name}.")
            return
        second = load_exoplanet(second_name)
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

    print("\n--- PLANET COMPARISON ---")
    print(f"{'Measurement':<22} {first['pl_name']:<25} {second['pl_name']}")
    for key, label, unit in measurements:
        print(f"{label:<22} {measurement(first.get(key), unit):<25} "
              f"{measurement(second.get(key), unit)}")


def exoplanet_menu():
    while True:
        print("\n--- EXOPLANET RESEARCH ---")
        print("1. Search planet")
        print("2. Compare two planets")
        print("0. Back to main menu")
        choice = input("\nSelect an option: ").strip()
        if choice == "0":
            break
        if choice == "2":
            compare_planets()
            continue
        if choice != "1":
            print("Invalid selection. Try again.")
            continue
        planet_name = input("Planet (blank to cancel): ").strip()
        if not planet_name:
            continue
        try:
            planet = load_exoplanet(planet_name)
            if planet:
                display_planet(planet)
            else:
                print("No matching exoplanet found.")
        except requests.RequestException as error:
            print("API connection error:", error)
        except ValueError as error:
            print("Invalid archive response:", error)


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

    while True:

        print("\n")
        print("=" * 45)
        print("        NASA SPACE RESEARCH TOOLKIT")
        print("=" * 45)

        print("1. Exoplanet Lookup")
        print("2. UV Spectrometer Information")
        print("3. Exit")

        choice = input("\nSelect an option: ").strip()

        if choice == "1":

            exoplanet_menu()

        elif choice == "2":

            uv_spectrometer()

        elif choice == "3":

            print("\nClosing research toolkit...")
            break

        else:

            print("\nInvalid selection. Try again.")


if __name__ == "__main__":
    main()

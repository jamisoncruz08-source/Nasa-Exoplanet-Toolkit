
import requests
import math


def load_exoplanet(planet_name):

    url = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"

    # Prevent SQL string issues
    safe_name = planet_name.replace("'", "''")

    query = f"""
    SELECT
        pl_name,
        hostname,
        discoverymethod,
        disc_year,
        pl_rade,
        pl_bmasse,
        pl_orbper,
        pl_eqt,
        sy_dist
    FROM pscomppars
    WHERE pl_name = '{safe_name}'
    """

    params = {
        "query": query,
        "format": "json"
    }

    response = requests.get(
        url,
        params=params,
        timeout=30
    )

    response.raise_for_status()

    data = response.json()

    if not data:
        return None

    return data[0]


# =================================
# DISPLAY PLANET INFORMATION
# =================================

def display_planet(planet):

    fields = {
        "pl_name": ("Planet Name", ""),
        "hostname": ("Host Star", ""),
        "discoverymethod": ("Discovery Method", ""),
        "disc_year": ("Discovery Year", ""),
        "pl_rade": ("Planet Radius", " Earth radii"),
        "pl_bmasse": ("Planet Mass", " Earth masses"),
        "pl_orbper": ("Orbital Period", " days"),
        "pl_eqt": ("Equilibrium Temperature", " K"),
        "sy_dist": ("Distance", " parsecs")
    }

    print("\n" + "=" * 45)
    print("          EXOPLANET DATABASE")
    print("=" * 45)

    displayed = 0

    for key, (label, unit) in fields.items():

        value = planet.get(key)

        # Ignore missing values
        if value is None:
            continue

        if isinstance(value, (int, float)):
            if not math.isfinite(value):
                continue

            value = round(value, 3)

        print(f"{label:<25}: {value}{unit}")

        displayed += 1

    if displayed == 0:
        print("No available measurements.")

    print("=" * 45)


# =================================
# INTERACTIVE SEARCH
# =================================

def exoplanet_menu():

    while True:

        print("\n===== EXOPLANET LOOKUP =====")

        planet_name = input(
            "Enter planet name (or 'back'): "
        ).strip()

        if planet_name.lower() == "back":
            break

        if not planet_name:
            print("Please enter a planet name.")
            continue

        try:

            planet = load_exoplanet(planet_name)

            if planet:
                display_planet(planet)

            else:
                print("\nNo matching exoplanet found.")

        except requests.RequestException as error:

            print("\nAPI connection error:", error)

        except ValueError as error:

            print("\nInvalid API response:", error)


if __name__ == "__main__":
    exoplanet_menu()

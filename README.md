# NASA Space Research Toolkit

A PySide6 desktop application for exploring NASA exoplanet records and browsing Galileo UVS observations.

## Setup

For Windows x64, download `NASA-Toolkit.exe` from [GitHub Releases](https://github.com/jamisoncruz08-source/Nasa-Exoplanet-Toolkit/releases) and double-click it. Python is bundled. The executable is unsigned, so Windows may display a security prompt.

## Building on Windows

The first portable build used Windows 11 and Python 3.14.2 x64. Run these commands from the project root to recreate the build environment. The resulting executable is in `dist`.

```powershell
python -m venv .buildenv
.\.buildenv\Scripts\python.exe -m pip install -r requirements-windows.txt
.\build-windows.ps1
```

## Running from source

From PowerShell in the project folder, create an environment and install dependencies.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

The original `Nasa Space Research station.py` filename also launches the desktop app. Internet access is required for NASA searches, images and downloads.

## Features

- Search the NASA Exoplanet Archive and view measurements and available NASA imagery.
- Compare two planets by mass, radius, orbital period and equilibrium temperature. Save a comparison plot as PNG.
- Save and reopen exoplanet history and the last comparison offline. Export measurements to CSV.
- Browse Galileo UVS observations by target, inspect metadata, open PDS labels and download matching DAT and XML files.
- Downloaded DAT files contain binary data and require a compatible byte decoder. The app does not decode or calibrate spectra.

## Saving research sessions

Open **Session data** and choose **Save session** to write a JSON file. After restarting, choose **Open session** and select that file. Confirm replacement if you have planets in the current session. Save your current work first if you want to keep it.

The comparison view restores the saved pair and measurements. Double-click a row in **Session data** to see the stored planet details offline. A fresh search or image request uses NASA services. CSV exports contain the history records only.

## Project structure

```text
main.py                         Desktop application launcher
desktop_app.py                  PySide6 window and interaction logic
planet_sessions.py              Saved planet records and comparison snapshots
exoplanets.py                   NASA exoplanet and image searches
galileo_uv.py                   Galileo index and download functions
```

The interface uses the DawnBringer 32 color palette. Data comes from the [NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/), [NASA Image Library](https://images.nasa.gov/), and [Galileo UVS archive](https://pds-atmospheres.nmsu.edu/data_and_services/atmospheres_data/Galileo/galileo_ultraviolet.html).

See [LICENSE](LICENSE) for licensing.

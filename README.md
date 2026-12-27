# NASA Space Research Toolkit

A Python terminal toolkit for exploring exoplanet data from the NASA Exoplanet Archive. Search and compare planets, export session data, save comparison plots, and optionally view matching NASA imagery. The Galileo UV Spectrometer section is a preview for future Europa research.

## Setup

Install Python 3, then open PowerShell in the project folder. For a fresh checkout, create a virtual environment and install the dependencies.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install requests rich matplotlib
```

Matplotlib is only needed for saving plots. You can omit it from the install command if you do not need plotting.

Run the toolkit with the same Python environment.

```powershell
.\.venv\Scripts\python.exe "Nasa Space Research station.py"
```

If you already have a configured environment, use its Python executable. Internet access is required for NASA searches and images.

## Using the toolkit

The main menu opens **Exoplanet Lookup** or the **UV Spectrometer Information** preview. Choose **Exit** to close the toolkit.

In Exoplanet Lookup:

| Option | Action |
| --- | --- |
| 1 | Search for a planet by its archive name, such as `Kepler-22 b`. Capitalization is ignored. |
| 2 | Compare two planets by mass, radius, orbital period, and equilibrium temperature. |
| 3 | Export the planets researched during this session to CSV. |
| 4 | View the session history. |
| 5 | Save a four-panel PNG comparison plot using two planets from the session. |
| 0 | Return to the main menu. |

After a successful search or comparison, enter `y` at the image prompt to open a browser view. Comparison images appear side by side when matches are available. NASA imagery can include artist concepts and observations. The viewer links to the NASA source and displays available credit information. Some planets have no matching image.

Session history is kept in memory until the program exits. CSV and PNG exports use the filename you enter, or the displayed default. Existing files are not overwritten. Missing measurements may be absent from the information table and are marked unavailable in comparisons and plots.

## Data sources

- [NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/) supplies planetary and host-star measurements through its TAP service.
- [NASA Image and Video Library](https://images.nasa.gov/) supplies image search results and source links.

The Galileo UV section currently displays instrument information. Spectral data analysis is planned for later development.

## Project structure

```text
Nasa Space Research station.py   Toolkit entry point and research tools
station_ui.py                    Rich menus, tables, prompts, and color theme
```

Keep both Python files in the same folder. The terminal theme uses [DawnBringer 32](https://lospec.com/palette-list/dawnbringer-32), with colors stored locally in `station_ui.py`.

## License

See [LICENSE](LICENSE).

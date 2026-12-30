# NASA Space Research Toolkit

A Python terminal toolkit for exploring exoplanet data from the NASA Exoplanet Archive and browsing or downloading Galileo UVS observations.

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

The main menu opens **Exoplanet Lookup** or **Galileo UV Spectrometer**. Choose **Exit** to close the toolkit.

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

The Galileo UV menu shows instrument information, browses observation metadata, and opens the archive guide. Choose **Browse observations** and press Enter for Europa, or enter another exact target name. Use `N` and `P` to page through results, enter a listed number for details and its PDS label link, or enter `B` to return. Results are cached while the Galileo menu is open. Raw spectral decoding and calibration are outside the current scope.

After selecting an observation, enter `y` at **Download raw data and XML label?** to save the original `.DAT` and matching PDS `.xml` label under `data/galileo_uv/`. Downloads never overwrite existing files. The toolkit preserves the original bytes and does not decode or calibrate them.

**Raw data disclaimer** — The `.DAT` file contains binary data and requires a compatible byte decoder to interpret its measurements. The toolkit does not currently include a decoder. The accompanying `.xml` file describes the product metadata.

The included `C03A_URT_EUPHAS40` pair is an example Europa observation from the [PDS Galileo UVS bundle](https://atmos.nmsu.edu/PDS/data/PDS4/go_uvs_bundle/).

## Galileo UVS index loader

List Europa observations from the public PDS Atmospheres index:

```powershell
.\.venv\Scripts\python.exe galileo_uv.py --target EUROPA --limit 5
```

To read a saved copy of the index instead, pass `--index path\to\index.csv`. Target matching is case-insensitive and uses the full target name. The loader returns observation identifiers, UTC times, target names, label filenames, and reported file sizes. It does not decode the raw science files.

The index is provided by the [Galileo UVS archive guide](https://pds-atmospheres.nmsu.edu/data_and_services/atmospheres_data/Galileo/galileo_ultraviolet.html).

Run the offline Galileo tests with:

```powershell
.\.venv\Scripts\python.exe -m unittest test_galileo_uv test_galileo_ui -v
```

## Project structure

```text
Nasa Space Research station.py   Toolkit entry point and research tools
station_ui.py                    Rich menus, tables, prompts, and color theme
galileo_ui.py                    Galileo instrument and observation browser
galileo_uv.py                    Galileo UVS observation index loader
test_galileo_uv.py               Offline loader tests
```

Keep the Python modules in the same folder. The terminal theme uses [DawnBringer 32](https://lospec.com/palette-list/dawnbringer-32), with colors stored locally in `station_ui.py`.

## License

See [LICENSE](LICENSE).

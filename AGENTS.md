# NASA Space Research Toolkit

## Project overview

This Python desktop application uses PySide6 to explore NASA exoplanet records and Galileo UVS observation metadata.

## Project layout

- `main.py` launches the desktop application.
- `desktop_app.py` contains the PySide6 window, navigation, and interactions.
- `exoplanets.py` handles NASA Exoplanet Archive and image searches.
- `galileo_uv.py` loads the UVS index and downloads original DAT and XML files.
- `README.md` documents setup and usage.

## Development

- Use the project virtual environment on Windows. Install dependencies with `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`.
- Launch the app with `.\.venv\Scripts\python.exe main.py`.
- Keep network requests off the Qt main thread so the interface stays responsive.
- Keep NASA data access separate from UI code. Handle missing values and network errors in the interface.
- Preserve original Galileo downloads and avoid overwriting existing research files. Raw DAT files need a compatible byte decoder.
- Keep the DawnBringer 32 palette consistent across the desktop interface.

## Tests and changes

- Use Python's `unittest` for offline tests. Mock NASA requests so tests do not need network access.
- Existing Galileo index tests can be run with `.\.venv\Scripts\python.exe -m unittest test_galileo_uv -v`.
- Keep changes focused and update the README when setup or user workflows change.
- Exclude virtual environments, caches, editor files, and secrets from commits.

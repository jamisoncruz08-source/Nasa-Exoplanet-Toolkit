# NASA Toolkit roadmap

Plan three milestones for the PySide6 toolkit, starting with a portable Windows release.

## In scope

- **First release — Windows desktop app.** Users can download the toolkit and double-click it on a Windows PC without installing Python or configuring `.venv`. Verify that the main window opens on a clean Windows machine. The earlier check covered imports only.

- **Second release — Saved exoplanet sessions.** Save the session history, recorded measurements and last comparison pair. Reopen the file after restarting and verify both planets and their saved values appear together offline.
- **Third release — Offline Galileo browsing.** Users select a folder and filter observations by target and date. Show target, observation times, archive ID and whether the matching DAT file is present. Verify offline with a complete pair and a label missing its DAT file.

## Saved exoplanet sessions

Use Save session and Open session in Session data. Reopen a JSON snapshot offline to restore the comparison and browse stored records. Verify that an invalid file leaves the active session intact.

## Galileo data

Read metadata from local XML labels and flag missing fields. Verify field availability against a real label during implementation. The previous Europa sample was missing from the expected project folder.

## Windows launch

The approved Windows release is underway. Double-clicking the downloaded `.exe` should open the toolkit directly.

| Step | Work | Acceptance check |
| --- | --- | --- |
| 1. Establish a baseline | Launch `main.py` in the project environment. Document the Windows and Python versions used. | The window opens, all four views respond and the app closes cleanly. |
| 2. Prepare file saving | Start the Galileo folder picker in Documents and retain the user's folder choice for each download. The current picker starts beside `desktop_app.py`. | CSV, PNG, XML and DAT files remain accessible after the app closes. A repeat Galileo download preserves existing files. |
| 3. Build the executable | Package `main.py` with PyInstaller in single-file windowed mode. Include Qt plugins, plotting dependencies and HTTPS certificates. Record the build command and package versions. | A fresh build produces one executable that opens from Downloads and from a folder with spaces. |
| 4. Check a clean Windows PC | Run as a standard user on a machine without Python. Check startup offline, then try NASA services online. | The app opens offline and handles connection errors. Online, search and compare two planets, load imagery, export CSV and PNG, and download a Galileo file pair. |
| 5. Publish the download | Prepare a versioned GitHub Release with the executable, launch instructions and known limitations. | Download the published file and repeat the launch check. Record any Windows security prompts and startup delays. |

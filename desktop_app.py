"""PySide6 desktop interface for the NASA Space Research Toolkit."""

import csv
import math
from pathlib import Path
import sys

import requests
from PySide6.QtCore import QObject, QRunnable, QThreadPool, QTimer, Signal, Slot, Qt, QUrl, QStandardPaths
from PySide6.QtGui import QDesktopServices, QPixmap
from PySide6.QtWidgets import (
    QApplication, QAbstractItemView, QFileDialog, QFormLayout, QHBoxLayout,
    QHeaderView, QLabel, QLineEdit, QListWidget, QMainWindow,
    QMessageBox, QPushButton, QStackedWidget, QTableWidget, QTableWidgetItem,
    QVBoxLayout, QWidget,
)

from exoplanets import PLANET_FIELDS, MEASUREMENTS, find_planet_image, load_exoplanet
from galileo_uv import download_observation, load_uvs_index, product_label_url
from planet_sessions import load_session, save_session

FIELD_LABELS = ("Planet", "Host star", "Discovery method", "Discovery year", "Radius (Earth radii)",
                "Mass (Earth masses)", "Orbital period (days)", "Equilibrium temperature (K)", "Distance (pc)")
ARCHIVE_GUIDE = "https://pds.nasa.gov"

STYLE = """
QWidget { background: #222034; color: #cbdbfc; font-family: 'Segoe UI'; font-size: 14px; }
QMainWindow { background: #222034; }
QLabel#heading { color: #5fcde4; font-size: 26px; font-weight: 600; }
QLabel#subheading { color: #9badb7; }
QLabel#brand { color: #5fcde4; font-size: 19px; font-weight: 700; }
QListWidget#navigation { background: #191827; border: none; padding: 8px; }
QListWidget#navigation::item { padding: 13px; border-radius: 6px; }
QListWidget#navigation::item:selected { background: #3f3f74; color: #5fcde4; }
QLineEdit, QComboBox, QTableWidget { background: #29273d; border: 1px solid #595652; border-radius: 5px; }
QLineEdit { padding: 8px; selection-background-color: #5b6ee1; }
QPushButton { background: #3f3f74; color: #cbdbfc; padding: 9px 14px; border: 1px solid #639bff; border-radius: 6px; }
QPushButton:hover { background: #306082; }
QPushButton:disabled { color: #696a6a; border-color: #595652; }
QHeaderView::section { background: #3f3f74; color: #5fcde4; padding: 7px; border: none; }
QTableWidget { gridline-color: #3f3f74; selection-background-color: #306082; }
QStatusBar { color: #9badb7; }
"""


def display_value(value):
    if value is None or isinstance(value, float) and not math.isfinite(value):
        return "Unavailable"
    return str(round(value, 3) if isinstance(value, float) else value)


def fetch_image(name):
    image = find_planet_image(name)
    if not image:
        return None
    response = requests.get(image["url"], timeout=20)
    response.raise_for_status()
    return image, response.content


def show_image_result(label, credit, result, missing_name="Planet"):
    credit.clear()
    if not result:
        label.setText(f"No matching NASA image for {missing_name}.")
        return
    image, data = result
    pixmap = QPixmap()
    if pixmap.loadFromData(data):
        label.setPixmap(pixmap.scaled(420, 200, Qt.AspectRatioMode.KeepAspectRatio,
                                      Qt.TransformationMode.SmoothTransformation))
        credit.setText(f"{image['title']} · Credit: {image['credit']} · NASA Image Library")
    else:
        label.setText("The image could not be displayed.")


class WorkerSignals(QObject):
    finished = Signal(int, object, object)


class Worker(QRunnable):
    def __init__(self, key, function, signals):
        super().__init__()
        self.key, self.function, self.signals = key, function, signals

    @Slot()
    def run(self):
        try:
            result = self.function()
        except Exception as error:
            self.signals.finished.emit(self.key, None, str(error))
        else:
            self.signals.finished.emit(self.key, result, None)


def table_widget(headers):
    table = QTableWidget(0, len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setAlternatingRowColors(False)
    return table


def fill_table(table, rows):
    table.setRowCount(len(rows))
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            table.setItem(r, c, QTableWidgetItem(display_value(value)))


def button(label, callback):
    widget = QPushButton(label)
    widget.clicked.connect(callback)
    return widget


def page(title, subtitle):
    widget = QWidget()
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(24, 22, 24, 22)
    heading = QLabel(title)
    heading.setObjectName("heading")
    description = QLabel(subtitle)
    description.setObjectName("subheading")
    description.setWordWrap(True)
    layout.addWidget(heading)
    layout.addWidget(description)
    return widget, layout


class ToolkitWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("NASA Space Research Toolkit")
        self.resize(1120, 740)
        self.history = {}
        self.session_generation = 0
        self.observations = []
        self.uv_cache = {}
        self.pool = QThreadPool(self)
        self.signals = WorkerSignals(self)
        self.signals.finished.connect(self.job_finished)
        self.callbacks = {}
        self.next_job = 0
        self.closing = False

        root = QWidget()
        layout = QHBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        sidebar = QWidget()
        sidebar.setFixedWidth(220)
        side = QVBoxLayout(sidebar)
        brand = QLabel("NASA RESEARCH")
        brand.setObjectName("brand")
        side.addWidget(brand)
        self.nav = QListWidget()
        self.nav.setObjectName("navigation")
        self.nav.addItems(["Planet search", "Compare planets", "Session data", "Galileo UV"])
        side.addWidget(self.nav)
        layout.addWidget(sidebar)
        self.stack = QStackedWidget()
        layout.addWidget(self.stack, 1)
        self.setCentralWidget(root)
        self.build_search()
        self.build_compare()
        self.build_session()
        self.build_galileo()
        self.nav.currentRowChanged.connect(self.stack.setCurrentIndex)
        self.nav.setCurrentRow(0)
        self.statusBar().showMessage("Ready")

    def submit(self, description, function, on_success, *, session_bound=True):
        if self.closing:
            return
        key = self.next_job
        self.next_job += 1
        self.callbacks[key] = (on_success, self.session_generation if session_bound else None)
        self.statusBar().showMessage(description)
        self.pool.start(Worker(key, function, self.signals))

    @Slot(int, object, object)
    def job_finished(self, key, result, error):
        job = self.callbacks.pop(key, None)
        if self.closing or job is None:
            return
        callback, generation = job
        if generation is not None and generation != self.session_generation:
            return
        if error:
            self.statusBar().showMessage("Request failed", 8000)
            QMessageBox.warning(self, "Research request failed", error)
        else:
            self.statusBar().showMessage("Ready", 3000)
            callback(result)

    def closeEvent(self, event):
        if self.pool.activeThreadCount():
            event.ignore()
            if not self.closing:
                self.closing = True
                self.pool.clear()
                self.statusBar().showMessage("Finishing active requests before closing…")
                QTimer.singleShot(100, self.finish_close)
        else:
            self.closing = True
            event.accept()

    def finish_close(self):
        if self.pool.activeThreadCount():
            QTimer.singleShot(100, self.finish_close)
        else:
            self.close()

    def remember(self, planet):
        if planet:
            self.history[planet["pl_name"].casefold()] = planet
            self.refresh_history()

    def build_search(self):
        widget, layout = page("Exoplanet search", "Search the NASA Exoplanet Archive by planet name.")
        bar = QHBoxLayout()
        self.search_name = QLineEdit()
        self.search_name.setPlaceholderText("Kepler-22 b")
        self.search_name.returnPressed.connect(self.search_planet)
        bar.addWidget(self.search_name)
        bar.addWidget(button("Search", self.search_planet))
        layout.addLayout(bar)
        self.planet_table = table_widget(["Measurement", "Value"])
        layout.addWidget(self.planet_table, 2)
        self.image_label = QLabel("Select a planet to load NASA imagery.")
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_label.setMinimumHeight(150)
        layout.addWidget(self.image_label, 1)
        self.image_credit = QLabel()
        self.image_credit.setTextFormat(Qt.TextFormat.PlainText)
        self.image_credit.setWordWrap(True)
        layout.addWidget(self.image_credit)
        self.image_button = button("Load NASA image", self.load_image)
        self.image_button.setEnabled(False)
        layout.addWidget(self.image_button)
        self.current_planet = None
        self.stack.addWidget(widget)

    def search_planet(self):
        name = self.search_name.text().strip()
        if name:
            def show(planet):
                if self.search_name.text().strip() == name:
                    self.show_planet(planet)
            self.submit("Searching NASA archive…", lambda: load_exoplanet(name), show)

    def show_planet(self, planet, *, remember=True):
        self.current_planet = planet
        self.image_button.setEnabled(bool(planet))
        self.image_label.clear()
        self.image_label.setText("Select Load NASA image to view available imagery.")
        self.image_credit.clear()
        fill_table(self.planet_table, [(label, planet.get(key)) for key, label in zip(PLANET_FIELDS, FIELD_LABELS)] if planet else [])
        if planet and remember:
            self.remember(planet)
        elif not planet:
            self.statusBar().showMessage("No matching planet found.", 6000)

    def load_image(self):
        if not self.current_planet:
            return
        name = self.current_planet["pl_name"]
        def show(result):
            if not self.current_planet or self.current_planet["pl_name"] != name:
                return
            show_image_result(self.image_label, self.image_credit, result, name)
        self.submit("Loading NASA image…", lambda: fetch_image(name), show)

    def build_compare(self):
        widget, layout = page("Planet comparison", "Compare measurements from two NASA archive records.")
        form = QFormLayout()
        self.first_name, self.second_name = QLineEdit(), QLineEdit()
        self.first_name.setPlaceholderText("Kepler-22 b")
        self.second_name.setPlaceholderText("Kepler-452 b")
        form.addRow("First planet", self.first_name)
        form.addRow("Second planet", self.second_name)
        layout.addLayout(form)
        layout.addWidget(button("Compare", self.compare))
        self.compare_table = table_widget(["Measurement", "Planet 1", "Planet 2"])
        layout.addWidget(self.compare_table)
        image_row = QHBoxLayout()
        self.compare_images = []
        for _ in range(2):
            card = QWidget()
            card_layout = QVBoxLayout(card)
            image = QLabel("NASA imagery")
            image.setAlignment(Qt.AlignmentFlag.AlignCenter)
            credit = QLabel()
            credit.setTextFormat(Qt.TextFormat.PlainText)
            credit.setWordWrap(True)
            card_layout.addWidget(image)
            card_layout.addWidget(credit)
            image_row.addWidget(card)
            self.compare_images.append((image, credit))
        layout.addLayout(image_row)
        layout.addWidget(button("Load comparison images", self.load_comparison_images))
        layout.addWidget(button("Save comparison plot", self.save_plot))
        self.comparison = None
        self.stack.addWidget(widget)

    def compare(self):
        names = self.first_name.text().strip(), self.second_name.text().strip()
        if not all(names):
            return
        self.comparison = None
        fill_table(self.compare_table, [])
        for image, credit in self.compare_images:
            image.setText("NASA imagery")
            credit.clear()
        def fetch():
            return tuple(load_exoplanet(name) for name in names)
        def show(planets):
            if names != (self.first_name.text().strip(), self.second_name.text().strip()):
                return
            self.comparison = None
            if not all(planets):
                fill_table(self.compare_table, [])
                QMessageBox.information(self, "Comparison", "One or both planets were not found.")
                return
            for planet in planets:
                self.remember(planet)
            self.display_comparison(planets)
        self.submit("Comparing planets…", fetch, show)

    def display_comparison(self, planets):
        self.comparison = planets
        names = [p["pl_name"] for p in planets] if planets else ["Planet 1", "Planet 2"]
        self.compare_table.setHorizontalHeaderLabels(["Measurement", *names])
        fill_table(self.compare_table, [
            (f"{label} ({unit})", *(p.get(key) for p in planets))
            for key, label, unit in MEASUREMENTS
        ] if planets else [])

    def load_comparison_images(self):
        if not self.comparison:
            QMessageBox.information(self, "Images", "Compare two planets first.")
            return
        comparison = self.comparison
        for index, planet in enumerate(comparison):
            name = planet["pl_name"]
            def show(result, index=index, name=name):
                if self.comparison is comparison:
                    show_image_result(*self.compare_images[index], result, name)
            self.submit(f"Loading image for {name}…", lambda name=name: fetch_image(name), show)

    def save_plot(self):
        if not self.comparison:
            QMessageBox.information(self, "Plot", "Compare two planets first.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save comparison plot", "planet_comparison.png", "PNG image (*.png)")
        if not path:
            return
        try:
            from matplotlib.figure import Figure
            from matplotlib.backends.backend_agg import FigureCanvasAgg
            figure = Figure(figsize=(10, 7), layout="constrained")
            FigureCanvasAgg(figure)
            for axis, (key, label, unit) in zip(figure.subplots(2, 2).flat, MEASUREMENTS):
                axis.set_title(label)
                axis.set_ylabel(unit)
                for i, planet in enumerate(self.comparison):
                    value = planet.get(key)
                    if isinstance(value, (float, int)) and math.isfinite(value):
                        axis.bar(i, value, color=("#639bff", "#df7126")[i])
                    else:
                        axis.text(i, 0.05, "Unavailable", ha="center", transform=axis.get_xaxis_transform())
                axis.set_xticks([0, 1], [p["pl_name"] for p in self.comparison])
            figure.savefig(path, format="png", dpi=150)
            self.statusBar().showMessage(f"Saved {path}", 6000)
        except (ImportError, OSError, ValueError) as error:
            QMessageBox.warning(self, "Could not save plot", str(error))

    def build_session(self):
        widget, layout = page("Session data", "Double-click a planet to view its saved measurements.")
        self.history_table = table_widget(["Planet", "Host star", "Mass", "Radius"])
        layout.addWidget(self.history_table)
        self.history_table.cellDoubleClicked.connect(self.view_record)
        actions = QHBoxLayout()
        actions.addWidget(button("Open session", self.open_session))
        actions.addWidget(button("Save session", self.save_session))
        actions.addWidget(button("Export CSV", self.export_csv))
        layout.addLayout(actions)
        self.stack.addWidget(widget)

    def view_record(self, row, column):
        planet = list(self.history.values())[row]
        self.search_name.setText(planet["pl_name"])
        self.show_planet(planet, remember=False)
        self.nav.setCurrentRow(0)

    def save_session(self):
        if not self.history:
            QMessageBox.information(self, "Save session", "Search for or compare planets first.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save session", "research.session.json", "Toolkit sessions (*.json)")
        if not path:
            return
        try:
            save_session(path, self.history, self.comparison)
            self.statusBar().showMessage(f"Saved session to {path}", 8000)
        except (OSError, ValueError, OverflowError) as error:
            QMessageBox.warning(self, "Could not save session", str(error))

    def open_session(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open session", "", "Toolkit sessions (*.json)")
        if not path:
            return
        try:
            history, pair = load_session(path)
        except (OSError, ValueError, OverflowError, RecursionError) as error:
            QMessageBox.warning(self, "Could not open session", str(error))
            return
        if self.history and QMessageBox.question(
                self, "Replace current session?", "Opening this file replaces the current history and comparison. Continue?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Cancel) != QMessageBox.StandardButton.Yes:
            return
        self.session_generation += 1
        self.history = history
        self.refresh_history()
        planet = next(reversed(history.values()))
        self.search_name.setText(planet["pl_name"])
        self.show_planet(planet, remember=False)
        self.first_name.setText(pair[0]["pl_name"] if pair else "")
        self.second_name.setText(pair[1]["pl_name"] if pair else "")
        for image, credit in self.compare_images:
            image.setText("NASA imagery")
            credit.clear()
        self.display_comparison(pair)
        self.nav.setCurrentRow(1 if pair else 2)
        self.statusBar().showMessage(f"Restored {len(history)} planets from {path}", 8000)

    def refresh_history(self):
        fill_table(self.history_table, [(p.get("pl_name"), p.get("hostname"), p.get("pl_bmasse"), p.get("pl_rade")) for p in self.history.values()])

    def export_csv(self):
        if not self.history:
            QMessageBox.information(self, "Export", "Search for or compare planets first.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Export session", "exoplanets.csv", "CSV files (*.csv)")
        if not path:
            return
        try:
            with Path(path).open("w", encoding="utf-8", newline="") as file:
                writer = csv.DictWriter(file, fieldnames=PLANET_FIELDS, extrasaction="ignore")
                writer.writeheader()
                writer.writerows(self.history.values())
            self.statusBar().showMessage(f"Saved {path}", 6000)
        except OSError as error:
            QMessageBox.warning(self, "Could not export CSV", str(error))

    def build_galileo(self):
        widget, layout = page("Galileo UV Spectrometer", "UVS coverage 113–432 nm · G 113–192 · F 162–323 · N 282–432 nm")
        bar = QHBoxLayout()
        self.target = QLineEdit("EUROPA")
        bar.addWidget(self.target)
        bar.addWidget(button("Browse observations", self.browse_uv))
        layout.addLayout(bar)
        self.uv_table = table_widget(["Target", "Start UTC", "Label"])
        self.uv_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        layout.addWidget(self.uv_table)
        self.uv_details = QLabel("Select an observation for details.")
        self.uv_details.setWordWrap(True)
        layout.addWidget(self.uv_details)
        self.uv_table.itemSelectionChanged.connect(self.show_uv_details)
        actions = QHBoxLayout()
        actions.addWidget(button("Open PDS label", self.open_label))
        actions.addWidget(button("Download DAT + XML", self.download_uv))
        actions.addWidget(button("Archive guide", lambda: QDesktopServices.openUrl(QUrl(ARCHIVE_GUIDE))))
        layout.addLayout(actions)
        layout.addWidget(QLabel("Raw DAT files require a compatible byte decoder to interpret measurements."))
        self.stack.addWidget(widget)

    def browse_uv(self):
        target = self.target.text().strip().upper() or "EUROPA"
        if target in self.uv_cache:
            self.show_uv(self.uv_cache[target])
            return
        def show(entries):
            self.uv_cache[target] = entries
            if self.target.text().strip().upper() in (target, ""):
                self.show_uv(entries)
        self.submit("Loading Galileo index…", lambda: load_uvs_index(target=target), show, session_bound=False)

    def show_uv(self, entries):
        self.observations = entries
        fill_table(self.uv_table, [(e.target, e.start_time.isoformat(), e.file_name) for e in entries])
        self.uv_details.setText(f"{len(entries)} observations. Select a row for details.")

    def selected_uv(self):
        row = self.uv_table.currentRow()
        return self.observations[row] if 0 <= row < len(self.observations) else None

    def show_uv_details(self):
        item = self.selected_uv()
        if item:
            self.uv_details.setText(f"{item.urn}\nStop: {item.stop_time.isoformat()} · Size: {item.file_size_mb:g} MB")

    def open_label(self):
        item = self.selected_uv()
        if item:
            try:
                QDesktopServices.openUrl(QUrl(product_label_url(item.file_name)))
            except ValueError as error:
                QMessageBox.warning(self, "Invalid label", str(error))

    def download_uv(self):
        item = self.selected_uv()
        if not item:
            QMessageBox.information(self, "Download", "Select an observation first.")
            return
        documents = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation)
        folder = QFileDialog.getExistingDirectory(self, "Choose download folder", documents or str(Path.home()))
        if folder:
            self.submit("Downloading Galileo files…", lambda: download_observation(item.file_name, folder),
                        lambda paths: QMessageBox.information(self, "Download complete", "\n".join(map(str, paths))),
                        session_bound=False)


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    window = ToolkitWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

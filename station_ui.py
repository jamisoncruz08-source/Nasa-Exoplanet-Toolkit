"""Rich terminal presentation for the NASA research toolkit."""

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table
    from rich.text import Text
    from rich.theme import Theme
except ImportError as error:
    raise SystemExit("Rich is required. Install it with: python -m pip install rich") from error

# DawnBringer 32 by DawnBringer, via https://lospec.com/palette-list/dawnbringer-32
# Stored locally so the interface works offline.
PALETTE = {
    "background": "#222034", "panel": "#3f3f74", "blue": "#639bff",
    "cyan": "#5fcde4", "text": "#cbdbfc", "muted": "#9badb7",
    "success": "#99e550", "warning": "#fbf236", "error": "#d95763",
    "accent": "#d77bba", "orange": "#df7126",
}

console = Console(theme=Theme({
    "station.title": f"bold {PALETTE['cyan']}",
    "station.border": PALETTE["blue"],
    "station.text": PALETTE["text"],
    "station.muted": PALETTE["muted"],
    "station.success": PALETTE["success"],
    "station.warning": PALETTE["warning"],
    "station.error": PALETTE["error"],
    "station.accent": PALETTE["accent"],
}))


def render_menu(title, options):
    table = Table.grid(padding=(0, 2))
    table.add_column(style="station.accent", justify="right")
    table.add_column(style="station.text")
    for number, label in options:
        table.add_row(str(number), Text(label))
    console.print(Panel(table, title=Text(title, style="station.title"),
                        border_style="station.border", padding=(1, 2)))


def render_table(title, columns, rows):
    table = Table(title=Text(title), title_style="station.title",
                  border_style="station.border", header_style="station.accent")
    for index, column in enumerate(columns):
        table.add_column(Text(str(column)), style="station.muted" if index == 0 else "station.text")
    for row in rows:
        table.add_row(*(Text(str(value)) for value in row))
    console.print(table)


def notice(message, style="station.muted"):
    console.print(Text(str(message), style=style))


def menu_choice():
    return console.input("[station.accent]Select an option: [/station.accent]").strip()

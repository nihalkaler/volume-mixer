"""Themes, sizes and the Qt stylesheet.

The four themes use the same colours as the World Clock Widget, so the two
widgets look like a set on the desktop.

``P`` (the palette) and ``S`` (the size scale) describe the look currently in
use. The window sets them with :func:`use` before it builds its contents, and
the icons, meters and stylesheet read them.
"""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtGui import QColor

UI_FONTS = ["Segoe UI Variable Text", "Segoe UI", "Inter", "Noto Sans", "sans-serif"]
HUD_FONTS = ["Bahnschrift", "Segoe UI", "DejaVu Sans Condensed", "sans-serif"]

THEMES = ("dark", "light", "cyberpunk", "tactical", "soundboard")
THEME_NAMES = {
    "dark": "Dark",
    "light": "Light",
    "cyberpunk": "Cyberpunk",
    "tactical": "Tactical",
    "soundboard": "Sound board",
}

# Size presets, on the clock's 1-100 scale where 50 is normal.
SIZES = ((40, "Small"), (50, "Normal"), (65, "Large"), (80, "Extra large"))
# The dials stay readable smaller than the full mixer, so they go one size lower.
DIAL_SIZES = ((35, "Extra small"), (42, "Small"), (50, "Normal"), (62, "Large"), (75, "Extra large"))
MIN_SIZE, MAX_SIZE = 30, 100


def scale_for(size: int) -> float:
    """50 is normal size; 100 is twice as big."""
    return max(MIN_SIZE, min(MAX_SIZE, size)) / 50.0


def rgba(r: int, g: int, b: int, a: float = 1.0) -> QColor:
    return QColor(r, g, b, round(max(0.0, min(1.0, a)) * 255))


@dataclass(frozen=True)
class Palette:
    name: str
    panel: QColor  # background (alpha replaced by the opacity setting)
    panel2: QColor | None  # bottom of a vertical background gradient
    border: QColor
    border2: QColor | None  # right-hand end of a border gradient
    separator: QColor
    text: QColor  # names and labels
    strong: QColor  # big numbers, slider handles
    muted: QColor  # secondary text
    accent: QColor  # sliders, badges, meters
    hot: QColor  # top of the level meters
    danger: QColor  # mute cross
    track: QColor  # empty slider / meter track
    hover: QColor  # row hover, selected tab
    tile: QColor  # icon tiles
    glow: bool = False  # neon halo round the panel
    hud: bool = False  # cut-corner panel, scanlines, HUD font
    tactical: bool = False  # even cut corners, hatching, corner brackets
    console: bool = False  # mixing desk: brushed metal, screws, fader caps, LED meters

    def with_accent(self, color: QColor) -> "Palette":
        from dataclasses import replace

        return replace(self, accent=color)


PALETTES: dict[str, Palette] = {
    "dark": Palette(
        name="dark",
        panel=rgba(32, 32, 34),
        panel2=None,
        border=rgba(255, 255, 255, 0.10),
        border2=None,
        separator=rgba(255, 255, 255, 0.07),
        text=rgba(236, 239, 244),
        strong=rgba(255, 255, 255),
        muted=rgba(164, 171, 184),
        accent=rgba(255, 138, 91),
        hot=rgba(255, 209, 102),
        danger=rgba(255, 107, 107),
        track=rgba(255, 255, 255, 0.13),
        hover=rgba(255, 255, 255, 0.055),
        tile=rgba(255, 255, 255, 0.07),
    ),
    "light": Palette(
        name="light",
        panel=rgba(243, 243, 245),
        panel2=None,
        border=rgba(0, 0, 0, 0.08),
        border2=None,
        separator=rgba(0, 0, 0, 0.07),
        text=rgba(30, 34, 42),
        strong=rgba(17, 19, 25),
        muted=rgba(95, 102, 116),
        accent=rgba(226, 96, 52),
        hot=rgba(214, 151, 0),
        danger=rgba(208, 52, 52),
        track=rgba(0, 0, 0, 0.11),
        hover=rgba(0, 0, 0, 0.045),
        tile=rgba(0, 0, 0, 0.055),
    ),
    "cyberpunk": Palette(
        name="cyberpunk",
        panel=rgba(10, 6, 20),
        panel2=rgba(24, 10, 44),
        border=rgba(255, 42, 109, 0.95),
        border2=rgba(5, 217, 232, 0.95),
        separator=rgba(5, 217, 232, 0.16),
        text=rgba(5, 217, 232),
        strong=rgba(242, 245, 255),
        muted=rgba(150, 150, 214),
        accent=rgba(255, 42, 109),
        hot=rgba(249, 240, 2),
        danger=rgba(255, 80, 80),
        track=rgba(5, 217, 232, 0.20),
        hover=rgba(5, 217, 232, 0.07),
        tile=rgba(5, 217, 232, 0.10),
        glow=True,
        hud=True,
    ),
    "tactical": Palette(
        name="tactical",
        panel=rgba(28, 32, 21),
        panel2=rgba(17, 20, 13),
        border=rgba(181, 161, 107, 0.9),
        border2=None,
        separator=rgba(181, 161, 107, 0.16),
        text=rgba(216, 198, 154),
        strong=rgba(236, 226, 200),
        muted=rgba(160, 150, 118),
        accent=rgba(242, 160, 61),
        hot=rgba(230, 90, 70),
        danger=rgba(230, 90, 70),
        track=rgba(181, 161, 107, 0.24),
        hover=rgba(242, 160, 61, 0.07),
        tile=rgba(181, 161, 107, 0.12),
        hud=True,
        tactical=True,
    ),
    "soundboard": Palette(
        name="soundboard",
        panel=rgba(38, 40, 43),
        panel2=rgba(21, 22, 24),
        border=rgba(196, 202, 208, 0.30),
        border2=None,
        separator=rgba(255, 255, 255, 0.075),
        text=rgba(206, 211, 216),
        strong=rgba(242, 244, 246),
        muted=rgba(134, 141, 148),
        accent=rgba(74, 222, 128),  # the green of a desk's LEDs
        hot=rgba(255, 75, 62),
        danger=rgba(255, 75, 62),
        track=rgba(0, 0, 0, 0.55),
        hover=rgba(255, 255, 255, 0.045),
        tile=rgba(255, 255, 255, 0.06),
        console=True,
    ),
}

# LED meter colours for the sound board theme: green, then yellow, then red.
LED_GREEN = rgba(74, 222, 128)
LED_YELLOW = rgba(250, 204, 21)
LED_RED = rgba(255, 75, 62)

# The look in use right now (set by the window before building widgets).
P: Palette = PALETTES["dark"]
S: float = 1.0


def use(palette: Palette, scale: float) -> None:
    global P, S
    P, S = palette, scale


def px(n: float) -> int:
    """A size in pixels at the current scale."""
    return max(1, round(n * S))


def css(c: QColor) -> str:
    return f"rgba({c.red()}, {c.green()}, {c.blue()}, {c.alpha()})"


def radius(kind: str = "control") -> int:
    """Corner radius: Windows 11 rounding, or nearly square for the HUD and
    sound board themes."""
    sharp = P.hud or P.console
    return {
        "panel": px(6) if P.console else px(12),
        "control": px(2) if sharp else px(6),
        "row": px(2) if sharp else px(8),
    }[kind]


def printed() -> bool:
    """The HUD and sound board themes keep their condensed, printed-legend
    labels in capitals; Dark and Light use plain sentence-case text."""
    return P.hud or P.console


def stylesheet() -> str:
    p = P
    hud_font = ", ".join(f'"{f}"' for f in HUD_FONTS)
    number_font = f"font-family: {hud_font};" if printed() else ""
    label_weight = 700 if printed() else 600
    ctl, row = radius("control"), radius("row")
    solid_panel = css(QColor(p.panel.red(), p.panel.green(), p.panel.blue()))
    sheet = f"""
QWidget {{ color: {css(p.text)}; font-size: {px(13)}px; background: transparent; }}
QToolTip {{
    background: {solid_panel}; color: {css(p.strong)}; border: 1px solid {css(p.border)};
    padding: {px(4)}px {px(7)}px; border-radius: {ctl}px;
}}

QLabel#Eyebrow, QLabel#Section {{
    color: {css(p.muted)}; font-size: {px(10.5 if printed() else 12)}px; font-weight: {label_weight};
}}
QLabel#Section {{ padding: {px(10)}px {px(8)}px {px(2)}px {px(8)}px; }}
QLabel#MasterDevice {{ color: {css(p.strong)}; font-size: {px(15)}px; font-weight: 600; }}
QLabel#MasterPercent {{
    color: {css(p.strong)}; font-size: {px(24)}px; font-weight: 600; {number_font}
}}
QLabel#RowTitle {{ color: {css(p.strong if not p.hud else p.text)}; font-size: {px(13)}px; font-weight: 600; }}
QLabel#RowSubtitle {{ color: {css(p.muted)}; font-size: {px(11.5)}px; }}
QLabel#Percent {{ color: {css(p.muted)}; font-size: {px(12)}px; font-weight: 600; {number_font} }}
QLabel#Empty {{ color: {css(p.muted)}; font-size: {px(12.5)}px; padding: {px(22)}px {px(12)}px; }}
QLabel#DefaultTag {{ color: {css(p.muted)}; font-size: {px(11.5)}px; font-weight: 600; padding: 0 {px(4)}px; }}

QFrame#Row {{ border-radius: {row}px; }}
QFrame#Row:hover {{ background: {css(p.hover)}; }}
QFrame#Rule {{ background: {css(p.separator)}; border: none; }}

QToolButton#IconButton {{ border: none; border-radius: {ctl}px; padding: {px(3)}px; }}
QToolButton#IconButton:hover {{ background: {css(p.hover)}; }}
QToolButton#IconButton:pressed {{ background: {css(p.tile)}; }}

QPushButton#Ghost {{
    color: {css(p.muted)}; border: none; border-radius: {ctl}px;
    padding: 0 {px(8)}px; font-size: {px(11.5)}px; font-weight: 600;
}}
QPushButton#Ghost:hover {{ color: {css(p.strong)}; background: {css(p.tile)}; }}

QFrame#Segmented {{ background: {css(p.hover)}; border-radius: {radius("control") + px(2)}px; }}

QSlider {{ min-height: {px(20)}px; }}
QSlider#MasterSlider {{ min-height: {px(24)}px; }}
QSlider::groove:horizontal {{ height: {px(4)}px; background: transparent; border: none; }}
QSlider::sub-page:horizontal, QSlider::add-page:horizontal {{ background: transparent; border: none; }}
QSlider::handle:horizontal {{
    background: transparent; border: none; width: {px(16)}px; height: {px(16)}px; margin: -{px(6)}px 0;
}}

QComboBox {{
    color: {css(p.strong)}; background: {css(p.hover)}; border: 1px solid {css(p.separator)};
    border-radius: {ctl}px; padding: {px(5)}px {px(22)}px {px(5)}px {px(8)}px;
    font-size: {px(12.5)}px; font-weight: 600;
}}
QComboBox:hover {{ border-color: {css(p.muted)}; }}
QComboBox:disabled {{ color: {css(p.muted)}; }}
QComboBox::drop-down {{ border: none; width: {px(20)}px; }}
QComboBox::down-arrow {{ image: none; width: 0; height: 0; }}
QComboBox QAbstractItemView {{
    background: {solid_panel}; color: {css(p.text)};
    border: 1px solid {css(p.border)}; outline: 0; padding: {px(4)}px;
    selection-background-color: {css(p.hover)}; selection-color: {css(p.strong)};
}}

QScrollArea {{ border: none; }}
QScrollBar:vertical {{ background: transparent; width: {px(6)}px; margin: {px(2)}px 0; }}
QScrollBar::handle:vertical {{ background: {css(p.track)}; border-radius: {px(3)}px; min-height: {px(24)}px; }}
QScrollBar::handle:vertical:hover {{ background: {css(p.muted)}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: none; }}
"""
    return sheet

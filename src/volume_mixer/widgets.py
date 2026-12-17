"""Pieces of the widget: level meters, volume rows, the master card, lists.

Sizes go through ``theme.px`` and colours through ``theme.P``, so building
these after ``theme.use(...)`` gives the chosen theme and size.
"""

from __future__ import annotations

import time

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QIcon, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QSlider,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from . import icons, theme
from .theme import px


def caps_label(text: str, name: str) -> QLabel:
    """A small label: plain sentence case, or spaced-out capitals in the HUD
    and sound board themes, like the printed legends on a desk."""
    label = QLabel(text.upper() if theme.printed() else text)
    label.setObjectName(name)
    if theme.printed():
        font = label.font()
        font.setFamilies(theme.HUD_FONTS)
        font.setLetterSpacing(QFont.AbsoluteSpacing, 1.6 * theme.S)
        label.setFont(font)
    return label


def tabular(label: QLabel) -> QLabel:
    """Figures of equal width, so a changing number doesn't jiggle."""
    font = label.font()
    font.setFeature(QFont.Tag("tnum"), 1)
    label.setFont(font)
    return label


# ---- the mouse wheel ---------------------------------------------------------
WHEEL_STEP = 2  # volume points per wheel notch...
WHEEL_STEP_FINE = 1  # ...or with Shift held
NOTCH = 120  # angleDelta of one wheel notch; touchpads send it in small pieces

# When a list scrolls, the rows slide under the mouse. Without care, the
# next wheel turn would land on a slider and change a volume when you only
# meant to scroll. Sliders in a list therefore leave the wheel to the list
# while it's scrolling, and for a moment after the mouse arrives on them.
LIST_SCROLL_GRACE = 0.5  # seconds after the list last moved
HOVER_SETTLE = 0.3  # seconds the mouse must rest on a slider first
_last_list_scroll = 0.0


def note_list_scrolled(*_args) -> None:
    global _last_list_scroll
    _last_list_scroll = time.monotonic()


def list_recently_scrolled() -> bool:
    return time.monotonic() - _last_list_scroll < LIST_SCROLL_GRACE


class WheelSteps:
    """Turns wheel events into whole volume steps, adding up the small
    pieces a touchpad sends instead of moving a step for each one."""

    def __init__(self):
        self._pending = 0

    def steps(self, event) -> int:
        delta = event.angleDelta()
        amount = delta.y() or delta.x()
        if (amount > 0) != (self._pending > 0):
            self._pending = 0  # changed direction
        self._pending += amount
        notches = int(self._pending / NOTCH)
        self._pending -= notches * NOTCH
        fine = bool(event.modifiers() & Qt.ShiftModifier)
        return notches * (WHEEL_STEP_FINE if fine else WHEEL_STEP)


class ElidedLabel(QLabel):
    """A label that trims long text with "…" instead of widening the widget."""

    def __init__(self, text: str = "", parent: QWidget | None = None):
        super().__init__(parent)
        self._full = ""
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.setMinimumWidth(10)
        self.set_full_text(text)

    def set_full_text(self, text: str, tooltip: str | None = None) -> None:
        self.setToolTip(tooltip or text)
        if text != self._full:
            self._full = text
            self._elide()

    def full_text(self) -> str:
        return self._full

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._elide()

    def _elide(self) -> None:
        shown = self.fontMetrics().elidedText(self._full, Qt.ElideRight, max(10, self.width()))
        if shown != self.text():
            super().setText(shown)


class LevelMeter(QWidget):
    """How loud something is right now.

    The level is shown inside the control it belongs to (the slider's track or
    the dial's scale), so this widget draws nothing itself: it holds the level,
    smooths it like a VU meter, and asks its host to repaint. Hiding it turns
    the meter off.
    """

    def __init__(self, host: QWidget):
        super().__init__(host)
        self._level = 0.0
        self._host = host
        self.setFixedSize(1, 1)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)

    def set_level(self, peak: float) -> None:
        peak = max(0.0, min(1.0, peak))
        # Rise instantly, fall gently, like a hardware VU meter.
        new = peak if peak > self._level else self._level * 0.8 + peak * 0.2
        if new < 0.004:
            new = 0.0
        if abs(new - self._level) > 0.002 or (new == 0.0 and self._level != 0.0):
            self._level = new
            self._host.update()

    def level(self) -> float:
        return self._level

    def shown_level(self) -> float:
        return 0.0 if self.isHidden() else self._level

    def paintEvent(self, _event) -> None:  # noqa: N802
        pass


def paint_leds(p: QPainter, r: QRectF, level: float) -> None:
    """A row of LEDs like a mixing desk: green, then yellow, then red."""
    h = r.height()
    seg = max(2.0, h * 0.9)
    gap = max(1.0, h * 0.4)
    count = max(1, int((r.width() + gap) // (seg + gap)))
    lit = round(level * count)
    for i in range(count):
        frac = (i + 1) / count
        color = QColor(theme.LED_GREEN if frac <= 0.7 else theme.LED_YELLOW if frac <= 0.9 else theme.LED_RED)
        if i >= lit:
            color.setAlpha(30)
        p.fillRect(QRectF(r.x() + i * (seg + gap), r.y(), seg, h), color)


HANDLE = 16  # the slider's handle width, at normal size (matches the stylesheet)


class VolumeSlider(QSlider):
    """0-100 slider. Clicking the track jumps straight to that spot. The live
    sound level glows inside the filled part of the track."""

    def __init__(self, parent: QWidget | None = None, big: bool = False):
        super().__init__(Qt.Horizontal, parent)
        self.setRange(0, 100)
        self.setSingleStep(1)
        self.setPageStep(5)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.NoFocus)
        self.setAttribute(Qt.WA_Hover)
        self.setProperty("muted", False)
        self.big = big
        self.in_list = False  # set for sliders inside a scrolling list
        self._entered = 0.0
        self._wheel = WheelSteps()
        self.meter = LevelMeter(self)

    def enterEvent(self, event) -> None:  # noqa: N802
        self._entered = time.monotonic()
        super().enterEvent(event)

    def wheelEvent(self, event) -> None:  # noqa: N802
        if self.in_list and (list_recently_scrolled() or time.monotonic() - self._entered < HOVER_SETTLE):
            event.ignore()  # let the list scroll instead
            return
        steps = self._wheel.steps(event)
        if steps:
            self.setValue(self.value() + steps)
        event.accept()

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.LeftButton:
            handle = px(HANDLE)
            span = max(1, self.width() - handle)
            value = round((event.position().x() - handle / 2) / span * 100)
            self.setValue(max(0, min(100, value)))
        super().mousePressEvent(event)

    def set_muted_look(self, muted: bool) -> None:
        if self.property("muted") != muted:
            self.setProperty("muted", muted)
            self.update()

    def set_value_quietly(self, value: int) -> None:
        """Update from the system without echoing the change back to it."""
        if self.isSliderDown() or self.value() == value:
            return
        self.blockSignals(True)
        self.setValue(value)
        self.blockSignals(False)

    # ---- drawing -----------------------------------------------------------
    def paintEvent(self, _event) -> None:  # noqa: N802
        P = theme.P  # noqa: N806
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if not self.isEnabled():
            p.setOpacity(0.4)
        muted = bool(self.property("muted"))
        half = px(HANDLE) / 2
        cy = self.height() / 2
        track_h = px(6 if self.big else 4) * (1.25 if P.console else 1.0)
        left, right = half, self.width() - half
        x = left + (right - left) * self.value() / 100
        track = QRectF(left - track_h / 2, cy - track_h / 2, right - left + track_h, track_h)
        rad = 0 if P.hud else track_h / 2

        # Empty track
        p.setPen(QPen(QColor(255, 255, 255, 22), 1) if P.console else Qt.NoPen)
        p.setBrush(QColor(8, 9, 10) if P.console else P.track)
        p.drawRoundedRect(track, rad, rad)

        # Filled part, up to the volume
        fill = QRectF(track.x(), track.y(), max(track_h, x - track.x()), track_h)
        level = self.meter.shown_level()
        if P.console:
            if not muted:
                paint_leds(p, fill.adjusted(track_h * 0.25, track_h * 0.25, 0, -track_h * 0.25), level)
        else:
            color = QColor(P.muted if muted else P.accent)
            if muted:
                color.setAlphaF(0.55)
            p.setPen(Qt.NoPen)
            p.setBrush(color)
            p.drawRoundedRect(fill, rad, rad)
            # The live level, as a lighter band inside the filled part.
            if level > 0 and not muted:
                band = QRectF(fill.x(), fill.y(), max(track_h, fill.width() * level), track_h)
                glow = QColor(P.strong if P.name != "light" else QColor(255, 255, 255))
                glow.setAlphaF(0.42)
                p.setBrush(glow)
                p.drawRoundedRect(band, rad, rad)

        self._paint_handle(p, QPointF(x, cy), muted)

    def _paint_handle(self, p: QPainter, c: QPointF, muted: bool) -> None:
        P = theme.P  # noqa: N806
        hovered = self.underMouse() and self.isEnabled()
        if P.console:
            # A metal fader cap with a white line across the middle.
            w, h = px(10 if self.big else 8), px(22 if self.big else 18)
            cap = QRectF(c.x() - w / 2, c.y() - h / 2, w, h)
            grad = QLinearGradient(cap.topLeft(), cap.topRight())
            for at, col in ((0, "#8E949A"), (0.42, "#D9DDE1"), (0.5, "#FFFFFF"), (0.58, "#C9CED3"), (1, "#6F757B")):
                grad.setColorAt(at, QColor(col))
            p.setPen(QPen(QColor("#141517"), 1))
            p.setBrush(grad)
            p.drawRoundedRect(cap, px(1.5), px(1.5))
            p.setPen(QPen(QColor(20, 21, 23), max(1.0, px(1.2))))
            p.drawLine(QPointF(cap.left() + 1, c.y()), QPointF(cap.right() - 1, c.y()))
            return
        r = px(9 if self.big else 7.5)
        if P.hud:
            # A squared-off slider block in the HUD themes.
            body = QRectF(c.x() - r * 0.55, c.y() - r, r * 1.1, 2 * r)
            p.setPen(QPen(P.panel2 or P.panel, max(1.0, px(1))))
            p.setBrush(P.muted if muted else P.strong)
            p.drawRect(body)
            return
        # Windows 11: a round thumb with an accent dot that grows on hover.
        light = P.name == "light"
        outer = QColor(255, 255, 255) if light else QColor(P.panel).lighter(185)
        p.setPen(QPen(QColor(0, 0, 0, 40) if light else QColor(0, 0, 0, 90), 1))
        p.setBrush(outer)
        p.drawEllipse(c, r, r)
        dot = QColor(P.muted if muted else P.accent)
        p.setPen(Qt.NoPen)
        p.setBrush(dot)
        inner = r * (0.62 if self.isSliderDown() else 0.7 if hovered else 0.54)
        p.drawEllipse(c, inner, inner)


class IconButton(QToolButton):
    """A button that is just an icon. Its tooltip is also the name a screen
    reader says, so the two never disagree."""

    def setToolTip(self, text: str) -> None:  # noqa: N802
        super().setToolTip(text)
        self.setAccessibleName(text)


def icon_button(tooltip: str, size: int) -> QToolButton:
    btn = IconButton()
    btn.setObjectName("IconButton")
    btn.setToolTip(tooltip)
    btn.setIconSize(QSize(size, size))
    btn.setCursor(Qt.PointingHandCursor)
    btn.setFocusPolicy(Qt.NoFocus)
    btn.setAutoRaise(True)
    return btn


ARROW_STEP = 1  # volume points per arrow click
ARROW_REPEAT_DELAY_MS = 350  # hold an arrow this long and it starts repeating...
ARROW_REPEAT_MS = 45  # ...this often


def step_button(up: bool, size: float = 16) -> QToolButton:
    """Minus or plus: turns a volume down or up 1%, repeating while held."""
    btn = icon_button("Turn up 1%" if up else "Turn down 1%", px(size))
    btn.setIcon(icons.step_arrow(px(size), up=up))
    btn.setFixedSize(px(28), px(28))
    btn.setAutoRepeat(True)
    btn.setAutoRepeatDelay(ARROW_REPEAT_DELAY_MS)
    btn.setAutoRepeatInterval(ARROW_REPEAT_MS)
    return btn


class RowIcon(IconButton):
    """The icon at the start of a row: the device or app, which also mutes
    it. A small speaker badge appears on hover to say so, and stays, in red,
    while it's muted."""

    def __init__(self, size: int):
        super().__init__()
        self.setObjectName("RowIcon")
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.NoFocus)
        self.setAttribute(Qt.WA_Hover)
        self.setFixedSize(size, size)
        self._icon = QIcon()
        self.muted = False

    def set_base_icon(self, icon: QIcon) -> None:
        self._icon = icon
        self.update()

    def set_muted(self, muted: bool) -> None:
        if muted != self.muted:
            self.muted = muted
            self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        size = self.width()
        art = round(size * 0.86)
        if self.underMouse():
            p.setPen(Qt.NoPen)
            p.setBrush(theme.P.hover)
            p.drawRoundedRect(QRectF(self.rect()), theme.radius(), theme.radius())
        if self.muted:
            p.setOpacity(0.45)
        off = (size - art) / 2
        self._icon.paint(p, round(off), round(off), art, art)
        p.setOpacity(1.0)
        if self.muted or self.underMouse():
            d = size * 0.46
            icons.paint_mute_badge(p, size - d, size - d, d, self.muted)


class VolumeRow(QFrame):
    """One line in a list: icon (click to mute), name, slider and %."""

    volumeChanged = Signal(str, int)
    muteToggled = Signal(str, bool)
    makeDefault = Signal(str)

    def __init__(self, key: str, icon: QIcon, is_input: bool = False, can_default: bool = False):
        super().__init__()
        self.key = key
        self.is_input = is_input
        self._muted = False
        self._shown: tuple[int, bool] | None = None
        self._can_default = can_default
        self.setObjectName("Row")
        self.setAttribute(Qt.WA_StyledBackground, True)

        self.mute_btn = RowIcon(px(34))
        self.mute_btn.clicked.connect(self._on_mute_clicked)
        self.set_icon(icon)

        self.title = ElidedLabel()
        self.title.setObjectName("RowTitle")
        self.subtitle = ElidedLabel()
        self.subtitle.setObjectName("RowSubtitle")
        self.subtitle.hide()

        self.badge = QLabel()
        self.badge.setObjectName("DefaultTag")
        self.badge.setTextFormat(Qt.RichText)
        word = "DEFAULT" if theme.printed() else "Default"
        self.badge.setText(f'<span style="color:{theme.css(theme.P.accent)}">●</span>&nbsp;{word}')
        self.badge.setToolTip("Windows uses this device")
        self.badge.hide()
        self.default_btn = QPushButton("Set default")
        self.default_btn.setObjectName("Ghost")
        self.default_btn.setCursor(Qt.PointingHandCursor)
        self.default_btn.setFocusPolicy(Qt.NoFocus)
        self.default_btn.setFixedHeight(px(24))
        self.default_btn.setToolTip("Make this the Windows default device")
        self.default_btn.clicked.connect(lambda: self.makeDefault.emit(self.key))
        self.default_btn.hide()

        self.slider = VolumeSlider()
        self.slider.in_list = True
        self.slider.valueChanged.connect(self._on_slider)
        self.meter = self.slider.meter
        self.percent = tabular(QLabel("0"))
        self.percent.setObjectName("Percent")
        self.percent.setFixedWidth(px(30))
        self.percent.setAlignment(Qt.AlignRight | Qt.AlignVCenter)

        head = QHBoxLayout()
        head.setSpacing(px(6))
        names = QVBoxLayout()
        names.setSpacing(0)
        names.addWidget(self.title)
        names.addWidget(self.subtitle)
        head.addLayout(names, 1)
        head.addWidget(self.badge, 0, Qt.AlignVCenter)
        head.addWidget(self.default_btn, 0, Qt.AlignVCenter)

        controls = QHBoxLayout()
        controls.setSpacing(px(8))
        controls.addWidget(self.slider, 1)
        controls.addWidget(self.percent, 0, Qt.AlignVCenter)

        right = QVBoxLayout()
        right.setSpacing(0)
        right.addLayout(head)
        right.addLayout(controls)

        outer = QHBoxLayout(self)
        outer.setContentsMargins(px(6), px(6), px(8), px(6))
        outer.setSpacing(px(10))
        outer.addWidget(self.mute_btn, 0, Qt.AlignVCenter)
        outer.addLayout(right, 1)

    def set_icon(self, icon: QIcon) -> None:
        self.mute_btn.set_base_icon(icon)

    def show_volume(self, volume: int) -> None:
        """A volume set from elsewhere in the widget (the master slider)."""
        self.slider.set_value_quietly(volume)
        self._show_volume(self.slider.value(), self._muted)

    def set_state(
        self,
        title: str,
        volume: int,
        muted: bool,
        subtitle: str = "",
        is_default: bool = False,
    ) -> None:
        self.title.set_full_text(title, f"{title} ({subtitle})" if subtitle and self._can_default else None)
        self.slider.setAccessibleName(f"{title} volume")
        self.default_btn.setAccessibleName(f"Make {title} the Windows default")
        if subtitle:
            self.subtitle.set_full_text(subtitle)
            self.subtitle.show()
        else:
            self.subtitle.hide()
        self.badge.setVisible(is_default)
        self.default_btn.setVisible(self._can_default and not is_default)
        self.slider.set_value_quietly(volume)
        self._show_volume(self.slider.value(), muted)

    def _show_volume(self, volume: int, muted: bool) -> None:
        self._muted = muted
        if self._shown == (volume, muted):
            return  # nothing changed
        self._shown = (volume, muted)
        self.percent.setText(str(volume))
        self.slider.set_muted_look(muted)
        self.mute_btn.set_muted(muted)
        name = self.title.full_text() or "this"
        self.mute_btn.setToolTip(f"Unmute {name}" if muted else f"Mute {name}")

    def _on_slider(self, value: int) -> None:
        self._show_volume(value, self._muted)
        self.volumeChanged.emit(self.key, value)

    def _on_mute_clicked(self) -> None:
        self._show_volume(self.slider.value(), not self._muted)
        self.muteToggled.emit(self.key, self._muted)


class MasterCard(QWidget):
    """The master volume, always shown at the top of the widget."""

    volumeChanged = Signal(int)
    muteToggled = Signal(bool)
    collapseToggled = Signal(bool)  # True = show the master volume only
    dialsRequested = Signal()  # switch to dials mode

    def __init__(self):
        super().__init__()
        self._muted = False
        self._shown: tuple[int, bool] | None = None

        eyebrow = caps_label("Master volume", "Eyebrow")
        self.device = ElidedLabel("Default output")
        self.device.setObjectName("MasterDevice")
        self.percent = tabular(QLabel("0"))
        self.percent.setObjectName("MasterPercent")
        self.percent.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.percent.setMinimumWidth(px(36))

        self.collapse_btn = icon_button("Show the master volume only", px(16))
        self.collapse_btn.setFixedSize(px(28), px(28))
        self.collapse_btn.setCheckable(True)
        self.collapse_btn.setIcon(icons.chevron(px(16), up=True))
        self.collapse_btn.toggled.connect(self._on_collapse)

        self.mute_btn = icon_button("Mute", px(20))
        self.mute_btn.setFixedSize(px(36), px(36))
        self.mute_btn.clicked.connect(self._on_mute_clicked)

        self.slider = VolumeSlider(big=True)
        self.slider.setObjectName("MasterSlider")
        self.slider.valueChanged.connect(self._on_slider)
        self.meter = self.slider.meter
        self.down_btn = step_button(up=False)
        self.up_btn = step_button(up=True)
        self.down_btn.clicked.connect(lambda: self.step(-ARROW_STEP))
        self.up_btn.clicked.connect(lambda: self.step(ARROW_STEP))

        self.dials_btn = icon_button("Switch to dials", px(16))
        self.dials_btn.setFixedSize(px(28), px(28))
        self.dials_btn.setIcon(icons.knob(px(16)))
        self.dials_btn.clicked.connect(self.dialsRequested)

        top = QHBoxLayout()
        top.setSpacing(px(2))
        top.addWidget(eyebrow, 1, Qt.AlignVCenter)
        top.addWidget(self.dials_btn, 0, Qt.AlignVCenter)
        top.addWidget(self.collapse_btn, 0, Qt.AlignVCenter)

        controls = QHBoxLayout()
        controls.setSpacing(px(6))
        controls.addWidget(self.mute_btn, 0, Qt.AlignVCenter)
        controls.addWidget(self.slider, 1, Qt.AlignVCenter)
        controls.addSpacing(px(2))
        controls.addWidget(self.down_btn, 0, Qt.AlignVCenter)
        controls.addWidget(self.up_btn, 0, Qt.AlignVCenter)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        lay.addLayout(top)
        name_row = QHBoxLayout()
        name_row.setSpacing(px(8))
        name_row.addWidget(self.device, 1, Qt.AlignVCenter)
        name_row.addWidget(self.percent, 0, Qt.AlignVCenter)
        lay.addSpacing(px(2))
        lay.addLayout(name_row)
        lay.addSpacing(px(6))
        lay.addLayout(controls)

    def step(self, amount: int) -> None:
        if self.slider.isEnabled():
            self.slider.setValue(self.slider.value() + amount)

    def set_device(self, name: str | None, volume: int = 0, muted: bool = False, full_name: str = "") -> None:
        """Show the default output. ``name`` is its short name ("Speakers"),
        ``full_name`` the whole Windows name, shown on hover."""
        has_device = name is not None
        self.slider.setEnabled(has_device)
        self.mute_btn.setEnabled(has_device)
        self.down_btn.setEnabled(has_device)
        self.up_btn.setEnabled(has_device)
        if name is None:
            self.device.set_full_text("No output device")
            self.percent.setText("–")
            self.meter.set_level(0)
            return
        self.device.set_full_text(name, full_name or name)
        self.slider.setAccessibleName(f"Master volume, {name}")
        self.slider.set_value_quietly(volume)
        self._show_volume(self.slider.value(), muted)

    def show_volume(self, volume: int) -> None:
        """A volume set from elsewhere in the widget (the device's own row)."""
        self.slider.set_value_quietly(volume)
        self._show_volume(self.slider.value(), self._muted)

    def set_collapsed(self, collapsed: bool) -> None:
        self.collapse_btn.blockSignals(True)
        self.collapse_btn.setChecked(collapsed)
        self.collapse_btn.blockSignals(False)
        self._update_collapse_icon(collapsed)

    def _update_collapse_icon(self, collapsed: bool) -> None:
        self.collapse_btn.setIcon(icons.chevron(px(16), up=not collapsed))
        self.collapse_btn.setToolTip(
            "Show devices and apps" if collapsed else "Show the master volume only"
        )

    def _show_volume(self, volume: int, muted: bool) -> None:
        self._muted = muted
        if self._shown == (volume, muted):
            return  # nothing changed: skip redrawing the icon
        self._shown = (volume, muted)
        self.percent.setText(str(volume))
        self.slider.set_muted_look(muted)
        self.mute_btn.setIcon(icons.speaker_for(volume, muted, px(20)))
        self.mute_btn.setToolTip("Unmute" if muted else "Mute")

    def _on_slider(self, value: int) -> None:
        self._show_volume(value, self._muted)
        self.volumeChanged.emit(value)

    def _on_mute_clicked(self) -> None:
        self._show_volume(self.slider.value(), not self._muted)
        self.muteToggled.emit(self._muted)

    def _on_collapse(self, collapsed: bool) -> None:
        self._update_collapse_icon(collapsed)
        self.collapseToggled.emit(collapsed)


class SegmentButton(QPushButton):
    """One side of the Devices / Apps switch: the name, a quiet count, and an
    accent bar under the one that's showing. Its text is "Devices 5"."""

    def __init__(self, text: str):
        super().__init__(text)
        self.setObjectName("Segment")
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.NoFocus)
        self.setAttribute(Qt.WA_Hover)
        self.setFixedHeight(px(30))

    def paintEvent(self, _event) -> None:  # noqa: N802
        P = theme.P  # noqa: N806
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect())
        if self.isChecked():
            fill = QColor(255, 255, 255) if P.name == "light" else QColor(P.strong)
            fill.setAlphaF(0.9 if P.name == "light" else 0.07)
            p.setPen(Qt.NoPen)
            p.setBrush(fill)
            p.drawRoundedRect(r, theme.radius(), theme.radius())
            bar_w, bar_h = px(18), max(2.0, px(3))
            p.setBrush(P.accent)
            p.drawRoundedRect(QRectF(r.center().x() - bar_w / 2, r.bottom() - bar_h - px(1), bar_w, bar_h),
                              bar_h / 2, bar_h / 2)
        name, _, count = self.text().rpartition(" ")
        if not name:
            name, count = count, ""
        if theme.printed():
            name = name.upper()
        font = QFont(self.font())
        font.setPixelSize(px(12.5))
        font.setWeight(QFont.DemiBold)
        if theme.printed():
            font.setFamilies(theme.HUD_FONTS)
            font.setLetterSpacing(QFont.AbsoluteSpacing, 1.2 * theme.S)
        small = QFont(font)
        small.setWeight(QFont.Normal)
        small.setFeature(QFont.Tag("tnum"), 1)
        gap = px(6)
        name_w = QFontMetricsF(font).horizontalAdvance(name)
        count_w = QFontMetricsF(small).horizontalAdvance(count) if count else 0
        x = r.center().x() - (name_w + (gap + count_w if count else 0)) / 2
        active = self.isChecked() or self.underMouse()
        p.setFont(font)
        p.setPen(P.strong if active else P.muted)
        p.drawText(QRectF(x, r.y(), name_w + 2, r.height() - px(1)), Qt.AlignLeft | Qt.AlignVCenter, name)
        if count:
            p.setFont(small)
            p.setPen(P.muted)
            p.drawText(QRectF(x + name_w + gap, r.y(), count_w + 2, r.height() - px(1)),
                       Qt.AlignLeft | Qt.AlignVCenter, count)


class ListPanel(QWidget):
    """A vertical list of rows kept in sync with the system.

    Rows are reused between refreshes (so a slider being dragged is never
    destroyed), new ones are added and vanished ones removed.
    """

    def __init__(self, empty_text: str):
        super().__init__()
        self.rows: dict[str, VolumeRow] = {}
        self._order: list[object] = []
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(0)
        self._empty = QLabel(empty_text)
        self._empty.setObjectName("Empty")
        self._empty.setAlignment(Qt.AlignCenter)
        self._empty.setWordWrap(True)
        self._layout.addWidget(self._empty)
        self._layout.addStretch(1)
        self._sections: dict[str, QLabel] = {}

    def section(self, title: str) -> QLabel:
        label = self._sections.get(title)
        if label is None:
            label = caps_label(title, "Section")
            self._sections[title] = label
        return label

    def arrange(self, items: list[object]) -> None:
        """Lay out ``items`` (rows and section labels) in exactly this order."""
        live_rows = {w for w in items if isinstance(w, VolumeRow)}
        for key, row in list(self.rows.items()):
            if row not in live_rows:
                self._layout.removeWidget(row)
                row.deleteLater()
                del self.rows[key]
        for label in self._sections.values():
            if label not in items:
                self._layout.removeWidget(label)
                label.hide()

        self._empty.setVisible(not live_rows)
        if items == self._order:
            return
        for w in self._order:
            if w in items:
                self._layout.removeWidget(w)
        for i, w in enumerate(items):
            self._layout.insertWidget(1 + i, w)  # index 0 is the empty label
            w.show()
        self._order = list(items)

    def content_height(self) -> int:
        """Height the list needs to show every row without scrolling."""
        self._layout.activate()
        return self._layout.sizeHint().height()

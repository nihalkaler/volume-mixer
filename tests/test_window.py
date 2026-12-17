"""Widget tests against the demo backend. They run on any OS (no sound card needed)."""

import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from PySide6.QtCore import QPoint, QPointF, Qt  # noqa: E402
from PySide6.QtGui import QMouseEvent  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from volume_mixer import theme  # noqa: E402
from volume_mixer.config import ConfigStore  # noqa: E402
from volume_mixer.demo_audio import SYSTEM_SOUNDS_KEY, DemoAudioBackend  # noqa: E402
from volume_mixer.models import AppInfo, DeviceInfo, clamp_percent, pretty_exe_name, short_device_names  # noqa: E402
from volume_mixer.window import TAB_APPS, TAB_DEVICES, MixerWindow  # noqa: E402


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


@pytest.fixture
def store(tmp_path):
    s = ConfigStore(tmp_path / "config.toml")
    s.load()
    return s


@pytest.fixture
def window(qapp, store):
    backend = DemoAudioBackend()
    w = MixerWindow(backend, store, demo=True)
    w.refresh_timer.stop()
    w.meter_timer.stop()
    yield w, backend
    w._quitting = True
    w.layer.close()
    w.close()


def _mouse(w, kind, pos: QPoint, button=Qt.LeftButton):
    local = QPointF(w.mapFromGlobal(pos))
    event = QMouseEvent(kind, local, QPointF(pos), button, button, Qt.NoModifier)
    QApplication.sendEvent(w, event)


# ---- master volume -------------------------------------------------------
def test_master_shows_default_output(window):
    w, backend = window
    assert w.master.device.full_text() == "Speakers"
    assert w.master.device.toolTip() == "Speakers (Realtek(R) Audio)"
    assert w.master.slider.value() == backend.devices["spk"].volume


def test_master_slider_changes_system_volume(window):
    w, backend = window
    w.master.slider.setValue(25)
    assert backend.devices["spk"].volume == 25
    assert w.devices_panel.rows["spk"].slider.value() == 25


def test_master_mute(window):
    w, backend = window
    w.master.mute_btn.click()
    assert backend.devices["spk"].muted is True
    w.master.mute_btn.click()
    assert backend.devices["spk"].muted is False


def test_master_stays_visible_in_compact_mode(window, store):
    w, _ = window
    full_height = w.height()
    w.master.collapse_btn.click()
    assert store.config.compact is True
    assert w.lists.isHidden() and not w.master.isHidden()
    assert w.height() < full_height
    w.master.collapse_btn.click()
    assert not w.lists.isHidden()


# ---- devices tab -------------------------------------------------------------
def test_devices_tab_lists_every_device(window):
    w, backend = window
    assert set(w.devices_panel.rows) == set(backend.devices)


def test_device_volume_and_mute(window):
    w, backend = window
    row = w.devices_panel.rows["hp"]
    row.slider.setValue(12)
    assert backend.devices["hp"].volume == 12
    row.mute_btn.click()
    assert backend.devices["hp"].muted is True


def test_set_default_device_moves_master(window):
    w, backend = window
    w.devices_panel.rows["hp"].default_btn.click()
    assert backend.devices["hp"].is_default and not backend.devices["spk"].is_default
    assert w.master.device.full_text() == "Headphones"
    w.master.slider.setValue(9)
    assert backend.devices["hp"].volume == 9


def test_default_badge_and_button(window):
    w, _ = window
    spk, hp = w.devices_panel.rows["spk"], w.devices_panel.rows["hp"]
    assert not spk.badge.isHidden() and spk.default_btn.isHidden()
    assert hp.badge.isHidden() and not hp.default_btn.isHidden()


# ---- apps tab --------------------------------------------------------------------
def test_apps_tab_controls_each_app_separately(window, store):
    w, backend = window
    w.show_tab(TAB_APPS)
    assert store.config.tab == "apps"
    w.apps_panel.rows["spotify"].slider.setValue(33)
    w.apps_panel.rows["chrome"].mute_btn.click()
    assert backend.apps["spotify"].volume == 33
    assert backend.apps["chrome"].muted is True
    assert backend.apps["discord"].volume == 70


def test_new_and_closed_apps_appear_and_disappear(window):
    w, backend = window
    backend.apps["zoom"] = AppInfo("zoom", "Zoom", 50, False)
    del backend.apps["vlc"]
    w.refresh()
    assert "zoom" in w.apps_panel.rows and "vlc" not in w.apps_panel.rows
    assert w.apps_tab_btn.text().endswith(str(len(backend.apps)))


def test_system_sounds_listed_first(window):
    _, backend = window
    assert backend.list_apps()[0].key == SYSTEM_SOUNDS_KEY


def test_refresh_does_not_fight_a_dragged_slider(window):
    w, backend = window
    slider = w.master.slider
    slider.setSliderDown(True)
    backend.devices["spk"].volume = 5
    w.refresh()
    assert slider.value() != 5
    slider.setSliderDown(False)
    w.refresh()
    assert slider.value() == 5


def test_meters_follow_audio(window):
    w, _ = window
    w.show_widget()
    w.show_tab(TAB_DEVICES)
    w.update_meters()
    assert w.master.meter.level() > 0
    assert w.devices_panel.rows["hdmi"].meter.level() == 0  # muted device


def test_long_names_are_trimmed_not_widened(window):
    w, _ = window
    w.show_widget()
    QApplication.processEvents()
    width = w.width()
    row = w.devices_panel.rows["hdmi"]
    row.set_state("LG ULTRAGEAR 27GP850 Gaming Monitor With A Long Name", 50, False, subtitle="NVIDIA")
    QApplication.processEvents()
    assert row.title.full_text().startswith("LG ULTRAGEAR")
    assert row.title.text().endswith("…")
    assert w.width() == width


# ---- widget behaviour --------------------------------------------------------------
def test_widget_has_no_frame_or_taskbar_button(window):
    w, _ = window
    flags = w.windowFlags()
    assert flags & Qt.FramelessWindowHint
    assert flags & Qt.Tool  # tool windows get no taskbar button
    assert w.testAttribute(Qt.WA_TranslucentBackground)


def test_drag_moves_widget_and_saves_position(window, store):
    w, _ = window
    w.show_widget()
    w.move(200, 200)
    start = w.mapToGlobal(QPoint(40, 40))
    _mouse(w, QMouseEvent.MouseButtonPress, start)
    _mouse(w, QMouseEvent.MouseMove, start + QPoint(30, 20))
    _mouse(w, QMouseEvent.MouseButtonRelease, start + QPoint(30, 20))
    assert (w.x(), w.y()) == (230, 220)
    assert (store.config.x, store.config.y) == (230, 220)


def test_lock_position_stops_dragging(window, store):
    w, _ = window
    w.show_widget()
    w.set_locked(True)
    assert store.config.locked
    w.move(200, 200)
    start = w.mapToGlobal(QPoint(40, 40))
    _mouse(w, QMouseEvent.MouseButtonPress, start)
    _mouse(w, QMouseEvent.MouseMove, start + QPoint(30, 20))
    _mouse(w, QMouseEvent.MouseButtonRelease, start + QPoint(30, 20))
    assert (w.x(), w.y()) == (200, 200)


@pytest.mark.parametrize("name", theme.THEMES)
def test_every_theme_builds(window, store, name):
    w, backend = window
    w.set_theme(name)
    assert store.config.theme == name and theme.P.name == name
    w.master.slider.setValue(41)  # the rebuilt widget still drives the system
    assert backend.devices["spk"].volume == 41
    assert not w.grab().isNull()


def test_size_changes_widget_size(window, store):
    w, _ = window
    normal = w.width()
    w.set_size(80)
    assert store.config.size == 80
    assert w.width() > normal * 1.4


def test_placement_setting_saved(window, store):
    w, _ = window
    for layer in ("top", "normal", "desktop"):
        w.set_layer(layer)
        assert store.config.layer == layer


def test_menu_has_the_clock_style_options(window):
    w, _ = window
    w._fill_menu()
    labels = [a.text().split(" (")[0] for a in w.menu.actions() if a.text()]
    for expected in ("Master volume only", "Size", "Theme", "Placement", "Lock position",
                     "Start with Windows", "Edit settings file…", "Exit"):
        assert expected in labels


def test_settings_file_edits_are_applied(window, store):
    w, _ = window
    text = store.path.read_text().replace('theme = "dark"', 'theme = "tactical"')
    store.path.write_text(text)
    w._reload_settings()
    assert store.config.theme == "tactical" and theme.P.name == "tactical"


def test_broken_settings_file_keeps_last_good(window, store, monkeypatch):
    w, _ = window
    shown = []
    monkeypatch.setattr("volume_mixer.window.QMessageBox.show", lambda self: shown.append(self.text()))
    store.path.write_text('theme = "neon"\n')
    w._reload_settings()
    assert store.config.theme == "dark"
    assert shown and "theme" in shown[0]


def test_close_does_not_quit_widget(window):
    w, _ = window
    w.show_widget()
    w.close()
    assert w.isVisible()


@pytest.mark.parametrize(
    "exe, expected",
    [("spotify.exe", "Spotify"), ("obs64.exe", "Obs64"), ("WhatsApp.exe", "WhatsApp"), ("", "Unknown app")],
)
def test_pretty_exe_name(exe, expected):
    assert pretty_exe_name(exe) == expected


def test_clamp_percent():
    assert clamp_percent(-4) == 0
    assert clamp_percent(49.6) == 50
    assert clamp_percent(130) == 100


# ---- Extra small: the dials view ------------------------------------------------
def _dials(w):
    w.set_mode("dials")
    assert w.dials is not None
    return w.dials


def _submenu(w, title):
    w._fill_menu()
    return next(a.menu() for a in w.menu.actions() if a.text().split(" (")[0] == title)


def test_switching_between_default_and_dials_modes(window, store):
    w, _ = window
    _dials(w)
    assert store.config.mode == "dials"
    w.dials.expand_btn.click()  # the faders button goes back to the full mixer
    assert w.dials is None and store.config.mode == "default"
    assert not w.master.isHidden()
    w.master.dials_btn.click()  # and the knob button goes to dials
    assert w.dials is not None


def test_mode_menu(window):
    w, _ = window
    mode = _submenu(w, "Mode")
    assert [a.text() for a in mode.actions()] == ["Full mixer", "Dials"]
    assert mode.actions()[0].isChecked()
    mode.actions()[1].trigger()
    assert w.dials is not None


def test_each_mode_has_its_own_sizes(window, store):
    w, _ = window
    assert "Extra small" not in [a.text() for a in _submenu(w, "Size").actions()]
    w.set_size(65)  # Large full mixer
    _dials(w)
    sizes = [a.text() for a in _submenu(w, "Size").actions()]
    assert sizes == ["Extra small", "Small", "Normal", "Large", "Extra large"]
    knob_sizes = []
    for value, _label in theme.DIAL_SIZES:
        w.set_size(value)
        knob_sizes.append(w.dials.device_col.knob.width())
    assert knob_sizes == sorted(knob_sizes) and len(set(knob_sizes)) == len(knob_sizes)
    assert store.config.dial_size == theme.DIAL_SIZES[-1][0]
    assert store.config.size == 65  # the full mixer kept its own size
    w.set_mode("default")
    assert theme.S == theme.scale_for(65)


def test_master_volume_only_is_for_default_mode(window):
    w, _ = window
    _dials(w)
    w._fill_menu()
    compact = next(a for a in w.menu.actions() if a.text() == "Master volume only")
    assert not compact.isEnabled()


def test_device_dial_starts_on_the_default_output(window):
    w, backend = window
    dials = _dials(w)
    assert dials.target_device().id == "spk"
    assert dials.device_col.knob.value() == backend.devices["spk"].volume
    dials.device_col.knob.setValue(30)
    assert backend.devices["spk"].volume == 30


def _pick(combo, data):
    index = combo.findData(data)
    combo.setCurrentIndex(index)
    combo.activated.emit(index)


def test_device_dropdown_moves_the_sound_there(window, store):
    w, backend = window
    dials = _dials(w)
    _pick(dials.device_col.combo, "hp")
    # Picking headphones makes them the Windows default, so sound plays there...
    assert backend.devices["hp"].is_default and not backend.devices["spk"].is_default
    assert backend.apps["spotify"].devices == ["Headphones (WH-1000XM5)"]
    # ...and the dial turns them, and keeps following the default output.
    assert store.config.dial_device == "default"
    assert dials.device_col.knob.value() == backend.devices["hp"].volume
    dials.device_col.knob.setValue(15)
    assert backend.devices["hp"].volume == 15
    assert backend.devices["spk"].volume == 64
    assert dials.device_col.combo.currentData() == "hp"


def test_picking_a_microphone_makes_it_the_default_microphone(window, store):
    w, backend = window
    dials = _dials(w)
    _pick(dials.device_col.combo, "usbmic")
    assert backend.devices["usbmic"].is_default and not backend.devices["mic"].is_default
    assert backend.devices["spk"].is_default  # the speakers are left alone
    assert store.config.dial_device == "default-input"
    assert dials.target_device().id == "usbmic"
    backend.set_default_device("mic")  # changed in Windows: the dial follows
    w.refresh()
    assert dials.target_device().id == "mic"


def test_failed_device_switch_shows_the_real_device(window):
    w, backend = window
    dials = _dials(w)

    def refuse(_device_id):
        raise OSError("Windows said no")

    backend.set_default_device = refuse
    _pick(dials.device_col.combo, "hp")
    w.refresh()
    assert dials.device_col.combo.currentData() == "spk"  # not pretending it worked
    assert dials.target_device().id == "spk"


def test_device_id_from_old_settings_still_works(window, store):
    w, backend = window
    store.config.dial_device = "hp"
    dials = _dials(w)
    assert dials.target_device().id == "hp"
    assert backend.devices["spk"].is_default  # loading settings never switches devices


def test_device_dropdown_lists_microphones_too(window):
    w, _ = window
    combo = _dials(w).device_col.combo
    assert combo.findData("mic") >= 0 and combo.findData("usbmic") >= 0


def test_default_follows_windows(window):
    w, backend = window
    dials = _dials(w)
    backend.set_default_device("hp")
    w.refresh()
    assert dials.target_device().id == "hp"


def test_app_dial_controls_the_chosen_app(window, store):
    w, backend = window
    dials = _dials(w)
    combo = dials.app_col.combo
    index = combo.findData("discord")
    combo.setCurrentIndex(index)
    combo.activated.emit(index)
    assert store.config.dial_app == "discord"
    dials.app_col.knob.setValue(22)
    assert backend.apps["discord"].volume == 22
    dials.app_col.mute_btn.click()
    assert backend.apps["discord"].muted is True


def test_app_choice_survives_the_app_closing(window, store):
    w, backend = window
    store.config.dial_app = "vlc"
    dials = _dials(w)
    assert dials.shown_app == "vlc"
    saved = backend.apps.pop("vlc")
    w.refresh()
    assert dials.shown_app != "vlc"  # shows something else meanwhile...
    assert store.config.dial_app == "vlc"  # ...but remembers the choice
    backend.apps["vlc"] = saved
    w.refresh()
    assert dials.shown_app == "vlc"


def test_app_dial_disabled_when_nothing_plays(window):
    w, backend = window
    dials = _dials(w)
    backend.apps.clear()
    w.refresh()
    assert not dials.app_col.knob.isEnabled()
    assert not dials.app_col.combo.isEnabled()


def test_knob_turns_with_wheel_and_drag(window, qapp):
    from PySide6.QtCore import QPoint
    from PySide6.QtGui import QWheelEvent

    w, backend = window
    dials = _dials(w)
    w.show_widget()
    knob = dials.device_col.knob
    start = knob.value()
    centre = QPointF(knob.width() / 2, knob.height() / 2)
    wheel = QWheelEvent(centre, QPointF(knob.mapToGlobal(centre.toPoint())), QPoint(), QPoint(0, 120),
                        Qt.NoButton, Qt.NoModifier, Qt.NoScrollPhase, False)
    QApplication.sendEvent(knob, wheel)
    assert knob.value() == start + 2
    g = knob.mapToGlobal(centre.toPoint())
    for kind, pos in ((QMouseEvent.MouseButtonPress, g), (QMouseEvent.MouseMove, g - QPoint(0, 20)),
                      (QMouseEvent.MouseButtonRelease, g - QPoint(0, 20))):
        QApplication.sendEvent(knob, QMouseEvent(kind, QPointF(knob.mapFromGlobal(pos)), QPointF(pos),
                                                 Qt.LeftButton, Qt.LeftButton, Qt.NoModifier))
    assert knob.value() == start + 2 + 10  # dragged up 20px
    assert backend.devices["spk"].volume == knob.value()


def test_refresh_does_not_fight_a_turning_knob(window):
    w, backend = window
    knob = _dials(w).device_col.knob
    knob._drag = ("angle", None, None)
    backend.devices["spk"].volume = 3
    w.refresh()
    assert knob.value() != 3
    knob._drag = None
    w.refresh()
    assert knob.value() == 3


@pytest.mark.parametrize("name", theme.THEMES)
def test_dials_in_every_theme(window, store, name):
    w, _ = window
    _dials(w)
    w.set_theme(name)
    assert w.dials is not None and theme.P.name == name
    w.update_meters()
    assert not w.grab().isNull()


def test_soundboard_meters_are_leds(window):
    w, _ = window
    w.set_theme("soundboard")
    assert theme.P.console
    w.show_widget()
    w.update_meters()
    assert not w.master.meter.grab().isNull()


# ---- turning a dial precisely -------------------------------------------------------
def _knob_event(knob, kind, local: QPointF, modifiers=Qt.NoModifier):
    g = QPointF(knob.mapToGlobal(local.toPoint()))
    QApplication.sendEvent(knob, QMouseEvent(kind, local, g, Qt.LeftButton,
                                             Qt.LeftButton if kind != QMouseEvent.MouseButtonRelease else Qt.NoButton,
                                             modifiers))


def _on_scale(knob, value: int) -> QPointF:
    """The point on the knob's scale for a volume."""
    import math

    from volume_mixer.dials import START, SWEEP

    _, c, radius, _ = knob._geometry()
    a = math.radians(START - SWEEP * value / 100)
    return QPointF(c.x() + math.cos(a) * radius, c.y() - math.sin(a) * radius)


@pytest.mark.parametrize("target", [0, 10, 25, 50, 64, 83, 100])
def test_clicking_the_scale_jumps_to_that_volume(window, target):
    w, backend = window
    knob = _dials(w).device_col.knob
    w.show_widget()
    _knob_event(knob, QMouseEvent.MouseButtonPress, _on_scale(knob, target))
    _knob_event(knob, QMouseEvent.MouseButtonRelease, _on_scale(knob, target))
    assert abs(knob.value() - target) <= 1
    assert backend.devices["spk"].volume == knob.value()


def test_dragging_follows_the_mouse_round_the_dial(window):
    w, backend = window
    knob = _dials(w).app_col.knob
    w.show_widget()
    _knob_event(knob, QMouseEvent.MouseButtonPress, _on_scale(knob, 20))
    for v in (30, 45, 60, 75):
        _knob_event(knob, QMouseEvent.MouseMove, _on_scale(knob, v))
        assert abs(knob.value() - v) <= 1
    _knob_event(knob, QMouseEvent.MouseButtonRelease, _on_scale(knob, 75))
    assert backend.apps[w.dials.shown_app].volume == knob.value()


def test_dragging_past_the_end_does_not_wrap_round(window):
    w, _ = window
    knob = _dials(w).device_col.knob
    w.show_widget()
    _, c, radius, _ = knob._geometry()
    _knob_event(knob, QMouseEvent.MouseButtonPress, _on_scale(knob, 95))
    # carry on clockwise, through the gap at the bottom, to where 5% would be
    _knob_event(knob, QMouseEvent.MouseMove, QPointF(c.x(), c.y() + radius))
    _knob_event(knob, QMouseEvent.MouseMove, _on_scale(knob, 5))
    assert knob.value() == 100
    _knob_event(knob, QMouseEvent.MouseButtonRelease, _on_scale(knob, 5))


def test_shift_drag_is_fine(window):
    w, _ = window
    knob = _dials(w).device_col.knob
    w.show_widget()
    start = knob.value()
    p = _on_scale(knob, 80)
    _knob_event(knob, QMouseEvent.MouseButtonPress, p, Qt.ShiftModifier)
    assert knob.value() == start  # Shift doesn't jump
    _knob_event(knob, QMouseEvent.MouseMove, p - QPointF(0, 10), Qt.ShiftModifier)
    assert knob.value() == start + 2  # 10px up = 2 points
    _knob_event(knob, QMouseEvent.MouseButtonRelease, p - QPointF(0, 10), Qt.ShiftModifier)


def test_hover_shows_where_a_click_would_go(window):
    w, _ = window
    knob = _dials(w).device_col.knob
    w.show_widget()
    QApplication.sendEvent(knob, QMouseEvent(QMouseEvent.MouseMove, _on_scale(knob, 30),
                                             QPointF(knob.mapToGlobal(_on_scale(knob, 30).toPoint())),
                                             Qt.NoButton, Qt.NoButton, Qt.NoModifier))
    assert abs(knob._hover - 30) <= 1
    assert not knob.grab().isNull()


def test_value_at_angle():
    from volume_mixer.dials import value_at_angle

    assert value_at_angle(225) == 0  # bottom-left
    assert value_at_angle(90) == 50  # top
    assert value_at_angle(-45) == 100  # bottom-right
    assert value_at_angle(-60) == 100  # in the gap, nearer the full end
    assert value_at_angle(240) == 0  # in the gap, nearer the empty end


def test_arrows_step_the_dial(window):
    w, backend = window
    col = _dials(w).device_col
    start = col.knob.value()
    col.up_btn.click()
    col.up_btn.click()
    assert col.knob.value() == start + 2
    assert backend.devices["spk"].volume == start + 2
    col.down_btn.click()
    assert backend.devices["spk"].volume == start + 1


def test_arrows_stop_at_the_ends(window):
    w, backend = window
    col = _dials(w).app_col
    col.knob.setValue(100)
    col.up_btn.click()
    assert col.knob.value() == 100
    col.knob.setValue(0)
    col.down_btn.click()
    assert col.knob.value() == 0


def test_arrows_repeat_while_held(window):
    w, _ = window
    col = _dials(w).device_col
    assert col.up_btn.autoRepeat() and col.down_btn.autoRepeat()


def test_arrows_disabled_when_nothing_to_control(window):
    w, backend = window
    dials = _dials(w)
    backend.apps.clear()
    w.refresh()
    assert not dials.app_col.up_btn.isEnabled() and not dials.app_col.down_btn.isEnabled()


# ---- refinements: live sync, wheel, arrows, snapping, meters ----------------------
def _wheel(widget, delta: int, modifiers=Qt.NoModifier):
    from PySide6.QtCore import QPoint
    from PySide6.QtGui import QWheelEvent

    centre = QPointF(widget.width() / 2, widget.height() / 2)
    event = QWheelEvent(centre, QPointF(widget.mapToGlobal(centre.toPoint())), QPoint(), QPoint(0, delta),
                        Qt.NoButton, modifiers, Qt.NoScrollPhase, False)
    QApplication.sendEvent(widget, event)
    return event


def test_master_follows_volume_keys_quickly(window):
    w, backend = window
    w.show_widget()
    backend.devices["spk"].volume = 23  # e.g. the keyboard's volume-down key
    backend.devices["spk"].muted = True
    w.quick_sync()  # runs 5 times a second, much cheaper than a full refresh
    assert w.master.slider.value() == 23 and w.master._muted
    assert w.devices_panel.rows["spk"].slider.value() == 23


def test_dials_follow_outside_changes_quickly(window):
    w, backend = window
    dials = _dials(w)
    w.show_widget()
    backend.devices["spk"].volume = 12
    backend.apps[dials.shown_app].volume = 7
    w.quick_sync()
    assert dials.device_col.knob.value() == 12
    assert dials.app_col.knob.value() == 7


def test_master_arrows(window):
    w, backend = window
    start = backend.devices["spk"].volume
    w.master.up_btn.click()
    assert backend.devices["spk"].volume == start + 1
    w.master.down_btn.click()
    w.master.down_btn.click()
    assert backend.devices["spk"].volume == start - 1
    assert w.master.up_btn.autoRepeat()


def test_wheel_steps_two_or_one_with_shift(window):
    w, backend = window
    w.show_widget()
    slider = w.master.slider
    start = slider.value()
    _wheel(slider, 120)
    assert slider.value() == start + 2
    _wheel(slider, -120, Qt.ShiftModifier)
    assert slider.value() == start + 1
    assert backend.devices["spk"].volume == start + 1


def test_touchpad_scrolling_adds_up(window):
    w, _ = window
    w.show_widget()
    knob = _dials(w).device_col.knob
    start = knob.value()
    for _ in range(3):
        _wheel(knob, 30)  # touchpads send small pieces of a notch
    assert knob.value() == start  # not a whole notch yet
    _wheel(knob, 30)
    assert knob.value() == start + 2  # four pieces = one notch


def test_scrolling_the_list_does_not_change_volumes(window, monkeypatch):
    import volume_mixer.widgets as widgets

    w, backend = window
    w.show_widget()
    slider = w.devices_panel.rows["hp"].slider
    before = backend.devices["hp"].volume
    widgets.note_list_scrolled()  # the list is scrolling under the mouse
    event = _wheel(slider, 120)
    assert backend.devices["hp"].volume == before
    assert not event.isAccepted()  # handed on to the list
    # Once the list is still and the mouse has rested on the slider, the
    # wheel adjusts that volume.
    monkeypatch.setattr(widgets, "_last_list_scroll", 0.0)
    slider._entered = 0.0
    _wheel(slider, 120)
    assert backend.devices["hp"].volume == before + 2


def test_snaps_to_screen_edges(window):
    w, _ = window
    w.show_widget()
    area = QApplication.primaryScreen().availableGeometry()
    m = w.margin
    from volume_mixer.theme import px
    from volume_mixer.window import SNAP_GAP

    middle_y = area.top() + (area.height() - w.height()) // 2  # far from top and bottom
    near_left = QPoint(area.left() + px(SNAP_GAP) - m + 5, middle_y)
    snapped = w._snapped(near_left, area.center())
    assert snapped.x() + m == area.left() + px(SNAP_GAP) and snapped.y() == middle_y
    near_bottom = QPoint(area.left() + 100, area.bottom() + 1 - w.height() + m - px(SNAP_GAP) - 6)
    snapped = w._snapped(near_bottom, area.center())
    assert snapped.y() + w.height() - m == area.bottom() + 1 - px(SNAP_GAP)
    far = QPoint(area.left() + 100, middle_y)
    assert w._snapped(far, area.center()) == far


def test_meters_can_be_turned_off(window, store):
    from volume_mixer.widgets import LevelMeter

    w, _ = window
    w.show_widget()
    w.set_meters(False)
    assert store.config.meters is False
    assert not w.meter_timer.isActive()
    assert all(m.isHidden() for m in w.findChildren(LevelMeter))
    _dials(w)  # stays off after rebuilding
    assert all(m.isHidden() for m in w._content.findChildren(LevelMeter))
    w.set_meters(True)
    assert w.meter_timer.isActive()


def test_menu_shows_version(window):
    from volume_mixer import __version__

    w, _ = window
    w._fill_menu()
    texts = [a.text() for a in w.menu.actions()]
    assert f"Volume Mixer {__version__}" in texts


def test_self_test_passes_with_the_demo_backend(qapp, tmp_path):
    from volume_mixer import selftest

    log = tmp_path / "selftest.txt"
    code = selftest.run(qapp, log, demo=True)
    text = log.read_text(encoding="utf-8")
    assert code == 0, text
    assert "PASSED" in text.splitlines()[0]
    assert "ERROR" not in text


def test_first_run_tip_points_to_the_menu(window):
    w, _ = window
    shown = []

    class FakeTray:
        def supportsMessages(self):  # noqa: N802
            return True

        def showMessage(self, title, text, icon, ms):  # noqa: N802
            shown.append((title, text))

    w.tray = None
    assert w.show_first_run_tip() is False  # no tray (as here): nothing to show
    w.tray = FakeTray()
    assert w.show_first_run_tip() is True
    assert "Right-click" in shown[0][1] and "this icon" in shown[0][1]


def test_menu_titles_show_the_current_mode_and_size(window, store):
    w, _ = window
    w._fill_menu()
    titles = [a.text() for a in w.menu.actions() if a.menu()]
    assert "Mode (full mixer)" in titles and "Size (normal)" in titles
    _dials(w)
    w.set_size(35)
    w._fill_menu()
    titles = [a.text() for a in w.menu.actions() if a.menu()]
    assert "Mode (dials)" in titles and "Size (extra small)" in titles
    store.config.dial_size = 57  # a size typed into the settings file
    w._fill_menu()
    assert "Size (57)" in [a.text() for a in w.menu.actions() if a.menu()]


def test_short_device_names():
    def dev(key, name):
        return DeviceInfo(key, name, "output", 50, False)

    names = short_device_names([
        dev("a", "Speakers (Realtek(R) Audio)"),
        dev("b", "Headphones (WH-1000XM5)"),
        dev("c", "Digital Output"),
        dev("d", "Speakers (USB Audio)"),
        dev("e", "Microphone (Blue Yeti)"),
        dev("f", "Microphone Array (Realtek(R) Audio)"),
    ])
    assert names["b"] == ("Headphones", "WH-1000XM5")
    assert names["c"] == ("Digital Output", "")
    # Two "Speakers": they keep their full names so you can tell them apart.
    assert names["a"] == ("Speakers (Realtek(R) Audio)", "")
    assert names["d"] == ("Speakers (USB Audio)", "")
    assert names["e"] == ("Microphone", "Blue Yeti")
    assert names["f"] == ("Microphone Array", "Realtek(R) Audio")


def test_device_rows_show_the_short_name_and_the_detail_under_it(window):
    w, _ = window
    row = w.devices_panel.rows["hp"]
    assert row.title.full_text() == "Headphones"
    assert row.subtitle.full_text() == "WH-1000XM5" and not row.subtitle.isHidden()
    assert row.title.toolTip() == "Headphones (WH-1000XM5)"


def test_dials_dropdown_shows_the_short_name(window):
    w, _ = window
    combo = _dials(w).device_col.combo
    assert combo.display_text["spk"] == "Speakers"
    assert combo.currentText() == "Speakers (Realtek(R) Audio)"  # the list keeps full names


def test_screen_readers_get_names(window):
    from PySide6.QtGui import QAccessible
    from PySide6.QtWidgets import QAbstractButton

    def name(widget):
        return QAccessible.queryAccessibleInterface(widget).text(QAccessible.Name)

    w, _ = window
    nameless = [b for b in w.findChildren(QAbstractButton) if b.isVisibleTo(w) and not name(b)]
    assert nameless == []
    row = w.devices_panel.rows["hp"]
    assert name(row.slider) == "Headphones volume"
    assert name(row.mute_btn) == "Mute Headphones"
    assert name(row.default_btn) == "Make Headphones the Windows default"
    assert name(w.master.slider) == "Master volume, Speakers"
    dials = _dials(w)
    knob = dials.device_col.knob
    assert name(knob) == "Device volume"
    knob.setValue(37)
    assert knob.accessibleDescription() == "37%"


def test_click_targets_are_at_least_24_pixels(window):
    from PySide6.QtWidgets import QAbstractButton, QComboBox, QSlider

    w, _ = window
    for mode in ("default", "dials"):
        w.set_mode(mode)
        w.show_widget()
        w.refresh()
        QApplication.processEvents()
        controls = w.findChildren(QAbstractButton) + w.findChildren(QSlider) + w.findChildren(QComboBox)
        small = [(c.accessibleName(), c.width(), c.height()) for c in controls
                 if c.isVisibleTo(w) and min(c.width(), c.height()) < 24]
        assert small == [], mode


def test_changing_mode_on_screen_keeps_the_widget_full_size(window):
    """A rebuild while the widget shows used to measure the new contents
    before they were shown, squashing the widget to a strip for a second."""
    w, _ = window
    w.show_widget()
    QApplication.processEvents()
    full = w.height()
    w.set_mode("dials")
    assert w.height() > 200
    w.set_mode("default")
    assert w.height() == full
    w.set_theme("light")
    assert w.height() == full


def test_apps_only_say_where_they_play_when_it_is_not_the_default(window):
    w, backend = window
    spotify = w.apps_panel.rows["spotify"]
    assert spotify.subtitle.isHidden()  # plays on the default output, like the master
    backend.apps["spotify"].devices = ["Headphones (WH-1000XM5)"]
    w.refresh()
    assert not spotify.subtitle.isHidden() and spotify.subtitle.full_text() == "Headphones"
    backend.apps["chrome"].devices = ["Speakers (Realtek(R) Audio)", "Headphones (WH-1000XM5)"]
    w.refresh()
    assert w.apps_panel.rows["chrome"].subtitle.full_text() == "Speakers, Headphones"


def test_saving_never_writes_over_an_edit_to_the_settings_file(window, store):
    """Moving the widget saves its position 0.6 s later. An edit made to the
    file just before that used to be written over and lost."""
    w, _ = window
    text = store.path.read_text().replace('theme = "dark"', 'theme = "tactical"')
    store.path.write_text(text)  # edited in Notepad; the watcher hasn't fired yet
    w.move(w.x() + 40, w.y())
    w._save_position()
    assert store.config.theme == "tactical" and theme.P.name == "tactical"
    assert 'theme = "tactical"' in store.path.read_text()
    assert store.config.x == w.x()
    # The same for a change made from the menu.
    store.path.write_text(store.path.read_text().replace("locked = false", "locked = true"))
    w.set_meters(False)
    assert store.config.locked is True and store.config.meters is False

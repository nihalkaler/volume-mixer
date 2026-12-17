"""Plain data types shared by the audio backends and the UI.

The UI never touches Windows audio objects directly. It only sees these
snapshots, which keeps the window code testable on any OS.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Protocol

OUTPUT = "output"
INPUT = "input"


@dataclass
class DeviceInfo:
    """One audio endpoint (speakers, headphones, microphone, ...)."""

    id: str
    name: str
    flow: str  # OUTPUT or INPUT
    volume: int  # 0-100
    muted: bool
    is_default: bool = False


@dataclass
class AppInfo:
    """One application playing audio.

    Windows can give a single app several audio sessions (a browser often has
    one per tab or per device). They are grouped under one ``key`` so the user
    sees one slider per app, like the Windows volume mixer does.
    """

    key: str
    name: str
    volume: int  # 0-100
    muted: bool
    exe_path: str | None = None
    devices: list[str] = field(default_factory=list)  # output device names
    is_system: bool = False


class AudioBackend(Protocol):
    """What the UI needs from an audio system."""

    # ---- master (default output device) -------------------------------
    def default_output(self) -> DeviceInfo | None: ...

    # ---- devices -------------------------------------------------------
    def list_devices(self) -> list[DeviceInfo]: ...

    def set_device_volume(self, device_id: str, percent: int) -> None: ...

    def set_device_mute(self, device_id: str, muted: bool) -> None: ...

    def set_default_device(self, device_id: str) -> None: ...

    def device_peak(self, device_id: str) -> float: ...

    def device_state(self, device_id: str) -> tuple[int, bool] | None:
        """(volume, muted) of one device, cheaply; None if it's gone."""
        ...

    # ---- applications ----------------------------------------------------
    def list_apps(self) -> list[AppInfo]: ...

    def set_app_volume(self, key: str, percent: int) -> None: ...

    def set_app_mute(self, key: str, muted: bool) -> None: ...

    def app_peak(self, key: str) -> float: ...

    def app_state(self, key: str) -> tuple[int, bool] | None:
        """(volume, muted) of one app, cheaply; None if it's gone."""
        ...


def clamp_percent(value: float) -> int:
    """Round and clamp a volume to a whole 0-100 percentage."""
    return int(max(0, min(100, round(value))))


def pretty_exe_name(exe_name: str) -> str:
    """Turn ``"spotify.exe"`` into ``"Spotify"`` as a last-resort app name."""
    stem = exe_name
    if stem.lower().endswith(".exe"):
        stem = stem[:-4]
    stem = stem.replace("_", " ").replace("-", " ").strip()
    if not stem:
        return exe_name or "Unknown app"
    # Keep names that already have capitals (e.g. "obs64", "WhatsApp").
    if stem.islower():
        stem = stem[:1].upper() + stem[1:]
    return stem


_NAME_AND_DETAIL = re.compile(r"^(.*?)\s*\((.*)\)\s*$")


def short_device_names(devices: list[DeviceInfo]) -> dict[str, tuple[str, str]]:
    """Split Windows device names into the name people use and the detail in
    brackets: "Speakers (Realtek(R) Audio)" becomes ("Speakers", "Realtek(R)
    Audio"). If two devices would then look the same, they keep their full
    names."""
    split: dict[str, tuple[str, str]] = {}
    for d in devices:
        match = _NAME_AND_DETAIL.match(d.name)
        split[d.id] = (match.group(1), match.group(2)) if match and match.group(1) else (d.name, "")
    seen: dict[str, int] = {}
    for short, _ in split.values():
        seen[short.lower()] = seen.get(short.lower(), 0) + 1
    by_id = {d.id: d for d in devices}
    return {
        key: (short, detail) if seen[short.lower()] == 1 else (by_id[key].name, "")
        for key, (short, detail) in split.items()
    }

# Volume Mixer Widget

[![Build](https://github.com/nihalkaler/volume-mixer/actions/workflows/build.yml/badge.svg)](https://github.com/nihalkaler/volume-mixer/actions/workflows/build.yml)
[![Latest release](https://img.shields.io/github/v/release/nihalkaler/volume-mixer)](https://github.com/nihalkaler/volume-mixer/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/nihalkaler/volume-mixer/total)](https://github.com/nihalkaler/volume-mixer/releases)
![Windows 10 and 11](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D4)
[![MIT licence](https://img.shields.io/github/license/nihalkaler/volume-mixer)](LICENSE)

Your volume controls, always on the desktop. The master volume sits on top;
underneath, one tab has every speaker, headset and microphone, and the other
has every app that's playing sound. For Windows 10 and 11.

**[Download VolumeMixer.exe](https://github.com/nihalkaler/volume-mixer/releases/latest/download/VolumeMixer.exe)**
(about 24 MB, nothing to install) · [all releases](https://github.com/nihalkaler/volume-mixer/releases)

<p align="center">
  <img src="docs/demo.gif" width="420" alt="The widget in action: the master volume and an app's volume change, then it switches to the dials and through the themes">
</p>

**Getting started**

1. Put `VolumeMixer.exe` somewhere permanent (for example
   `C:\Users\<you>\Apps\VolumeMixer\`) and double-click it. Windows
   SmartScreen may warn about an unsigned app the first time: choose
   **More info → Run anyway**.
2. It appears in the bottom-right corner, near the Windows volume icon, and
   starts with Windows from now on.
3. Right-click it, or click its icon in the system tray, to change the theme,
   size, mode and placement. Drag it anywhere to move it.

It's the sister of my [World Clock Widget](https://github.com/nihalkaler/world-clock-widget):
same themes, same placements, same right-click menu, so the two make a set.

## What it does

| Devices | Apps |
| --- | --- |
| ![Devices tab](docs/devices.png) | ![Apps tab](docs/apps.png) |

- **Master volume, always on show**: a slider with the live level drawn
  inside it, **−** and **+** for 1% steps, and mute. It follows Windows when
  you switch speakers, and keeps up within a fifth of a second when you use
  the keyboard's volume keys or the Windows volume flyout.
- **Devices tab**: every output (speakers, headphones, HDMI) and input
  (microphones), each with its own volume, mute and level. Devices show their
  short name with the rest underneath ("Speakers", "Realtek(R) Audio").
  **Set default** makes any of them the Windows default.
- **Apps tab**: every app using sound, each with its own volume and mute, like
  the Windows volume mixer. Apps come and go as they start and stop playing.
  An app playing somewhere other than your default device says where.
- **Master volume only**: click the arrow top-right (or use the menu) to
  shrink the widget down to just the master volume.

  ![Master volume only](docs/compact.png)

- **Stays in a fixed spot**: drag it where you want (it snaps neatly to the
  screen edges), then lock it. It can sit on the desktop behind your windows,
  act like a normal window, or stay always on top.
- **Runs all the time**: starts with Windows, sits in the tray, and has no
  taskbar button.
- **Two modes**: the **Full mixer**, and **Dials**, a pair of knobs: one for a
  device, one for an app.
- **Dark, Light, Cyberpunk, Tactical and Sound board themes**, sizes for each
  mode, and your own accent colour.

![Light, Cyberpunk and Tactical themes](docs/themes.png)

**Sound board** looks like a mixing desk: a brushed-metal panel with a screw
in each corner, metal fader caps, and LED meters that go green, yellow, red.

![Sound board theme](docs/soundboard.png)

## Dials mode

Right-click → **Mode** → **Dials** (or click the little knob icon next to
**Master volume**) turns the widget into two knobs:

![The dials in every theme](docs/dials.png)

- **Device** (left) turns the volume of the device Windows is using. Pick
  other speakers, headphones or a microphone from its dropdown and Windows
  switches to it, so the sound really moves there and the dial follows.
- **App** (right): pick any app that's playing sound. If that app closes, the
  dial shows another one meanwhile and switches back when your app starts
  playing again.
- **Click anywhere on a dial's scale** and it jumps straight to that volume;
  a faint dot shows where it will land before you click. **Drag round the
  dial** and it follows the mouse (it stops at 0% and 100% rather than
  jumping across the gap at the bottom).
- **−** and **+** under each dial turn it down or up 1% a click, and keep
  going while you hold them.
- For fine control you can also **scroll** over a dial (2% a notch, 1% with
  Shift) or **hold Shift and drag** up or down.
- The speaker between them mutes it, and the bright band on the scale shows
  how loud it is right now.
- The faders icon top-right, or right-click → **Mode** → **Full mixer**,
  brings back the full mixer.

Your picks are remembered, also across restarts.

**Sizes.** Each mode has its own sizes and remembers its own choice, so a
Large mixer and Small dials stay that way when you switch back and forth.
Dials come in Extra small, Small, Normal, Large and Extra large:

![The dials from Extra small to Large](docs/dial-sizes.png)

## Using it

| To do this | Do this |
| --- | --- |
| Change a volume | Drag a slider or click where you want it, or scroll over it (2% a notch, 1% with Shift) |
| Nudge the master volume | Click (or hold) **−** or **+** beside its slider |
| Mute / unmute | Click the icon at the start of a row, or the speaker beside the master volume. A red badge shows what's muted |
| Move the widget | Drag any empty part of it with the left mouse button; near a screen edge it snaps into place |
| Stop accidental dragging | Right-click → **Lock position** |
| Make a device the Windows default | Devices tab → **Set default**, or pick it in the Device dial's dropdown |
| See a device's full name | Rest the mouse on it |
| Show just the master volume | Click the arrow top-right, or right-click → **Master volume only** |
| Keep it behind windows, normal, or on top | Right-click → **Placement** |
| Switch between the full mixer and the dials | Right-click → **Mode**, or the knob / faders icon top-right |
| Change the size | Right-click → **Size** (sizes for whichever mode is showing) |
| Change the theme | Right-click → **Theme** |
| Set a dial | Click the spot on its scale, or drag round it |
| Nudge a dial up or down | Click (or hold) **−** or **+** under it |
| Fine-tune a dial | Scroll over it, or Shift-drag up or down |
| Reach the menu when the widget is covered | Click the icon in the system tray |
| Open the Windows sound settings | Right-click → **Windows sound settings…** |
| Turn the level meters off | Right-click → untick **Level meters** (saves a little power while sound plays) |
| See which version you have | Right-click: it's shown above **Exit** |

The menu shows what's chosen now next to **Mode** and **Size**, for example
**Mode (full mixer)** and **Size (normal)**.

In **On the desktop** placement the widget stays behind your other windows.
When you press Win+D or click the wallpaper, it comes forward so you can see
it. **Bring the widget forward** in the menu does the same at any time.

Clicking the widget never takes the focus away from what you're typing in.

Scrolling a long list of devices or apps scrolls the list: the sliders only
take the mouse wheel once the list has stopped and the mouse has rested on
one, so you don't change a volume by accident on the way past.

Screen readers get a name for every control ("Spotify volume", "Mute
Headphones", "Make Headphones the Windows default").

## Settings file

Everything is saved to `%APPDATA%\VolumeMixerWidget\config.toml`.
Right-click → **Edit settings file…** opens it in Notepad, and changes appear
within a second of saving:

```toml
mode = "default"      # default (the full mixer) | dials
theme = "dark"        # dark | light | cyberpunk | tactical | soundboard
size = 50             # full mixer: 30 to 100, 50 is normal, 100 is twice as big
dial_size = 50        # dials: 35 to 100, 50 is normal
layer = "desktop"     # desktop | normal | top
locked = false        # true stops the widget being dragged
opacity = 0.85        # background, 0.3 to 1.0
tab = "devices"       # devices | apps
compact = false       # true shows the master volume only
meters = true         # false hides the live level meters
accent = "#2EC4B6"    # optional: your own accent colour

dial_device = "default"   # the device dial: "default" (speakers) or "default-input" (microphone)
dial_app = "spotify.exe"  # what the app dial controls
```

If the file has a mistake, the widget tells you what's wrong and keeps using
the last good settings.

## If something's not right

- **I picked other speakers but an app keeps playing on the old ones.** The
  widget switches the Windows default device, and most apps follow it. An app
  that was given its own device in Windows stays on that device: in Windows
  11 that's Settings → System → Sound → **Volume mixer**, in Windows 10
  Settings → System → Sound → **App volume and device preferences**. Set the
  app's output back to **Default** there. A few apps only choose a device when they
  start, so restart those.
- **The widget has gone.** Click its icon in the system tray, or press Win+D
  if it's set to sit **On the desktop**.
- **A change to the settings file didn't work.** The widget shows what's wrong
  with the file and keeps the last good settings until you fix it.
- **Checking a download.** Each release says the SHA-256 of
  `VolumeMixer.exe`. In PowerShell, `Get-FileHash VolumeMixer.exe` should
  print the same.

## Removing it

Right-click → untick **Start with Windows** → **Exit**, then delete the exe
and the `%APPDATA%\VolumeMixerWidget` folder.

## Run from source

Needs Python 3.11 or newer.

```bash
git clone https://github.com/nihalkaler/volume-mixer.git
cd volume-mixer
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
python run.py
```

`python run.py --demo` uses pretend devices and apps, and works on macOS and
Linux too, which is handy for working on the look. `--settings PATH` uses a
different settings file.

## Checking it works on your PC

```bash
VolumeMixer.exe --self-test result.txt
```

runs through the real Windows parts (your sound devices and apps, the three
placements, Start with Windows, every theme, mode and size) for a few seconds
and writes what it found to `result.txt`. It doesn't change anything: volumes
are written back with the values they already have, Start with Windows is put
back as it was, and it uses its own throwaway settings.

## Build the .exe yourself

```bash
pip install -r requirements-dev.txt
pyinstaller VolumeMixer.spec --noconfirm
```

The file appears in `dist\VolumeMixer.exe`. `VolumeMixer.spec` is the recipe:
it packs Python, Qt and the code into one file and leaves out the parts the
widget never uses (software OpenGL, SSL, Qt's translations and unused
plugins). A one-file exe unpacks itself every time it starts, so that keeps
the download at about 24 MB instead of 41 MB and makes it start faster.

## Releasing a new version

Create a release on GitHub with a new tag such as `v2.1.0`. GitHub Actions
(`.github/workflows/build.yml`) then, on a Windows machine:

1. on Linux, quickly: lints the code with ruff, runs the tests and the
   self-test against the demo audio,
2. on Windows: runs the tests, builds `VolumeMixer.exe` with the version taken
   from the tag (`v2.1.0` becomes 2.1.0 inside the app), installs a virtual
   sound card, plays a sound, and runs the exe's `--self-test`,
3. attaches the exe and its SHA-256 to the release, but only if the
   self-test passed.

It takes a few minutes. The same happens on every push, minus the
release, and the result shows on the Actions tab and in the Build badge at
the top.

## Tests and lint

```bash
python -m pytest -q tests
ruff check .
```

The tests drive the real widget against the demo audio backend, so they run on
any OS without a sound card. They cover the volume controls, every theme,
sizes, the dials (picking devices and apps, turning knobs, apps closing and
coming back), the mouse wheel and touchpads, staying in step with outside
volume changes, dragging, snapping and locking, compact mode, and the settings
file (including mistakes in it and edits made while the widget is saving),
click-target sizes and screen-reader names. The Windows-only parts are covered by the
self-test, which the build runs on Windows.

## How it works

| File | What it does |
| --- | --- |
| `src/volume_mixer/window.py` | The widget: borderless see-through panel (drawn per theme, with shadow, scanlines, hatching and corner brackets), dragging, the right-click and tray menu, settings changes, and the refresh timers |
| `src/volume_mixer/desktop.py` | Windows integration through `ctypes`: placement layers, bringing the widget forward on Win+D (a foreground-window hook, as in the clock), not stealing focus, and Start with Windows (registry `Run` key) |
| `src/volume_mixer/windows_audio.py` | Windows Core Audio via [pycaw](https://github.com/AndreMiras/pycaw): devices, per-app sessions, level meters, and `IPolicyConfig` for the default device |
| `src/volume_mixer/widgets.py` | Master volume card, volume rows, the Devices / Apps selector, and sliders with the level drawn inside them (LEDs on the sound board) |
| `src/volume_mixer/dials.py` | Dials mode: knobs drawn per theme (knurled desk knobs on the sound board, faceted ones on the HUD themes), and the device and app dropdowns (picking a device makes it the Windows default) |
| `src/volume_mixer/theme.py` | The five themes (the World Clock Widget's four, plus the sound board), corner radii, and the size-aware stylesheet |
| `src/volume_mixer/config.py` | Settings: TOML load/save, defaults, keeping values in range, and never saving over an edit made in Notepad |
| `src/volume_mixer/icons.py` | Icons drawn in code in the theme's colours, including the mute badge |
| `src/volume_mixer/demo_audio.py` | Pretend audio system for `--demo` and the tests |
| `src/volume_mixer/selftest.py` | `--self-test`: checks the real Windows parts and reports what it found |
| `src/volume_mixer/models.py` | Devices and apps as plain data, and short device names |
| `VolumeMixer.spec` | How the one-file exe is put together, and what's left out of it |
| `pyproject.toml` | ruff and pytest settings |

The widget re-reads the lists of devices and apps once a second, the volumes
on show five times a second, and the level meters 20 times a second, all on
the UI thread, so there are no COM threading issues. The panel behind the
controls is drawn once and reused, so the meters are cheap to redraw.

## Licence

MIT, see [LICENSE](LICENSE).

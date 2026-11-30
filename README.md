<p align="center">
  <img src="docs/icon-256.png" width="128" alt="Controller Mapper icon">
</p>

<h1 align="center">Controller Mapper</h1>

<p align="center">
  Map your PS5 DualSense controller to keyboard keys and the mouse on macOS and Windows. Click a button, press a key, and you're done.
</p>

<p align="center">
  <a href="https://github.com/ElegantSoft/controller-mapper/releases/latest"><b>⬇ Download for macOS &amp; Windows</b></a>
</p>

<p align="center">
  <img src="docs/screenshot.png" width="720" alt="Controller Mapper screenshot">
</p>

---

Many games and apps on Mac and PC only accept keyboard input. Controller Mapper sits in the background, reads your controller, and sends real key presses to whichever app is focused. You can play keyboard-only games, browser games and emulators, or control any app from your couch.

One example: control **Netflix + [Language Reactor](https://www.languagereactor.com/)** from the couch while learning a language. Map buttons to `A` / `S` / `D` to jump to the previous subtitle, repeat the current one, and skip to the next. The right stick moves the cursor, and R1 / R2 click.

## Features

- **Click-to-bind.** Click a button on the on-screen controller, then press the keyboard key you want it to send, or click a mouse button (left / right / middle).
- **Every input is mappable:** D-pad, ✕ ○ □ △, L1/R1, L2/R2 (triggers), L3/R3, Create, Options, PS, and all four directions of **both analog sticks**.
- **Live feedback.** Buttons light up on screen as you press them on the controller.
- **Right stick → mouse cursor**, with adjustable speed (1–10) and a precise, curved response: tilt slightly for fine control, all the way for speed. You can switch it back to sending keys with one click.
- **Mouse clicks on any button.** By default R1 = left click and R2 = right click. Double-clicks and click-and-drag work like a real mouse (hold R1 and move the stick).
- **Real key holds.** Holding a button holds the key, so running and charging attacks work as expected.
- **Works in the background.** Keys go to whatever app is in front, such as your game.
- **Works with any keyboard layout** (English, Arabic, etc.). It sends the physical key code, exactly like pressing the real key, so web apps that read `event.code` get the right key.
- **Auto-save.** Your mappings are saved and restored the next time you open the app.
- **One-click ON/OFF** to pause mapping without quitting.
- Hot-plug: connect or disconnect the controller at any time.

Supported keys: letters, numbers, punctuation, Space, Enter, Tab, Esc, arrows, Shift / Ctrl / Option / Cmd (left and right), F1–F12, Home/End, Page Up/Down, Delete, Caps Lock.

## Install

### macOS

1. Download the latest **`.dmg`** from [Releases](https://github.com/ElegantSoft/controller-mapper/releases/latest).
2. Open it and drag **Controller Mapper** into **Applications**.
3. The app isn't signed with a paid Apple Developer certificate, so on first launch **right-click the app → Open → Open**. You only need to do this once.

> Requires an **Apple Silicon Mac** (M1 or newer) running **macOS 15 or later**. Intel Macs can [run from source](#run-from-source).

#### Grant Accessibility permission (required on macOS)

macOS only lets apps send key presses after you allow it:

**System Settings → Privacy & Security → Accessibility → `+` → choose Controller Mapper**, then quit and reopen the app.

The app asks for this permission on launch. While it's missing, a **red banner** appears at the bottom of the window with an **Open Settings** button that takes you straight there.

After updating to a new version, macOS may silently forget the permission even though the toggle still looks enabled. If the red banner shows up again, remove Controller Mapper from the list with `−` and add it back, or run:

```bash
tccutil reset Accessibility com.local.controllermapper
```

### Windows

1. Download **`Controller-Mapper-…-windows-x64.exe`** from [Releases](https://github.com/ElegantSoft/controller-mapper/releases/latest).
2. Double-click it. There's nothing to install, and you can keep the exe anywhere (Desktop, Documents, …).
3. The exe isn't code-signed, so Windows SmartScreen may warn you. Click **More info → Run anyway**. You only need to do this once.

> Requires **Windows 10 or 11** (64-bit). No extra drivers are needed: the DualSense works by USB or Bluetooth (Settings → Bluetooth & devices → Add device, then hold **PS + Create** until the light bar flashes).
>
> If a game runs **as administrator**, Windows blocks key presses from normal apps. Right-click the exe → **Run as administrator** too.
>
> If **DS4Windows** or **Steam Input** is running, it may hide or remap the controller. Close it, or turn off Steam Input for that game.

## Usage

1. Connect your DualSense by **USB** or **Bluetooth** (System Settings → Bluetooth; hold **PS + Create** until the light bar flashes to pair).
2. Open Controller Mapper. The top line should say `Connected: DualSense Wireless Controller`.
3. **Click** a button in the window. It turns orange.
4. **Press** the keyboard key to bind it, or **click** a mouse button to bind a mouse click.
   - `Esc` cancels
   - `Backspace` clears that button's binding
5. Switch to your game and play.

Use the **Right stick: Mouse / Keys** button under the controller to choose what the right stick does, and **− / +** to set the cursor speed.

Example layout for a platformer:

| Controller | Key |
|---|---|
| D-pad Left | `A` |
| D-pad Right | `D` |
| D-pad Down | `Space` |
| ✕ Cross | `Enter` |
| L2 | `Left Shift` |
| R1 / R2 | Left / Right click |
| Right stick | Mouse cursor |

Mappings are stored in `~/Library/Application Support/Controller Mapper/mappings.json` on macOS and `%APPDATA%\Controller Mapper\mappings.json` on Windows. You can back that file up or share it.

## Run from source

```bash
git clone https://github.com/ElegantSoft/controller-mapper.git
cd controller-mapper
./run.sh          # macOS: creates a venv, installs deps, launches the app
```

On Windows:

```powershell
py -m pip install pygame-ce pynput
py mapper.py
```

Needs Python 3.10+. On macOS, when running from source, grant Accessibility permission to your **terminal app** (or VS Code) instead of Controller Mapper.

### Build the .app and .dmg yourself

```bash
./build.sh              # builds dist/Controller Mapper.app and Controller Mapper.dmg
./build.sh --install    # same, then installs to /Applications
```

The Windows exe is built by GitHub Actions ([`.github/workflows/windows.yml`](.github/workflows/windows.yml)) and attached to each release automatically.

## How it works

- **Controller input:** [pygame-ce](https://pyga.me) (SDL2 GameController API). SDL's standard controller mapping means other controllers SDL recognizes, such as DualShock 4 or Xbox, should also work, though they haven't been tested. Background input is enabled with `SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS`.
- **Keyboard output:** [pynput](https://github.com/moses-palmer/pynput), which posts native keyboard events (Quartz on macOS, `SendInput` on Windows) using physical key codes.
- **Packaging:** [PyInstaller](https://pyinstaller.org) → `.app` + `hdiutil` → `.dmg` on macOS, and a single `.exe` on Windows.
- The app icon is drawn in code: [`assets/make_icon.py`](assets/make_icon.py).

```
mapper.py             the app (UI, controller reading, key output)
assets/make_icon.py   generates icon.png and icon.icns
build.sh              builds the macOS .app and .dmg
.github/workflows/    builds the Windows .exe on each release
run.sh                run from source
```

## Troubleshooting

| Problem | Fix |
|---|---|
| "No controller connected" | Reconnect the controller. With Bluetooth, make sure it shows *Connected* in System Settings. Try a USB-C cable. |
| Red "Accessibility permission missing" banner | Click **Open Settings**, enable Controller Mapper, then reopen the app. If it's already enabled, remove it with `−` and add it again. |
| Buttons light up but no keys are sent | Check the red banner above. Then test in TextEdit: if keys work there but not in your game, the game is ignoring synthetic input. |
| "Last controller input" doesn't change | The app isn't receiving the controller. Reconnect it, or try USB. |
| "App can't be opened / unidentified developer" | Right-click → Open, or run `xattr -dr com.apple.quarantine "/Applications/Controller Mapper.app"`. |
| PS button opens Launchpad | That's macOS behavior. Avoid binding the PS button, or turn off *Game Controllers → Home button* in System Settings. |
| Game ignores the keys | Some games read raw hardware input and ignore synthetic key events. Try running the game in windowed mode. |

## Contributing

Issues and pull requests are welcome. Some ideas:

- Multiple profiles (per game)
- Mapping a button to key combos (e.g. `Cmd+Tab`)
- Left stick or touchpad → mouse / scroll wheel
- Menu-bar mode
- Universal (Intel + Apple Silicon) macOS build
- Linux build

## License

[MIT](LICENSE)

---

<details>
<summary><b>🇪🇬 بالعربي</b></summary>

<div dir="rtl">

**Controller Mapper** برنامج للماك بيخليك تربط زراير دراع PS5 بزراير الكيبورد.

- دوس على أي زرار في صورة الدراع اللي في البرنامج، وبعدين دوس الحرف اللي عايزه في الكيبورد.
- تقدر تربط كل الزراير والتريجرز واتجاهات الـ Sticks.
- الحروف بتروح للبرنامج أو اللعبة اللي مفتوحة قدامك.

**التثبيت:** نزّل ملف الـ `.dmg` من [Releases](https://github.com/ElegantSoft/controller-mapper/releases/latest)، واسحب البرنامج على Applications، وأول مرة افتحه بكليك يمين ← Open.

**مهم:** لازم تدي البرنامج صلاحية من
System Settings ← Privacy & Security ← Accessibility، وبعدين اقفله وافتحه تاني.

</div>
</details>

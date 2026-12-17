<p align="center">
  <img src="assets/icon.ico" alt="TrackIt icon" width="128">
</p>

<h1 align="center">TrackIt</h1>

<p align="center">Webcam head tracking for DCS World.</p>

TrackIt uses your webcam to follow your head movement and sends it to
[OpenTrack](https://github.com/opentrack/opentrack), so you can look around the cockpit just by
turning your head. No IR clip or special hardware needed.

## Features

- **Webcam only** – works with any standard webcam
- **3DOF rotation** – yaw (turn), pitch (look up/down) and roll (tilt)
- **Stable tracking** – uses MediaPipe's Face Landmarker and its 3D face transform
- **Smoothing and deadzone** – filters out small jitters so the view stays steady
- **Recenter hotkey** – `Ctrl + Alt + Shift + C` works even while DCS is focused
- **Live display** – shows your camera feed with yaw, pitch and roll bars and tracking status

## Requirements

- Windows 10 or 11
- A webcam
- [OpenTrack](https://github.com/opentrack/opentrack/releases)
- DCS World

## Download

Get the latest `TrackIt-windows.zip` from the [Releases](../../releases) page.

1. Unzip it anywhere.
2. Open the `TrackIt` folder and run `TrackIt.exe`.

Keep `TrackIt.exe` next to its `_internal` folder – it needs it to run. To put it on your desktop,
right-click `TrackIt.exe` → **Send to → Desktop (create shortcut)** instead of moving the exe.

> **First launch:** Windows SmartScreen may warn that the app is unrecognized because it isn't
> code-signed yet. Click **More info → Run anyway**. Windows Firewall may also ask about network
> access – allow it so TrackIt can send data to OpenTrack on your PC.

## Setup with OpenTrack and DCS

1. Open **OpenTrack**.
2. Set **Input** to **UDP over network** and make sure the port is **4242**.
3. Set **Output** to **freetrack 2.0 Enhanced**.
> I suggest using the natural filter as it is the smoothest for head tracking.
5. Click **Start** in OpenTrack.
6. Run **TrackIt.exe**. Sit in your normal position and press `Ctrl + Alt + Shift + C` to recenter.
7. Launch DCS. Head tracking should work in the cockpit.

You can fine-tune how far the view moves using the curves in OpenTrack's **Mapping** settings.

## Controls

| Action   | Key                      |
| -------- | ------------------------ |
| Recenter | `Ctrl + Alt + Shift + C` |
| Quit     | Close the TrackIt window |

## Tips

- Face the camera straight on with even lighting on your face. Strong light behind you makes
  tracking worse.
- Recenter whenever you shift in your seat.
- If the status shows **NO FACE**, check that nothing is blocking the camera and that no other app
  is using it.

  
## How it works

1. Each webcam frame is passed to MediaPipe's Face Landmarker, which fits a 3D face model and returns a 4×4 facial transformation matrix.
2. The rotation part of that matrix is decomposed into yaw, pitch and roll.
3. Angles are made relative to your recentered position, smoothed with an exponential moving average, and passed through a small deadzone.
4. Gains are applied and the pose is sent to OpenTrack over UDP (`127.0.0.1:4242`), which passes it to DCS.

An earlier version used OpenCV's `solvePnP` with a generic face model, but it became unstable at larger head turns, so TrackIt now uses MediaPipe's transform directly.

## Building from source

Requires Python 3.13.

```powershell
git clone <this repo>
cd trackit
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Run it directly:

```powershell
python src\main.py
```

Build the Windows app:

```powershell
pyinstaller --clean --noconfirm TrackIt.spec
```

The app is created in `dist\TrackIt\`.

## Project structure

```
trackit/
├── src/
│   ├── main.py              # Tracking loop, pose maths, hotkeys
│   ├── output/udp_output.py # Sends pose to OpenTrack over UDP
│   ├── ui/display.py        # Camera view and yaw/pitch/roll panel
│   └── utils/helper.py      # Angle normalization and deadzone
├── models/                  # MediaPipe face landmarker model
├── assets/                  # App icon
├── TrackIt.spec             # PyInstaller build config
└── .github/workflows/       # Windows build and release workflow
```

## Roadmap

- Position tracking (6DOF: lean forward/back, side to side, up/down)
- Settings for sensitivity, smoothing and deadzone without editing code
- Camera selection

## Releases

Every push is built and checked on Windows by GitHub Actions. Pushing a version tag (e.g. `v0.1.0`) builds TrackIt and publishes it to the Releases page automatically.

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
4. Click **Start** in OpenTrack.
5. Run **TrackIt.exe**. Sit in your normal position and press `Ctrl + Alt + Shift + C` to recenter.
6. Launch DCS. Head tracking should work in the cockpit.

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

1. Each webcam frame is passed to MediaPipe's Face

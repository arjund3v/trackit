import time

import cv2
import numpy as np

PANEL_HEIGHT = 170
FONT = cv2.FONT_HERSHEY_SIMPLEX
BG = (24, 24, 24)
TEXT = (235, 235, 235)
MUTED = (140, 140, 140)
GREEN = (80, 200, 120)
RED = (80, 80, 230)
ACCENT = (255, 170, 60)      # OpenCV colours are BGR
RECENTER_KEY_LABEL = "Ctrl+Alt+Shift+C"


def draw_axis(panel, x, w, label, value, limit):
    cv2.putText(panel, label.upper(), (x, 32), FONT, 0.5, MUTED, 1, cv2.LINE_AA)
    cv2.putText(panel, f"{value:+6.1f}", (x, 72), FONT, 1.1, TEXT, 2, cv2.LINE_AA)

    # direction bar: centre line = 0, fills left/right with the value
    bar_y = 92
    cv2.rectangle(panel, (x, bar_y), (x + w, bar_y + 6), (60, 60, 60), -1)
    mid = x + w // 2
    cv2.line(panel, (mid, bar_y - 3), (mid, bar_y + 9), MUTED, 1)
    clamped = max(-limit, min(limit, value))
    end = int(mid + (clamped / limit) * (w // 2))
    cv2.rectangle(panel, (min(mid, end), bar_y), (max(mid, end), bar_y + 6), ACCENT, -1)


def build_display(frame, pitch, yaw, roll, tracking, recentered_at):
    h, w = frame.shape[:2]
    panel = np.full((PANEL_HEIGHT, w, 3), BG, dtype=np.uint8)

    col_w = (w - 80) // 3
    axes = [("Yaw", yaw, 45), ("Pitch", pitch, 30), ("Roll", roll, 30)]
    for i, (label, value, limit) in enumerate(axes):
        draw_axis(panel, 20 + i * (col_w + 20), col_w, label, value, limit)

    cv2.line(panel, (0, 120), (w, 120), (50, 50, 50), 1)

    cv2.putText(panel, f"Recenter: {RECENTER_KEY_LABEL}", (20, 150),
                FONT, 0.5, MUTED, 1, cv2.LINE_AA)

    if time.monotonic() - recentered_at < 1.5:
        status, colour = "RECENTERED", ACCENT
    elif tracking:
        status, colour = "TRACKING", GREEN
    else:
        status, colour = "NO FACE", RED

    (tw, _), _ = cv2.getTextSize(status, FONT, 0.55, 2)
    cv2.circle(panel, (w - 20 - tw - 14, 145), 5, colour, -1, cv2.LINE_AA)
    cv2.putText(panel, status, (w - 20 - tw, 150), FONT, 0.55, colour, 2, cv2.LINE_AA)

    return np.vstack([frame, panel])
import time
import os
import sys
import time
import threading
from pynput import keyboard

import cv2
import mediapipe as mp
import numpy as np

from mediapipe.tasks import python
from mediapipe.tasks.python import vision

from utils.helper import apply_deadzone, normalize_angle

from output.udp_output import OpenTrackUDP

from ui.display import build_display

if sys.platform == "win32":
    import ctypes
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("TrackIt.App")
icon_set = False

# landmark visualization on the webcam feed.
DRAW_DEBUG_LANDMARKS = True

# Allows us to send OpenTrack our telemetry data over UDP protocol
opentrack = OpenTrackUDP()

# For recentering the head pose
recenter_requested = threading.Event()
def on_recenter():
    recenter_requested.set()

def resource_path(relative):
    """Works both when running normally and inside the packaged app."""
    if hasattr(sys, "_MEIPASS"):
        base = sys._MEIPASS  # packaged app
    else:
        # src/main.py -> go up one level to the project root
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, relative)

# Icon for the window and the packaged app.
ICON_PATH = resource_path("assets/icon.ico")

def set_window_icon(title, icon_path):
    """OpenCV can't set a window icon, so do it through the Win32 API."""
    if sys.platform != "win32":
        return
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    user32.FindWindowW.restype = wintypes.HWND
    user32.LoadImageW.restype = wintypes.HANDLE
    user32.LoadImageW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT,ctypes.c_int, ctypes.c_int, wintypes.UINT]
    user32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]

    hwnd = user32.FindWindowW(None, title)
    if not hwnd:
        return
    
    IMAGE_ICON, LR_LOADFROMFILE, WM_SETICON = 1, 0x10, 0x80
    big = user32.LoadImageW(None, icon_path, IMAGE_ICON, 32, 32, LR_LOADFROMFILE)
    small = user32.LoadImageW(None, icon_path, IMAGE_ICON, 16, 16, LR_LOADFROMFILE)
    user32.SendMessageW(hwnd, WM_SETICON, 1, big)    # taskbar / alt-tab
    user32.SendMessageW(hwnd, WM_SETICON, 0, small)  # title bar

MODEL_PATH = resource_path("models/face_landmarker.task")

def main():

    if sys.platform == "win32":
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("TrackIt.App")
    icon_set = False

    # --------------------------------------------------
    # MediaPipe setup
    # --------------------------------------------------

    base_options = python.BaseOptions(
        model_asset_path=MODEL_PATH
    )

    options = vision.FaceLandmarkerOptions(
        base_options=base_options,
        running_mode=vision.RunningMode.VIDEO,
        num_faces=1,

        # This tells MediaPipe to also return a 4x4 facial
        # transformation matrix for the detected face.
        #
        # We use this matrix for head pose estimation.
        output_facial_transformation_matrixes=True
    )

    landmarker = vision.FaceLandmarker.create_from_options(options)


    # --------------------------------------------------
    # Camera setup
    # --------------------------------------------------

    camera = None
    for _ in range(20):  # wait up to ~10 seconds for camera permission
        camera = cv2.VideoCapture(0)
        if camera.isOpened():
            break
        camera.release()
        time.sleep(0.5)
    else:
        raise RuntimeError("Could not open webcam. Allow camera access in System Settings.")

    # --------------------------------------------------
    # Center position
    # --------------------------------------------------
    #
    # These values represent the pose that we consider
    # "looking straight ahead".
    #
    # Pressing C updates these values.

    center_pitch = 0.0
    center_yaw = 0.0
    center_roll = 0.0


    # --------------------------------------------------
    # Smoothed pose values
    # --------------------------------------------------

    smoothed_pitch = 0.0
    smoothed_yaw = 0.0
    smoothed_roll = 0.0

    # -------------------------------------------------
    # Output pose values
    # --------------------------------------------------
    output_pitch = output_yaw = output_roll = 0.0
    recentered_at = 0.0


    # EMA smoothing factor.
    #
    # Higher alpha:
    #   faster response
    #   more jitter
    #
    # Lower alpha:
    #   smoother movement
    #   more delay
    alpha = 0.5

    # Deadzone for small movements.
    #
    # This prevents small jittery movements from being sent to the output.
    #
    # Higher deadzone: 
    #   less jitter
    #   more delay
    #
    # Lower deadzone:
    #   more jitter
    #   less delay
    deadzone = 1.75


    # --------------------------------------------------
    # Main loop
    # --------------------------------------------------
    
    
    hotkeys = keyboard.GlobalHotKeys({
        '<ctrl>+<alt>+<shift>+c': on_recenter,
    })
    hotkeys.start()

    while True:

        success, frame = camera.read()

        if not success:
            break
        
        frame = cv2.flip(frame, 1)

        # Keeps track of whether we successfully calculated
        # a valid pose on this frame.
        #
        # We only allow recentering when a pose exists.
        has_pose = False


        # --------------------------------------------------
        # Convert OpenCV image into MediaPipe image
        # --------------------------------------------------
        #
        # OpenCV uses BGR by default.
        # MediaPipe expects RGB.

        rgb_frame = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=rgb_frame
        )


        # --------------------------------------------------
        # MediaPipe timestamp
        # --------------------------------------------------
        #
        # VIDEO mode requires timestamps that always increase.
        #
        # Instead of pretending every frame takes exactly
        # 16 ms, use the real monotonic clock.

        timestamp_ms = int(
            time.monotonic() * 1000
        )


        # --------------------------------------------------
        # Detect face
        # --------------------------------------------------

        result = landmarker.detect_for_video(
            mp_image,
            timestamp_ms
        )


        # --------------------------------------------------
        # Face detected
        # --------------------------------------------------

        if result.face_landmarks:

            landmarks = result.face_landmarks[0]

            height, width, _ = frame.shape


            # ==================================================
            # DEBUG LANDMARK VISUALIZATION
            # ==================================================
            #
            # These landmarks are NOT used to calculate head
            # rotation anymore.
            #
            # They are only drawn so we can visually confirm
            # that MediaPipe is tracking the face correctly.
            #
            # Earlier in the prototype, these points were used
            # as the 2D image points for solvePnP().
            #
            # That approach has now been replaced by MediaPipe's
            # facial transformation matrix.

            if DRAW_DEBUG_LANDMARKS:

                # ----------------------------------------------
                # Selected facial landmarks
                # ----------------------------------------------

                chin = landmarks[152]
                nose_tip = landmarks[4]

                left_eye_inner_corner = landmarks[154]
                right_eye_inner_corner = landmarks[463]

                left_mouth_corner = landmarks[146]
                right_mouth_corner = landmarks[375]

                left_cheekbone = landmarks[116]
                right_cheekbone = landmarks[345]


                # ----------------------------------------------
                # Convert normalized coordinates to pixels
                # ----------------------------------------------
                #
                # MediaPipe coordinates are normalized:
                #
                # x = 0.0 -> left side
                # x = 1.0 -> right side
                #
                # y = 0.0 -> top
                # y = 1.0 -> bottom

                chin_x = int(chin.x * width)
                chin_y = int(chin.y * height)

                nose_tip_x = int(nose_tip.x * width)
                nose_tip_y = int(nose_tip.y * height)

                left_eye_inner_corner_x = int(
                    left_eye_inner_corner.x * width
                )

                left_eye_inner_corner_y = int(
                    left_eye_inner_corner.y * height
                )

                right_eye_inner_corner_x = int(
                    right_eye_inner_corner.x * width
                )

                right_eye_inner_corner_y = int(
                    right_eye_inner_corner.y * height
                )

                left_mouth_corner_x = int(
                    left_mouth_corner.x * width
                )

                left_mouth_corner_y = int(
                    left_mouth_corner.y * height
                )

                right_mouth_corner_x = int(
                    right_mouth_corner.x * width
                )

                right_mouth_corner_y = int(
                    right_mouth_corner.y * height
                )

                left_cheekbone_x = int(
                    left_cheekbone.x * width
                )

                left_cheekbone_y = int(
                    left_cheekbone.y * height
                )

                right_cheekbone_x = int(
                    right_cheekbone.x * width
                )

                right_cheekbone_y = int(
                    right_cheekbone.y * height
                )


                # ----------------------------------------------
                # Draw debug head lines
                # ----------------------------------------------

                LINE_COLOUR = (0, 255, 0)


                # Chin -> nose
                cv2.line(
                    frame,
                    (chin_x, chin_y),
                    (nose_tip_x, nose_tip_y),
                    LINE_COLOUR,
                    2
                )


                # Nose -> left eye
                cv2.line(
                    frame,
                    (nose_tip_x, nose_tip_y),
                    (
                        left_eye_inner_corner_x,
                        left_eye_inner_corner_y
                    ),
                    LINE_COLOUR,
                    2
                )


                # Nose -> right eye
                cv2.line(
                    frame,
                    (nose_tip_x, nose_tip_y),
                    (
                        right_eye_inner_corner_x,
                        right_eye_inner_corner_y
                    ),
                    LINE_COLOUR,
                    2
                )


                # Nose -> left cheek
                cv2.line(
                    frame,
                    (nose_tip_x, nose_tip_y),
                    (
                        left_cheekbone_x,
                        left_cheekbone_y
                    ),
                    LINE_COLOUR,
                    2
                )


                # Nose -> right cheek
                cv2.line(
                    frame,
                    (nose_tip_x, nose_tip_y),
                    (
                        right_cheekbone_x,
                        right_cheekbone_y
                    ),
                    LINE_COLOUR,
                    2
                )


                # Mouth corner -> mouth corner
                cv2.line(
                    frame,
                    (
                        left_mouth_corner_x,
                        left_mouth_corner_y
                    ),
                    (
                        right_mouth_corner_x,
                        right_mouth_corner_y
                    ),
                    LINE_COLOUR,
                    2
                )


            # ==================================================
            # HEAD POSE ESTIMATION
            # ==================================================
            #
            # Originally, this prototype calculated head pose
            # using OpenCV's solvePnP().
            #
            # The solvePnP approach required us to:
            #
            #   1. Select a small group of 2D facial landmarks
            #      from the webcam image.
            #
            #   2. Create matching points on an approximate
            #      generic 3D face model.
            #
            #   3. Create an estimated camera matrix.
            #
            #   4. Pass everything into solvePnP() to estimate
            #      rotation and translation.
            #
            # That method worked for small movements, but larger
            # head rotations caused unstable pose solutions.
            #
            # In particular, yaw could suddenly jump to another
            # valid pose solution and would sometimes remain
            # incorrect even after returning to center.
            #
            # MediaPipe's Face Landmarker already uses a full
            # canonical 3D face model and can return its own
            # facial transformation matrix.
            #
            # This gives us a much more stable estimate of the
            # face pose, so we use MediaPipe's transform directly
            # instead of rebuilding the pose with solvePnP().
            #
            # MediaPipe returns a 4x4 transformation matrix:
            #
            #     [ R R R Tx ]
            #     [ R R R Ty ]
            #     [ R R R Tz ]
            #     [ 0 0 0  1 ]
            #
            # The upper-left 3x3 part contains the rotation.

            if result.facial_transformation_matrixes:

                transform = np.array(
                    result.facial_transformation_matrixes[0],
                    dtype=np.float64
                )


                # --------------------------------------------------
                # Extract rotation matrix
                # --------------------------------------------------

                rotation_matrix = transform[:3, :3]


                # --------------------------------------------------
                # Rotation matrix -> Euler angles
                # --------------------------------------------------
                #
                # Euler angles give us three intuitive rotations:
                #
                # pitch = look up / down
                # yaw   = turn left / right
                # roll  = tilt head sideways

                angles, *_ = cv2.RQDecomp3x3(
                    rotation_matrix
                )


                # --------------------------------------------------
                # Normalize raw angles
                # --------------------------------------------------

                # Flip pitch so:
                #
                # looking up   = positive
                # looking down = negative

                true_pitch = -normalize_angle(
                    angles[0]
                )

                true_yaw = normalize_angle(
                    angles[1]
                )

                true_roll = -normalize_angle(
                    angles[2]
                )


                # --------------------------------------------------
                # Calculate pose relative to center
                # --------------------------------------------------
                #
                # Example:
                #
                # current yaw = 15
                # center yaw  = 10
                #
                # relative yaw = 5

                relative_pitch = normalize_angle(
                    true_pitch - center_pitch
                )

                relative_yaw = normalize_angle(
                    true_yaw - center_yaw
                )

                relative_roll = normalize_angle(
                    true_roll - center_roll
                )


                # --------------------------------------------------
                # EMA smoothing
                # --------------------------------------------------
                #
                # Webcam landmark tracking naturally contains
                # small amounts of noise.
                #
                # Exponential moving average smoothing reduces
                # this jitter while still allowing the tracker
                # to respond quickly.

                smoothed_pitch = (
                    alpha * relative_pitch
                    + (1 - alpha) * smoothed_pitch
                )

                smoothed_yaw = (
                    alpha * relative_yaw
                    + (1 - alpha) * smoothed_yaw
                )

                smoothed_roll = (
                    alpha * relative_roll
                    + (1 - alpha) * smoothed_roll
                )

                output_pitch = apply_deadzone(smoothed_pitch, deadzone)
                output_yaw = apply_deadzone(smoothed_yaw, deadzone)
                output_roll = apply_deadzone(smoothed_roll, deadzone)


                # --------------------------------------------------
                # Current rotation pose
                # --------------------------------------------------
                #
                # Later this will likely expand into 6DOF:
                #
                # x
                # y
                # z
                # pitch
                # yaw
                # roll

                has_pose = True

                yaw_gain = 4.0
                pitch_gain = 2.25
                roll_gain = 1.5

                game_yaw = output_yaw * yaw_gain
                game_pitch = output_pitch * pitch_gain
                game_roll = output_roll * roll_gain

                opentrack.send_pose(
                    0,
                    0,
                    0,
                    game_yaw,
                    game_pitch,
                    game_roll
                )


        # --------------------------------------------------
        # Display webcam
        # --------------------------------------------------

        cv2.imshow(
            "TrackIt",
            build_display(
                frame,
                output_pitch,
                output_yaw,
                output_roll,
                has_pose,
                recentered_at
            )
        )

        if not icon_set:
            set_window_icon("TrackIt", ICON_PATH)
            icon_set = True


        # --------------------------------------------------
        # Keyboard input
        # --------------------------------------------------
        #
        # Only call waitKey once per frame.

        key = cv2.waitKey(1) & 0xFF

        # Quit if the window was closed with the X button
        if cv2.getWindowProperty("TrackIt", cv2.WND_PROP_VISIBLE) < 1:
            break


        # --------------------------------------------------
        # Center tracking
        # --------------------------------------------------

        if (recenter_requested.is_set()) and has_pose:
            recenter_requested.clear()
            center_pitch = true_pitch
            center_yaw = true_yaw
            center_roll = true_roll


            # Reset EMA history.
            #
            # Without this, the smoothed values would still contain
            # information from before the recenter and would slowly
            # drift toward zero instead of immediately becoming zero.
            smoothed_pitch = 0.0
            smoothed_yaw = 0.0
            smoothed_roll = 0.0
            recentered_at = time.monotonic()


        # --------------------------------------------------
        # Quit
        # --------------------------------------------------

        elif key == ord("q"):
            break


    # --------------------------------------------------
    # Cleanup
    # --------------------------------------------------

    landmarker.close()
    camera.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
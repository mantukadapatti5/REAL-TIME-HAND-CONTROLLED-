# Real-Time Hand Gesture Controlled Virtual Drawing Interface

A touchless virtual drawing application that allows users to interact with a digital canvas using hand gestures.

## Features
- **Real-time Hand Tracking**: Uses MediaPipe to detect hand landmarks.
- **Gesture Controls**:
  - **Index Finger Up**: Draw mode.
  - **Index + Middle Finger Up**: Selection mode (does not draw, moves cursor).
  - **Open Palm (4+ Fingers)**: Eraser mode (wipes the canvas).
- **Virtual Header**: Select colors (Pink, Green, Blue) or Eraser from the top of the screen.

## Prerequisites
- Python 3.x
- Webcam (or DroidCam for mobile camera integration)

## Installation
1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage
1. Run the application:
   ```bash
   python main.py
   ```
2. The webcam feed will open.
3. Use your **Right Hand** (or mirrored left) to control the interface.
   - **Colors**: Move your "Selection Mode" fingers (Index + Middle) to the top headers to change color.
   - **Draw**: Keep only Index finger up to draw.
   - **Erase**: Show your open palm to act as a large eraser.
4. Press `q` to quit the application.

## Troubleshooting
- **Camera not opening?**
  - If you are using DroidCam or an external camera, you might need to change the camera index in `main.py`.
  - Look for line: `cap = cv2.VideoCapture(0)`
  - Change `0` to `1` or `2`.

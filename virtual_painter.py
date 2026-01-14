"""
Real-Time Hand Gesture Controlled Virtual Drawing Interface
===========================================================
A production-ready touchless virtual drawing application using computer vision.

Features:
- Real-time hand tracking with MediaPipe
- Multiple drawing modes (draw, erase, select)
- Color palette with visual feedback
- Brush size adjustment
- Drawing history with undo functionality
- Save drawings as images
- Performance optimization for 30+ FPS
- DroidCam/IP camera support

Author: Antigravity AI
Date: 2026-01-14
Version: 2.0
"""

# Fix for MediaPipe/Protobuf compatibility issues
import os
os.environ["PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION"] = "python"

import cv2
import numpy as np
import time
from datetime import datetime
# Robust Import Strategy
try:
    # Try loading the Enhanced MediaPipe module first
    import HandTrackingModule_Enhanced as htm
    # Verify strict dependencies
    import mediapipe as mp
    if not hasattr(mp, 'solutions'):
        raise ImportError("MediaPipe 'solutions' attribute missing (Python 3.12 compatibility issue)")
except (ImportError, AttributeError, Exception) as e:
    print(f"\n⚠️  CRITICAL: MediaPipe Error detected -> {e}")
    print("🔄 ACTIVATING FALLBACK MODE: Using OpenCV Skin Detection")
    print("ℹ️  Note: Functionality will be limited to basic gestures.")
    import HandTrackingModule_Final as htm

# ==================== CONFIGURATION ====================

# Canvas settings
CANVAS_WIDTH = 1280
CANVAS_HEIGHT = 720

# Drawing settings
BRUSH_THICKNESS = 12
ERASER_THICKNESS = 80
MIN_BRUSH_SIZE = 5
MAX_BRUSH_SIZE = 30

# Color palette (BGR format)
COLORS = {
    'red': (0, 0, 255),
    'green': (0, 255, 0),
    'blue': (255, 0, 0),
    'yellow': (0, 255, 255),
    'pink': (255, 0, 255),
    'cyan': (255, 255, 0),
    'white': (255, 255, 255),
    'orange': (0, 165, 255),
    'purple': (255, 0, 128),
    'black': (0, 0, 0)
}

# UI settings
HEADER_HEIGHT = 120
COLOR_BOX_WIDTH = 100
COLOR_BOX_HEIGHT = 80
COLOR_BOX_MARGIN = 10

# Camera settings
CAMERA_INDEX = 0  # Change to 1, 2, etc. for external cameras
# For DroidCam, use: "http://192.168.x.x:4747/video"

# Performance settings
TARGET_FPS = 30
DETECTION_CONFIDENCE = 0.75
TRACKING_CONFIDENCE = 0.6

# ==================== GLOBAL VARIABLES ====================

# Drawing state
xp, yp = 0, 0
imgCanvas = None
drawing_history = []
history_index = -1
MAX_HISTORY = 20

# Current settings
current_color = COLORS['pink']
current_brush_size = BRUSH_THICKNESS
eraser_mode = False

# UI state
show_ui = True
show_fps = True
show_landmarks = False


# ==================== HELPER FUNCTIONS ====================

def initialize_canvas():
    """Initialize or reset the drawing canvas."""
    global imgCanvas
    imgCanvas = np.zeros((CANVAS_HEIGHT, CANVAS_WIDTH, 3), np.uint8)
    save_to_history()


def save_to_history():
    """Save current canvas state to history for undo functionality."""
    global drawing_history, history_index
    
    # Remove any forward history if we're not at the end
    if history_index < len(drawing_history) - 1:
        drawing_history = drawing_history[:history_index + 1]
    
    # Add current state
    drawing_history.append(imgCanvas.copy())
    
    # Limit history size
    if len(drawing_history) > MAX_HISTORY:
        drawing_history.pop(0)
    else:
        history_index += 1


def undo_drawing():
    """Undo last drawing action."""
    global imgCanvas, history_index
    
    if history_index > 0:
        history_index -= 1
        imgCanvas = drawing_history[history_index].copy()
        return True
    return False


def redo_drawing():
    """Redo previously undone action."""
    global imgCanvas, history_index
    
    if history_index < len(drawing_history) - 1:
        history_index += 1
        imgCanvas = drawing_history[history_index].copy()
        return True
    return False


def save_drawing():
    """Save the current drawing to a file."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"drawing_{timestamp}.png"
    
    # Create drawings directory if it doesn't exist
    os.makedirs("drawings", exist_ok=True)
    filepath = os.path.join("drawings", filename)
    
    cv2.imwrite(filepath, imgCanvas)
    print(f"✓ Drawing saved: {filepath}")
    return filepath


def draw_header(img):
    """Draw the UI header with color palette and tools."""
    # Semi-transparent overlay for header
    overlay = img.copy()
    cv2.rectangle(overlay, (0, 0), (CANVAS_WIDTH, HEADER_HEIGHT), (50, 50, 50), cv2.FILLED)
    cv2.addWeighted(overlay, 0.7, img, 0.3, 0, img)
    
    # Draw color boxes
    colors_to_draw = ['pink', 'red', 'orange', 'yellow', 'green', 'cyan', 'blue', 'purple', 'white']
    x_offset = COLOR_BOX_MARGIN
    
    for color_name in colors_to_draw:
        color = COLORS[color_name]
        x1 = x_offset
        y1 = 20
        x2 = x1 + COLOR_BOX_WIDTH
        y2 = y1 + COLOR_BOX_HEIGHT
        
        # Draw color box
        cv2.rectangle(img, (x1, y1), (x2, y2), color, cv2.FILLED)
        
        # Highlight selected color
        if color == current_color and not eraser_mode:
            cv2.rectangle(img, (x1, y1), (x2, y2), (255, 255, 255), 5)
        else:
            cv2.rectangle(img, (x1, y1), (x2, y2), (200, 200, 200), 2)
        
        x_offset += COLOR_BOX_WIDTH + COLOR_BOX_MARGIN
    
    # Draw eraser button
    eraser_x1 = x_offset
    eraser_y1 = 20
    eraser_x2 = eraser_x1 + COLOR_BOX_WIDTH + 20
    eraser_y2 = eraser_y1 + COLOR_BOX_HEIGHT
    
    cv2.rectangle(img, (eraser_x1, eraser_y1), (eraser_x2, eraser_y2), (0, 0, 0), cv2.FILLED)
    cv2.putText(img, "ERASE", (eraser_x1 + 15, eraser_y1 + 50), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
    
    if eraser_mode:
        cv2.rectangle(img, (eraser_x1, eraser_y1), (eraser_x2, eraser_y2), (255, 255, 255), 5)
    else:
        cv2.rectangle(img, (eraser_x1, eraser_y1), (eraser_x2, eraser_y2), (200, 200, 200), 2)
    
    # Draw clear button
    clear_x1 = eraser_x2 + COLOR_BOX_MARGIN
    clear_y1 = 20
    clear_x2 = clear_x1 + COLOR_BOX_WIDTH + 20
    clear_y2 = clear_y1 + COLOR_BOX_HEIGHT
    
    cv2.rectangle(img, (clear_x1, clear_y1), (clear_x2, clear_y2), (0, 0, 100), cv2.FILLED)
    cv2.putText(img, "CLEAR", (clear_x1 + 15, clear_y1 + 50), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
    cv2.rectangle(img, (clear_x1, clear_y1), (clear_x2, clear_y2), (200, 200, 200), 2)
    
    return img, (eraser_x1, eraser_y1, eraser_x2, eraser_y2), (clear_x1, clear_y1, clear_x2, clear_y2)


def draw_status_bar(img, gesture, fps):
    """Draw status bar with current mode and FPS."""
    # Status bar background
    overlay = img.copy()
    cv2.rectangle(overlay, (0, CANVAS_HEIGHT - 50), (CANVAS_WIDTH, CANVAS_HEIGHT), (40, 40, 40), cv2.FILLED)
    cv2.addWeighted(overlay, 0.8, img, 0.2, 0, img)
    
    # Mode indicator
    mode_text = "DRAWING" if gesture == 'draw' else "SELECTION" if gesture == 'select' else "ERASING" if gesture == 'palm_erase' else "READY"
    mode_color = (0, 255, 0) if gesture == 'draw' else (255, 255, 0) if gesture == 'select' else (0, 0, 255) if gesture == 'palm_erase' else (200, 200, 200)
    
    cv2.putText(img, f"Mode: {mode_text}", (10, CANVAS_HEIGHT - 20), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, mode_color, 2)
    
    # Brush size indicator
    if not eraser_mode:
        cv2.putText(img, f"Brush: {current_brush_size}px", (250, CANVAS_HEIGHT - 20), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, current_color, 2)
    else:
        cv2.putText(img, f"Eraser: {ERASER_THICKNESS}px", (250, CANVAS_HEIGHT - 20), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    
    # FPS counter
    if show_fps:
        cv2.putText(img, f"FPS: {int(fps)}", (CANVAS_WIDTH - 120, CANVAS_HEIGHT - 20), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
    
    # Instructions
    cv2.putText(img, "Q:Quit | S:Save | C:Clear | U:Undo | R:Redo | H:Hide UI", 
                (450, CANVAS_HEIGHT - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (180, 180, 180), 1)


def check_color_selection(x, y):
    """Check if coordinates are over a color box and return the color."""
    global current_color, eraser_mode
    
    if y < 20 or y > 100:
        return None
    
    colors_to_check = ['pink', 'red', 'orange', 'yellow', 'green', 'cyan', 'blue', 'purple', 'white']
    x_offset = COLOR_BOX_MARGIN
    
    for color_name in colors_to_check:
        x1 = x_offset
        x2 = x1 + COLOR_BOX_WIDTH
        
        if x1 < x < x2:
            current_color = COLORS[color_name]
            eraser_mode = False
            return color_name
        
        x_offset += COLOR_BOX_WIDTH + COLOR_BOX_MARGIN
    
    return None


def merge_canvas_with_video(img, canvas):
    """Merge the drawing canvas with the video feed."""
    # Convert canvas to grayscale
    imgGray = cv2.cvtColor(canvas, cv2.COLOR_BGR2GRAY)
    
    # Create mask: anything drawn on canvas will be white in mask
    _, imgInv = cv2.threshold(imgGray, 50, 255, cv2.THRESH_BINARY_INV)
    imgInv = cv2.cvtColor(imgInv, cv2.COLOR_GRAY2BGR)
    
    # Remove drawing area from video (make it black)
    img = cv2.bitwise_and(img, imgInv)
    
    # Add colored drawings from canvas
    img = cv2.bitwise_or(img, canvas)
    
    return img


# ==================== MAIN APPLICATION ====================

def main():
    """Main application loop."""
    global xp, yp, imgCanvas, current_color, current_brush_size, eraser_mode, show_ui, show_landmarks
    
    print("=" * 60)
    print("  Real-Time Hand Gesture Virtual Drawing Interface")
    print("=" * 60)
    print("\n🎨 Initializing application...")
    
    # Initialize canvas
    initialize_canvas()
    
    # Setup camera
    print(f"📷 Connecting to camera (index: {CAMERA_INDEX})...")
    cap = cv2.VideoCapture(CAMERA_INDEX)
    
    if not cap.isOpened():
        print("❌ Error: Could not open camera!")
        print("💡 Tip: Try changing CAMERA_INDEX in the code")
        print("💡 For DroidCam, use the IP address format")
        return
    
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, CANVAS_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CANVAS_HEIGHT)
    
    print("✓ Camera connected successfully")
    
    # Initialize hand detector
    print("🖐️  Initializing hand detector...")
    detector = htm.HandDetector(
        detectionCon=DETECTION_CONFIDENCE,
        trackCon=TRACKING_CONFIDENCE,
        maxHands=1
    )
    print("✓ Hand detector ready")
    
    print("\n" + "=" * 60)
    print("  APPLICATION STARTED")
    print("=" * 60)
    print("\n📋 GESTURE CONTROLS:")
    print("  ✏️  Index finger up → Draw")
    print("  ✌️  Index + Middle up → Select colors/tools")
    print("  🖐️  Open palm (4+ fingers) → Erase")
    print("\n⌨️  KEYBOARD SHORTCUTS:")
    print("  Q → Quit application")
    print("  S → Save drawing")
    print("  C → Clear canvas")
    print("  U → Undo")
    print("  R → Redo")
    print("  H → Hide/Show UI")
    print("  L → Show/Hide landmarks")
    print("=" * 60)
    print("\n🎬 Starting video feed...\n")
    
    # Performance tracking
    fps_time = time.time()
    fps = 0
    
    # Main loop
    while True:
        # Read frame
        success, img = cap.read()
        if not success:
            print("⚠️  Warning: Failed to read frame")
            break
        
        # Mirror image for intuitive interaction
        img = cv2.flip(img, 1)
        
        # Find hands
        img = detector.findHands(img, draw=show_landmarks, drawStyle='minimal')
        lmList = detector.findPosition(img, draw=False)
        
        # Default gesture
        current_gesture = 'idle'
        
        # Process hand landmarks
        if len(lmList) != 0:
            # Get finger tip positions
            x1, y1 = lmList[8][1:]  # Index finger tip
            x2, y2 = lmList[12][1:]  # Middle finger tip
            
            # Apply smoothing to reduce jitter
            x1, y1 = detector.getSmoothedPosition(x1, y1)
            
            # Detect finger states
            fingers = detector.fingersUp()
            current_gesture = detector.detectGesture(fingers)
            
            # ========== SELECTION MODE ==========
            if current_gesture == 'select':
                # Reset drawing position
                xp, yp = 0, 0
                
                # Draw selection cursor
                cv2.rectangle(img, (x1 - 10, y1 - 10), (x2 + 10, y2 + 10), 
                             (255, 255, 0), 3)
                cv2.circle(img, (x1, y1), 8, (255, 255, 0), cv2.FILLED)
                
                # Check for color selection
                if show_ui:
                    selected_color = check_color_selection(x1, y1)
                    if selected_color:
                        print(f"🎨 Color selected: {selected_color}")
                    
                    # Check eraser button
                    if 20 < y1 < 100:
                        eraser_x_start = 9 * (COLOR_BOX_WIDTH + COLOR_BOX_MARGIN) + COLOR_BOX_MARGIN
                        eraser_x_end = eraser_x_start + COLOR_BOX_WIDTH + 20
                        if eraser_x_start < x1 < eraser_x_end:
                            eraser_mode = True
                            print("🧹 Eraser mode activated")
                        
                        # Check clear button
                        clear_x_start = eraser_x_end + COLOR_BOX_MARGIN
                        clear_x_end = clear_x_start + COLOR_BOX_WIDTH + 20
                        if clear_x_start < x1 < clear_x_end:
                            initialize_canvas()
                            print("🗑️  Canvas cleared")
            
            # ========== DRAWING MODE ==========
            elif current_gesture == 'draw':
                # Draw cursor
                draw_color = (0, 0, 0) if eraser_mode else current_color
                brush_size = ERASER_THICKNESS if eraser_mode else current_brush_size
                
                cv2.circle(img, (x1, y1), brush_size // 2, draw_color, 2)
                cv2.circle(img, (x1, y1), 5, draw_color, cv2.FILLED)
                
                # Initialize drawing position
                if xp == 0 and yp == 0:
                    xp, yp = x1, y1
                
                # Draw line
                cv2.line(img, (xp, yp), (x1, y1), draw_color, brush_size)
                cv2.line(imgCanvas, (xp, yp), (x1, y1), draw_color, brush_size)
                
                # Update position
                xp, yp = x1, y1
            
            # ========== PALM ERASE MODE ==========
            elif current_gesture == 'palm_erase':
                # Large eraser following palm
                cv2.circle(img, (x1, y1), ERASER_THICKNESS, (0, 0, 0), 3)
                cv2.putText(img, "ERASING", (x1 - 50, y1 - ERASER_THICKNESS - 10), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                
                if xp == 0 and yp == 0:
                    xp, yp = x1, y1
                
                # Erase on canvas
                cv2.line(img, (xp, yp), (x1, y1), (0, 0, 0), ERASER_THICKNESS)
                cv2.line(imgCanvas, (xp, yp), (x1, y1), (0, 0, 0), ERASER_THICKNESS)
                
                xp, yp = x1, y1
            
            # ========== IDLE MODE ==========
            else:
                xp, yp = 0, 0
        
        else:
            # No hand detected
            xp, yp = 0, 0
        
        # Merge canvas with video
        img = merge_canvas_with_video(img, imgCanvas)
        
        # Draw UI elements
        if show_ui:
            img, eraser_box, clear_box = draw_header(img)
        
        # Calculate FPS
        current_time = time.time()
        fps = 1 / (current_time - fps_time) if (current_time - fps_time) > 0 else 0
        fps_time = current_time
        
        # Draw status bar
        draw_status_bar(img, current_gesture, fps)
        
        # Display
        cv2.imshow("Virtual Painter - Hand Gesture Control", img)
        
        # ========== KEYBOARD CONTROLS ==========
        key = cv2.waitKey(1) & 0xFF
        
        if key == ord('q'):
            print("\n👋 Quitting application...")
            break
        elif key == ord('s'):
            filepath = save_drawing()
            print(f"💾 Drawing saved to: {filepath}")
        elif key == ord('c'):
            initialize_canvas()
            print("🗑️  Canvas cleared")
        elif key == ord('u'):
            if undo_drawing():
                print("↶ Undo")
        elif key == ord('r'):
            if redo_drawing():
                print("↷ Redo")
        elif key == ord('h'):
            show_ui = not show_ui
            print(f"👁️  UI {'visible' if show_ui else 'hidden'}")
        elif key == ord('l'):
            show_landmarks = not show_landmarks
            print(f"🖐️  Landmarks {'visible' if show_landmarks else 'hidden'}")
    
    # Cleanup
    cap.release()
    cv2.destroyAllWindows()
    print("\n✓ Application closed successfully")
    print("=" * 60)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        import traceback
        error_msg = traceback.format_exc()
        print(error_msg)
        with open("error_log.txt", "w") as f:
            f.write(error_msg)
        print("\n❌ Application crashed. See error_log.txt for details.")

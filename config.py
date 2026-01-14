"""
Configuration File for Virtual Drawing Interface
================================================
Centralized configuration for easy customization without editing main code.
"""

# ==================== CAMERA SETTINGS ====================

# Camera source
# Options:
#   - 0, 1, 2, etc. for built-in/USB webcams
#   - "http://IP:PORT/video" for DroidCam/IP cameras
CAMERA_INDEX = 0

# Camera resolution
CAMERA_WIDTH = 1280
CAMERA_HEIGHT = 720

# DroidCam example (uncomment and modify):
# CAMERA_INDEX = "http://192.168.1.100:4747/video"


# ==================== CANVAS SETTINGS ====================

CANVAS_WIDTH = 1280
CANVAS_HEIGHT = 720


# ==================== DRAWING SETTINGS ====================

# Brush settings
DEFAULT_BRUSH_SIZE = 12
MIN_BRUSH_SIZE = 5
MAX_BRUSH_SIZE = 30

# Eraser settings
ERASER_SIZE = 80

# Line smoothness (higher = smoother but more lag)
SMOOTHING_BUFFER_SIZE = 3


# ==================== COLOR PALETTE ====================

# Colors in BGR format (Blue, Green, Red)
COLORS = {
    'pink': (255, 0, 255),
    'red': (0, 0, 255),
    'orange': (0, 165, 255),
    'yellow': (0, 255, 255),
    'green': (0, 255, 0),
    'cyan': (255, 255, 0),
    'blue': (255, 0, 0),
    'purple': (255, 0, 128),
    'white': (255, 255, 255),
    'black': (0, 0, 0)
}

# Default color
DEFAULT_COLOR = 'pink'


# ==================== UI SETTINGS ====================

# Header
HEADER_HEIGHT = 120
COLOR_BOX_WIDTH = 100
COLOR_BOX_HEIGHT = 80
COLOR_BOX_MARGIN = 10

# Status bar
STATUS_BAR_HEIGHT = 50

# UI visibility defaults
SHOW_UI_DEFAULT = True
SHOW_FPS_DEFAULT = True
SHOW_LANDMARKS_DEFAULT = False


# ==================== PERFORMANCE SETTINGS ====================

# Hand detection
DETECTION_CONFIDENCE = 0.75  # 0.0 - 1.0 (higher = more accurate, slower)
TRACKING_CONFIDENCE = 0.6    # 0.0 - 1.0 (higher = smoother tracking)
MAX_HANDS = 1                # Number of hands to detect (1 or 2)

# Gesture recognition
GESTURE_DEBOUNCE_FRAMES = 3  # Frames needed for gesture confirmation

# Target FPS
TARGET_FPS = 30


# ==================== HISTORY SETTINGS ====================

# Undo/Redo
MAX_HISTORY_STEPS = 20


# ==================== FILE SETTINGS ====================

# Save directory
SAVE_DIRECTORY = "drawings"

# Save format
SAVE_FORMAT = "png"  # png, jpg, bmp

# Filename format
# Available variables: {timestamp}, {date}, {time}
FILENAME_FORMAT = "drawing_{timestamp}.{format}"


# ==================== ADVANCED SETTINGS ====================

# Mirror mode (flip video horizontally)
MIRROR_VIDEO = True

# Show debug info
DEBUG_MODE = False

# Log gestures to console
LOG_GESTURES = False

# Auto-save interval (0 = disabled, otherwise seconds)
AUTO_SAVE_INTERVAL = 0


# ==================== GESTURE THRESHOLDS ====================

# Finger detection thresholds
FINGER_TIP_THRESHOLD = 0.8  # How far tip must be from base

# Palm detection
MIN_FINGERS_FOR_PALM = 4    # Minimum fingers up for palm gesture


# ==================== KEYBOARD SHORTCUTS ====================

KEYS = {
    'quit': 'q',
    'save': 's',
    'clear': 'c',
    'undo': 'u',
    'redo': 'r',
    'toggle_ui': 'h',
    'toggle_landmarks': 'l',
    'toggle_fps': 'f',
    'increase_brush': '+',
    'decrease_brush': '-'
}


# ==================== VALIDATION ====================

def validate_config():
    """Validate configuration values."""
    errors = []
    
    if not 0.0 <= DETECTION_CONFIDENCE <= 1.0:
        errors.append("DETECTION_CONFIDENCE must be between 0.0 and 1.0")
    
    if not 0.0 <= TRACKING_CONFIDENCE <= 1.0:
        errors.append("TRACKING_CONFIDENCE must be between 0.0 and 1.0")
    
    if MIN_BRUSH_SIZE > MAX_BRUSH_SIZE:
        errors.append("MIN_BRUSH_SIZE must be <= MAX_BRUSH_SIZE")
    
    if MAX_HANDS not in [1, 2]:
        errors.append("MAX_HANDS must be 1 or 2")
    
    if errors:
        print("⚠️  Configuration Errors:")
        for error in errors:
            print(f"   - {error}")
        return False
    
    return True


if __name__ == "__main__":
    print("Configuration File")
    print("=" * 50)
    print(f"Camera Index: {CAMERA_INDEX}")
    print(f"Resolution: {CANVAS_WIDTH}x{CANVAS_HEIGHT}")
    print(f"Detection Confidence: {DETECTION_CONFIDENCE}")
    print(f"Tracking Confidence: {TRACKING_CONFIDENCE}")
    print(f"Default Brush Size: {DEFAULT_BRUSH_SIZE}")
    print(f"Colors Available: {len(COLORS)}")
    print("=" * 50)
    
    if validate_config():
        print("✓ Configuration is valid")
    else:
        print("✗ Configuration has errors")

import sys
try:
    import mediapipe as mp
    print(f"MediaPipe version: {getattr(mp, '__version__', 'unknown')}")
    from mediapipe.tasks.python import vision
    print("Tasks Vision import successful")
except ImportError as e:
    print(f"ImportError details: {e}")
except Exception as e:
    print(f"Error details: {e}")

import sys
try:
    import mediapipe as mp
    print(f"MediaPipe path: {mp.__file__}")
    print(f"MediaPipe version: {getattr(mp, '__version__', 'unknown')}")
    
    if hasattr(mp, 'solutions'):
        print("mp.solutions exists")
        print(f"mp.solutions content: {dir(mp.solutions)}")
        if hasattr(mp.solutions, 'hands'):
             print("mp.solutions.hands exists")
        else:
             print("mp.solutions.hands DOES NOT exist")
    else:
        print("mp.solutions DOES NOT exist")
        
except ImportError as e:
    print(f"ImportError details: {e}")
except Exception as e:
    print(f"Error details: {e}")

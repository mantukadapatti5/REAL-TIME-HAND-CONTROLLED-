import sys
print("Attempting to fix import...")
try:
    import mediapipe as mp
    try:
        import mediapipe.python.solutions as solutions
        mp.solutions = solutions
        print("Success: Imported mediapipe.python.solutions and assigned to mp.solutions")
    except ImportError as e:
        print(f"Failed to import mediapipe.python.solutions: {e}")

    try:
        from mediapipe import solutions
        print("Success: from mediapipe import solutions working")
    except ImportError as e:
        print(f"Failed: from mediapipe import solutions: {e}")

    if hasattr(mp, 'solutions'):
        print("mp.solutions now exists")
    else:
        print("Still no mp.solutions")

except Exception as e:
    print(f"General error: {e}")

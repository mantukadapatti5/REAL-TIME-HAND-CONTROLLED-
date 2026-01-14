import mediapipe as mp
print(dir(mp))
try:
    import mediapipe.python
    print("mediapipe.python exists")
except ImportError:
    print("mediapipe.python DOES NOT exist")

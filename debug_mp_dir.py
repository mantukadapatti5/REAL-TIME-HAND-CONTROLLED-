import mediapipe as mp
import os

path = os.path.dirname(mp.__file__)
print(f"MP Path: {path}")
print("Contents:")
for f in os.listdir(path):
    print(f)

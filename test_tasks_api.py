import mediapipe as mp
import cv2
import numpy as np
import time
import os

BaseOptions = mp.tasks.BaseOptions
HandLandmarker = mp.tasks.vision.HandLandmarker
HandLandmarkerOptions = mp.tasks.vision.HandLandmarkerOptions
VisionRunningMode = mp.tasks.vision.RunningMode

model_path = os.path.abspath('hand_landmarker.task')

print(f"Model path: {model_path}")
if not os.path.exists(model_path):
    print("Error: Model file not found")
    exit(1)

try:
    options = HandLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=model_path),
        running_mode=VisionRunningMode.VIDEO,
        num_hands=2
    )
    
    detector = HandLandmarker.create_from_options(options)
    print("Success: HandLandmarker created")
    
    # Create dummy image
    img = np.zeros((720, 1280, 3), dtype=np.uint8)
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=img)
    
    result = detector.detect_for_video(mp_image, int(time.time() * 1000))
    print("Success: detection ran")
    
except Exception as e:
    print(f"Error: {e}")

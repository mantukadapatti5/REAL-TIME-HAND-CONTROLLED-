"""
Final Hand Tracking Module (OpenCV Fallback)
============================================
Uses Computer Vision (Skin Detection & Convexity Defects) instead of MediaPipe
to ensure compatibility with Python 3.12 and all environments.

Author: Antigravity AI
"""

import cv2
import numpy as np
import time
import math
from collections import deque

class HandDetector:
    def __init__(self, mode=False, maxHands=2, detectionCon=0.5, trackCon=0.5):
        self.mode = mode
        self.maxHands = maxHands
        self.lmList = []
        self.defects_count = 0
        
        # Smoothing buffers
        self.gesture_buffer = deque(maxlen=5)
        self.smoothing_buffer = [] # For position smoothing (from Enhanced)
        self.buffer_size = 3
        
        # Gesture debouncing (from Enhanced)
        self.last_gesture = None
        self.gesture_stable_frames = 0
        self.gesture_threshold = 3
        
        # Performance tracking
        self.pTime = 0
        self.cTime = 0
        
        # Tip IDs (standard MediaPipe-like)
        self.tipIds = [4, 8, 12, 16, 20]

        # Skin detection parameters (HSV)
        self.lower_skin = np.array([0, 30, 60], dtype=np.uint8)
        self.upper_skin = np.array([20, 150, 255], dtype=np.uint8)

    def findHands(self, img, draw=True, drawStyle='default'):
        # 1. Preprocessing
        img_filtered = cv2.bilateralFilter(img, 9, 75, 75)
        imgHSV = cv2.cvtColor(img_filtered, cv2.COLOR_BGR2HSV)
        
        # 2. Skin Mask
        mask = cv2.inRange(imgHSV, self.lower_skin, self.upper_skin)
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=1)
        
        # 3. Find Contours
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        self.lmList = []
        self.defects_count = 0
        
        if len(contours) > 0:
            # Get largest contour
            hand_contour = max(contours, key=cv2.contourArea)
            
            if cv2.contourArea(hand_contour) > 5000:
                x, y, w, h = cv2.boundingRect(hand_contour)
                
                if draw:
                    cv2.rectangle(img, (x, y), (x+w, y+h), (0, 255, 0), 2)
                    
                # Convex Hull & Defects
                hull = cv2.convexHull(hand_contour)
                hull_indices = cv2.convexHull(hand_contour, returnPoints=False)
                
                if draw:
                    cv2.drawContours(img, [hull], -1, (0, 255, 255), 2)
                    
                try:
                    if len(hull_indices) > 3 and len(hand_contour) > 3:
                        defects = cv2.convexityDefects(hand_contour, hull_indices)
                        
                        if defects is not None:
                            defect_count = 0
                            for i in range(defects.shape[0]):
                                s, e, f, d = defects[i, 0]
                                far = tuple(hand_contour[f][0])
                                # Simple depth check
                                if d > 10000: 
                                    defect_count += 1
                                    if draw:
                                        cv2.circle(img, far, 8, [0, 0, 255], -1)
                            self.defects_count = defect_count
                except Exception:
                    pass
                    
                # Find Index Finger Tip (Approximated as topmost point)
                topmost = tuple(hand_contour[hand_contour[:, :, 1].argmin()][0])
                
                # Create fake landmarks for compatibility
                # We mainly need Index (8) and others for gesture logic
                self.lmList = [[i, 0, 0] for i in range(21)]
                
                # Refine tip positions based on count
                # This is an approximation!
                self.lmList[8] = [8, topmost[0], topmost[1]]
                
                # Estimate other fingers relative to bounding box for very basic logic
                # But better reuse the defects count for gestures directly
                
        return img

    def findPosition(self, img, handNo=0, draw=True):
        # Already populated in findHands
        return self.lmList

    def fingersUp(self):
        """
        Returns list of 5 fingers based on defects count.
        """
        if not self.lmList:
            return []
            
        # Logic:
        # 0 defects ~= 1 finger (Index)
        # 1 defect ~= 2 fingers (Index + Middle)
        # 3+ defects ~= Open palm
        
        fingers = [0, 0, 0, 0, 0]
        
        if self.defects_count == 0:
            fingers = [0, 1, 0, 0, 0] # Index up
        elif self.defects_count == 1:
            fingers = [0, 1, 1, 0, 0] # Index + Middle (V shape)
        elif self.defects_count >= 3:
            fingers = [1, 1, 1, 1, 1] # Open palm
        else:
             # Default to index only if unsure
             fingers = [0, 1, 0, 0, 0]
             
        return fingers

    def detectGesture(self, fingers):
        """
        Robust gesture detection using fingers list (derived from defects).
        """
        if len(fingers) == 0:
            return 'idle'
            
        gesture = 'idle'
        
        # Drawing: Index only
        if fingers[1] == 1 and fingers[2] == 0 and sum(fingers) <= 2:
            gesture = 'draw'
            
        # Select: Index + Middle
        elif fingers[1] == 1 and fingers[2] == 1 and sum(fingers) < 5:
            gesture = 'select'
            
        # Erase: Open Palm
        elif sum(fingers) >= 4:
            gesture = 'palm_erase'
            
        # Debouncing
        if gesture == self.last_gesture:
            self.gesture_stable_frames += 1
        else:
            self.gesture_stable_frames = 0
            self.last_gesture = gesture
            
        if self.gesture_stable_frames >= self.gesture_threshold:
            return gesture
        else:
            return 'idle'

    def getSmoothedPosition(self, x, y):
        self.smoothing_buffer.append((x, y))
        if len(self.smoothing_buffer) > self.buffer_size:
            self.smoothing_buffer.pop(0)
            
        if len(self.smoothing_buffer) > 0:
            avg_x = int(sum(p[0] for p in self.smoothing_buffer) / len(self.smoothing_buffer))
            avg_y = int(sum(p[1] for p in self.smoothing_buffer) / len(self.smoothing_buffer))
            return avg_x, avg_y
        return x, y

    def getFPS(self, img, pos=(10, 70)):
        self.cTime = time.time()
        fps = 1 / (self.cTime - self.pTime) if (self.cTime - self.pTime) > 0 else 0
        self.pTime = self.cTime
        cv2.putText(img, f'FPS: {int(fps)}', pos, 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        return fps

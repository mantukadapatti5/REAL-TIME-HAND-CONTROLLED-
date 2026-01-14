import cv2
import numpy as np
import time
from collections import deque

class HandDetector:
    """
    Enhanced Hand Detector using Computer Vision with gesture smoothing
    """
    def __init__(self, mode=False, maxHands=2, detectionCon=0.5, trackCon=0.5):
        self.mode = mode
        self.maxHands = maxHands
        self.lmList = []
        self.defects_count = 0
        
        # Smoothing buffer for gesture detection
        self.gesture_buffer = deque(maxlen=5)
        
        # Optimized skin detection range (HSV)
        # Adjust these if needed for your lighting
        self.lower_skin = np.array([0, 30, 60], dtype=np.uint8)
        self.upper_skin = np.array([20, 150, 255], dtype=np.uint8)
        
        # Position smoothing
        self.prev_positions = deque(maxlen=3)

    def findHands(self, img, draw=True):
        # Apply bilateral filter to preserve edges while reducing noise
        img_filtered = cv2.bilateralFilter(img, 9, 75, 75)
        
        # Convert to HSV for better skin detection
        imgHSV = cv2.cvtColor(img_filtered, cv2.COLOR_BGR2HSV)
        
        # Create mask for skin color
        mask = cv2.inRange(imgHSV, self.lower_skin, self.upper_skin)
        
        # Morphological operations to clean up the mask
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=1)
        
        # Find contours
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        self.lmList = []
        self.defects_count = 0
        
        if len(contours) > 0:
            # Get the largest contour (assumed to be the hand)
            hand_contour = max(contours, key=cv2.contourArea)
            
            # Only process if contour is large enough
            if cv2.contourArea(hand_contour) > 5000:
                # Get bounding rectangle
                x, y, w, h = cv2.boundingRect(hand_contour)
                
                # Draw bounding box
                if draw:
                    cv2.rectangle(img, (x, y), (x+w, y+h), (0, 255, 0), 2)
                
                # Get convex hull
                hull = cv2.convexHull(hand_contour)
                hull_indices = cv2.convexHull(hand_contour, returnPoints=False)
                
                # Draw hull
                if draw:
                    cv2.drawContours(img, [hull], -1, (0, 255, 255), 2)
                
                # Calculate convexity defects
                try:
                    if len(hull_indices) > 3 and len(hand_contour) > 3:
                        defects = cv2.convexityDefects(hand_contour, hull_indices)
                        
                        if defects is not None:
                            defect_count = 0
                            for i in range(defects.shape[0]):
                                s, e, f, d = defects[i, 0]
                                start = tuple(hand_contour[s][0])
                                end = tuple(hand_contour[e][0])
                                far = tuple(hand_contour[f][0])
                                
                                # Calculate the sides of triangle
                                a = np.linalg.norm(np.array(end) - np.array(start))
                                b = np.linalg.norm(np.array(far) - np.array(start))
                                c = np.linalg.norm(np.array(end) - np.array(far))
                                
                                # Calculate angle using cosine rule
                                if b * c > 0:
                                    angle = np.arccos((b**2 + c**2 - a**2) / (2 * b * c))
                                    angle_deg = np.degrees(angle)
                                    
                                    # Filter defects based on angle and depth
                                    if angle_deg <= 90 and d > 10000:
                                        defect_count += 1
                                        if draw:
                                            cv2.circle(img, far, 8, [0, 0, 255], -1)
                            
                            self.defects_count = defect_count
                except Exception as e:
                    pass
                
                # Find the topmost point (fingertip)
                topmost = tuple(hand_contour[hand_contour[:, :, 1].argmin()][0])
                
                # Smooth the position
                self.prev_positions.append(topmost)
                if len(self.prev_positions) > 0:
                    avg_x = int(np.mean([p[0] for p in self.prev_positions]))
                    avg_y = int(np.mean([p[1] for p in self.prev_positions]))
                    topmost = (avg_x, avg_y)
                
                # Create landmark list (mimicking MediaPipe structure)
                self.lmList = [[i, 0, 0] for i in range(21)]
                
                # Set key landmarks
                self.lmList[8] = [8, topmost[0], topmost[1]]  # Index finger tip
                self.lmList[12] = [12, topmost[0] + 20, topmost[1]]  # Middle finger tip (offset)
                
                # Draw tracking point
                if draw:
                    cv2.circle(img, topmost, 12, (255, 0, 255), cv2.FILLED)
                    cv2.putText(img, f"Defects: {self.defects_count}", (10, 30), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
        
        return img

    def findPosition(self, img, handNo=0, draw=True):
        if not self.lmList:
            return []
        return self.lmList

    def fingersUp(self):
        """
        Improved gesture detection with smoothing
        Returns: [Thumb, Index, Middle, Ring, Pinky]
        """
        if not self.lmList:
            return []
        
        fingers = [0, 0, 0, 0, 0]
        
        # Gesture mapping based on defects:
        # 0 defects = 1 finger (Index only) - DRAW
        # 1 defect = 2 fingers (Index + Middle) - SELECT
        # 3+ defects = Open palm (All fingers) - ERASE
        
        if self.defects_count == 0:
            # One finger - Drawing mode
            fingers = [0, 1, 0, 0, 0]
        elif self.defects_count == 1:
            # Two fingers - Selection mode
            fingers = [0, 1, 1, 0, 0]
        elif self.defects_count >= 3:
            # Open palm - Eraser mode
            fingers = [1, 1, 1, 1, 1]
        else:
            # Ambiguous - default to selection to prevent accidental drawing
            fingers = [0, 1, 1, 0, 0]
        
        # Add to buffer for smoothing
        self.gesture_buffer.append(fingers)
        
        # Return most common gesture in buffer
        if len(self.gesture_buffer) >= 3:
            # Average the gestures
            avg_fingers = [0] * 5
            for gesture in self.gesture_buffer:
                for i in range(5):
                    avg_fingers[i] += gesture[i]
            
            # Threshold at half the buffer size
            threshold = len(self.gesture_buffer) / 2
            smoothed_fingers = [1 if f > threshold else 0 for f in avg_fingers]
            return smoothed_fingers
        
        return fingers

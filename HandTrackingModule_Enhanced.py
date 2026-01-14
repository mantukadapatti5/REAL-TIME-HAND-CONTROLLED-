"""
Enhanced Hand Tracking Module for Virtual Drawing Interface
============================================================
This module provides robust hand detection and gesture recognition using MediaPipe.
It includes advanced features like gesture debouncing, smoothing, and multi-hand support.

Author: Antigravity AI
Date: 2026-01-14
"""

import cv2
import mediapipe as mp
import time
import math
import numpy as np


class HandDetector:
    """
    Advanced Hand Detector with gesture recognition and tracking capabilities.
    
    Features:
    - Real-time hand landmark detection (21 points per hand)
    - Finger state detection (up/down)
    - Gesture recognition (drawing, erasing, selection)
    - Position smoothing for stable tracking
    - Gesture debouncing to prevent false triggers
    """
    
    def __init__(self, mode=False, maxHands=2, detectionCon=0.7, trackCon=0.5):
        """
        Initialize the Hand Detector.
        
        Args:
            mode (bool): Static image mode (False for video stream)
            maxHands (int): Maximum number of hands to detect
            detectionCon (float): Minimum detection confidence (0.0-1.0)
            trackCon (float): Minimum tracking confidence (0.0-1.0)
        """
        self.mode = mode
        self.maxHands = maxHands
        self.detectionCon = detectionCon
        self.trackCon = trackCon

        # Initialize MediaPipe Hands
        self.mpHands = mp.solutions.hands
        self.hands = self.mpHands.Hands(
            static_image_mode=self.mode,
            max_num_hands=self.maxHands,
            min_detection_confidence=self.detectionCon,
            min_tracking_confidence=self.trackCon
        )
        self.mpDraw = mp.solutions.drawing_utils
        
        # Finger tip landmark IDs
        self.tipIds = [4, 8, 12, 16, 20]  # Thumb, Index, Middle, Ring, Pinky
        
        # Tracking variables
        self.results = None
        self.lmList = []
        
        # Smoothing buffer for position tracking (reduces jitter)
        self.smoothing_buffer = []
        self.buffer_size = 3
        
        # Gesture debouncing
        self.last_gesture = None
        self.gesture_stable_frames = 0
        self.gesture_threshold = 3  # Frames needed for gesture confirmation
        
        # Performance tracking
        self.pTime = 0
        self.cTime = 0

    def findHands(self, img, draw=True, drawStyle='default'):
        """
        Detect hands in the image and optionally draw landmarks.
        
        Args:
            img: Input image (BGR format)
            draw (bool): Whether to draw hand landmarks
            drawStyle (str): Drawing style - 'default', 'minimal', or 'detailed'
            
        Returns:
            Image with drawn landmarks (if draw=True)
        """
        # Convert BGR to RGB for MediaPipe
        imgRGB = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        self.results = self.hands.process(imgRGB)

        # Draw hand landmarks if detected
        if self.results.multi_hand_landmarks:
            for handLms in self.results.multi_hand_landmarks:
                if draw:
                    if drawStyle == 'minimal':
                        # Draw only key points
                        for id in self.tipIds:
                            lm = handLms.landmark[id]
                            h, w, c = img.shape
                            cx, cy = int(lm.x * w), int(lm.y * h)
                            cv2.circle(img, (cx, cy), 8, (0, 255, 255), cv2.FILLED)
                    elif drawStyle == 'detailed':
                        # Draw with custom colors
                        self.mpDraw.draw_landmarks(
                            img, handLms, self.mpHands.HAND_CONNECTIONS,
                            self.mpDraw.DrawingSpec(color=(0, 255, 0), thickness=2, circle_radius=4),
                            self.mpDraw.DrawingSpec(color=(255, 0, 255), thickness=2)
                        )
                    else:
                        # Default drawing
                        self.mpDraw.draw_landmarks(img, handLms, self.mpHands.HAND_CONNECTIONS)
        
        return img

    def findPosition(self, img, handNo=0, draw=True):
        """
        Find hand landmark positions in pixel coordinates.
        
        Args:
            img: Input image
            handNo (int): Which hand to track (0 for first hand)
            draw (bool): Whether to draw circles on landmarks
            
        Returns:
            List of landmarks [[id, x, y], ...]
        """
        self.lmList = []
        
        if self.results.multi_hand_landmarks:
            if handNo < len(self.results.multi_hand_landmarks):
                myHand = self.results.multi_hand_landmarks[handNo]
                
                for id, lm in enumerate(myHand.landmark):
                    h, w, c = img.shape
                    cx, cy = int(lm.x * w), int(lm.y * h)
                    self.lmList.append([id, cx, cy])
                    
                    if draw:
                        # Draw smaller, subtle dots
                        cv2.circle(img, (cx, cy), 3, (255, 0, 255), cv2.FILLED)
        
        return self.lmList

    def fingersUp(self):
        """
        Detect which fingers are up.
        
        Returns:
            List of 5 integers [thumb, index, middle, ring, pinky]
            1 = finger up, 0 = finger down
        """
        fingers = []
        
        if len(self.lmList) == 0:
            return []
        
        # Thumb detection (horizontal check)
        # For right hand: thumb tip should be to the right of thumb IP joint
        # For left hand: thumb tip should be to the left of thumb IP joint
        # We'll use a simple horizontal distance check
        if self.lmList[self.tipIds[0]][1] > self.lmList[self.tipIds[0] - 1][1]:
            fingers.append(1)
        else:
            fingers.append(0)
        
        # Four fingers detection (vertical check)
        # Finger is up if tip Y < PIP Y (since Y increases downward)
        for id in range(1, 5):
            if self.lmList[self.tipIds[id]][2] < self.lmList[self.tipIds[id] - 2][2]:
                fingers.append(1)
            else:
                fingers.append(0)
        
        return fingers

    def getSmoothedPosition(self, x, y):
        """
        Apply smoothing to finger position to reduce jitter.
        
        Args:
            x, y: Current finger position
            
        Returns:
            Smoothed (x, y) coordinates
        """
        self.smoothing_buffer.append((x, y))
        
        # Keep buffer size limited
        if len(self.smoothing_buffer) > self.buffer_size:
            self.smoothing_buffer.pop(0)
        
        # Calculate average position
        if len(self.smoothing_buffer) > 0:
            avg_x = int(sum(p[0] for p in self.smoothing_buffer) / len(self.smoothing_buffer))
            avg_y = int(sum(p[1] for p in self.smoothing_buffer) / len(self.smoothing_buffer))
            return avg_x, avg_y
        
        return x, y

    def detectGesture(self, fingers):
        """
        Detect specific gestures with debouncing.
        
        Args:
            fingers: List of finger states from fingersUp()
            
        Returns:
            Gesture name: 'draw', 'select', 'erase', 'palm_erase', or 'idle'
        """
        if len(fingers) == 0:
            return 'idle'
        
        gesture = 'idle'
        
        # Drawing gesture: Only index finger up
        if fingers[1] == 1 and fingers[2] == 0 and fingers[3] == 0 and fingers[4] == 0:
            gesture = 'draw'
        
        # Selection gesture: Index and middle fingers up
        elif fingers[1] == 1 and fingers[2] == 1 and sum(fingers) < 4:
            gesture = 'select'
        
        # Palm erase gesture: All or most fingers up (4+)
        elif sum(fingers) >= 4:
            gesture = 'palm_erase'
        
        # Fist gesture: All fingers down
        elif sum(fingers) == 0 or sum(fingers) == 1:
            gesture = 'idle'
        
        # Apply debouncing
        if gesture == self.last_gesture:
            self.gesture_stable_frames += 1
        else:
            self.gesture_stable_frames = 0
            self.last_gesture = gesture
        
        # Return gesture only if stable for threshold frames
        if self.gesture_stable_frames >= self.gesture_threshold:
            return gesture
        else:
            return 'idle'

    def findDistance(self, p1, p2, img=None, draw=True):
        """
        Calculate distance between two landmarks.
        
        Args:
            p1, p2: Landmark IDs
            img: Image to draw on (optional)
            draw: Whether to draw the line
            
        Returns:
            Distance, image, [x1, y1, x2, y2, cx, cy]
        """
        if len(self.lmList) == 0:
            return 0, img, []
        
        x1, y1 = self.lmList[p1][1], self.lmList[p1][2]
        x2, y2 = self.lmList[p2][1], self.lmList[p2][2]
        cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
        
        if img is not None and draw:
            cv2.circle(img, (x1, y1), 10, (255, 0, 255), cv2.FILLED)
            cv2.circle(img, (x2, y2), 10, (255, 0, 255), cv2.FILLED)
            cv2.line(img, (x1, y1), (x2, y2), (255, 0, 255), 3)
            cv2.circle(img, (cx, cy), 8, (255, 0, 255), cv2.FILLED)
        
        length = math.hypot(x2 - x1, y2 - y1)
        
        return length, img, [x1, y1, x2, y2, cx, cy]

    def getFPS(self, img, pos=(10, 70)):
        """
        Calculate and display FPS on image.
        
        Args:
            img: Image to draw FPS on
            pos: Position tuple (x, y)
            
        Returns:
            FPS value
        """
        self.cTime = time.time()
        fps = 1 / (self.cTime - self.pTime) if (self.cTime - self.pTime) > 0 else 0
        self.pTime = self.cTime
        
        cv2.putText(img, f'FPS: {int(fps)}', pos, 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        return fps


def main():
    """
    Test function to demonstrate hand tracking capabilities.
    """
    cap = cv2.VideoCapture(0)
    cap.set(3, 1280)
    cap.set(4, 720)
    
    detector = HandDetector(detectionCon=0.7, maxHands=2)
    
    print("Hand Tracking Module Test")
    print("Press 'q' to quit")
    
    while True:
        success, img = cap.read()
        if not success:
            break
        
        img = cv2.flip(img, 1)
        
        # Find hands
        img = detector.findHands(img, drawStyle='detailed')
        lmList = detector.findPosition(img, draw=False)
        
        # Detect gestures
        if len(lmList) != 0:
            fingers = detector.fingersUp()
            gesture = detector.detectGesture(fingers)
            
            # Display gesture info
            cv2.putText(img, f'Gesture: {gesture}', (10, 120), 
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 0), 2)
            cv2.putText(img, f'Fingers: {fingers}', (10, 160), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
        
        # Show FPS
        detector.getFPS(img)
        
        cv2.imshow("Hand Tracking Test", img)
        
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    
    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()

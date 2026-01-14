# Fix for MediaPipe/Protobuf crash on some systems
import os
os.environ["PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION"] = "python"

import cv2
import numpy as np
import time
import os
import HandTrackingModule_New as htm

#######################
brushThickness = 15
eraserThickness = 100
#######################

# Global variables for drawing
xp, yp = 0, 0
imgCanvas = np.zeros((720, 1280, 3), np.uint8)

def main():
    global xp, yp, imgCanvas
    
    # Initialize Websam
    cap = cv2.VideoCapture(0)
    cap.set(3, 1280)
    cap.set(4, 720)

    detector = htm.HandDetector(detectionCon=0.7)
    
    # Default draw color (Pink)
    drawColor = (255, 0, 255)

    while True:
        # Import image
        success, img = cap.read()
        if not success:
            print("Failed to read from camera")
            break
            
        img = cv2.flip(img, 1) # Mirror the image

        # Draw UI Header
        # Eraser
        cv2.rectangle(img, (1100, 10), (1250, 100), (0, 0, 0), cv2.FILLED)
        cv2.putText(img, "Eraser", (1120, 65), cv2.FONT_HERSHEY_PLAIN, 2, (255, 255, 255), 2)
        cv2.rectangle(img, (1100, 10), (1250, 100), (255, 255, 255), 2) # Border

        # Blue
        cv2.rectangle(img, (850, 10), (1000, 100), (255, 0, 0), cv2.FILLED)
        if drawColor == (255, 0, 0): cv2.rectangle(img, (850, 10), (1000, 100), (255, 255, 255), 5)

        # Green
        cv2.rectangle(img, (600, 10), (750, 100), (0, 255, 0), cv2.FILLED)
        if drawColor == (0, 255, 0): cv2.rectangle(img, (600, 10), (750, 100), (255, 255, 255), 5)

        # Red / Pink
        cv2.rectangle(img, (350, 10), (500, 100), (255, 0, 255), cv2.FILLED)
        if drawColor == (255, 0, 255): cv2.rectangle(img, (350, 10), (500, 100), (255, 255, 255), 5)


        # Find Hand Landmarks
        img = detector.findHands(img)
        lmList = detector.findPosition(img, draw=False)

        if len(lmList) != 0:
            # tip of index and middle fingers
            x1, y1 = lmList[8][1:]
            x2, y2 = lmList[12][1:]

            # Check which fingers are up
            fingers = detector.fingersUp()
            # fingers array: [Thumb, Index, Middle, Ring, Pinky]

            # Selection Mode - Two fingers up (Index and Middle)
            if fingers[1] and fingers[2] and sum(fingers) < 4:
                xp, yp = 0, 0 # Reset drawing history
                
                # Show clicking cursor
                cv2.rectangle(img, (x1, y1 - 25), (x2, y2 + 25), drawColor, cv2.FILLED)

                # Check for clicks
                if y1 < 125: # In header area
                    if 350 < x1 < 500: # Pink
                        drawColor = (255, 0, 255)
                    elif 600 < x1 < 750: # Green
                        drawColor = (0, 255, 0)
                    elif 850 < x1 < 1000: # Blue
                        drawColor = (255, 0, 0)
                    elif 1100 < x1 < 1250: # Eraser
                        drawColor = (0, 0, 0)

            # Drawing Mode - Index finger up and Middle finger down
            elif fingers[1] and not fingers[2]:
                cv2.circle(img, (x1, y1), 15, drawColor, cv2.FILLED)
                
                if xp == 0 and yp == 0:
                    xp, yp = x1, y1

                if drawColor == (0, 0, 0):
                    cv2.line(img, (xp, yp), (x1, y1), drawColor, eraserThickness)
                    cv2.line(imgCanvas, (xp, yp), (x1, y1), drawColor, eraserThickness)
                else:
                    cv2.line(img, (xp, yp), (x1, y1), drawColor, brushThickness)
                    cv2.line(imgCanvas, (xp, yp), (x1, y1), drawColor, brushThickness)

                xp, yp = x1, y1
            
            # Open Palm - Eraser Mode (All fingers up or at least 4)
            elif sum(fingers) >= 4:
                # Use the Center of the palm or average of fingers? 
                # Let's use landmark 9 (Middle MCP) or 0 (Wrist) or just the average of tips.
                # Usually standard eraser tool is fine, but let's make it a large eraser following the hand center.
                # Landmark 9 is a stable center point.
                # But to be intuitive with "wiping", users might use their hand.
                # Let's switch to Eraser tool temporarily.
                
                # We can use the position of the Index finger tip for consistency or the palm center.
                # Let's use Index tip (x1, y1) but force color to black and thickness to large.
                
                cv2.circle(img, (x1, y1), eraserThickness, (0,0,0), cv2.FILLED) # Visual indicator
                cv2.putText(img, "Eraser Active", (x1+20, y1+20), cv2.FONT_HERSHEY_PLAIN, 1, (0,0,0), 1)

                if xp == 0 and yp == 0:
                    xp, yp = x1, y1
                
                cv2.line(img, (xp, yp), (x1, y1), (0, 0, 0), eraserThickness)
                cv2.line(imgCanvas, (xp, yp), (x1, y1), (0, 0, 0), eraserThickness)
                
                # Note: We do NOT change the global 'drawColor' state here, 
                # so when they go back to 1 finger, it resumes previous color.
                # Unless we want to permanently switch. Let's keep it temporary for the gesture.
                
                xp, yp = x1, y1

            else:
                 # If not drawing mode, reset xp, yp so lines don't jump
                 xp, yp = 0, 0

        # Merging the two images
        # 1. Convert canvas to gray
        imgGray = cv2.cvtColor(imgCanvas, cv2.COLOR_BGR2GRAY)
        
        # 2. Threshold the gray image to create a mask (inverse)
        # Any color drawn will be > 0. Background is 0.
        _, imgInv = cv2.threshold(imgGray, 50, 255, cv2.THRESH_BINARY_INV)
        
        # 3. Use bitwise_and to cut out the drawing area from the original image (make it black)
        # Convert inv back to BGR for bitwise
        imgInv = cv2.cvtColor(imgInv,cv2.COLOR_GRAY2BGR)
        
        # Cut the drawing shape out of the main image
        img = cv2.bitwise_and(img, imgInv)
        
        # 4. Use bitwise_or to add the color drawing from canvas to the image
        img = cv2.bitwise_or(img, imgCanvas)


        # Add instructions text
        cv2.putText(img, "Index: Draw | Index+Middle: Select/Hover | Palm: Stop", (10, 700), cv2.FONT_HERSHEY_PLAIN, 1.5, (200, 200, 200), 2)
        
        cv2.imshow("Virtual Painter", img)
        # cv2.imshow("Canvas", imgCanvas)
        # cv2.imshow("Inv", imgInv)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()

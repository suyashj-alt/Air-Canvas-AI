import cv2
import numpy as np
import HandTrackingModule as htm
import math
from collections import deque

class VideoCamera(object):
    def __init__(self):
        self.cap = cv2.VideoCapture(0)
        self.cap.set(3, 640) 
        self.cap.set(4, 480) 
        self.detector = htm.HandDetector(detectionCon=0.75) 
        
        # Canvas & Tools
        self.imgCanvas = np.zeros((480, 640, 3), np.uint8)
        self.xp, self.yp = 0, 0
        self.brushThickness = 10
        self.eraserThickness = 40
        self.drawColor = (255, 0, 255) # Default Purple
        self.mode = "Waiting..."
        
        # --- FEATURE STATES ---
        self.rainbowMode = False
        self.hue = 0 
        
        self.stampMode = False
        self.readyToStamp = True # Fix: prevents continuous stamping
        
        self.artActive = False
        self.currentArt = "NONE" # Options: STAR, FLOWER, TREE
        
        # --- SHAKE DETECTION ---
        self.recent_x = deque(maxlen=10)
        self.shake_threshold = 300

    def __del__(self):
        self.cap.release()

    # --- ART TEMPLATE ENGINE ---
    def draw_art_overlay(self, img):
        if self.currentArt == "STAR":
            center = (320, 240)
            points = []
            angle = -np.pi / 2
            for i in range(10):
                r = 100 if i % 2 == 0 else 50
                x = int(center[0] + r * np.cos(angle))
                y = int(center[1] + r * np.sin(angle))
                points.append((x, y))
                angle += np.pi / 5
            for i in range(len(points)):
                cv2.line(img, points[i], points[(i + 1) % len(points)], (0, 0, 0), 4)
            cv2.putText(img, "COLOR THE STAR!", (220, 400), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,255), 2)

        elif self.currentArt == "FLOWER":
            center = (320, 240)
            cv2.circle(img, center, 30, (0, 0, 0), 3)
            offsets = [(0, -60), (0, 60), (-60, 0), (60, 0)]
            for dx, dy in offsets:
                cv2.circle(img, (center[0]+dx, center[1]+dy), 40, (0, 0, 0), 3)
            cv2.putText(img, "COLOR THE FLOWER!", (200, 400), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,0,255), 2)

        elif self.currentArt == "TREE":
            cv2.rectangle(img, (290, 300), (350, 400), (0, 0, 0), 3)
            pts = np.array([[200, 300], [440, 300], [320, 100]], np.int32).reshape((-1, 1, 2))
            cv2.polylines(img, [pts], True, (0, 0, 0), 3)
            cv2.putText(img, "COLOR THE TREE!", (220, 430), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,0), 2)

    def get_frame(self):
        success, img = self.cap.read()
        if not success: return None
        img = cv2.flip(img, 1)

        # 1. Rainbow Logic
        if self.rainbowMode:
            self.hue = (self.hue + 1) % 180
            c = np.uint8([[[self.hue, 255, 255]]])
            bgr = cv2.cvtColor(c, cv2.COLOR_HSV2BGR)[0][0]
            self.drawColor = (int(bgr[0]), int(bgr[1]), int(bgr[2]))

        img = self.detector.findHands(img)
        lmList = self.detector.findPosition(img, draw=False)

        if len(lmList) != 0:
            x1, y1 = lmList[8][1:]   # Index
            x2, y2 = lmList[12][1:]  # Middle
            x_thumb, y_thumb = lmList[4][1:] # Thumb
            
            # 2. Shake-to-Clear Logic
            self.recent_x.append(lmList[0][1]) 
            if len(self.recent_x) == 10:
                if max(self.recent_x) - min(self.recent_x) > self.shake_threshold:
                    self.imgCanvas = np.zeros((480, 640, 3), np.uint8)
                    self.mode = "CLEARED!"
                    self.artActive = False # Reset Art
                    self.currentArt = "NONE"
                    self.recent_x.clear()

            fingers = self.detector.fingersUp()

            # --- A. SELECTION MODE (Index + Middle) ---
            if fingers[1] and fingers[2]:
                self.mode = "SELECTING"
                self.xp, self.yp = 0, 0
                cv2.rectangle(img, (x1, y1 - 25), (x2, y2 + 25), self.drawColor, cv2.FILLED)
                
                if y1 < 65: # Header Click
                    # Reset special modes unless selected
                    if not (270 < x1 < 340): self.rainbowMode = False
                    if not (360 < x1 < 430): self.stampMode = False
                    
                    if 0 < x1 < 80: self.drawColor = (255, 0, 255)   # Purple
                    elif 90 < x1 < 170: self.drawColor = (255, 0, 0) # Blue
                    elif 180 < x1 < 260: self.drawColor = (0, 255, 0)# Green
                    
                    elif 270 < x1 < 350: self.rainbowMode = True     # RAINBOW
                    elif 360 < x1 < 440: self.stampMode = True       # STAMP
                    
                    elif 450 < x1 < 530:                             # ART CYCLE
                        self.artActive = True
                        self.imgCanvas = np.zeros((480, 640, 3), np.uint8)
                        if self.currentArt == "NONE": self.currentArt = "STAR"
                        elif self.currentArt == "STAR": self.currentArt = "FLOWER"
                        elif self.currentArt == "FLOWER": self.currentArt = "TREE"
                        elif self.currentArt == "TREE": 
                            self.currentArt = "NONE"
                            self.artActive = False
                        
                    elif 540 < x1 < 640: self.drawColor = (0, 0, 0)  # Eraser

            # --- B. PINCH GESTURES (Index + Thumb) ---
            elif fingers[1] and not fingers[2] and fingers[0]:
                length = math.hypot(x1 - x_thumb, y1 - y_thumb)
                
                if self.stampMode:
                    self.mode = "STAMPING"
                    # Only stamp if fingers are very close
                    if length < 30:
                        if self.readyToStamp:
                            cx, cy = (x1 + x_thumb) // 2, (y1 + y_thumb) // 2
                            # Draw Yellow Diamond
                            pts = np.array([[cx, cy-15], [cx+15, cy], [cx, cy+15], [cx-15, cy]], np.int32)
                            cv2.fillPoly(self.imgCanvas, [pts], (0, 255, 255))
                            self.readyToStamp = False # Lock
                    elif length > 60:
                        self.readyToStamp = True # Unlock

                else:
                    self.mode = "RESIZING"
                    target_thickness = int(np.interp(length, [20, 100], [5, 50]))
                    if self.drawColor == (0, 0, 0): self.eraserThickness = target_thickness
                    else: self.brushThickness = target_thickness
                    
                    cx, cy = (x1 + x_thumb) // 2, (y1 + y_thumb) // 2
                    cv2.circle(img, (cx, cy), target_thickness // 2, self.drawColor, cv2.FILLED)

            # --- C. DRAWING MODE (Index Only) ---
            elif fingers[1] and not fingers[2] and not fingers[0]:
                self.mode = "DRAWING"
                if self.xp == 0 and self.yp == 0: self.xp, self.yp = x1, y1

                if self.drawColor == (0, 0, 0):
                    cv2.line(img, (self.xp, self.yp), (x1, y1), self.drawColor, self.eraserThickness)
                    cv2.line(self.imgCanvas, (self.xp, self.yp), (x1, y1), self.drawColor, self.eraserThickness)
                else:
                    cv2.line(img, (self.xp, self.yp), (x1, y1), self.drawColor, self.brushThickness)
                    cv2.line(self.imgCanvas, (self.xp, self.yp), (x1, y1), self.drawColor, self.brushThickness)
                self.xp, self.yp = x1, y1
            else:
                self.xp, self.yp = 0, 0

        # --- MERGING & UI ---
        imgGray = cv2.cvtColor(self.imgCanvas, cv2.COLOR_BGR2GRAY)
        _, imgInv = cv2.threshold(imgGray, 50, 255, cv2.THRESH_BINARY_INV)
        imgInv = cv2.cvtColor(imgInv, cv2.COLOR_GRAY2BGR)
        try:
            img = cv2.bitwise_and(img, imgInv)
            img = cv2.bitwise_or(img, self.imgCanvas)
        except: pass

        if self.artActive:
            self.draw_art_overlay(img)

        # Draw Header UI
        cv2.rectangle(img, (0, 0), (640, 65), (30, 30, 30), cv2.FILLED) 
        
        # Color Buttons
        cv2.rectangle(img, (10, 5), (80, 60), (255, 0, 255), cv2.FILLED) # Purple
        cv2.rectangle(img, (90, 5), (170, 60), (255, 0, 0), cv2.FILLED)  # Blue
        cv2.rectangle(img, (180, 5), (260, 60), (0, 255, 0), cv2.FILLED) # Green
        
        # Feature Buttons
        cv2.rectangle(img, (270, 5), (350, 60), (0, 255, 255), cv2.FILLED) # Rainbow
        cv2.putText(img, "RNBW", (280, 40), cv2.FONT_HERSHEY_PLAIN, 1.5, (0,0,0), 2)
        
        cv2.rectangle(img, (360, 5), (440, 60), (255, 255, 255), cv2.FILLED) # Stamp
        cv2.putText(img, "STMP", (370, 40), cv2.FONT_HERSHEY_PLAIN, 1.5, (0,0,0), 2)
        
        cv2.rectangle(img, (450, 5), (530, 60), (0, 165, 255), cv2.FILLED) # Art
        cv2.putText(img, "ART", (465, 40), cv2.FONT_HERSHEY_PLAIN, 1.5, (255,255,255), 2)
        
        cv2.rectangle(img, (540, 5), (630, 60), (0, 0, 0), cv2.FILLED)     # Eraser
        cv2.putText(img, "X", (575, 40), cv2.FONT_HERSHEY_PLAIN, 2, (255, 255, 255), 2)
        
        cv2.putText(img, f"MODE: {self.mode}", (10, 470), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)

        ret, jpeg = cv2.imencode('.jpg', img, [cv2.IMWRITE_JPEG_QUALITY, 85])
        return jpeg.tobytes()
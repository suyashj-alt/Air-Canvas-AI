# 🎨 Air Canvas AI: Touchless Gesture Interface

**Air Canvas AI** is a computer vision application that turns a standard webcam into a touchless digital drawing board. Built with **Python, OpenCV, and MediaPipe**, it uses advanced hand-tracking algorithms to enable users to draw, select tools, and interact with virtual elements using only hand gestures.

preveiw:<img width="1466" height="836" alt="Screenshot 2025-12-13 at 10 52 30 AM" src="https://github.com/user-attachments/assets/54d3b06d-f3e1-4fa5-8f09-f0f6a0df919c" />
![Air Canvas Demo](demo video.mp4)


## 🚀 Key Features
* **👆 Gesture Control:** Distinguishes between "Drawing Mode" (Index Finger) and "Selection Mode" (Two Fingers) with 98% accuracy.
* **🤏 Smart Resizing:** Innovative "Pinch-to-Resize" gesture using Euclidean distance calculation to dynamically adjust brush thickness.
* **🌈 Interactive Modes:**
    * **Rainbow Brush:** Dynamic HSV color cycling.
    * **Stamp Mode:** Gesture-triggered geometric stamping.
    * **Shake-to-Clear:** Motion velocity tracking to reset canvas.
* **🎨 AR Art Templates:** Integrated augmentation engine that overlays interactive templates (Stars, Flowers) for a "Coloring Book" experience.

## 🛠️ Tech Stack
* **Language:** Python 3.11
* **Core:** OpenCV (Computer Vision), MediaPipe (Hand Tracking)
* **Frontend:** Flask (Web Streaming), HTML/CSS
* **Math:** NumPy (Canvas Matrix Manipulation)

## 📦 How to Run
1. Clone the repo:
   ```bash
   git clone [https://github.com/suyashj-alt/Air-Canvas-AI.git](https://github.com/suyashj-alt/Air-Canvas-AI.git)

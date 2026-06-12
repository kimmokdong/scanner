import cv2
import time

print("Opening camera 1 (ManyCam Virtual Webcam)...")
cap = cv2.VideoCapture(1)

if not cap.isOpened():
    print("Failed to open camera 1. Trying 0...")
    cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("No camera found.")
    exit()

time.sleep(2) # Wait for camera to warm up
ret, frame = cap.read()

if ret:
    h, w, c = frame.shape
    print(f"Captured frame size: {w}x{h}")
    cv2.imwrite("test_raw_grab.jpg", frame)
    print("Saved test_raw_grab.jpg")
else:
    print("Failed to grab frame.")

cap.release()

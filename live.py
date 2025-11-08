import cv2
import numpy as np
from ultralytics import YOLO
import sys # exit() சரியாக வேலை செய்ய இதைச் சேர்க்கவும்

# --- [FIX] Try-Except block to handle model loading errors ---
try:
    # Load the YOLOv8 model (உங்கள் 'best.pt' ஃபைலை லோட் செய்கிறது)
    model = YOLO("best.pt")
except Exception as e:
    print(f"Error loading model: best.pt. Make sure the file exists and is not corrupted. Error: {e}")
    sys.exit() # மாடல் லோட் ஆகவில்லை என்றால் வெளியேறவும்

# --- [FIX] கேமராவைத் திறக்கும் பகுதி (Camera Opening Section) ---
# பல லேப்டாப்களில் விண்டோஸ் (Windows) பிழையைத் தவிர்க்கும் CAP_DSHOW முறையைப் பயன்படுத்தவும்.
cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)

# 0-ல் திறக்கவில்லை என்றால், 1-ல் முயற்சிக்கவும்
if not cap.isOpened():
    print("Warning: கேமரா இன்டெக்ஸ் 0-வில் திறக்க முடியவில்லை. 1-இல் முயற்சி செய்கிறோம்.")
    cap = cv2.VideoCapture(1, cv2.CAP_DSHOW)

# 1-லும் திறக்கவில்லை என்றால், பிழையை அச்சிட்டு வெளியேறவும்
if not cap.isOpened():
    print("Error: கேமரா-வை திறக்க முடியவில்லை. வேறொரு அப்ளிகேஷன் கேமராவை பயன்படுத்துகிறதா என சரிபார்க்கவும்.")
    sys.exit()

# கேமராவின் அளவு விவரங்களைப் பெறவும்
width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

print("Camera is opened successfully. Starting live detection...")

# === முக்கிய லூப் (Main Loop) ===
while True:
    # Read a frame from the camera
    ret, frame = cap.read()
    
    if not ret:
        print("Error: கேமராவில் இருந்து ஃபிரேமை படிக்க முடியவில்லை. லூப்பை நிறுத்துகிறது.")
        break

    # Perform object detection on the frame
    # verbose=False: டெர்மினலில் கண்டறிதல் விவரங்கள் அச்சிடப்படுவதைத் தவிர்க்கிறது.
    results = model.predict(frame, verbose=False)

    # Draw the detection results on the frame (பாக்ஸ் வரையும் பகுதி)
    if results and results[0].boxes:
        for box in results[0].boxes:
            # Get coordinates, label, and confidence
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            # Check if class ID exists before accessing names
            if int(box.cls[0]) < len(results[0].names):
                label = results[0].names[int(box.cls[0])]
                confidence = round(box.conf[0].item(), 2)
            else:
                label = "Unknown"
                confidence = round(box.conf[0].item(), 2)
            
            # Draw the bounding box (Green color)
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            
            # Draw the label and confidence text
            cv2.putText(frame, f"{label} {confidence}", (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
        
    # விண்டோவை திரையில் காண்பிக்கும் வரி
    cv2.imshow("FARM-TO-MARKET AI LIVE", frame)  
    
    # 'q' கீ-யை அழுத்தினால் விண்டோவை மூடும் வரி (1ms காத்திருப்பு)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# === சுத்தம் செய்யும் பகுதி (Cleanup) ===
cap.release()
cv2.destroyAllWindows()

print("\nCamera stopped and windows closed successfully.")
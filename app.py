import cv2
import time
import os
import threading
import json
from datetime import datetime
from fastapi import FastAPI, Response
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

# Import local modules
from face_detector import FaceDetector
from face_recognizer_module import FaceRecognizerSystem
from attendance_manager import AttendanceManager
from hand_detector import HandDetector

app = FastAPI()

# Enable CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration
CAMERA_INDEX = 0
VISITOR_LOG_DIR = "visitor_log"
DATASET_DIR = "faces_dataset"

class GlobalState:
    def __init__(self):
        self.frame = None
        self.is_running = True
        self.face_info = {"count": 0, "name": "Scanning..."}
        self.hand_info = {"count": 0, "fingers": [0,0,0,0,0], "total": 0}
        self.stats = {}
        self.mode = "face" # Options: "face", "hand", "both"
        self.lock = threading.Lock()
        
        # Enrollment state
        self.collecting_data = False
        self.collection_name = ""
        self.collection_count = 0
        self.collection_limit = 5

state = GlobalState()

# Initialize AI Modules
face_detector = FaceDetector(min_detection_con=0.6)
hand_detector = HandDetector(detection_con=0.7, max_hands=1)
recog_system = FaceRecognizerSystem()
attendance_manager = AttendanceManager()

def get_next_auto_name():
    existing_folders = os.listdir(DATASET_DIR)
    max_id = 0
    for folder in existing_folders:
        if folder.startswith("Person_"):
            try:
                pid = int(folder.split("_")[1])
                if pid > max_id: max_id = pid
            except: pass
    return f"Person_{max_id + 1}"

def video_worker():
    global state
    print(f"Starting video worker with camera index {CAMERA_INDEX}...")
    cap = cv2.VideoCapture(CAMERA_INDEX)
    if not cap.isOpened():
        print(f"ERROR: Could not open camera with index {CAMERA_INDEX}")
    else:
        print("Camera opened successfully.")
        
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    
    face_persistence = 0
    unknown_face_persistence = 0
    frame_count = 0
    
    while state.is_running:
        success, img = cap.read()
        if not success:
            if frame_count == 0:
                print("FAILED to capture initial frame. Retrying...")
            time.sleep(0.1)
            continue
            
        if frame_count == 0:
            print("Successfully captured first frame.")
        frame_count += 1
        if frame_count % 100 == 0:
            print(f"Processed {frame_count} frames...")
            
        img = cv2.flip(img, 1)
        raw_img = img.copy()
        
        # 1. Hand & Finger Detection
        fingers = [0,0,0,0,0]
        total_fingers = 0
        lm_list = []
        
        if state.mode in ["hand", "both"]:
            img = hand_detector.find_hands(img, draw=True)
            lm_list, _ = hand_detector.find_position(img, draw=False)
            
            if lm_list:
                hand_label, _ = hand_detector.get_handedness()
                fingers = hand_detector.fingers_up(hand_label)
                total_fingers = fingers.count(1)
                cv2.putText(img, f"Fingers: {total_fingers}", (img.shape[1]-250, 60), 
                            cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 0, 255), 3)

        # 2. Face Detection & Recognition
        faces = []
        current_face_name = "Scanning..."
        
        if state.mode in ["face", "both"]:
            img, faces = face_detector.find_faces(img, draw=False)
            
            if faces:
                face_persistence += 1
                for face in faces:
                    id, score, bbox = face
                    x, y, w, h = bbox
                    if w < 50 or h < 50: continue
                    
                    face_img = raw_img[y:y+h, x:x+w]
                    if face_img.size == 0: continue
                    
                    # Enrollment or Prediction
                    if state.collecting_data and state.collection_count < state.collection_limit:
                        recog_system.save_face(face_img, state.collection_name)
                        state.collection_count += 1
                        if state.collection_count >= state.collection_limit:
                            state.collecting_data = False
                            recog_system.train()
                    else:
                        name, conf = recog_system.predict(face_img)
                        face_detector.fancy_draw(img, bbox)
                        
                        if name != "Unknown":
                            current_face_name = name
                            unknown_face_persistence = 0
                            attendance_manager.track(name, bbox, img.shape[1])
                            
                            if face_persistence > 20:
                                # Save log if consistent sighting
                                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                                path = os.path.join(VISITOR_LOG_DIR, f"{timestamp}_{name}.jpg")
                                if not os.path.exists(path):
                                    log_img = raw_img.copy()
                                    cv2.rectangle(log_img, (x, y), (x+w, y+h), (0, 255, 0), 2)
                                    cv2.putText(log_img, name, (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
                                    cv2.imwrite(path, log_img)
                        else:
                            unknown_face_persistence += 1
                            if unknown_face_persistence > 40:
                                state.collection_name = get_next_auto_name()
                                state.collecting_data = True
                                state.collection_count = 0
                    
                    color = (0, 255, 0) if name != "Unknown" else (0, 0, 255)
                    cv2.putText(img, name, (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)
            else:
                face_persistence = 0
                unknown_face_persistence = 0
            
        with state.lock:
            state.frame = img
            state.face_info = {"count": len(faces), "name": current_face_name}
            state.hand_info = {"count": 1 if lm_list else 0, "fingers": fingers, "total": total_fingers}
            state.stats = attendance_manager.daily_stats
            
    cap.release()

# Start Worker
threading.Thread(target=video_worker, daemon=True).start()

@app.get("/video_feed")
async def video_feed():
    def generate():
        while True:
            if state.frame is not None:
                with state.lock:
                    ret, buffer = cv2.imencode('.jpg', state.frame)
                if ret:
                    yield (b'--frame\r\n'
                           b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            time.sleep(0.03)
    return StreamingResponse(generate(), media_type="multipart/x-mixed-replace; boundary=frame")

class ModeUpdate(BaseModel):
    mode: str

@app.post("/api/mode")
async def update_mode(data: ModeUpdate):
    if data.mode in ["face", "hand", "both"]:
        with state.lock:
            state.mode = data.mode
        return {"status": "success", "mode": state.mode}
    return {"status": "error", "message": "Invalid mode"}

@app.get("/api/status")
async def get_status():
    return {
        "face": state.face_info,
        "hand": state.hand_info,
        "stats": state.stats,
        "mode": state.mode
    }

@app.get("/api/logs")
async def get_logs():
    logs = []
    if os.path.exists(VISITOR_LOG_DIR):
        files = sorted(os.listdir(VISITOR_LOG_DIR), reverse=True)[:15]
        for f in files:
            parts = f.replace(".jpg", "").split("_")
            if len(parts) >= 3:
                logs.append({
                    "id": f,
                    "time": f"{parts[1][:2]}:{parts[1][2:4]}",
                    "name": "_".join(parts[2:]),
                    "url": f"/logs/{f}"
                })
    return logs

if not os.path.exists(VISITOR_LOG_DIR): os.makedirs(VISITOR_LOG_DIR)
app.mount("/logs", StaticFiles(directory=VISITOR_LOG_DIR), name="logs")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

import threading
import time

import cv2
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from hand_detector import HandDetector

CAMERA_INDEX = 0
MAX_HANDS = 10

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class State:
    def __init__(self):
        self.frame = None
        self.is_running = True
        self.hands = []
        self.total = 0
        self.lock = threading.Lock()


state = State()
detector = HandDetector(max_hands=MAX_HANDS, detection_con=0.7)


def video_worker():
    cap = cv2.VideoCapture(CAMERA_INDEX)
    if not cap.isOpened():
        print(f"ERROR: Could not open camera with index {CAMERA_INDEX}")
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

    while state.is_running:
        success, img = cap.read()
        if not success:
            time.sleep(0.1)
            continue

        img = cv2.flip(img, 1)
        detected = detector.process(img, draw=True)

        hands = [{"id": hd["id"], "label": hd["label"], "fingers": hd["fingers"], "total": hd["total"]}
                 for hd in detected]
        total = sum(hd["total"] for hd in hands)

        cv2.putText(img, f"Hands: {len(hands)}  Fingers: {total}", (30, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.4, (255, 0, 255), 4)

        with state.lock:
            state.frame = img
            state.hands = hands
            state.total = total

    cap.release()


threading.Thread(target=video_worker, daemon=True).start()


@app.get("/video_feed")
async def video_feed():
    def generate():
        while True:
            if state.frame is not None:
                with state.lock:
                    ok, buffer = cv2.imencode(".jpg", state.frame)
                if ok:
                    yield (b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + buffer.tobytes() + b"\r\n")
            time.sleep(0.03)

    return StreamingResponse(generate(), media_type="multipart/x-mixed-replace; boundary=frame")


@app.get("/api/status")
async def get_status():
    with state.lock:
        return {"hands": state.hands, "hand_count": len(state.hands), "total": state.total, "max_hands": MAX_HANDS}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)

import math

import cv2
import mediapipe as mp

TIP_IDS = [4, 8, 12, 16, 20]
FINGER_NAMES = ["Thumb", "Index", "Middle", "Ring", "Pinky"]


def _dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


class HandDetector:
    """Detects every hand in the frame (up to `max_hands`) with MediaPipe and counts raised fingers per hand."""

    def __init__(self, max_hands=10, detection_con=0.7, track_con=0.5):
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=max_hands,
            min_detection_confidence=detection_con,
            min_tracking_confidence=track_con,
        )
        self.mp_draw = mp.solutions.drawing_utils

    @staticmethod
    def fingers_up(pts):
        """
        Returns [thumb, index, middle, ring, pinky] as 0/1.
        Uses distances instead of x/y comparisons, so it works for either
        hand and for tilted or rotated hands.
        """
        wrist = pts[0]
        pinky_mcp = pts[17]
        fingers = []

        # Thumb: extended when its tip is farther from the pinky knuckle than its IP joint.
        fingers.append(1 if _dist(pts[4], pinky_mcp) > _dist(pts[3], pinky_mcp) * 1.1 else 0)

        # Other fingers: extended when the tip is farther from the wrist than the PIP joint.
        for tip in TIP_IDS[1:]:
            fingers.append(1 if _dist(pts[tip], wrist) > _dist(pts[tip - 2], wrist) else 0)
        return fingers

    def process(self, img, draw=True):
        """
        Finds hands in a BGR image (already mirrored for selfie view).
        Returns a list of {"id", "label", "fingers", "total", "bbox"} dicts, one per hand, sorted left to right.
        """
        h, w = img.shape[:2]
        results = self.hands.process(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
        hands = []

        if not results.multi_hand_landmarks:
            return hands

        for hand_lms, handedness in zip(results.multi_hand_landmarks, results.multi_handedness):
            pts = [(int(lm.x * w), int(lm.y * h)) for lm in hand_lms.landmark]
            label = handedness.classification[0].label  # "Left" / "Right"
            fingers = self.fingers_up(pts)
            total = sum(fingers)

            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            bbox = (min(xs), min(ys), max(xs), max(ys))

            hands.append({"label": label, "fingers": fingers, "total": total, "bbox": bbox, "lms": hand_lms})

        # Number hands left-to-right across the screen so IDs are stable and readable.
        hands.sort(key=lambda hd: hd["bbox"][0])
        for i, hand in enumerate(hands, start=1):
            hand["id"] = i
            lms = hand.pop("lms")
            if draw:
                self.mp_draw.draw_landmarks(img, lms, self.mp_hands.HAND_CONNECTIONS)
                x1, y1, x2, y2 = hand["bbox"]
                cv2.rectangle(img, (x1 - 20, y1 - 20), (x2 + 20, y2 + 20), (241, 102, 99), 2)
                cv2.putText(img, f"#{i} {hand['label'][0]}: {hand['total']}", (x1 - 20, y1 - 30),
                            cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 0, 255), 2)

        return hands

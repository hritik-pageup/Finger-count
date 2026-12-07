import cv2
import mediapipe as mp
import math

class HandDetector:
    """
    Finds Hands using the mediapipe library. Exports the landmarks
    in pixel format. Adds extra functionalities like finding how
    many fingers are up or the distance between two fingers. Also
    provides bounding box info.
    """

    def __init__(self, mode=False, max_hands=2, detection_con=0.5, track_con=0.5):
        self.mode = mode
        self.max_hands = max_hands
        self.detection_con = detection_con
        self.track_con = track_con

        self.mpHands = mp.solutions.hands
        self.hands = self.mpHands.Hands(
            static_image_mode=self.mode,
            max_num_hands=self.max_hands,
            min_detection_confidence=self.detection_con,
            min_tracking_confidence=self.track_con
        )
        self.mpDraw = mp.solutions.drawing_utils
        self.tipIds = [4, 8, 12, 16, 20]
        self.fingers = []
        self.lmList = []

    def find_hands(self, img, draw=True):
        """
        Finds hands in a BGR image.
        :param img: Image to find the hands in.
        :param draw: Flag to draw the output on the image.
        :return: Image with or without drawings
        """
        imgRGB = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        self.results = self.hands.process(imgRGB)

        if self.results.multi_hand_landmarks:
            for handLms in self.results.multi_hand_landmarks:
                if draw:
                    self.mpDraw.draw_landmarks(img, handLms, self.mpHands.HAND_CONNECTIONS)
        return img

    def find_position(self, img, hand_no=0, draw=True):
        """
        Finds landmarks of a specific hand and returns their position
        and the bounding box.
        """
        xList = []
        yList = []
        bbox = []
        self.lmList = []
        if self.results.multi_hand_landmarks:
            myHand = self.results.multi_hand_landmarks[hand_no]
            for id, lm in enumerate(myHand.landmark):
                h, w, c = img.shape
                cx, cy = int(lm.x * w), int(lm.y * h)
                xList.append(cx)
                yList.append(cy)
                self.lmList.append([id, cx, cy])
                if draw:
                    cv2.circle(img, (cx, cy), 5, (255, 0, 255), cv2.FILLED)

            xmin, xmax = min(xList), max(xList)
            ymin, ymax = min(yList), max(yList)
            bbox = xmin, ymin, xmax, ymax

            if draw:
                cv2.rectangle(img, (xmin - 20, ymin - 20), (xmax + 20, ymax + 20),
                              (0, 255, 0), 2)

        return self.lmList, bbox

    def fingers_up(self, hand_type="Right"):
        """
        Finds how many fingers are open and returns a list of length 5.
        Considers handedness (Left vs Right hand) for the thumb.
        """
        fingers = [] # [Thumb, Index, Middle, Ring, Pinky]
        
        if len(self.lmList) == 0:
            return [0, 0, 0, 0, 0]

        # Thumb
        # For Right Hand: Thumb is open if tip.x < ip.x (points to left)
        # For Left Hand: Thumb is open if tip.x > ip.x (points to right)
        # Note: MediaPipe assumes mirror image by default for selfie view? 
        # Usually: 
        # Right Hand -> Thumb on left side of hand. Open if x is SMALLER than knuckle.
        # But wait, main.py does cv2.flip(img, 1) BEFORE calling find_hands.
        # So it is a mirror image.
        
        # Adjust logic based on hand_type detection if needed, but simple relative x often works.
        # Let's use the explicit hand_type passed in which comes from get_handedness
        
        # Tip x < IP x  => Open for Right Hand?
        # Let's stick to standard logic. 
        if hand_type == "Right":
            if self.lmList[self.tipIds[0]][1] > self.lmList[self.tipIds[0] - 1][1]:
                fingers.append(1)
            else:
                fingers.append(0)
        else: # Left Hand
            if self.lmList[self.tipIds[0]][1] < self.lmList[self.tipIds[0] - 1][1]:
                fingers.append(1)
            else:
                fingers.append(0)

        # 4 Fingers
        for id in range(1, 5):
            if self.lmList[self.tipIds[id]][2] < self.lmList[self.tipIds[id] - 2][2]:
                fingers.append(1)
            else:
                fingers.append(0)

        self.fingers = fingers
        return fingers

    def get_handedness(self):
        """
        Returns the label of the detected hand (Left/Right) and score.
        """
        if not self.results.multi_hand_landmarks:
            return "None", 0.0
            
        # Assuming single hand for now as per main.py usage (find_hands returns one list structure usually but results has multi)
        # main.py does: hand_type, _ = hand_detector.get_handedness()
        
        if self.results.multi_handedness:
            # Return info for the first hand detected
            output = self.results.multi_handedness[0].classification[0]
            label = output.label
            score = output.score
            return label, score
        return "None", 0.0

    def find_distance(self, p1, p2, img, draw=True, r=15, t=3):
        """
        Finds the distance between two landmarks based on their
        index numbers.
        """
        x1, y1 = self.lmList[p1][1:]
        x2, y2 = self.lmList[p2][1:]
        cx, cy = (x1 + x2) // 2, (y1 + y2) // 2

        if draw:
            cv2.line(img, (x1, y1), (x2, y2), (255, 0, 255), t)
            cv2.circle(img, (x1, y1), r, (255, 0, 255), cv2.FILLED)
            cv2.circle(img, (x2, y2), r, (255, 0, 255), cv2.FILLED)
            cv2.circle(img, (cx, cy), r, (0, 0, 255), cv2.FILLED)
        
        length = math.hypot(x2 - x1, y2 - y1)

        return length, img, [x1, y1, x2, y2, cx, cy]

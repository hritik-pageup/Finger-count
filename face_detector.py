import cv2
import mediapipe as mp

class FaceDetector:
    def __init__(self, min_detection_con=0.5, model_selection=1):
        """
        :param min_detection_con: Minimum confidence value ([0.0, 1.0]).
        :param model_selection: 0 for short-range faces (2 meters), 1 for full-range (5 meters).
        """
        self.min_detection_con = min_detection_con
        self.model_selection = model_selection
        
        self.mp_face_detection = mp.solutions.face_detection
        self.mp_draw = mp.solutions.drawing_utils
        self.face_detection = self.mp_face_detection.FaceDetection(
            min_detection_confidence=self.min_detection_con, 
            model_selection=self.model_selection
        )
        self.results = None

    def find_faces(self, img, draw=True):
        """
        Detects faces in the image.
        Returns the image and a list of bounding boxes: [id, score, bbox]
        """
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        self.results = self.face_detection.process(img_rgb)
        
        bbox_list = []
        
        if self.results.detections:
            for id, detection in enumerate(self.results.detections):
                score = detection.score[0]
                
                # MediaPipe gives normalized bbox
                bboxC = detection.location_data.relative_bounding_box
                ih, iw, ic = img.shape
                bbox = int(bboxC.xmin * iw), int(bboxC.ymin * ih), \
                       int(bboxC.width * iw), int(bboxC.height * ih)
                
                bbox_list.append([id, score, bbox])
                
                if draw:
                    img = self.fancy_draw(img, bbox)
                    cv2.putText(img, f'{int(score * 100)}%', 
                                (bbox[0], bbox[1] - 20), 
                                cv2.FONT_HERSHEY_PLAIN, 
                                2, (255, 0, 255), 2)
        return img, bbox_list

    def fancy_draw(self, img, bbox, l=30, t=5, rt=1):
        """
        Draws a cool corner-bracket bounding box.
        """
        x, y, w, h = bbox
        x1, y1 = x + w, y + h
        
        # Color: Magenta-ish
        color = (255, 0, 255)
        
        # Rectangle (Thin)
        cv2.rectangle(img, bbox, (255, 0, 255), rt)
        
        # Top Left  x,y
        cv2.line(img, (x, y), (x + l, y), color, t)
        cv2.line(img, (x, y), (x, y + l), color, t)
        
        # Top Right  x1,y
        cv2.line(img, (x1, y), (x1 - l, y), color, t)
        cv2.line(img, (x1, y), (x1, y + l), color, t)
        
        # Bottom Left  x,y1
        cv2.line(img, (x, y1), (x + l, y1), color, t)
        cv2.line(img, (x, y1), (x, y1 - l), color, t)
        
        # Bottom Right  x1,y1
        cv2.line(img, (x1, y1), (x1 - l, y1), color, t)
        cv2.line(img, (x1, y1), (x1, y1 - l), color, t)
        
        return img

import cv2
import os
import numpy as np
import pickle

class FaceRecognizerSystem:
    def __init__(self, dataset_path='faces_dataset', trainer_path='trainer.yml'):
        self.dataset_path = dataset_path
        self.trainer_path = trainer_path
        self.labels_file = "labels.pickle"
        
        self.recognizer = cv2.face.LBPHFaceRecognizer_create()
        self.labels = {} # {Name: ID}
        
        if not os.path.exists(self.dataset_path):
            os.makedirs(self.dataset_path)
            
        # JSON Hot Reload State
        self.json_path = "names.json"
        self.last_json_mtime = 0
            
        # Load existing model if available
        self.load_model()
        self.check_hot_reload()

    def process_face(self, img):
        """Applies Histogram Equalization to improve recognition accuracy."""
        if len(img.shape) > 2:
            img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        return cv2.equalizeHist(img)

    def load_json_labels(self):
        """Loads names from JSON file, converting string keys to integers."""
        if os.path.exists(self.json_path):
            try:
                import json
                with open(self.json_path, 'r') as f:
                    data = json.load(f)
                    new_labels = {int(k): v for k, v in data.items()}
                    self.labels = new_labels
                    print("Loaded names from names.json")
            except Exception as e:
                print(f"Error loading names.json: {e}")

    def check_hot_reload(self):
        """Checks if names.json has changed and reloads if so."""
        if os.path.exists(self.json_path):
            current_mtime = os.path.getmtime(self.json_path)
            if current_mtime > self.last_json_mtime:
                self.load_json_labels()
                self.last_json_mtime = current_mtime
                return True
        return False

    def load_model(self):
        """Loads the trained model and labels if they exist."""
        if os.path.exists(self.trainer_path):
            try:
                self.recognizer.read(self.trainer_path)
                print("Model loaded successfully.")
            except Exception as e:
                print(f"Error loading model: {e}")
                
        if os.path.exists(self.labels_file):
            with open(self.labels_file, 'rb') as f:
                self.labels = pickle.load(f)

    def save_face(self, face_img, name):
        """Saves a face image to the dataset (Normalized)."""
        user_path = os.path.join(self.dataset_path, name)
        if not os.path.exists(user_path):
            os.makedirs(user_path)
        
        # Count existing images to enforce limit strictly
        current_count = len([f for f in os.listdir(user_path) if f.endswith('.jpg') or f.endswith('.png')])
        if current_count >= 5:
            return current_count # Already full
            
        filename = f"{name}_{current_count}.jpg"
        path = os.path.join(user_path, filename)
        
        # Save processed (equalized) image for consistency
        processed = self.process_face(face_img)
        cv2.imwrite(path, processed)
        return current_count + 1

    def train(self):
        """Traverses dataset, trains LBPH, and saves mappings."""
        print("Training model...")
        current_id = 0
        label_ids = {}
        x_train = []
        y_labels = []
        
        existing_names = {}
        if os.path.exists(self.json_path):
             try:
                 import json
                 with open(self.json_path, 'r') as f:
                     data = json.load(f)
                     existing_names = {int(k): v for k, v in data.items()}
             except: pass

        train_dirs = [d for d in os.listdir(self.dataset_path) if os.path.isdir(os.path.join(self.dataset_path, d))]
        train_dirs.sort()

        for dir_name in train_dirs:
            label_dir = dir_name 
            if label_dir not in label_ids:
                label_ids[label_dir] = current_id
                current_id += 1
            
            id_ = label_ids[label_dir]
            path_to_folder = os.path.join(self.dataset_path, dir_name)
            
            for file in os.listdir(path_to_folder):
                if file.endswith("png") or file.endswith("jpg"):
                    path = os.path.join(path_to_folder, file)
                    pil_image = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
                    if pil_image is not None:
                         # Ensure it's equalized if old data wasn't
                         # Actually, safer to just use as-is if saved processing, 
                         # but applying equalizeHist again on already equalized is ok-ish, 
                         # usually better to be consistent. Let's start fresh.
                         # Logic: The save_face does equalize. If we trust that, we load as is.
                         # If we have mixed data, treating inputs might be smart.
                         # Let's re-equalize to be safe.
                         img_np = cv2.equalizeHist(pil_image)
                         x_train.append(img_np)
                         y_labels.append(id_)

        if len(x_train) > 0:
            self.recognizer.train(x_train, np.array(y_labels))
            self.recognizer.write(self.trainer_path)
            
            final_labels = {}
            for folder_name, id_ in label_ids.items():
                if id_ in existing_names:
                    final_labels[id_] = existing_names[id_]
                else:
                    final_labels[id_] = folder_name
            
            self.labels = final_labels
            with open(self.labels_file, 'wb') as f:
                pickle.dump(self.labels, f)
            
            import json
            with open("names.json", "w") as f:
                json_output = {str(k): v for k, v in self.labels.items()}
                json.dump(json_output, f, indent=4)
                
            print(f"Training Complete. Trained on {len(x_train)} samples.")
            return True
        else:
            print("No data to train on.")
            return False

    def predict(self, face_img):
        """Predicts the identity of the given face image."""
        if self.recognizer:
            try:
                # IMPORTANT: Process input exactly like training data
                processed = self.process_face(face_img)
                id_, conf = self.recognizer.predict(processed)
                
                # LBPH Confidence: Lower is better. 0 = perfect match.
                # Threshold: < 50 is usually a match. > 80 is unknown.
                 
                if conf < 50: # Stricter Threshold for Higher Accuracy
                    name = self.labels.get(id_, "Unknown")
                    confidence_score = int(100 - conf) 
                    return name, confidence_score
                else:
                    return "Unknown", 0
            except Exception as e:
                print(e)
                return "Unknown", 0
        return "Unknown", 0

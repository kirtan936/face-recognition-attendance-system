import cv2
import numpy as np
import time
import os
import platform
import logging
import threading
import pickle
from typing import List, Dict, Tuple, Optional, Any
from src.config.config import (
    FACE_DETECTION_CASCADE,
    REGISTRATION_IMAGES,
    REGISTRATION_DURATION,
    CAPTURE_INTERVAL,
    FACE_RECOGNITION_TOLERANCE
)

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger('face_recognition')

class FaceRecognitionModule:
    def __init__(self, db):
        self.db = db
        self.camera = None
        
        # Paths to models
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
        model_dir = os.path.join(base_dir, "data", "models")
        
        self.det_model_path = os.path.join(model_dir, "face_detection_yunet_2023mar.onnx")
        self.rec_model_path = os.path.join(model_dir, "face_recognition_sface_2021dec.onnx")
        
        # Initialize models
        self.detector = None
        self.recognizer = None
        self._init_models()
        
        # Recognition settings
        self.frame_skip = 2
        self.frame_count = 0
        self.last_recognition_time = 0
        self.recognition_cooldown = 1.0
        
        # Active encodings
        self.active_encodings = {}
        self.known_faces = [] # List of (name, image) tuples
        
        # Registration state
        self.registration_callback = None
        self.registration_images = 30
        
        # Metrics
        self.metrics = {
            'total_faces_detected': 0,
            'total_faces_recognized': 0,
            'detection_times': [],
            'recognition_times': [],
            'avg_recognition_time': 0.0
        }
        self.lock = threading.Lock()
        
        self.cache_dir = os.path.join(os.path.dirname(__file__), 'cache')
        os.makedirs(self.cache_dir, exist_ok=True)

    def _init_models(self):
        try:
            # Backend selection: use CUDA if available, else CPU
            backend_id = cv2.dnn.DNN_BACKEND_OPENCV
            target_id = cv2.dnn.DNN_TARGET_CPU
            
            # Simple check for CUDA - can be expanded
            if cv2.cuda.getCudaEnabledDeviceCount() > 0:
                 backend_id = cv2.dnn.DNN_BACKEND_CUDA
                 target_id = cv2.dnn.DNN_TARGET_CUDA
            
            self.detector = cv2.FaceDetectorYN.create(
                self.det_model_path,
                "",
                (640, 480),
                0.9, # Score threshold
                0.3, # NMS threshold
                5000, # Top K
                backend_id,
                target_id
            )
            
            self.recognizer = cv2.FaceRecognizerSF.create(
                self.rec_model_path,
                "",
                backend_id,
                target_id
            )
            logger.info("OpenCV Face Analysis models loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load models: {e}")

    def start_camera(self, camera_id=0):
        try:
            self.camera = cv2.VideoCapture(camera_id)
            if not self.camera.isOpened():
                return False
            self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            
            # Update detector input size
            if self.detector:
                self.detector.setInputSize((640, 480))
            
            return True
        except Exception as e:
            logger.error(f"Error starting camera: {e}")
            return False

    def stop_camera(self):
        if self.camera:
            self.camera.release()
            self.camera = None

    def get_frame(self):
        if not self.camera or not self.camera.isOpened():
            return None
        ret, frame = self.camera.read()
        if not ret:
            return None
        # Flip the frame horizontally to fix the orientation issue
        # This makes left/right movements match the user's reflection
        frame = cv2.flip(frame, 1)
        return frame

    def detect_face(self, frame):
        # Returns list of faces compatible with legacy code if possible, 
        # but internal logic uses new format.
        # Legacy format expected: [(x, y, w, h)] based on grep usage, wait, legacy was (x1, y1, x2, y2) or similar? 
        # Previous code return: [(x, y, x+w, y+h)]
        
        if self.detector is None:
            return []
            
        img_h, img_w, _ = frame.shape
        self.detector.setInputSize((img_w, img_h))
        
        faces = self.detector.detect(frame)
        if faces[1] is None:
            return []
            
        # faces[1] is the array of faces
        # Each face: [x1, y1, w, h, x_re, y_re, x_le, y_le, x_nose, y_nose, x_rm, y_rm, x_lm, y_lm, score]
        # We process to return format compatible with caller if needed, or just use internally
        
        # Adaptation for simple bounding boxes
        result = []
        for face in faces[1]:
            x, y, w, h = map(int, face[:4])
            result.append((x, y, x+w, y+h))
        return result

    def _get_embeddings(self, frame, faces_data):
        # Helper to get embeddings from detector output
        embeddings = []
        if faces_data[1] is None:
            return []
            
        for face in faces_data[1]:
            aligned_face = self.recognizer.alignCrop(frame, face)
            embedding = self.recognizer.feature(aligned_face)
            embeddings.append(embedding)
        return embeddings

    def recognize_face(self, frame):
        if self.frame_count % self.frame_skip != 0:
            self.frame_count += 1
            return None, 0.0
        self.frame_count += 1
        
        if self.detector is None or self.recognizer is None:
            return None, 0.0

        img_h, img_w, _ = frame.shape
        self.detector.setInputSize((img_w, img_h))
        
        # Detect
        faces = self.detector.detect(frame)
        if faces[1] is None:
            return None, 0.0

        # Recognize first face
        face_data = faces[1][0]
        aligned_face = self.recognizer.alignCrop(frame, face_data)
        query_embedding = self.recognizer.feature(aligned_face)
        
        best_match = None
        best_score = 0.0 # For cosine similarity, higher is better? 
        # SFace uses cosine distance or L2. 
        # OpenCV match: score = recognizer.match(emb1, emb2, DIST_COSINE)
        # Cosine Similarity: higher is better. Threshold usually around 0.363 (for verification)
        
        max_score = 0.0
        
        for user_id, data in self.active_encodings.items():
            stored_embedding = data['encoding']
            # recognizer.match returns score. For cosine, 1 is perfect match.
            score = self.recognizer.match(query_embedding, stored_embedding, cv2.FaceRecognizerSF_FR_COSINE)
            
            if score > max_score:
                max_score = score
                best_match = user_id
                
        # Threshold for SFace is typically around 0.363 for Cosine.
        # Let's be lenient or check existing config tolerance.
        if max_score > 0.363: 
            return best_match, max_score
            
        return None, -1.0

    def register_face_with_multiple_images(self, user_id, name, callback=None):
        self.registration_callback = callback
        captured_embeddings = []
        captured_images = []
        
        start_time = time.time()
        duration = 10.0
        
        angles = ["center", "left", "right", "up", "down"] 
        # Simplified angles for basic logic
        
        while time.time() - start_time < duration:
            frame = self.get_frame()
            if frame is None: continue
            
            img_h, img_w, _ = frame.shape
            self.detector.setInputSize((img_w, img_h))
            
            faces = self.detector.detect(frame)
            if faces[1] is not None:
                # Process first face
                face_data = faces[1][0]
                aligned_face = self.recognizer.alignCrop(frame, face_data)
                embedding = self.recognizer.feature(aligned_face)
                
                captured_embeddings.append(embedding)
                captured_images.append(aligned_face)
                
                # Update progress
                elapsed = time.time() - start_time
                progress = min(99, (elapsed / duration) * 100)
                if callback:
                    callback(progress, {'current_angle': 'auto', 'captured_angles': [], 'remaining_time': duration - elapsed})
            
            time.sleep(0.1)

        if not captured_embeddings:
            return False
            
        # Average embeddings
        avg_embedding = np.mean(captured_embeddings, axis=0)
        avg_embedding = np.array(avg_embedding, dtype=np.float32)
        
        # Create user in DB if user_id is None
        if user_id is None:
            user_id = self.db.add_user(name, captured_images[0])
            if user_id is None:
                logger.error("Failed to create user in database")
                return False
        
        # Store in active encodings
        self.active_encodings[user_id] = {
            'encoding': avg_embedding,
            'name': name
        }
        
        # Update DB
        try:
             self.db.add_face_encoding(user_id, avg_embedding)
             self.known_faces.append((name, captured_images[0])) 
             return True
        except Exception as e:
            logger.error(f"DB Error: {e}")
            return False

    def load_known_faces(self, users):
        self.active_encodings = {}
        self.known_faces = []
        for user in users:
            try:
                # If we have stored encodings in DB (blobs), load them
                # But wait, old dlib encodings might be incompatible (128d dlib vs 128d SFace are diff spaces)
                # If existing DB has data, it might need re-enrollment.
                # Assuming empty or fresh start for now.
                
                # If the DB has 'face_encodings' table populated
                 encodings = self.db.get_face_encodings(user['id'])
                 if encodings:
                     # Load first encoding
                     # SFace is 128 float
                     emb = encodings[0]['encoding']
                     # Ensure shape is correct (1, 128)
                     if emb.shape != (1, 128):
                         emb = emb.reshape(1, 128)
                         
                     self.active_encodings[user['id']] = {
                         'encoding': emb,
                         'name': user['name']
                     }
            except Exception as e:
                logger.error(f"Error loading user {user['id']}: {e}")

    def get_performance_metrics(self):
        return self.metrics

    def close(self):
        self.stop_camera()
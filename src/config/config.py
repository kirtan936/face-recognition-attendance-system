"""
Configuration settings for the application.
Loads database credentials from environment variables (.env).
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from the project root regardless of current working directory
BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")

# Database configuration
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'user': os.getenv('DB_USER', 'root'),
    'password': os.getenv('DB_PASSWORD', ''),
    'database': os.getenv('DB_NAME', 'facethree'),
    'port': int(os.getenv('DB_PORT', '3306'))
}

# Camera settings
CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480

# Face Recognition settings
FACE_DETECTION_CASCADE = 'face_detection_yunet_2023mar.onnx'
FACE_RECOGNITION_MODEL = 'sface'
FACE_RECOGNITION_TOLERANCE = 0.363  # Cosine similarity threshold
FACE_RECOGNITION_NUM_JITTERS = 1
FACE_RECOGNITION_MODEL_LOCATION = 'data/models'
FACE_RECOGNITION_KNOWN_FACES_DIR = 'known_faces'

# Registration settings
REGISTRATION_IMAGES = 30  # Number of images to capture during registration
REGISTRATION_DURATION = 10  # Total duration for registration in seconds
CAPTURE_INTERVAL = 0.3  # Time between captures in seconds
REGISTRATION_MIN_FACE_SIZE = (100, 100)  # Minimum face size for registration
REGISTRATION_MAX_FACE_SIZE = (400, 400)  # Maximum face size for registration

# Application settings
APP_CONFIG = {
    'debug': True,
    'cache_dir': 'cache',
    'face_recognition_model': 'hog',  # or 'cnn' for better accuracy but slower
    'tolerance': 0.6,  # Face recognition tolerance (lower = more strict)
    'frame_skip': 2,  # Process every nth frame for performance
}

# UI settings
UI_CONFIG = {
    'window_title': 'FaceThree - Face Recognition System',
    'window_size': '1024x768',
    'theme': 'light',
}

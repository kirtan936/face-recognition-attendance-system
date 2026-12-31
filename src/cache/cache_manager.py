from typing import Dict, Any, Optional
from datetime import datetime, timedelta
import threading
import json
import numpy as np

class CacheEntry:
    def __init__(self, data: Any, ttl_seconds: int):
        self.data = data
        self.expiry = datetime.now() + timedelta(seconds=ttl_seconds)
    
    def is_expired(self) -> bool:
        return datetime.now() > self.expiry

class CacheManager:
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(CacheManager, cls).__new__(cls)
                    cls._instance._initialize()
        return cls._instance
    
    def _initialize(self):
        self._cache: Dict[str, CacheEntry] = {}
        self._user_profile_ttl = 300  # 5 minutes
        self._attendance_ttl = 60  # 1 minute
        self._face_encoding_ttl = 600  # 10 minutes
        self._face_detection_ttl = 30  # 30 seconds
        self._cleanup_thread = threading.Thread(target=self._cleanup_expired, daemon=True)
        self._cleanup_thread.start()
    
    def set(self, key: str, value: Any, ttl_seconds: Optional[int] = None) -> None:
        """Set a value in the cache with optional TTL"""
        if ttl_seconds is None:
            if 'user_profile' in key:
                ttl_seconds = self._user_profile_ttl
            elif 'attendance' in key:
                ttl_seconds = self._attendance_ttl
            else:
                ttl_seconds = 300  # default 5 minutes
        
        with self._lock:
            self._cache[key] = CacheEntry(value, ttl_seconds)
    
    def get(self, key: str) -> Optional[Any]:
        """Get a value from the cache if it exists and is not expired"""
        with self._lock:
            entry = self._cache.get(key)
            if entry and not entry.is_expired():
                return entry.data
            if entry:  # If entry exists but is expired
                del self._cache[key]
            return None
    
    def delete(self, key: str) -> None:
        """Delete a key from the cache"""
        with self._lock:
            if key in self._cache:
                del self._cache[key]
    
    def clear(self) -> None:
        """Clear all entries from the cache"""
        with self._lock:
            self._cache.clear()
    
    def _cleanup_expired(self) -> None:
        """Periodically clean up expired entries"""
        while True:
            with self._lock:
                current_time = datetime.now()
                expired_keys = [
                    key for key, entry in self._cache.items()
                    if current_time > entry.expiry
                ]
                for key in expired_keys:
                    del self._cache[key]
            # Sleep for 30 seconds before next cleanup
            threading.Event().wait(30)
    
    def cache_user_profile(self, user_id: int, profile_data: Dict) -> None:
        """Cache user profile data"""
        key = f"user_profile:{user_id}"
        self.set(key, profile_data, self._user_profile_ttl)
    
    def get_cached_user_profile(self, user_id: int) -> Optional[Dict]:
        """Get cached user profile data"""
        key = f"user_profile:{user_id}"
        return self.get(key)
    
    def cache_attendance_records(self, date: str, records: list) -> None:
        """Cache attendance records for a specific date"""
        key = f"attendance:{date}"
        self.set(key, records, self._attendance_ttl)
    
    def get_cached_attendance_records(self, date: str) -> Optional[list]:
        """Get cached attendance records for a specific date"""
        key = f"attendance:{date}"
        return self.get(key)
    
    def invalidate_user_cache(self, user_id: int) -> None:
        """Invalidate user profile cache"""
        key = f"user_profile:{user_id}"
        self.delete(key)
    
    def invalidate_attendance_cache(self, date: str) -> None:
        """Invalidate attendance cache for a specific date"""
        key = f"attendance:{date}"
        self.delete(key)
    
    def cache_face_encoding(self, user_id: int, encoding: np.ndarray) -> None:
        """Cache face encoding for a user
        
        This stores the computed face encoding vector to avoid 
        recomputing it frequently during face recognition
        """
        key = f"face_encoding:{user_id}"
        self.set(key, encoding, self._face_encoding_ttl)
    
    def get_cached_face_encoding(self, user_id: int) -> Optional[np.ndarray]:
        """Get cached face encoding for a user"""
        key = f"face_encoding:{user_id}"
        return self.get(key)
    
    def cache_detected_faces(self, frame_id: str, faces: list) -> None:
        """Cache detected face locations in a frame
        
        This prevents re-running face detection on the same frame
        when multiple operations need it (e.g., detection + recognition)
        """
        key = f"detected_faces:{frame_id}"
        self.set(key, faces, self._face_detection_ttl)
    
    def get_cached_detected_faces(self, frame_id: str) -> Optional[list]:
        """Get cached face locations for a frame"""
        key = f"detected_faces:{frame_id}"
        return self.get(key)
    
    def cache_recognition_result(self, frame_id: str, face_location: tuple, user_id: int) -> None:
        """Cache face recognition result for a specific face in a frame
        
        This helps avoid re-running recognition on the same face
        when displaying results or recording attendance
        """
        key = f"recognition:{frame_id}:{face_location}"
        self.set(key, user_id, self._face_detection_ttl)
    
    def get_cached_recognition_result(self, frame_id: str, face_location: tuple) -> Optional[int]:
        """Get cached recognition result for a specific face"""
        key = f"recognition:{frame_id}:{face_location}"
        return self.get(key)
    
    def invalidate_face_encoding(self, user_id: int) -> None:
        """Invalidate cached face encoding for a user"""
        key = f"face_encoding:{user_id}"
        self.delete(key)
    
    def invalidate_frame_cache(self, frame_id: str) -> None:
        """Invalidate all cached data for a specific frame"""
        # Delete detected faces
        self.delete(f"detected_faces:{frame_id}")
        
        # Find and delete all recognition results for this frame
        prefix = f"recognition:{frame_id}:"
        with self._lock:
            keys_to_delete = [
                key for key in self._cache.keys()
                if key.startswith(prefix)
            ]
            for key in keys_to_delete:
                del self._cache[key] 
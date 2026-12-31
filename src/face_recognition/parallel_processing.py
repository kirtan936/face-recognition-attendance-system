import numpy as np
import face_recognition
import threading
import queue
import time
import logging
import os
import pickle
from typing import List, Dict, Tuple, Optional, Set, Any, Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from src.face_recognition.advanced_recognition import TieredFaceRecognition

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger('parallel_processing')

class BatchLoader:
    """Loads face encodings in batches for efficient memory usage"""
    
    def __init__(self, cache_dir: str = "cache", batch_size: int = 100):
        """
        Initialize the batch loader
        
        Args:
            cache_dir: Directory to store cache files
            batch_size: Number of encodings to load at once
        """
        self.cache_dir = cache_dir
        self.batch_size = batch_size
        self.encoding_file = os.path.join(cache_dir, "face_encodings.pkl")
        self.metadata_file = os.path.join(cache_dir, "encoding_metadata.pkl")
        
        # Create cache directory if it doesn't exist
        os.makedirs(cache_dir, exist_ok=True)
        
        # Initialize metadata
        self.metadata = self._load_metadata()
        
        # Lock for thread safety
        self.lock = threading.Lock()
    
    def _load_metadata(self) -> Dict[str, Any]:
        """Load metadata about stored encodings"""
        if os.path.exists(self.metadata_file):
            try:
                with open(self.metadata_file, 'rb') as f:
                    return pickle.load(f)
            except Exception as e:
                logger.error(f"Error loading metadata: {e}")
        
        # Default metadata
        return {
            'total_encodings': 0,
            'last_updated': None,
            'user_ids': set(),
            'batch_indices': {}  # user_id -> batch index
        }
    
    def _save_metadata(self) -> None:
        """Save metadata about stored encodings"""
        try:
            with open(self.metadata_file, 'wb') as f:
                pickle.dump(self.metadata, f)
        except Exception as e:
            logger.error(f"Error saving metadata: {e}")
    
    def add_encoding(self, user_id: int, encoding: np.ndarray) -> None:
        """
        Add a face encoding to the batch storage
        
        Args:
            user_id: User ID
            encoding: Face encoding
        """
        with self.lock:
            # Load existing encodings
            encodings = self._load_encodings()
            
            # Add new encoding
            encodings[user_id] = encoding
            
            # Update metadata
            self.metadata['total_encodings'] = len(encodings)
            self.metadata['last_updated'] = time.time()
            self.metadata['user_ids'].add(user_id)
            
            # Calculate batch index
            batch_idx = len(encodings) // self.batch_size
            self.metadata['batch_indices'][user_id] = batch_idx
            
            # Save encodings and metadata
            self._save_encodings(encodings)
            self._save_metadata()
            
            logger.info(f"Added encoding for user {user_id} to batch {batch_idx}")
    
    def remove_encoding(self, user_id: int) -> None:
        """
        Remove a face encoding from the batch storage
        
        Args:
            user_id: User ID
        """
        with self.lock:
            # Load existing encodings
            encodings = self._load_encodings()
            
            # Remove encoding if it exists
            if user_id in encodings:
                del encodings[user_id]
                
                # Update metadata
                self.metadata['total_encodings'] = len(encodings)
                self.metadata['last_updated'] = time.time()
                self.metadata['user_ids'].discard(user_id)
                
                if user_id in self.metadata['batch_indices']:
                    del self.metadata['batch_indices'][user_id]
                
                # Save encodings and metadata
                self._save_encodings(encodings)
                self._save_metadata()
                
                logger.info(f"Removed encoding for user {user_id}")
    
    def get_encoding(self, user_id: int) -> Optional[np.ndarray]:
        """
        Get a specific face encoding
        
        Args:
            user_id: User ID
            
        Returns:
            Face encoding or None if not found
        """
        encodings = self._load_encodings()
        return encodings.get(user_id)
    
    def get_batch(self, batch_idx: int) -> Dict[int, np.ndarray]:
        """
        Get a batch of face encodings
        
        Args:
            batch_idx: Batch index
            
        Returns:
            Dictionary mapping user IDs to encodings
        """
        encodings = self._load_encodings()
        
        # Calculate start and end indices
        start_idx = batch_idx * self.batch_size
        end_idx = start_idx + self.batch_size
        
        # Filter encodings for this batch
        batch_encodings = {}
        for i, (user_id, encoding) in enumerate(encodings.items()):
            if start_idx <= i < end_idx:
                batch_encodings[user_id] = encoding
        
        return batch_encodings
    
    def get_all_encodings(self) -> Dict[int, np.ndarray]:
        """
        Get all face encodings
        
        Returns:
            Dictionary mapping user IDs to encodings
        """
        return self._load_encodings()
    
    def _load_encodings(self) -> Dict[int, np.ndarray]:
        """Load all encodings from disk"""
        if os.path.exists(self.encoding_file):
            try:
                with open(self.encoding_file, 'rb') as f:
                    return pickle.load(f)
            except Exception as e:
                logger.error(f"Error loading encodings: {e}")
        
        return {}
    
    def _save_encodings(self, encodings: Dict[int, np.ndarray]) -> None:
        """Save all encodings to disk"""
        try:
            with open(self.encoding_file, 'wb') as f:
                pickle.dump(encodings, f)
        except Exception as e:
            logger.error(f"Error saving encodings: {e}")
    
    def get_metadata(self) -> Dict[str, Any]:
        """Get metadata about stored encodings"""
        return self.metadata.copy()

class ParallelFaceRecognition:
    """Implements parallel face recognition processing"""
    
    def __init__(self, cache_dir: str = "cache", num_threads: int = 4, batch_size: int = 100):
        """
        Initialize the parallel face recognition system
        
        Args:
            cache_dir: Directory to store cache files
            num_threads: Number of threads to use for parallel processing
            batch_size: Number of encodings to process in each batch
        """
        self.cache_dir = cache_dir
        self.num_threads = num_threads
        self.batch_size = batch_size
        
        # Initialize components
        self.tiered_recognition = TieredFaceRecognition(cache_dir)
        self.batch_loader = BatchLoader(cache_dir, batch_size)
        
        # Thread pool for parallel processing
        self.thread_pool = ThreadPoolExecutor(max_workers=num_threads)
        
        # Queue for processing results
        self.result_queue = queue.Queue()
        
        # Performance metrics
        self.metrics = {
            'total_processed': 0,
            'parallel_processing_time': 0,
            'batch_loading_time': 0,
            'recognition_times': []
        }
        
        # Lock for thread safety
        self.lock = threading.Lock()
        
        logger.info(f"Initialized parallel face recognition with {num_threads} threads")
    
    def add_user(self, user_id: int, face_image: np.ndarray) -> None:
        """
        Add a new user to the recognition system
        
        Args:
            user_id: User ID
            face_image: Face image (RGB format)
        """
        # Extract face embedding
        face_locations = face_recognition.face_locations(face_image)
        if not face_locations:
            logger.warning(f"No face detected for user {user_id}")
            return
        
        face_encoding = face_recognition.face_encodings(face_image, face_locations)[0]
        
        # Add to tiered recognition
        self.tiered_recognition.add_user(user_id, face_image)
        
        # Add to batch loader
        self.batch_loader.add_encoding(user_id, face_encoding)
        
        logger.info(f"Added user {user_id} to the recognition system")
    
    def remove_user(self, user_id: int) -> None:
        """
        Remove a user from the recognition system
        
        Args:
            user_id: User ID
        """
        # Remove from tiered recognition
        self.tiered_recognition.remove_user(user_id)
        
        # Remove from batch loader
        self.batch_loader.remove_encoding(user_id)
        
        logger.info(f"Removed user {user_id} from the recognition system")
    
    def _process_batch(self, batch_encodings: Dict[int, np.ndarray], 
                      query_embedding: np.ndarray, threshold: float) -> List[Tuple[int, float]]:
        """
        Process a batch of encodings in parallel
        
        Args:
            batch_encodings: Dictionary mapping user IDs to encodings
            query_embedding: Query face embedding
            threshold: Recognition threshold
            
        Returns:
            List of (user_id, confidence) tuples
        """
        results = []
        
        # Create tasks for each encoding in the batch
        futures = []
        for user_id, encoding in batch_encodings.items():
            future = self.thread_pool.submit(
                self._compare_encodings, 
                query_embedding, 
                encoding, 
                user_id, 
                threshold
            )
            futures.append(future)
        
        # Collect results as they complete
        for future in as_completed(futures):
            result = future.result()
            if result is not None:
                results.append(result)
        
        return results
    
    def _compare_encodings(self, query_embedding: np.ndarray, 
                          stored_encoding: np.ndarray, 
                          user_id: int, 
                          threshold: float) -> Optional[Tuple[int, float]]:
        """
        Compare two face encodings
        
        Args:
            query_embedding: Query face embedding
            stored_encoding: Stored face embedding
            user_id: User ID
            threshold: Recognition threshold
            
        Returns:
            Tuple of (user_id, confidence) or None if below threshold
        """
        # Calculate distance
        distance = np.linalg.norm(query_embedding - stored_encoding)
        
        # Convert distance to confidence (1 - normalized distance)
        max_distance = 1.0
        confidence = max(0.0, 1.0 - (distance / max_distance))
        
        # Return result if confidence exceeds threshold
        if confidence >= threshold:
            return (user_id, confidence)
        else:
            return None
    
    def recognize_face(self, face_image: np.ndarray, threshold: float = 0.6) -> Tuple[Optional[int], float]:
        """
        Recognize a face using parallel processing
        
        Args:
            face_image: Face image (RGB format)
            threshold: Recognition threshold
            
        Returns:
            Tuple of (user_id, confidence) or (None, 0.0) if no match
        """
        start_time = time.time()
        
        # Extract face embedding
        face_locations = face_recognition.face_locations(face_image)
        if not face_locations:
            return None, 0.0
        
        query_embedding = face_recognition.face_encodings(face_image, face_locations)[0]
        
        # Update metrics
        with self.lock:
            self.metrics['total_processed'] += 1
        
        # Step 1: Use tiered recognition to get initial candidates
        batch_loading_start = time.time()
        all_encodings = self.batch_loader.get_all_encodings()
        batch_loading_time = time.time() - batch_loading_start
        
        with self.lock:
            self.metrics['batch_loading_time'] += batch_loading_time
        
        # If no encodings, return early
        if not all_encodings:
            return None, 0.0
        
        # Step 2: Process encodings in parallel batches
        parallel_start = time.time()
        
        # Get metadata
        metadata = self.batch_loader.get_metadata()
        num_batches = (metadata['total_encodings'] + self.batch_size - 1) // self.batch_size
        
        # Process each batch
        all_results = []
        for batch_idx in range(num_batches):
            batch_encodings = self.batch_loader.get_batch(batch_idx)
            batch_results = self._process_batch(batch_encodings, query_embedding, threshold)
            all_results.extend(batch_results)
        
        parallel_time = time.time() - parallel_start
        
        with self.lock:
            self.metrics['parallel_processing_time'] += parallel_time
            self.metrics['recognition_times'].append(time.time() - start_time)
        
        # Find best match
        if all_results:
            # Sort by confidence (descending)
            all_results.sort(key=lambda x: x[1], reverse=True)
            return all_results[0]
        else:
            return None, 0.0
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get performance metrics for the recognition system"""
        with self.lock:
            metrics = self.metrics.copy()
            
            # Calculate average recognition time
            if metrics['recognition_times']:
                metrics['avg_recognition_time'] = sum(metrics['recognition_times']) / len(metrics['recognition_times'])
            else:
                metrics['avg_recognition_time'] = 0.0
            
            # Add tiered recognition metrics
            tiered_metrics = self.tiered_recognition.get_performance_metrics()
            metrics.update({
                'tiered_recognition': tiered_metrics,
                'batch_loader': self.batch_loader.get_metadata()
            })
            
            return metrics
    
    def reset_metrics(self) -> None:
        """Reset performance metrics"""
        with self.lock:
            self.metrics = {
                'total_processed': 0,
                'parallel_processing_time': 0,
                'batch_loading_time': 0,
                'recognition_times': []
            }
            
            # Reset tiered recognition metrics
            self.tiered_recognition.reset_metrics()
    
    def shutdown(self) -> None:
        """Shutdown the parallel processing system"""
        self.thread_pool.shutdown(wait=True)
        logger.info("Shutdown parallel face recognition system") 
import numpy as np
import faiss
import platform
import logging
from typing import List, Tuple, Optional, Dict
import torch
import torch.nn.functional as F

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger('face_recognition')

class OptimizedFaceSearch:
    def __init__(self, dimension: int = 128, use_gpu: bool = True):
        """
        Initialize the optimized face search module.
        
        Args:
            dimension: Dimension of face encodings (default: 128 for face_recognition)
            use_gpu: Whether to use GPU acceleration if available
        """
        self.dimension = dimension
        self.use_gpu = use_gpu
        self.index = None
        self.user_ids = []
        self.user_names = []
        self.device = self._setup_device()
        
        # Initialize FAISS index
        self._initialize_index()
        
    def _setup_device(self) -> torch.device:
        """Setup the appropriate device (CPU/GPU) based on platform and availability"""
        if not self.use_gpu:
            return torch.device('cpu')
            
        if platform.system() == 'Darwin':  # macOS
            if platform.machine() == 'arm64':  # Apple Silicon
                if torch.backends.mps.is_available():
                    logger.info("Using Apple Metal GPU acceleration")
                    return torch.device('mps')
            return torch.device('cpu')
        else:  # Windows/Linux
            if torch.cuda.is_available():
                logger.info("Using CUDA GPU acceleration")
                return torch.device('cuda')
            return torch.device('cpu')
            
    def _initialize_index(self):
        """Initialize FAISS index with appropriate configuration"""
        # Use simple Flat index for small datasets
        self.index = faiss.IndexFlatL2(self.dimension)
        
        # Enable GPU if available
        if self.use_gpu:
            if platform.system() == 'Darwin' and platform.machine() == 'arm64':
                # Apple Silicon - use CPU as FAISS doesn't support Metal
                logger.info("Using CPU for FAISS on Apple Silicon")
            elif torch.cuda.is_available():
                # Move index to GPU
                res = faiss.StandardGpuResources()
                self.index = faiss.index_cpu_to_gpu(res, 0, self.index)
                logger.info("FAISS index moved to GPU")
                
    def add_faces(self, encodings: List[np.ndarray], user_ids: List[int], user_names: List[str]):
        """
        Add face encodings to the search index.
        
        Args:
            encodings: List of face encodings
            user_ids: List of corresponding user IDs
            user_names: List of corresponding user names
        """
        if not encodings:
            return
            
        # Convert encodings to float32
        encodings = np.array(encodings).astype('float32')
        
        # Add to FAISS index
        if not self.index.is_trained:
            self.index.train(encodings)
        self.index.add(encodings)
        
        # Store user information
        self.user_ids.extend(user_ids)
        self.user_names.extend(user_names)
        
        logger.info(f"Added {len(encodings)} faces to search index")
        
    def search(self, query_encoding: np.ndarray, k: int = 1, threshold: float = 0.65) -> List[Tuple[int, str, float]]:
        """
        Search for similar faces in the index.
        
        Args:
            query_encoding: Face encoding to search for
            k: Number of results to return
            threshold: Similarity threshold (0-1)
            
        Returns:
            List of tuples (user_id, user_name, confidence)
        """
        if self.index is None or self.index.ntotal == 0:
            return []
            
        # Convert query to float32
        query = np.array([query_encoding]).astype('float32')
        
        # Search in FAISS index
        distances, indices = self.index.search(query, k)
        
        results = []
        for i, (distance, idx) in enumerate(zip(distances[0], indices[0])):
            if idx < 0:  # Invalid index
                continue
                
            # Convert distance to confidence (1 - normalized_distance)
            confidence = 1 - (distance / np.sqrt(2))  # L2 distance normalization
            
            if confidence >= threshold:
                user_id = self.user_ids[idx]
                user_name = self.user_names[idx]
                results.append((user_id, user_name, float(confidence)))
                
        return results
        
    def batch_search(self, query_encodings: List[np.ndarray], k: int = 1, threshold: float = 0.65) -> List[List[Tuple[int, str, float]]]:
        """
        Perform batch search for multiple face encodings.
        
        Args:
            query_encodings: List of face encodings to search for
            k: Number of results per query
            threshold: Similarity threshold (0-1)
            
        Returns:
            List of results for each query
        """
        if not query_encodings:
            return []
            
        # Convert queries to float32
        queries = np.array(query_encodings).astype('float32')
        
        # Batch search in FAISS index
        distances, indices = self.index.search(queries, k)
        
        results = []
        for batch_distances, batch_indices in zip(distances, indices):
            batch_results = []
            for distance, idx in zip(batch_distances, batch_indices):
                if idx < 0:  # Invalid index
                    continue
                    
                # Convert distance to confidence
                confidence = 1 - (distance / np.sqrt(2))
                
                if confidence >= threshold:
                    user_id = self.user_ids[idx]
                    user_name = self.user_names[idx]
                    batch_results.append((user_id, user_name, float(confidence)))
                    
            results.append(batch_results)
            
        return results
        
    def clear(self):
        """Clear the search index and stored user information"""
        if self.index is not None:
            self.index.reset()
        self.user_ids = []
        self.user_names = []
        logger.info("Search index cleared") 
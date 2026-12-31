import numpy as np
import face_recognition
from sklearn.cluster import DBSCAN
from typing import List, Dict, Tuple, Optional, Set, Any
import time
import threading
import pickle
import os
from datetime import datetime
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger('advanced_recognition')

class LocalitySensitiveHashing:
    """Implements Locality-Sensitive Hashing for face embeddings"""
    
    def __init__(self, num_hashes=8, num_bits=8, embedding_dim=128):
        """
        Initialize LSH for face embeddings
        
        Args:
            num_hashes: Number of hash functions to use
            num_bits: Number of bits per hash function
            embedding_dim: Dimension of face embeddings
        """
        self.num_hashes = num_hashes
        self.num_bits = num_bits
        self.embedding_dim = embedding_dim
        
        # Generate random projection vectors for each hash function
        self.projection_vectors = np.random.randn(num_hashes, num_bits, embedding_dim)
        
        # Initialize hash tables
        self.hash_tables = [{} for _ in range(num_hashes)]
        
        # Lock for thread safety
        self.lock = threading.Lock()
    
    def _compute_hash(self, embedding: np.ndarray, hash_idx: int) -> int:
        """Compute hash value for an embedding using a specific hash function"""
        # Project the embedding onto each bit's random vector
        projections = np.dot(self.projection_vectors[hash_idx], embedding)
        
        # Convert to binary hash (0 or 1 for each bit)
        binary_hash = (projections > 0).astype(int)
        
        # Convert binary hash to integer
        return int(''.join(map(str, binary_hash)), 2)
    
    def add_embedding(self, embedding: np.ndarray, user_id: int) -> None:
        """Add a face embedding to the LSH index"""
        with self.lock:
            for i in range(self.num_hashes):
                hash_value = self._compute_hash(embedding, i)
                if hash_value not in self.hash_tables[i]:
                    self.hash_tables[i][hash_value] = set()
                self.hash_tables[i][hash_value].add(user_id)
    
    def find_candidates(self, query_embedding: np.ndarray, threshold: float = 0.6) -> Set[int]:
        """
        Find candidate user IDs that might match the query embedding
        
        Args:
            query_embedding: The face embedding to search for
            threshold: Minimum fraction of hash functions that must match
            
        Returns:
            Set of candidate user IDs
        """
        candidates = {}
        
        # Count how many hash functions match each user
        for i in range(self.num_hashes):
            hash_value = self._compute_hash(query_embedding, i)
            if hash_value in self.hash_tables[i]:
                for user_id in self.hash_tables[i][hash_value]:
                    candidates[user_id] = candidates.get(user_id, 0) + 1
        
        # Filter candidates based on threshold
        min_matches = self.num_hashes * threshold
        return {user_id for user_id, count in candidates.items() if count >= min_matches}
    
    def remove_embedding(self, user_id: int) -> None:
        """Remove a user's embeddings from the LSH index"""
        with self.lock:
            for hash_table in self.hash_tables:
                for hash_value in list(hash_table.keys()):
                    if user_id in hash_table[hash_value]:
                        hash_table[hash_value].remove(user_id)
                        if not hash_table[hash_value]:
                            del hash_table[hash_value]
    
    def save(self, filepath: str) -> None:
        """Save the LSH index to a file"""
        with open(filepath, 'wb') as f:
            pickle.dump({
                'projection_vectors': self.projection_vectors,
                'hash_tables': self.hash_tables,
                'num_hashes': self.num_hashes,
                'num_bits': self.num_bits,
                'embedding_dim': self.embedding_dim
            }, f)
    
    @classmethod
    def load(cls, filepath: str) -> 'LocalitySensitiveHashing':
        """Load the LSH index from a file"""
        with open(filepath, 'rb') as f:
            data = pickle.load(f)
        
        lsh = cls(
            num_hashes=data['num_hashes'],
            num_bits=data['num_bits'],
            embedding_dim=data['embedding_dim']
        )
        lsh.projection_vectors = data['projection_vectors']
        lsh.hash_tables = data['hash_tables']
        return lsh

    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get performance metrics for the recognition system"""
        with self.lock:
            metrics = self.metrics.copy()
            
            # Calculate average recognition time
            if metrics['recognition_times']:
                metrics['avg_recognition_time'] = sum(metrics['recognition_times']) / len(metrics['recognition_times'])
            else:
                metrics['avg_recognition_time'] = 0.0
            
            # Calculate reduction ratios
            total_encodings = len(self.batch_loader.get_all_encodings())
            if metrics['total_queries'] > 0 and total_encodings > 0:
                metrics['lsh_reduction'] = 1.0 - (metrics['lsh_candidates'] / (metrics['total_queries'] * total_encodings))
                metrics['clustering_reduction'] = 1.0 - (metrics['clustering_candidates'] / metrics['lsh_candidates']) if metrics['lsh_candidates'] > 0 else 0.0
                metrics['total_reduction'] = 1.0 - (metrics['full_comparisons'] / (metrics['total_queries'] * total_encodings))
            else:
                metrics['lsh_reduction'] = 0.0
                metrics['clustering_reduction'] = 0.0
                metrics['total_reduction'] = 0.0
            
            return metrics

class FaceClustering:
    """Implements face embedding clustering to group similar faces"""
    
    def __init__(self, eps=0.6, min_samples=3):
        """
        Initialize face clustering
        
        Args:
            eps: Maximum distance between samples for them to be considered neighbors
            min_samples: Number of samples in a neighborhood for a point to be considered a core point
        """
        self.eps = eps
        self.min_samples = min_samples
        self.clusterer = DBSCAN(eps=eps, min_samples=min_samples, metric='euclidean')
        self.clusters = {}  # cluster_id -> list of user_ids
        self.user_to_cluster = {}  # user_id -> cluster_id
        self.centroids = {}  # cluster_id -> centroid embedding
        self.lock = threading.Lock()
    
    def fit(self, embeddings: List[np.ndarray], user_ids: List[int]) -> None:
        """
        Fit the clustering model to the embeddings
        
        Args:
            embeddings: List of face embeddings
            user_ids: List of user IDs corresponding to the embeddings
        """
        if not embeddings:
            return
        
        # Perform clustering
        labels = self.clusterer.fit_predict(embeddings)
        
        # Reset clusters
        self.clusters = {}
        self.user_to_cluster = {}
        self.centroids = {}
        
        # Process clustering results
        for i, label in enumerate(labels):
            user_id = user_ids[i]
            embedding = embeddings[i]
            
            if label == -1:  # Noise point (not in any cluster)
                continue
            
            # Add to cluster
            if label not in self.clusters:
                self.clusters[label] = []
                self.centroids[label] = embedding
            else:
                # Update centroid (moving average)
                n = len(self.clusters[label])
                self.centroids[label] = (self.centroids[label] * n + embedding) / (n + 1)
            
            self.clusters[label].append(user_id)
            self.user_to_cluster[user_id] = label
    
    def get_cluster_for_user(self, user_id: int) -> Optional[int]:
        """Get the cluster ID for a user"""
        return self.user_to_cluster.get(user_id)
    
    def get_users_in_cluster(self, cluster_id: int) -> List[int]:
        """Get all user IDs in a cluster"""
        return self.clusters.get(cluster_id, [])
    
    def get_cluster_centroid(self, cluster_id: int) -> Optional[np.ndarray]:
        """Get the centroid embedding for a cluster"""
        return self.centroids.get(cluster_id)
    
    def add_user(self, embedding: np.ndarray, user_id: int) -> None:
        """Add a new user to the clustering model"""
        with self.lock:
            # Find the closest cluster
            if not self.centroids:
                # First user, create a new cluster
                cluster_id = 0
                self.clusters[cluster_id] = [user_id]
                self.centroids[cluster_id] = embedding
                self.user_to_cluster[user_id] = cluster_id
            else:
                # Find closest cluster
                min_dist = float('inf')
                closest_cluster = None
                
                for cluster_id, centroid in self.centroids.items():
                    dist = np.linalg.norm(embedding - centroid)
                    if dist < min_dist:
                        min_dist = dist
                        closest_cluster = cluster_id
                
                # If close enough to an existing cluster, add to it
                if min_dist <= self.eps:
                    cluster_id = closest_cluster
                    n = len(self.clusters[cluster_id])
                    self.centroids[cluster_id] = (self.centroids[cluster_id] * n + embedding) / (n + 1)
                    self.clusters[cluster_id].append(user_id)
                    self.user_to_cluster[user_id] = cluster_id
                else:
                    # Create a new cluster
                    cluster_id = max(self.clusters.keys()) + 1
                    self.clusters[cluster_id] = [user_id]
                    self.centroids[cluster_id] = embedding
                    self.user_to_cluster[user_id] = cluster_id
    
    def remove_user(self, user_id: int) -> None:
        """Remove a user from the clustering model"""
        with self.lock:
            if user_id in self.user_to_cluster:
                cluster_id = self.user_to_cluster[user_id]
                
                # Remove user from cluster
                self.clusters[cluster_id].remove(user_id)
                
                # If cluster is empty, remove it
                if not self.clusters[cluster_id]:
                    del self.clusters[cluster_id]
                    del self.centroids[cluster_id]
                
                # Remove user from mapping
                del self.user_to_cluster[user_id]
    
    def save(self, filepath: str) -> None:
        """Save the clustering model to a file"""
        with open(filepath, 'wb') as f:
            pickle.dump({
                'clusters': self.clusters,
                'user_to_cluster': self.user_to_cluster,
                'centroids': self.centroids,
                'eps': self.eps,
                'min_samples': self.min_samples
            }, f)
    
    @classmethod
    def load(cls, filepath: str) -> 'FaceClustering':
        """Load the clustering model from a file"""
        with open(filepath, 'rb') as f:
            data = pickle.load(f)
        
        clustering = cls(eps=data['eps'], min_samples=data['min_samples'])
        clustering.clusters = data['clusters']
        clustering.user_to_cluster = data['user_to_cluster']
        clustering.centroids = data['centroids']
        return clustering

class TieredFaceRecognition:
    """Implements a tiered approach to face recognition for large datasets"""
    
    def __init__(self, cache_dir: str = "cache"):
        """
        Initialize the tiered face recognition system
        
        Args:
            cache_dir: Directory to store cache files
        """
        self.cache_dir = cache_dir
        os.makedirs(cache_dir, exist_ok=True)
        
        # Initialize components
        self.lsh = LocalitySensitiveHashing()
        self.clustering = FaceClustering()
        
        # Store face encodings
        self.face_encodings = {}
        
        # Performance metrics
        self.metrics = {
            'total_queries': 0,
            'lsh_candidates': 0,
            'clustering_candidates': 0,
            'full_comparisons': 0,
            'cache_hits': 0,
            'recognition_times': []
        }
        
        # Lock for thread safety
        self.lock = threading.Lock()
        
        # Load cached data if available
        self._load_cache()
    
    def recognize_face(self, face_image: np.ndarray, threshold: float = 0.6) -> Tuple[Optional[int], float]:
        """
        Recognize a face using the tiered approach
        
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
            self.metrics['total_queries'] += 1
        
        # Step 1: Use LSH to find candidate users
        lsh_candidates = self.lsh.find_candidates(query_embedding, threshold=0.5)
        
        with self.lock:
            self.metrics['lsh_candidates'] += len(lsh_candidates)
        
        # If no candidates, return early
        if not lsh_candidates:
            return None, 0.0
        
        # Step 2: Use clustering to further filter candidates
        clustering_candidates = set()
        for user_id in lsh_candidates:
            cluster_id = self.clustering.get_cluster_for_user(user_id)
            if cluster_id is not None:
                # Add all users in the same cluster
                clustering_candidates.update(self.clustering.get_users_in_cluster(cluster_id))
        
        with self.lock:
            self.metrics['clustering_candidates'] += len(clustering_candidates)
        
        # If no clustering candidates, return early
        if not clustering_candidates:
            return None, 0.0
        
        # Step 3: Perform full comparison on remaining candidates
        best_match = None
        best_distance = float('inf')
        
        for user_id in clustering_candidates:
            if user_id in self.face_encodings:
                distance = np.linalg.norm(query_embedding - self.face_encodings[user_id])
                if distance < best_distance:
                    best_distance = distance
                    best_match = user_id
        
        with self.lock:
            self.metrics['full_comparisons'] += len(clustering_candidates)
        
        # Convert distance to confidence (1 - normalized distance)
        max_distance = 1.0
        confidence = max(0.0, 1.0 - (best_distance / max_distance))
        
        # Update metrics
        with self.lock:
            self.metrics['recognition_times'].append(time.time() - start_time)
        
        # Return result if confidence exceeds threshold
        if confidence >= threshold:
            return best_match, confidence
        else:
            return None, 0.0
    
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
        
        with self.lock:
            # Add to face encodings
            self.face_encodings[user_id] = face_encoding
            
            # Add to LSH index
            self.lsh.add_embedding(face_encoding, user_id)
            
            # Add to clustering model
            self.clustering.add_user(face_encoding, user_id)
            
            # Save cache
            self._save_cache()
    
    def remove_user(self, user_id: int) -> None:
        """
        Remove a user from the recognition system
        
        Args:
            user_id: User ID
        """
        with self.lock:
            # Remove from face encodings
            if user_id in self.face_encodings:
                del self.face_encodings[user_id]
            
            # Remove from LSH index
            self.lsh.remove_embedding(user_id)
            
            # Remove from clustering model
            self.clustering.remove_user(user_id)
            
            # Save cache
            self._save_cache()
    
    def _save_cache(self) -> None:
        """Save cached data to disk"""
        try:
            cache_file = os.path.join(self.cache_dir, "tiered_recognition.pkl")
            with open(cache_file, 'wb') as f:
                pickle.dump({
                    'face_encodings': self.face_encodings,
                    'metrics': self.metrics
                }, f)
            logger.info("Saved cache to disk")
        except Exception as e:
            logger.error(f"Error saving cache: {e}")
    
    def _load_cache(self) -> None:
        """Load cached data from disk"""
        try:
            cache_file = os.path.join(self.cache_dir, "tiered_recognition.pkl")
            if os.path.exists(cache_file):
                with open(cache_file, 'rb') as f:
                    data = pickle.load(f)
                    self.face_encodings = data['face_encodings']
                    self.metrics = data['metrics']
                logger.info("Loaded cache from disk")
        except Exception as e:
            logger.error(f"Error loading cache: {e}")
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get performance metrics for the recognition system"""
        with self.lock:
            metrics = self.metrics.copy()
            
            # Calculate average recognition time
            if metrics['recognition_times']:
                metrics['avg_recognition_time'] = sum(metrics['recognition_times']) / len(metrics['recognition_times'])
            else:
                metrics['avg_recognition_time'] = 0.0
            
            # Calculate reduction ratios
            total_encodings = len(self.face_encodings)
            if metrics['total_queries'] > 0 and total_encodings > 0:
                metrics['lsh_reduction'] = 1.0 - (metrics['lsh_candidates'] / (metrics['total_queries'] * total_encodings))
                metrics['clustering_reduction'] = 1.0 - (metrics['clustering_candidates'] / metrics['lsh_candidates']) if metrics['lsh_candidates'] > 0 else 0.0
                metrics['total_reduction'] = 1.0 - (metrics['full_comparisons'] / (metrics['total_queries'] * total_encodings))
            else:
                metrics['lsh_reduction'] = 0.0
                metrics['clustering_reduction'] = 0.0
                metrics['total_reduction'] = 0.0
            
            return metrics
    
    def reset_metrics(self) -> None:
        """Reset performance metrics"""
        with self.lock:
            self.metrics = {
                'total_queries': 0,
                'lsh_candidates': 0,
                'clustering_candidates': 0,
                'full_comparisons': 0,
                'cache_hits': 0,
                'recognition_times': []
            } 
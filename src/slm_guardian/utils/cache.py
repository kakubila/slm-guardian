"""
Caching utilities for SLM Guardian.
"""
import hashlib
import json
import time
from collections import OrderedDict
from typing import Any, Optional, Dict
from threading import Lock


class LRUCache:
    """Thread-safe LRU cache with TTL support."""
    
    def __init__(self, max_size: int = 1000, ttl_seconds: int = 300):
        """
        Initialize LRU cache.
        
        Args:
            max_size: Maximum number of entries
            ttl_seconds: Time-to-live for entries in seconds
        """
        self.max_size = max_size
        self.ttl_seconds = ttl_seconds
        self._cache: OrderedDict = OrderedDict()
        self._timestamps: Dict[str, float] = {}
        self._lock = Lock()
        self._hits = 0
        self._misses = 0
    
    def _hash_key(self, data: Any) -> str:
        """Generate hash key from data."""
        if isinstance(data, dict):
            # Sort dict for consistent hashing
            json_str = json.dumps(data, sort_keys=True)
        else:
            json_str = json.dumps(data)
        return hashlib.sha256(json_str.encode()).hexdigest()
    
    def get(self, key: Any) -> Optional[Any]:
        """
        Get value from cache.
        
        Args:
            key: Cache key (will be hashed)
            
        Returns:
            Cached value or None if not found/expired
        """
        hash_key = self._hash_key(key)
        
        with self._lock:
            # Check if key exists
            if hash_key not in self._cache:
                self._misses += 1
                return None
            
            # Check if expired
            timestamp = self._timestamps[hash_key]
            if time.time() - timestamp > self.ttl_seconds:
                # Expired - remove and return None
                del self._cache[hash_key]
                del self._timestamps[hash_key]
                self._misses += 1
                return None
            
            # Move to end (most recently used)
            self._cache.move_to_end(hash_key)
            self._hits += 1
            return self._cache[hash_key]
    
    def put(self, key: Any, value: Any) -> None:
        """
        Put value in cache.
        
        Args:
            key: Cache key (will be hashed)
            value: Value to cache
        """
        hash_key = self._hash_key(key)
        
        with self._lock:
            # If key exists, remove it first (will re-add at end)
            if hash_key in self._cache:
                del self._cache[hash_key]
            
            # Add new entry
            self._cache[hash_key] = value
            self._timestamps[hash_key] = time.time()
            
            # Enforce max size
            if len(self._cache) > self.max_size:
                # Remove oldest entry
                oldest_key = next(iter(self._cache))
                del self._cache[oldest_key]
                del self._timestamps[oldest_key]
    
    def clear(self) -> None:
        """Clear all cache entries."""
        with self._lock:
            self._cache.clear()
            self._timestamps.clear()
            self._hits = 0
            self._misses = 0
    
    def stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        with self._lock:
            total_requests = self._hits + self._misses
            hit_rate = self._hits / total_requests if total_requests > 0 else 0.0
            
            return {
                'size': len(self._cache),
                'max_size': self.max_size,
                'hits': self._hits,
                'misses': self._misses,
                'hit_rate': hit_rate,
                'ttl_seconds': self.ttl_seconds
            }
    
    def evict_expired(self) -> int:
        """
        Manually evict expired entries.
        
        Returns:
            Number of entries evicted
        """
        with self._lock:
            current_time = time.time()
            expired_keys = [
                key for key, timestamp in self._timestamps.items()
                if current_time - timestamp > self.ttl_seconds
            ]
            
            for key in expired_keys:
                del self._cache[key]
                del self._timestamps[key]
            
            return len(expired_keys)


class ValidationCache:
    """Specialized cache for validation results."""
    
    def __init__(self, max_size: int = 1000, ttl_seconds: int = 300):
        self._cache = LRUCache(max_size, ttl_seconds)
    
    def get_validation_result(self, input_data: Any) -> Optional[Dict[str, Any]]:
        """Get cached validation result for input."""
        return self._cache.get(input_data)
    
    def cache_validation_result(self, input_data: Any, result: Dict[str, Any]) -> None:
        """Cache validation result for input."""
        self._cache.put(input_data, result)
    
    def stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        return self._cache.stats()
    
    def clear(self) -> None:
        """Clear cache."""
        self._cache.clear()

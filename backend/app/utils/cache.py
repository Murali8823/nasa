"""
Caching utilities for NASA Earth Dashboard
"""
import json
import hashlib
from datetime import datetime, timedelta
from typing import Any, Optional, Dict, Union
from functools import wraps
import asyncio
from pathlib import Path

class InMemoryCache:
    """Simple in-memory cache with TTL support"""
    
    def __init__(self, default_ttl: int = 3600):
        self.cache: Dict[str, Dict[str, Any]] = {}
        self.default_ttl = default_ttl
    
    def _is_expired(self, entry: Dict[str, Any]) -> bool:
        """Check if cache entry is expired"""
        return datetime.utcnow() > entry['expires_at']
    
    def _cleanup_expired(self):
        """Remove expired entries"""
        expired_keys = [
            key for key, entry in self.cache.items() 
            if self._is_expired(entry)
        ]
        for key in expired_keys:
            del self.cache[key]
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        if key not in self.cache:
            return None
        
        entry = self.cache[key]
        if self._is_expired(entry):
            del self.cache[key]
            return None
        
        entry['last_accessed'] = datetime.utcnow()
        return entry['value']
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Set value in cache"""
        ttl = ttl or self.default_ttl
        expires_at = datetime.utcnow() + timedelta(seconds=ttl)
        
        self.cache[key] = {
            'value': value,
            'created_at': datetime.utcnow(),
            'last_accessed': datetime.utcnow(),
            'expires_at': expires_at,
            'ttl': ttl
        }
        
        # Cleanup expired entries periodically
        if len(self.cache) % 100 == 0:
            self._cleanup_expired()
    
    def delete(self, key: str) -> bool:
        """Delete key from cache"""
        if key in self.cache:
            del self.cache[key]
            return True
        return False
    
    def clear(self) -> None:
        """Clear all cache entries"""
        self.cache.clear()
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        self._cleanup_expired()
        total_entries = len(self.cache)
        
        if total_entries == 0:
            return {
                'total_entries': 0,
                'memory_usage_mb': 0,
                'hit_rate': 0.0,
                'oldest_entry': None,
                'newest_entry': None
            }
        
        # Calculate approximate memory usage
        memory_usage = sum(
            len(str(entry['value'])) + len(key) 
            for key, entry in self.cache.items()
        )
        
        # Find oldest and newest entries
        entries_by_age = sorted(
            self.cache.items(), 
            key=lambda x: x[1]['created_at']
        )
        
        return {
            'total_entries': total_entries,
            'memory_usage_mb': memory_usage / (1024 * 1024),
            'oldest_entry': entries_by_age[0][1]['created_at'].isoformat(),
            'newest_entry': entries_by_age[-1][1]['created_at'].isoformat()
        }

class FileCache:
    """File-based cache for persistent storage"""
    
    def __init__(self, cache_dir: str = "cache", default_ttl: int = 3600):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        self.default_ttl = default_ttl
    
    def _get_cache_path(self, key: str) -> Path:
        """Get file path for cache key"""
        # Create safe filename from key
        safe_key = hashlib.md5(key.encode()).hexdigest()
        return self.cache_dir / f"{safe_key}.json"
    
    def _is_expired(self, metadata: Dict[str, Any]) -> bool:
        """Check if cache entry is expired"""
        expires_at = datetime.fromisoformat(metadata['expires_at'])
        return datetime.utcnow() > expires_at
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from file cache"""
        cache_path = self._get_cache_path(key)
        
        if not cache_path.exists():
            return None
        
        try:
            with open(cache_path, 'r') as f:
                cache_data = json.load(f)
            
            if self._is_expired(cache_data['metadata']):
                cache_path.unlink()  # Delete expired file
                return None
            
            # Update last accessed time
            cache_data['metadata']['last_accessed'] = datetime.utcnow().isoformat()
            with open(cache_path, 'w') as f:
                json.dump(cache_data, f)
            
            return cache_data['value']
        
        except (json.JSONDecodeError, KeyError, OSError):
            # Handle corrupted cache files
            if cache_path.exists():
                cache_path.unlink()
            return None
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Set value in file cache"""
        ttl = ttl or self.default_ttl
        expires_at = datetime.utcnow() + timedelta(seconds=ttl)
        
        cache_data = {
            'value': value,
            'metadata': {
                'created_at': datetime.utcnow().isoformat(),
                'last_accessed': datetime.utcnow().isoformat(),
                'expires_at': expires_at.isoformat(),
                'ttl': ttl,
                'key': key
            }
        }
        
        cache_path = self._get_cache_path(key)
        try:
            with open(cache_path, 'w') as f:
                json.dump(cache_data, f, indent=2)
        except OSError:
            # Handle file system errors gracefully
            pass
    
    def delete(self, key: str) -> bool:
        """Delete key from file cache"""
        cache_path = self._get_cache_path(key)
        if cache_path.exists():
            try:
                cache_path.unlink()
                return True
            except OSError:
                pass
        return False
    
    def clear(self) -> None:
        """Clear all cache files"""
        for cache_file in self.cache_dir.glob("*.json"):
            try:
                cache_file.unlink()
            except OSError:
                pass
    
    def cleanup_expired(self) -> int:
        """Remove expired cache files"""
        removed_count = 0
        for cache_file in self.cache_dir.glob("*.json"):
            try:
                with open(cache_file, 'r') as f:
                    cache_data = json.load(f)
                
                if self._is_expired(cache_data['metadata']):
                    cache_file.unlink()
                    removed_count += 1
            
            except (json.JSONDecodeError, KeyError, OSError):
                # Remove corrupted files
                cache_file.unlink()
                removed_count += 1
        
        return removed_count

class CacheManager:
    """Unified cache manager with multiple backends"""
    
    def __init__(self, 
                 memory_cache_ttl: int = 300,  # 5 minutes
                 file_cache_ttl: int = 3600,   # 1 hour
                 cache_dir: str = "cache"):
        self.memory_cache = InMemoryCache(memory_cache_ttl)
        self.file_cache = FileCache(cache_dir, file_cache_ttl)
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache (memory first, then file)"""
        # Try memory cache first
        value = self.memory_cache.get(key)
        if value is not None:
            return value
        
        # Try file cache
        value = self.file_cache.get(key)
        if value is not None:
            # Store in memory cache for faster access
            self.memory_cache.set(key, value)
            return value
        
        return None
    
    def set(self, key: str, value: Any, 
            memory_ttl: Optional[int] = None,
            file_ttl: Optional[int] = None) -> None:
        """Set value in both caches"""
        self.memory_cache.set(key, value, memory_ttl)
        self.file_cache.set(key, value, file_ttl)
    
    def delete(self, key: str) -> bool:
        """Delete key from both caches"""
        memory_deleted = self.memory_cache.delete(key)
        file_deleted = self.file_cache.delete(key)
        return memory_deleted or file_deleted
    
    def clear(self) -> None:
        """Clear both caches"""
        self.memory_cache.clear()
        self.file_cache.clear()
    
    def get_stats(self) -> Dict[str, Any]:
        """Get statistics for both caches"""
        return {
            'memory_cache': self.memory_cache.get_stats(),
            'file_cache': {
                'cache_dir': str(self.file_cache.cache_dir),
                'file_count': len(list(self.file_cache.cache_dir.glob("*.json")))
            }
        }

# Global cache instance
cache_manager = CacheManager()

def cache_key(*args, **kwargs) -> str:
    """Generate cache key from function arguments"""
    key_parts = []
    
    # Add positional arguments
    for arg in args:
        if isinstance(arg, (str, int, float, bool)):
            key_parts.append(str(arg))
        else:
            key_parts.append(str(hash(str(arg))))
    
    # Add keyword arguments
    for k, v in sorted(kwargs.items()):
        if isinstance(v, (str, int, float, bool)):
            key_parts.append(f"{k}={v}")
        else:
            key_parts.append(f"{k}={hash(str(v))}")
    
    return ":".join(key_parts)

def cached(ttl: int = 3600, key_prefix: str = ""):
    """Decorator for caching function results"""
    def decorator(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            # Generate cache key
            func_key = f"{key_prefix}{func.__name__}:{cache_key(*args, **kwargs)}"
            
            # Try to get from cache
            cached_result = cache_manager.get(func_key)
            if cached_result is not None:
                return cached_result
            
            # Execute function and cache result
            result = await func(*args, **kwargs)
            cache_manager.set(func_key, result, memory_ttl=ttl//4, file_ttl=ttl)
            
            return result
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            # Generate cache key
            func_key = f"{key_prefix}{func.__name__}:{cache_key(*args, **kwargs)}"
            
            # Try to get from cache
            cached_result = cache_manager.get(func_key)
            if cached_result is not None:
                return cached_result
            
            # Execute function and cache result
            result = func(*args, **kwargs)
            cache_manager.set(func_key, result, memory_ttl=ttl//4, file_ttl=ttl)
            
            return result
        
        # Return appropriate wrapper based on function type
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator

def invalidate_cache_pattern(pattern: str) -> int:
    """Invalidate cache entries matching a pattern"""
    # This is a simplified implementation
    # In a real Redis cache, you'd use SCAN with pattern matching
    invalidated = 0
    
    # For now, we'll clear all caches if pattern matching is requested
    if pattern:
        cache_manager.clear()
        invalidated = 1
    
    return invalidated
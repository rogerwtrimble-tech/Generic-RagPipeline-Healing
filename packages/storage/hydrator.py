"""
Efficient text hydration from Parquet files with caching.
Optimizes retrieval by caching frequently accessed files.
"""

import pandas as pd
import logging
from pathlib import Path
from typing import Dict, List
from collections import OrderedDict

logger = logging.getLogger(__name__)


class ParquetHydrator:
    """Efficient text hydration from parquet files with LRU caching."""
    
    def __init__(self, parquet_dir: str, cache_size: int = 10):
        """
        Initialize ParquetHydrator.
        
        Args:
            parquet_dir: Directory containing parquet files
            cache_size: Maximum number of parquet files to cache in memory
        """
        self.parquet_dir = Path(parquet_dir)
        self.cache_size = cache_size
        self._cache: OrderedDict[str, pd.DataFrame] = OrderedDict()
        self._cache_hits = 0
        self._cache_misses = 0
    
    def _load_parquet(self, source: str) -> pd.DataFrame:
        """
        Load parquet file with in-memory caching.
        
        Args:
            source: Source filename (e.g., "US7620655.pdf")
            
        Returns:
            DataFrame with id and text columns, or None if not found
        """
        # Check cache first
        if source in self._cache:
            self._cache_hits += 1
            # Move to end (most recently used)
            self._cache.move_to_end(source)
            logger.debug(f"Cache hit for {source}")
            return self._cache[source]
        
        self._cache_misses += 1
        
        # Construct parquet path
        pq_path = self.parquet_dir / f"{source}.parquet"
        if not pq_path.exists():
            logger.warning(f"Parquet not found: {pq_path}")
            return None
        
        try:
            # Only load necessary columns for efficiency
            df = pd.read_parquet(pq_path, columns=["id", "text"])
            
            # Implement LRU cache eviction
            if len(self._cache) >= self.cache_size:
                # Remove oldest (first) item
                oldest = next(iter(self._cache))
                del self._cache[oldest]
                logger.debug(f"Evicted {oldest} from cache")
            
            # Add to cache
            self._cache[source] = df
            logger.info(f"Cached parquet: {source} ({len(df)} rows)")
            return df
            
        except Exception as e:
            logger.error(f"Failed to load {pq_path}: {e}")
            return None
    
    def hydrate_batch(
        self,
        results: List[Dict],
        result_map: Dict[str, Dict]
    ) -> None:
        """
        Hydrate multiple results efficiently by grouping by source.
        
        Args:
            results: List of result dictionaries with metadata
            result_map: Dictionary mapping chunk IDs to result objects (modified in-place)
        """
        # Group chunk IDs by source for efficient batch loading
        by_source = {}
        for r in results:
            src = r.get("metadata", {}).get("source")
            if src:
                by_source.setdefault(src, []).append(r['id'])
        
        logger.info(f"Hydrating text from {len(by_source)} parquet files...")
        
        # Bulk load and merge
        for src, chunk_ids in by_source.items():
            df = self._load_parquet(src)
            if df is not None:
                # Filter to only requested IDs for efficiency
                subset = df[df['id'].isin(chunk_ids)]
                
                # Update result_map with hydrated text
                for _, row in subset.iterrows():
                    chunk_id = row['id']
                    if chunk_id in result_map:
                        result_map[chunk_id]['text'] = row['text']
                
                logger.debug(f"Hydrated {len(subset)} chunks from {src}")
            else:
                logger.warning(f"Using Vector DB text fallback for {src}")
    
    def clear_cache(self):
        """Clear in-memory cache."""
        self._cache.clear()
        self._cache_hits = 0
        self._cache_misses = 0
        logger.info("Parquet cache cleared")
    
    def get_cache_stats(self) -> Dict[str, int]:
        """
        Get cache statistics.
        
        Returns:
            Dictionary with cache hits, misses, and hit rate
        """
        total = self._cache_hits + self._cache_misses
        hit_rate = (self._cache_hits / total * 100) if total > 0 else 0
        
        return {
            "hits": self._cache_hits,
            "misses": self._cache_misses,
            "hit_rate_percent": round(hit_rate, 2),
            "cached_files": len(self._cache)
        }

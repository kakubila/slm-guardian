"""
Monitoring, logging, and metrics for SLM Guardian.
"""
import logging
import json
import time
import hashlib
from datetime import datetime
from typing import Dict, Any, List, Optional
from collections import defaultdict
from threading import Lock


class AuditLogger:
    """Audit trail for all requests and validation results."""
    
    def __init__(self, enabled: bool = True, max_input_length: int = 500):
        self.enabled = enabled
        self.max_input_length = max_input_length
        self.entries: List[Dict[str, Any]] = []
        self._lock = Lock()
        
        # Set up logger
        self.logger = logging.getLogger('slm_guardian.audit')
        if not self.logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)
            self.logger.setLevel(logging.INFO)
    
    def _hash_input(self, input_data: Any) -> str:
        """Create hash of input for privacy."""
        input_str = str(input_data)
        return hashlib.sha256(input_str.encode()).hexdigest()[:16]
    
    def log_input_rejected(self, input_data: Any, reason: str) -> None:
        """Log rejected input."""
        if not self.enabled:
            return
        
        entry = {
            'timestamp': datetime.utcnow().isoformat(),
            'type': 'INPUT_REJECTED',
            'reason': reason,
            'input_hash': self._hash_input(input_data),
            'input_sample': str(input_data)[:self.max_input_length],
        }
        
        with self._lock:
            self.entries.append(entry)
        
        self.logger.warning(f"Input rejected: {reason}")
    
    def log_output_rejected(self, output_data: Any, reason: str) -> None:
        """Log rejected output."""
        if not self.enabled:
            return
        
        entry = {
            'timestamp': datetime.utcnow().isoformat(),
            'type': 'OUTPUT_REJECTED',
            'reason': reason,
            'output_sample': str(output_data)[:200],
        }
        
        with self._lock:
            self.entries.append(entry)
        
        self.logger.warning(f"Output rejected: {reason}")
    
    def log_success(self, input_data: Any, output_data: Any, 
                   input_time_ms: float, output_time_ms: float) -> None:
        """Log successful request."""
        if not self.enabled:
            return
        
        entry = {
            'timestamp': datetime.utcnow().isoformat(),
            'type': 'SUCCESS',
            'input_hash': self._hash_input(input_data),
            'input_length': len(str(input_data)),
            'output_confidence': output_data.get('confidence') if isinstance(output_data, dict) else None,
            'input_filter_time_ms': input_time_ms,
            'output_filter_time_ms': output_time_ms,
            'total_filter_time_ms': input_time_ms + output_time_ms,
        }
        
        with self._lock:
            self.entries.append(entry)
        
        self.logger.info(f"Request successful (filters: {input_time_ms + output_time_ms:.2f}ms)")
    
    def log_model_error(self, error: Exception) -> None:
        """Log model execution error."""
        if not self.enabled:
            return
        
        entry = {
            'timestamp': datetime.utcnow().isoformat(),
            'type': 'MODEL_ERROR',
            'error': str(error),
            'error_type': type(error).__name__,
        }
        
        with self._lock:
            self.entries.append(entry)
        
        self.logger.error(f"Model error: {error}")
    
    def get_entries(self, entry_type: Optional[str] = None, 
                   limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """Get audit log entries."""
        with self._lock:
            entries = self.entries
            
            if entry_type:
                entries = [e for e in entries if e['type'] == entry_type]
            
            if limit:
                entries = entries[-limit:]
            
            return entries.copy()
    
    def clear(self) -> None:
        """Clear audit log."""
        with self._lock:
            self.entries.clear()
    
    def export_json(self, filepath: str) -> None:
        """Export audit log to JSON file."""
        with self._lock:
            with open(filepath, 'w') as f:
                json.dump(self.entries, f, indent=2)


class MetricsCollector:
    """Collect performance and operational metrics."""
    
    def __init__(self, enabled: bool = True):
        self.enabled = enabled
        self._lock = Lock()
        
        # Counters
        self.total_requests = 0
        self.input_rejections = 0
        self.output_rejections = 0
        self.model_errors = 0
        self.fallback_invocations = 0
        self.cache_hits = 0
        self.cache_misses = 0
        
        # Timing (milliseconds)
        self.input_filter_times: List[float] = []
        self.output_filter_times: List[float] = []
        self.model_inference_times: List[float] = []
        self.total_times: List[float] = []
        
        # Keep only recent times for percentile calculation
        self.max_timing_samples = 10000
    
    def record_request(self) -> None:
        """Record a request."""
        if not self.enabled:
            return
        with self._lock:
            self.total_requests += 1
    
    def record_input_rejection(self) -> None:
        """Record input rejection."""
        if not self.enabled:
            return
        with self._lock:
            self.input_rejections += 1
    
    def record_output_rejection(self) -> None:
        """Record output rejection."""
        if not self.enabled:
            return
        with self._lock:
            self.output_rejections += 1
    
    def record_model_error(self) -> None:
        """Record model error."""
        if not self.enabled:
            return
        with self._lock:
            self.model_errors += 1
    
    def record_fallback(self) -> None:
        """Record fallback invocation."""
        if not self.enabled:
            return
        with self._lock:
            self.fallback_invocations += 1
    
    def record_cache_hit(self) -> None:
        """Record cache hit."""
        if not self.enabled:
            return
        with self._lock:
            self.cache_hits += 1
    
    def record_cache_miss(self) -> None:
        """Record cache miss."""
        if not self.enabled:
            return
        with self._lock:
            self.cache_misses += 1
    
    def record_timing(self, input_time_ms: float, output_time_ms: float, 
                     model_time_ms: float, total_time_ms: float) -> None:
        """Record timing metrics."""
        if not self.enabled:
            return
        
        with self._lock:
            self.input_filter_times.append(input_time_ms)
            self.output_filter_times.append(output_time_ms)
            self.model_inference_times.append(model_time_ms)
            self.total_times.append(total_time_ms)
            
            # Keep only recent samples
            if len(self.total_times) > self.max_timing_samples:
                self.input_filter_times = self.input_filter_times[-self.max_timing_samples:]
                self.output_filter_times = self.output_filter_times[-self.max_timing_samples:]
                self.model_inference_times = self.model_inference_times[-self.max_timing_samples:]
                self.total_times = self.total_times[-self.max_timing_samples:]
    
    def _percentile(self, data: List[float], percentile: int) -> float:
        """Calculate percentile."""
        if not data:
            return 0.0
        sorted_data = sorted(data)
        index = int(len(sorted_data) * percentile / 100)
        return sorted_data[min(index, len(sorted_data) - 1)]
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get all metrics."""
        with self._lock:
            total_cache_requests = self.cache_hits + self.cache_misses
            cache_hit_rate = (self.cache_hits / total_cache_requests 
                            if total_cache_requests > 0 else 0.0)
            
            input_rejection_rate = (self.input_rejections / self.total_requests 
                                  if self.total_requests > 0 else 0.0)
            
            output_rejection_rate = (self.output_rejections / self.total_requests 
                                   if self.total_requests > 0 else 0.0)
            
            return {
                'requests': {
                    'total': self.total_requests,
                    'input_rejections': self.input_rejections,
                    'output_rejections': self.output_rejections,
                    'model_errors': self.model_errors,
                    'fallback_invocations': self.fallback_invocations,
                    'input_rejection_rate': input_rejection_rate,
                    'output_rejection_rate': output_rejection_rate,
                },
                'cache': {
                    'hits': self.cache_hits,
                    'misses': self.cache_misses,
                    'hit_rate': cache_hit_rate,
                },
                'latency_ms': {
                    'input_filter': {
                        'p50': self._percentile(self.input_filter_times, 50),
                        'p95': self._percentile(self.input_filter_times, 95),
                        'p99': self._percentile(self.input_filter_times, 99),
                    },
                    'output_filter': {
                        'p50': self._percentile(self.output_filter_times, 50),
                        'p95': self._percentile(self.output_filter_times, 95),
                        'p99': self._percentile(self.output_filter_times, 99),
                    },
                    'model_inference': {
                        'p50': self._percentile(self.model_inference_times, 50),
                        'p95': self._percentile(self.model_inference_times, 95),
                        'p99': self._percentile(self.model_inference_times, 99),
                    },
                    'total': {
                        'p50': self._percentile(self.total_times, 50),
                        'p95': self._percentile(self.total_times, 95),
                        'p99': self._percentile(self.total_times, 99),
                    },
                }
            }
    
    def reset(self) -> None:
        """Reset all metrics."""
        with self._lock:
            self.total_requests = 0
            self.input_rejections = 0
            self.output_rejections = 0
            self.model_errors = 0
            self.fallback_invocations = 0
            self.cache_hits = 0
            self.cache_misses = 0
            self.input_filter_times.clear()
            self.output_filter_times.clear()
            self.model_inference_times.clear()
            self.total_times.clear()
    
    def print_summary(self) -> None:
        """Print metrics summary."""
        metrics = self.get_metrics()
        
        print("\n=== SLM Guardian Metrics ===")
        print(f"\nRequests:")
        print(f"  Total: {metrics['requests']['total']}")
        print(f"  Input Rejections: {metrics['requests']['input_rejections']} "
              f"({metrics['requests']['input_rejection_rate']:.1%})")
        print(f"  Output Rejections: {metrics['requests']['output_rejections']} "
              f"({metrics['requests']['output_rejection_rate']:.1%})")
        print(f"  Model Errors: {metrics['requests']['model_errors']}")
        print(f"  Fallbacks: {metrics['requests']['fallback_invocations']}")
        
        print(f"\nCache:")
        print(f"  Hits: {metrics['cache']['hits']}")
        print(f"  Misses: {metrics['cache']['misses']}")
        print(f"  Hit Rate: {metrics['cache']['hit_rate']:.1%}")
        
        print(f"\nLatency (ms):")
        print(f"  Input Filter:  p50={metrics['latency_ms']['input_filter']['p50']:.1f}  "
              f"p95={metrics['latency_ms']['input_filter']['p95']:.1f}  "
              f"p99={metrics['latency_ms']['input_filter']['p99']:.1f}")
        print(f"  Output Filter: p50={metrics['latency_ms']['output_filter']['p50']:.1f}  "
              f"p95={metrics['latency_ms']['output_filter']['p95']:.1f}  "
              f"p99={metrics['latency_ms']['output_filter']['p99']:.1f}")
        print(f"  Model:         p50={metrics['latency_ms']['model_inference']['p50']:.1f}  "
              f"p95={metrics['latency_ms']['model_inference']['p95']:.1f}  "
              f"p99={metrics['latency_ms']['model_inference']['p99']:.1f}")
        print(f"  Total:         p50={metrics['latency_ms']['total']['p50']:.1f}  "
              f"p95={metrics['latency_ms']['total']['p95']:.1f}  "
              f"p99={metrics['latency_ms']['total']['p99']:.1f}")
        print()

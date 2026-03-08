"""
Main SecureGateway class - the heart of SLM Guardian.
"""
import time
from typing import Any, Optional, Dict, Callable

from .config import Config, FallbackStrategy
from .exceptions import (
    InputRejected, 
    OutputRejected, 
    ModelError, 
    TimeoutError,
    SLMGuardianException
)
from ..filters.input_filters import CompositeInputFilter, InputFilterPresets
from ..filters.output_filters import CompositeOutputFilter, OutputFilterPresets
from ..monitoring.metrics import AuditLogger, MetricsCollector
from ..utils.cache import ValidationCache


class SecureGateway:
    """
    Secure wrapper for Small Language Models.
    
    Provides defense-in-depth protection through:
    - Input validation and sanitization
    - Output validation and sanitization
    - Fallback mechanisms
    - Audit logging
    - Performance metrics
    - Caching
    
    Example:
        >>> from slm_guardian import SecureGateway, Config
        >>> 
        >>> config = Config.balanced()
        >>> gateway = SecureGateway(your_model, config=config)
        >>> result = gateway.query(user_input)
    """
    
    def __init__(
        self,
        model: Any,
        config: Optional[Config] = None,
        input_filter: Optional[CompositeInputFilter] = None,
        output_filter: Optional[CompositeOutputFilter] = None,
        custom_fallback: Optional[Callable] = None
    ):
        """
        Initialize SecureGateway.
        
        Args:
            model: The underlying SLM to wrap (must have a query/predict/generate method)
            config: Configuration object
            input_filter: Custom input filter (uses default if None)
            output_filter: Custom output filter (uses default if None)
            custom_fallback: Custom fallback function
        """
        self.model = model
        self.config = config or Config()
        
        # Set up filters
        self.input_filter = input_filter or InputFilterPresets.standard()
        self.output_filter = output_filter
        
        # Set custom fallback if provided
        if custom_fallback:
            self.config.custom_fallback = custom_fallback
            self.config.fallback_strategy = FallbackStrategy.CUSTOM
        
        # Set up monitoring
        self.audit_logger = AuditLogger(
            enabled=self.config.audit_enabled,
            max_input_length=self.config.max_audit_input_length
        )
        self.metrics = MetricsCollector(enabled=self.config.metrics_enabled)
        
        # Set up caching
        self.cache = ValidationCache(
            max_size=self.config.cache_max_size,
            ttl_seconds=self.config.cache_ttl_seconds
        ) if self.config.enable_caching else None
        
        # Detect model interface
        self._detect_model_interface()
    
    def _detect_model_interface(self):
        """Detect how to call the model."""
        if hasattr(self.model, 'query'):
            self._model_method = 'query'
        elif hasattr(self.model, 'predict'):
            self._model_method = 'predict'
        elif hasattr(self.model, 'generate'):
            self._model_method = 'generate'
        elif hasattr(self.model, '__call__'):
            self._model_method = '__call__'
        else:
            raise ValueError(
                "Model must have one of: query(), predict(), generate(), or __call__()"
            )
    
    def _call_model(self, input_data: Any) -> Any:
        """Call the underlying model."""
        if self._model_method == '__call__':
            return self.model(input_data)
        else:
            method = getattr(self.model, self._model_method)
            return method(input_data)
    
    def _get_fallback(self, reason: str) -> Dict[str, Any]:
        """Get fallback response based on strategy."""
        self.metrics.record_fallback()
        
        if self.config.fallback_strategy == FallbackStrategy.BLOCK:
            # Re-raise the exception
            raise
        
        elif self.config.fallback_strategy == FallbackStrategy.SAFE_DEFAULT:
            return self.config.safe_default_output.copy()
        
        elif self.config.fallback_strategy == FallbackStrategy.CUSTOM:
            if self.config.custom_fallback:
                return self.config.custom_fallback(reason)
            else:
                return self.config.safe_default_output.copy()
        
        else:
            return self.config.safe_default_output.copy()
    
    def query(self, input_data: Any) -> Dict[str, Any]:
        """
        Query the model with input/output validation.
        
        Args:
            input_data: Input to the model
            
        Returns:
            Validated and sanitized output
            
        Raises:
            InputRejected: If input validation fails (in strict mode)
            OutputRejected: If output validation fails (in strict mode)
            ModelError: If model execution fails
        """
        start_time = time.perf_counter()
        self.metrics.record_request()
        
        # Check cache first
        if self.cache:
            cached_result = self.cache.get_validation_result(input_data)
            if cached_result is not None:
                self.metrics.record_cache_hit()
                return cached_result
            self.metrics.record_cache_miss()
        
        try:
            # === INPUT FILTERING ===
            input_start = time.perf_counter()
            try:
                sanitized_input = self.input_filter.process(input_data)
                input_time_ms = (time.perf_counter() - input_start) * 1000
            except InputRejected as e:
                self.metrics.record_input_rejection()
                self.audit_logger.log_input_rejected(input_data, str(e))
                return self._get_fallback(f"Input rejected: {e}")
            except Exception as e:
                self.metrics.record_input_rejection()
                self.audit_logger.log_input_rejected(input_data, f"Unexpected error: {e}")
                return self._get_fallback(f"Input validation error: {e}")
            
            # === MODEL EXECUTION ===
            model_start = time.perf_counter()
            try:
                raw_output = self._call_model(sanitized_input)
                model_time_ms = (time.perf_counter() - model_start) * 1000
            except Exception as e:
                self.metrics.record_model_error()
                self.audit_logger.log_model_error(e)
                return self._get_fallback(f"Model error: {e}")
            
            # === OUTPUT FILTERING ===
            output_start = time.perf_counter()
            try:
                if self.output_filter:
                    validated_output = self.output_filter.process(raw_output)
                else:
                    validated_output = raw_output
                output_time_ms = (time.perf_counter() - output_start) * 1000
            except OutputRejected as e:
                self.metrics.record_output_rejection()
                self.audit_logger.log_output_rejected(raw_output, str(e))
                return self._get_fallback(f"Output rejected: {e}")
            except Exception as e:
                self.metrics.record_output_rejection()
                self.audit_logger.log_output_rejected(raw_output, f"Unexpected error: {e}")
                return self._get_fallback(f"Output validation error: {e}")
            
            # === SUCCESS ===
            total_time_ms = (time.perf_counter() - start_time) * 1000
            
            # Record metrics
            self.metrics.record_timing(
                input_time_ms=input_time_ms,
                output_time_ms=output_time_ms,
                model_time_ms=model_time_ms,
                total_time_ms=total_time_ms
            )
            
            # Log success
            self.audit_logger.log_success(
                input_data=input_data,
                output_data=validated_output,
                input_time_ms=input_time_ms,
                output_time_ms=output_time_ms
            )
            
            # Cache result
            if self.cache:
                self.cache.cache_validation_result(input_data, validated_output)
            
            return validated_output
            
        except Exception as e:
            # Catch-all for any unexpected errors
            if isinstance(e, SLMGuardianException):
                raise
            else:
                self.metrics.record_model_error()
                self.audit_logger.log_model_error(e)
                return self._get_fallback(f"Unexpected error: {e}")
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get performance metrics."""
        return self.metrics.get_metrics()
    
    def print_metrics(self) -> None:
        """Print metrics summary."""
        self.metrics.print_summary()
    
    def get_audit_log(self, entry_type: Optional[str] = None, 
                     limit: Optional[int] = None) -> list:
        """Get audit log entries."""
        return self.audit_logger.get_entries(entry_type, limit)
    
    def export_audit_log(self, filepath: str) -> None:
        """Export audit log to JSON file."""
        self.audit_logger.export_json(filepath)
    
    def clear_cache(self) -> None:
        """Clear validation cache."""
        if self.cache:
            self.cache.clear()
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        if self.cache:
            return self.cache.stats()
        return {}
    
    def reset_metrics(self) -> None:
        """Reset all metrics."""
        self.metrics.reset()
    
    def set_output_filter(self, output_filter: CompositeOutputFilter) -> None:
        """Set or update output filter."""
        self.output_filter = output_filter
    
    def set_input_filter(self, input_filter: CompositeInputFilter) -> None:
        """Set or update input filter."""
        self.input_filter = input_filter


# Convenience function
def secure_model(
    model: Any,
    preset: str = 'balanced',
    **kwargs
) -> SecureGateway:
    """
    Quick way to secure a model with preset configuration.
    
    Args:
        model: Model to secure
        preset: Configuration preset ('strict', 'balanced', 'permissive', 'development')
        **kwargs: Additional arguments passed to SecureGateway
        
    Returns:
        SecureGateway instance
        
    Example:
        >>> secure_model = secure_model(my_slm, preset='strict')
        >>> result = secure_model.query(user_input)
    """
    from .config import ConfigPresets
    
    presets = {
        'strict': ConfigPresets.strict,
        'balanced': ConfigPresets.balanced,
        'permissive': ConfigPresets.permissive,
        'development': ConfigPresets.development,
    }
    
    if preset not in presets:
        raise ValueError(f"Unknown preset: {preset}. Choose from: {list(presets.keys())}")
    
    config = presets[preset]()
    return SecureGateway(model, config=config, **kwargs)

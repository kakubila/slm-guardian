"""
Configuration system for SLM Guardian.
"""
from dataclasses import dataclass, field
from typing import Literal, Optional, Dict, Any
from enum import Enum


class FallbackStrategy(Enum):
    """Strategy for handling validation failures."""
    BLOCK = "block"  # Raise exception
    SAFE_DEFAULT = "safe_default"  # Return conservative default
    CUSTOM = "custom"  # Use custom fallback function


class LogLevel(Enum):
    """Logging levels."""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"


@dataclass
class Config:
    """
    Configuration for SecureGateway.
    
    Attributes:
        input_max_length: Maximum allowed input length in characters
        output_timeout_ms: Maximum time to wait for output validation (milliseconds)
        enable_caching: Whether to cache validated outputs
        cache_ttl_seconds: Time-to-live for cache entries
        rate_limit_rpm: Rate limit in requests per minute (0 = disabled)
        fallback_strategy: How to handle validation failures
        custom_fallback: Custom fallback function (if strategy is CUSTOM)
        log_level: Logging verbosity
        metrics_enabled: Whether to collect performance metrics
        strict_mode: If True, fail on any violation; if False, try to fix/sanitize
        audit_enabled: Whether to log all requests for audit trail
        max_audit_input_length: Max length of input to store in audit log
    """
    # Input validation
    input_max_length: int = 10000
    input_min_length: int = 1
    
    # Output validation
    output_timeout_ms: int = 100
    
    # Caching
    enable_caching: bool = True
    cache_ttl_seconds: int = 300
    cache_max_size: int = 1000
    
    # Rate limiting
    rate_limit_rpm: int = 0  # 0 = disabled
    
    # Fallback behavior
    fallback_strategy: FallbackStrategy = FallbackStrategy.SAFE_DEFAULT
    custom_fallback: Optional[callable] = None
    safe_default_output: Dict[str, Any] = field(default_factory=lambda: {
        'result': 'REVIEW',
        'confidence': 0.0,
        'reasoning': 'Validation failed - manual review required'
    })
    
    # Logging and monitoring
    log_level: LogLevel = LogLevel.INFO
    metrics_enabled: bool = True
    audit_enabled: bool = True
    max_audit_input_length: int = 500
    
    # Validation strictness
    strict_mode: bool = True
    allow_missing_fields: bool = False
    
    # Performance
    parallel_validation: bool = False  # Run independent checks in parallel
    
    def __post_init__(self):
        """Validate configuration."""
        if self.input_max_length < self.input_min_length:
            raise ValueError("input_max_length must be >= input_min_length")
        
        if self.rate_limit_rpm < 0:
            raise ValueError("rate_limit_rpm must be >= 0")
        
        if self.fallback_strategy == FallbackStrategy.CUSTOM and self.custom_fallback is None:
            raise ValueError("custom_fallback must be provided when strategy is CUSTOM")
        
        if self.cache_ttl_seconds <= 0:
            raise ValueError("cache_ttl_seconds must be positive")


# Preset configurations for common use cases
class ConfigPresets:
    """Pre-configured settings for common scenarios."""
    
    @staticmethod
    def strict() -> Config:
        """Maximum security, fail on any violation."""
        return Config(
            input_max_length=5000,
            strict_mode=True,
            fallback_strategy=FallbackStrategy.BLOCK,
            rate_limit_rpm=100,
            audit_enabled=True
        )
    
    @staticmethod
    def balanced() -> Config:
        """Balance between security and usability."""
        return Config(
            input_max_length=10000,
            strict_mode=False,
            fallback_strategy=FallbackStrategy.SAFE_DEFAULT,
            rate_limit_rpm=1000,
            audit_enabled=True
        )
    
    @staticmethod
    def permissive() -> Config:
        """Minimal filtering, maximum throughput."""
        return Config(
            input_max_length=50000,
            strict_mode=False,
            fallback_strategy=FallbackStrategy.SAFE_DEFAULT,
            rate_limit_rpm=0,
            audit_enabled=False,
            metrics_enabled=False
        )
    
    @staticmethod
    def development() -> Config:
        """Development/testing mode with verbose logging."""
        return Config(
            log_level=LogLevel.DEBUG,
            strict_mode=False,
            metrics_enabled=True,
            audit_enabled=True,
            enable_caching=False  # Don't cache during development
        )

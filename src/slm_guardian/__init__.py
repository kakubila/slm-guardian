"""
SLM Guardian - Production-ready security wrapper for Small Language Models.

Provides defense-in-depth protection through input/output validation,
sanitization, fallback mechanisms, and comprehensive monitoring.

Example:
    >>> from slm_guardian import SecureGateway, Config
    >>> 
    >>> config = Config()
    >>> gateway = SecureGateway(your_model, config=config)
    >>> result = gateway.query(user_input)

For quick setup with presets:
    >>> from slm_guardian import secure_model
    >>> 
    >>> gateway = secure_model(your_model, preset='balanced')
    >>> result = gateway.query(user_input)
"""

__version__ = "0.1.0"

# Core components
from .core.gateway import SecureGateway, secure_model
from .core.config import Config, ConfigPresets, FallbackStrategy, LogLevel
from .core.exceptions import (
    SLMGuardianException,
    SecurityViolation,
    ValidationError,
    InputRejected,
    OutputRejected,
    ModelError,
    ConfigurationError,
    TimeoutError,
)

# Filters
from .filters.input_filters import (
    InputFilterPresets,
    CompositeInputFilter,
    BaseInputFilter,
    TypeValidator,
    LengthValidator,
    InjectionDetector,
    EncodingValidator,
    InputSanitizer,
    PIIDetector,
    ExecutableContentDetector,
    SQLInjectionDetector,
)

from .filters.output_filters import (
    OutputFilterPresets,
    CompositeOutputFilter,
    BaseOutputFilter,
    StructureValidator,
    TypeEnforcer,
    RangeValidator,
    ConsistencyChecker,
    PIIRedactor,
    ExecutableContentStripper,
    ConfidenceThresholdFilter,
)

# Monitoring
from .monitoring.metrics import AuditLogger, MetricsCollector

# Utils
from .utils.patterns import (
    InjectionPatterns,
    PIIPatterns,
    ExecutablePatterns,
    SQLInjectionPatterns,
)
from .utils.cache import LRUCache, ValidationCache

# Public API
__all__ = [
    # Core
    'SecureGateway',
    'secure_model',
    'Config',
    'ConfigPresets',
    'FallbackStrategy',
    'LogLevel',
    
    # Exceptions
    'SLMGuardianException',
    'SecurityViolation',
    'ValidationError',
    'InputRejected',
    'OutputRejected',
    'ModelError',
    'ConfigurationError',
    'TimeoutError',
    
    # Input Filters
    'InputFilterPresets',
    'CompositeInputFilter',
    'BaseInputFilter',
    'TypeValidator',
    'LengthValidator',
    'InjectionDetector',
    'EncodingValidator',
    'InputSanitizer',
    'PIIDetector',
    'ExecutableContentDetector',
    'SQLInjectionDetector',
    
    # Output Filters
    'OutputFilterPresets',
    'CompositeOutputFilter',
    'BaseOutputFilter',
    'StructureValidator',
    'TypeEnforcer',
    'RangeValidator',
    'ConsistencyChecker',
    'PIIRedactor',
    'ExecutableContentStripper',
    'ConfidenceThresholdFilter',
    
    # Monitoring
    'AuditLogger',
    'MetricsCollector',
    
    # Utils
    'InjectionPatterns',
    'PIIPatterns',
    'ExecutablePatterns',
    'SQLInjectionPatterns',
    'LRUCache',
    'ValidationCache',
]

# SLM Guardian 🛡️

**Production-ready security wrapper for Small Language Models**

Stop bad SLM behavior at the source with defense-in-depth input/output validation, sanitization, and monitoring.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)

---

## Why SLM Guardian?

Small Language Models are powerful but **fundamentally unreliable**:
- They hallucinate confidently
- They're vulnerable to prompt injection  
- They return inconsistent outputs
- They lack uncertainty quantification
- They can leak sensitive data

**SLM Guardian treats your model as an untrusted component** and validates everything that goes in and comes out.

### The Problem

```python
# ❌ Naive approach - dangerous in production
result = fraud_detection_slm.query(user_input)
if result['action'] == 'approve':
    process_payment()  # What could go wrong?
```

**What could go wrong?**
- Prompt injection: User manipulates the model
- Invalid output: Model returns garbage
- Inconsistent logic: High fraud score but "approve"
- PII leakage: Model includes credit card numbers in reasoning
- Missing fields: Downstream code crashes

### The Solution

```python
# ✅ Secure approach - production ready
from slm_guardian import secure_model

secure_slm = secure_model(fraud_detection_slm, preset='strict')
result = secure_slm.query(user_input)  # Validated, sanitized, logged
if result['action'] == 'approve':
    process_payment()  # Safe!
```

**What SLM Guardian does:**
- ✅ Validates and sanitizes all inputs
- ✅ Detects prompt injection attempts  
- ✅ Enforces output schemas and ranges
- ✅ Checks logical consistency
- ✅ Redacts PII automatically
- ✅ Provides safe fallbacks
- ✅ Logs everything for audit
- ✅ Tracks performance metrics

---

## Quick Start

### Installation

```bash
pip install slm-guardian
```

### Basic Usage

```python
from slm_guardian import secure_model

# Wrap your model (works with any SLM)
secure_slm = secure_model(your_slm_instance, preset='balanced')

# Use it like normal, but now it's secure
result = secure_slm.query(user_input)
```

That's it! Your model is now protected.

### Custom Configuration

```python
from slm_guardian import SecureGateway, Config, OutputFilterPresets

config = Config(
    input_max_length=5000,
    strict_mode=True,
    fallback_strategy='safe_default',
    metrics_enabled=True,
)

gateway = SecureGateway(
    model=your_slm,
    config=config,
    output_filter=OutputFilterPresets.fraud_detection()
)

result = gateway.query(transaction_data)
```

---

## Features

### 🔒 Input Security

**Detects and blocks:**
- Prompt injection attempts
- SQL injection patterns
- Executable content (XSS, scripts)
- Encoding attacks
- Excessively long inputs

**Automatically sanitizes:**
- Unicode normalization
- Whitespace cleanup
- PII redaction (optional)

### ✅ Output Validation

**Enforces:**
- Required field presence
- Type checking and conversion
- Numeric range bounds
- Logical consistency rules
- Schema compliance

**Prevents:**
- Missing required fields
- Wrong data types
- Out-of-range values
- Logically inconsistent outputs
- PII leakage in responses

### 🎯 Domain-Specific Presets

**Fraud Detection:**
```python
OutputFilterPresets.fraud_detection()
```
- Validates fraud scores (0-1 range)
- Checks action consistency with scores
- Ensures reasoning is substantial
- Blocks high-confidence contradictions

**Classification:**
```python
OutputFilterPresets.classification()
```
- Validates labels and confidence
- Enforces confidence bounds
- Strips executable content

### 📊 Monitoring & Observability

**Metrics tracked:**
- Request counts (total, rejections, errors)
- Latency percentiles (p50, p95, p99)
- Cache hit rates
- Filter performance

**Audit logging:**
- Every request logged with hash
- Rejection reasons captured
- Timing data recorded
- Exportable to JSON

```python
# View metrics
gateway.print_metrics()

# Export audit log
gateway.export_audit_log('audit.json')
```

### ⚡ Performance Optimizations

- **Caching**: LRU cache with TTL (optional)
- **Pre-compiled regex**: Minimal overhead
- **Short-circuit validation**: Fail fast
- **Typical overhead**: 5-12ms (~2-3% of total time)

---

## Configuration Presets

### Strict Mode
Maximum security, fail on any violation:
```python
from slm_guardian import ConfigPresets

config = ConfigPresets.strict()
gateway = SecureGateway(model, config=config)
```

### Balanced Mode (Recommended)
Security with usability:
```python
config = ConfigPresets.balanced()
```

### Permissive Mode
Minimal filtering, maximum throughput:
```python
config = ConfigPresets.permissive()
```

### Development Mode
Verbose logging, no caching:
```python
config = ConfigPresets.development()
```

---

## Examples

### Fraud Detection (Payment Systems)

See [`examples/fraud_detection.py`](examples/fraud_detection.py) for a complete example.

```python
from slm_guardian import SecureGateway, Config, OutputFilterPresets

# Your fraud detection SLM
fraud_slm = YourFraudDetectionModel()

# Configure for payments
config = Config(
    strict_mode=True,
    fallback_strategy='safe_default',
    safe_default_output={
        'action': 'REVIEW',  # Conservative fallback
        'fraud_score': 0.5,
        'confidence': 0.0,
        'reasoning': 'Validation failed - manual review required'
    }
)

# Secure it
secure_model = SecureGateway(
    model=fraud_slm,
    config=config,
    output_filter=OutputFilterPresets.fraud_detection()
)

# Use it
transaction = {
    'transaction_id': 'TXN001',
    'amount': 9999.00,
    'merchant': 'Unknown Vendor',
}

result = secure_model.query(transaction)
print(f"Action: {result['action']}")
print(f"Fraud Score: {result['fraud_score']}")
```

### Custom Validation Rules

```python
from slm_guardian.filters.output_filters import (
    CompositeOutputFilter,
    ConsistencyChecker,
    RangeValidator,
)

# Define your domain rules
def high_amount_extra_scrutiny(output):
    """Transactions over $10k need extra checks."""
    # Your custom logic here
    return True

# Build custom filter
custom_filter = CompositeOutputFilter([
    RangeValidator({'fraud_score': (0.0, 1.0)}),
    ConsistencyChecker([high_amount_extra_scrutiny]),
])

gateway = SecureGateway(model, output_filter=custom_filter)
```

---

## Testing

Run the test suite:

```bash
pytest tests/ -v
```

Run with coverage:

```bash
pytest tests/ --cov=slm_guardian --cov-report=html
```

---

## Architecture

```
┌─────────────────────────────────────────┐
│         User Input                       │
└──────────────┬──────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────┐
│      Input Filters                        │
│  • Type validation                        │
│  • Length limits                          │
│  • Injection detection                    │
│  • PII redaction                          │
│  • Sanitization                           │
└──────────────┬───────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────┐
│      Your SLM                             │
│  (Any framework: HF, ONNX, custom)       │
└──────────────┬───────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────┐
│      Output Filters                       │
│  • Schema validation                      │
│  • Range checking                         │
│  • Type enforcement                       │
│  • Consistency checks                     │
│  • PII redaction                          │
└──────────────┬───────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────┐
│      Validated Output                     │
│  • Logged for audit                       │
│  • Cached (optional)                      │
│  • Metrics recorded                       │
└──────────────────────────────────────────┘
```

---

## API Reference

### Core Classes

#### `SecureGateway`

Main wrapper class.

```python
SecureGateway(
    model: Any,                              # Your SLM instance
    config: Optional[Config] = None,         # Configuration
    input_filter: Optional[...] = None,      # Custom input filter
    output_filter: Optional[...] = None,     # Custom output filter
    custom_fallback: Optional[Callable] = None  # Custom fallback function
)
```

**Methods:**
- `query(input_data)` - Main query method
- `get_metrics()` - Get performance metrics
- `print_metrics()` - Print metrics summary
- `get_audit_log()` - Get audit log entries
- `export_audit_log(path)` - Export audit log to JSON

#### `Config`

Configuration object with all settings.

```python
Config(
    input_max_length: int = 10000,
    strict_mode: bool = True,
    fallback_strategy: str = 'safe_default',
    metrics_enabled: bool = True,
    audit_enabled: bool = True,
    enable_caching: bool = True,
    # ... many more options
)
```

### Convenience Functions

#### `secure_model()`

Quick way to secure a model:

```python
secure_model(
    model: Any,
    preset: str = 'balanced',  # 'strict', 'balanced', 'permissive', 'development'
    **kwargs
) -> SecureGateway
```

---

## Performance

**Typical latency overhead:** 5-12ms (2-3% of total request time)

```
Total request time: ~100-300ms
├─ Input filtering: 2-5ms
├─ Model inference: 90-280ms  ← The expensive part
└─ Output filtering: 3-7ms
```

**Optimization tips:**
- Use caching for repeated inputs
- Choose appropriate preset (permissive is fastest)
- Disable audit logging in high-throughput scenarios
- Use parallel validation for independent checks

---

## When to Use SLM Guardian

### ✅ Must Have
- **Financial services**: Fraud detection, lending, trading decisions
- **Healthcare**: Diagnosis assistance, treatment recommendations
- **Legal**: Contract analysis, compliance checking
- **Infrastructure**: Security monitoring, incident response

### ✅ Should Have
- Any customer-facing AI application
- Any AI making automated decisions
- Any AI handling sensitive data

### 🤔 Nice to Have
- Internal tools and prototypes
- Low-stakes applications
- Development/testing environments

---

## Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Ensure all tests pass
5. Submit a pull request

---

## License

MIT License - see [LICENSE](LICENSE) file for details.

---

## Citation

If you use SLM Guardian in your research or production systems, please cite:

```bibtex
@software{slm_guardian,
  title = {SLM Guardian: Production-Ready Security for Small Language Models},
  year = {2025},
  url = {https://github.com/yourusername/slm-guardian}
}
```

---

## Support

- **Issues**: [GitHub Issues](https://github.com/yourusername/slm-guardian/issues)
- **Discussions**: [GitHub Discussions](https://github.com/yourusername/slm-guardian/discussions)
- **Documentation**: [Full docs](https://slm-guardian.readthedocs.io)

---

## Acknowledgments

Inspired by decades of web security best practices (input sanitization, output encoding) applied to the emerging field of production AI systems.

---

**Built with ❤️ for teams deploying SLMs in high-stakes applications.**

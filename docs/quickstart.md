# Quickstart Guide

Get started with SLM Guardian in 5 minutes.

## Installation

```bash
# Clone the repository (when published, use: pip install slm-guardian)
cd slm-guardian
pip install -e .
```

## Basic Usage

### Step 1: Import

```python
from slm_guardian import secure_model
```

### Step 2: Secure Your Model

```python
# You have an existing SLM
your_slm = YourLanguageModel()

# Wrap it with SLM Guardian
secure_slm = secure_model(your_slm, preset='balanced')
```

### Step 3: Use It

```python
# Query as normal - but now it's validated
result = secure_slm.query("Your input here")
```

That's it! Your model now has:
- ✅ Input validation
- ✅ Output validation  
- ✅ Audit logging
- ✅ Performance metrics
- ✅ Safe fallbacks

## Example: Fraud Detection

```python
from slm_guardian import SecureGateway, Config, OutputFilterPresets

# Your fraud detection model
fraud_model = YourFraudDetectionSLM()

# Configure for high-stakes fraud detection
config = Config(
    strict_mode=True,
    fallback_strategy='safe_default',
    safe_default_output={
        'action': 'REVIEW',  # Conservative fallback
        'fraud_score': 0.5,
        'confidence': 0.0,
    }
)

# Use fraud detection preset filters
secure_model = SecureGateway(
    model=fraud_model,
    config=config,
    output_filter=OutputFilterPresets.fraud_detection()
)

# Process a transaction
transaction = {
    'transaction_id': 'TXN001',
    'amount': 1500.00,
    'merchant': 'Electronics Store',
}

result = secure_model.query(transaction)

print(f"Action: {result['action']}")
print(f"Fraud Score: {result['fraud_score']:.2f}")
print(f"Confidence: {result['confidence']:.2f}")
```

## Viewing Metrics

```python
# Print metrics summary
secure_model.print_metrics()

# Or get metrics programmatically
metrics = secure_model.get_metrics()
print(f"Total requests: {metrics['requests']['total']}")
print(f"Average latency: {metrics['latency_ms']['total']['p50']:.1f}ms")
```

## Viewing Audit Log

```python
# Get audit entries
audit_log = secure_model.get_audit_log()

# Show rejections only
rejections = secure_model.get_audit_log(entry_type='OUTPUT_REJECTED')
print(f"Found {len(rejections)} rejected outputs")

# Export to JSON
secure_model.export_audit_log('audit_log.json')
```

## Configuration Presets

Choose a preset that matches your needs:

### Strict (High Security)
```python
from slm_guardian import ConfigPresets, SecureGateway

config = ConfigPresets.strict()
gateway = SecureGateway(model, config=config)
```
- Maximum validation
- Fails on any violation
- Shorter input limits
- Full audit logging

### Balanced (Recommended)
```python
config = ConfigPresets.balanced()
```
- Security with usability
- Attempts to fix minor issues
- Standard input limits
- Full audit logging

### Permissive (High Throughput)
```python
config = ConfigPresets.permissive()
```
- Minimal filtering
- Maximum performance
- Longer input limits
- Reduced logging

### Development
```python
config = ConfigPresets.development()
```
- Verbose logging
- No caching
- Helpful for debugging

## Custom Filters

Add your own validation logic:

```python
from slm_guardian.filters.output_filters import BaseOutputFilter, CompositeOutputFilter

class MyCustomFilter(BaseOutputFilter):
    def validate(self, output):
        # Your validation logic
        return output.get('score') < 1.0
    
    def sanitize(self, output):
        # Your sanitization logic
        if not self.validate(output):
            output['score'] = 1.0
        return output

# Use it
custom_filter = CompositeOutputFilter([
    MyCustomFilter(),
    # ... other filters
])

gateway = SecureGateway(model, output_filter=custom_filter)
```

## Testing Your Integration

```python
# Run the tests
cd slm-guardian
pytest tests/ -v
```

## Next Steps

- Read the full [README](README.md) for detailed documentation
- Check out [examples/fraud_detection.py](examples/fraud_detection.py) for a complete example
- Explore custom filters in the [API Reference](README.md#api-reference)
- Run the test suite to see all features in action

## Common Patterns

### Pattern 1: Wrapping HuggingFace Models

```python
from transformers import pipeline
from slm_guardian import secure_model

hf_model = pipeline("text-classification", model="your-model")
secure_hf = secure_model(hf_model, preset='balanced')

result = secure_hf.query("input text")
```

### Pattern 2: Custom Fallback Logic

```python
def my_fallback(reason: str):
    """Custom fallback based on failure reason."""
    if 'PII' in reason:
        return {'status': 'rejected', 'reason': 'Privacy violation'}
    else:
        return {'status': 'error', 'reason': 'Please try again'}

config = Config(
    fallback_strategy='custom',
    custom_fallback=my_fallback
)

gateway = SecureGateway(model, config=config)
```

### Pattern 3: Monitoring in Production

```python
# Periodic metrics export
import schedule
import time

def export_metrics():
    metrics = gateway.get_metrics()
    # Send to your monitoring system
    # e.g., CloudWatch, DataDog, Prometheus
    print(f"Requests/hour: {metrics['requests']['total']}")

schedule.every(1).hours.do(export_metrics)

while True:
    schedule.run_pending()
    time.sleep(60)
```

## Troubleshooting

### Issue: "Model must have one of: query(), predict(), generate()"
**Solution**: Your model needs one of these methods. Add a wrapper:

```python
class ModelWrapper:
    def __init__(self, model):
        self.model = model
    
    def query(self, input):
        return self.model.your_method(input)

wrapped_model = ModelWrapper(your_model)
gateway = SecureGateway(wrapped_model)
```

### Issue: Too many outputs rejected
**Solution**: Switch to permissive mode or customize filters:

```python
config = ConfigPresets.permissive()
# Or disable strict mode
config = Config(strict_mode=False)
```

### Issue: High latency
**Solution**: Enable caching and optimize:

```python
config = Config(
    enable_caching=True,
    cache_ttl_seconds=300,
    metrics_enabled=False,  # Disable if not needed
    audit_enabled=False,    # Disable in high-throughput scenarios
)
```

## Getting Help

- **Issues**: Report bugs on [GitHub Issues](https://github.com/yourusername/slm-guardian/issues)
- **Questions**: Ask in [GitHub Discussions](https://github.com/yourusername/slm-guardian/discussions)
- **Examples**: Check the `examples/` directory

---

Happy securing! 🛡️

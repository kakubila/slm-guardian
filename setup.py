"""Setup script for SLM Guardian."""

from setuptools import setup, find_packages
from pathlib import Path

# Read README for long description
this_directory = Path(__file__).parent
long_description = (this_directory / "README.md").read_text()

setup(
    name="slm-guardian",
    version="0.1.0",
    author="Your Name",
    author_email="your.email@example.com",
    description="Production-ready security wrapper for Small Language Models",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/slm-guardian",
    project_urls={
        "Bug Tracker": "https://github.com/yourusername/slm-guardian/issues",
        "Documentation": "https://github.com/yourusername/slm-guardian",
        "Source Code": "https://github.com/yourusername/slm-guardian",
    },
    package_dir={"": "src"},
    packages=find_packages(where="src"),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Intended Audience :: Science/Research",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
        "Topic :: Security",
        "Topic :: Software Development :: Libraries :: Python Modules",
    ],
    python_requires=">=3.9",
    install_requires=[
        # No external dependencies for core functionality!
        # Optional dependencies listed below
    ],
    extras_require={
        "dev": [
            "pytest>=7.0",
            "pytest-cov>=4.0",
            "black>=23.0",
            "flake8>=6.0",
            "mypy>=1.0",
        ],
        "examples": [
            # For running examples
        ],
    },
    keywords=[
        "llm",
        "slm",
        "security",
        "validation",
        "ml-ops",
        "machine-learning",
        "artificial-intelligence",
        "prompt-injection",
        "model-security",
        "fraud-detection",
    ],
)

"""
Shared test fixtures and configuration
"""
import pytest
import sys
import os
from pathlib import Path

# Set environment variables BEFORE any imports
# This prevents ValidationError when Settings() is initialized during imports
os.environ.setdefault("TURNEO_API_URL", "https://api.test.turneo.co")
os.environ.setdefault("TURNEO_API_KEY", "test_key")
os.environ.setdefault("CLAUDE_API_KEY", "test_claude_key")
os.environ.setdefault("CLAUDE_MODEL", "claude-3-sonnet-20240229")

# Add project root to Python path (so 'src' can be imported)
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))
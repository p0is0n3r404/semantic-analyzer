"""
Dependency Parser Module
PyPI ve NPM paketlerini indiren ve analiz eden modül
"""

from .parser import DependencyParser
from .pypi_client import PyPIClient
from .npm_client import NPMClient

__all__ = ['DependencyParser', 'PyPIClient', 'NPMClient']

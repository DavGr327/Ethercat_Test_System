"""
EtherCAT Diagnostic Tool
Strumento di diagnostica per reti EtherCAT su Raspberry Pi + CODESYS.
"""

__version__ = "1.0.0"
__author__ = "Davide"

from .core import EtherCATCore
from .cli import EtherCATCLI, run_cli
from .models import (
    ECState, LinkStatus, NetworkInterface, SlaveInfo,
    RingStatus, DiagnosticResult, NetworkScanResult, SystemInfo
)

__all__ = [
    "EtherCATCore",
    "EtherCATCLI",
    "run_cli",
    "ECState",
    "LinkStatus",
    "NetworkInterface",
    "SlaveInfo",
    "RingStatus",
    "DiagnosticResult",
    "NetworkScanResult",
    "SystemInfo",
]

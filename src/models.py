"""
EtherCAT Diagnostic Tool - Data Models
Modelli dati per la diagnostica EtherCAT.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from enum import Enum
from datetime import datetime


class ECState(Enum):
    """Stati EtherCAT."""
    NONE = 0x00
    INIT = 0x01
    PREOP = 0x02
    BOOT = 0x03
    SAFEOP = 0x04
    OP = 0x08
    ERROR = 0x10
    
    @classmethod
    def from_value(cls, value: int) -> "ECState":
        """Crea stato da valore numerico."""
        # Maschera per lo stato base (ignora flag errore)
        base_state = value & 0x0F
        for state in cls:
            if state.value == base_state:
                return state
        return cls.NONE
    
    @property
    def display_name(self) -> str:
        """Nome visualizzabile."""
        names = {
            ECState.NONE: "NONE",
            ECState.INIT: "INIT",
            ECState.PREOP: "PRE-OP",
            ECState.BOOT: "BOOT",
            ECState.SAFEOP: "SAFE-OP",
            ECState.OP: "OP",
            ECState.ERROR: "ERROR",
        }
        return names.get(self, "UNKNOWN")
    
    @property
    def is_operational(self) -> bool:
        """True se lo stato è operativo."""
        return self == ECState.OP
    
    @property
    def is_error(self) -> bool:
        """True se c'è errore."""
        return self == ECState.ERROR


class LinkStatus(Enum):
    """Stato del link fisico."""
    UP = "up"
    DOWN = "down"
    UNKNOWN = "unknown"


@dataclass
class NetworkInterface:
    """Interfaccia di rete."""
    name: str
    mac_address: Optional[str] = None
    link_status: LinkStatus = LinkStatus.UNKNOWN
    oper_state: str = "unknown"
    is_ethercat: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "mac_address": self.mac_address,
            "link_status": self.link_status.value,
            "oper_state": self.oper_state,
            "is_ethercat": self.is_ethercat,
        }


@dataclass
class SlaveInfo:
    """Informazioni su uno slave EtherCAT."""
    index: int
    name: str
    manufacturer: int
    product_code: int
    revision: int
    serial: int = 0
    state: ECState = ECState.NONE
    state_raw: int = 0
    has_error: bool = False
    al_status_code: int = 0
    
    # Porte
    port_in_linked: bool = False
    port_out_linked: bool = False
    
    # Contatori errori (se disponibili)
    frame_errors: int = 0
    crc_errors: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "index": self.index,
            "name": self.name,
            "manufacturer": f"0x{self.manufacturer:08X}",
            "product_code": f"0x{self.product_code:08X}",
            "revision": f"0x{self.revision:08X}",
            "serial": self.serial,
            "state": self.state.display_name,
            "state_raw": self.state_raw,
            "has_error": self.has_error,
            "al_status_code": self.al_status_code,
            "port_in_linked": self.port_in_linked,
            "port_out_linked": self.port_out_linked,
            "frame_errors": self.frame_errors,
            "crc_errors": self.crc_errors,
        }
    
    @property
    def manufacturer_name(self) -> str:
        """Ritorna il nome del produttore se noto."""
        manufacturers = {
            0x00000002: "Beckhoff",
            0x000000B9: "SMC",
            0x00000539: "SICK",
            0x00000079: "Balluff",
            0x0000066E: "Metal Work",  # EB80
            0x00000174: "LINAK",
        }
        return manufacturers.get(self.manufacturer, f"Unknown (0x{self.manufacturer:08X})")


@dataclass
class RingStatus:
    """Stato dell'anello di ridondanza."""
    is_closed: bool = False
    is_broken: bool = False
    primary_link: LinkStatus = LinkStatus.UNKNOWN
    redundancy_link: LinkStatus = LinkStatus.UNKNOWN
    break_location: Optional[str] = None
    last_online_slave: Optional[int] = None
    first_offline_slave: Optional[int] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "is_closed": self.is_closed,
            "is_broken": self.is_broken,
            "primary_link": self.primary_link.value,
            "redundancy_link": self.redundancy_link.value,
            "break_location": self.break_location,
            "last_online_slave": self.last_online_slave,
            "first_offline_slave": self.first_offline_slave,
        }


@dataclass
class DiagnosticResult:
    """Risultato di un test diagnostico."""
    test_name: str
    success: bool
    message: str
    details: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "test_name": self.test_name,
            "success": self.success,
            "message": self.message,
            "details": self.details,
            "timestamp": self.timestamp.isoformat(),
        }


@dataclass
class NetworkScanResult:
    """Risultato della scansione di rete."""
    interface: str
    success: bool = False
    error_message: Optional[str] = None
    slave_count: int = 0
    slaves: List[SlaveInfo] = field(default_factory=list)
    ring_status: Optional[RingStatus] = None
    interfaces: List[NetworkInterface] = field(default_factory=list)
    scan_time: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "interface": self.interface,
            "success": self.success,
            "error_message": self.error_message,
            "slave_count": self.slave_count,
            "slaves": [s.to_dict() for s in self.slaves],
            "ring_status": self.ring_status.to_dict() if self.ring_status else None,
            "interfaces": [i.to_dict() for i in self.interfaces],
            "scan_time": self.scan_time.isoformat(),
        }
    
    @property
    def slaves_in_op(self) -> int:
        """Conta gli slave in stato OP."""
        return sum(1 for s in self.slaves if s.state.is_operational)
    
    @property
    def slaves_with_error(self) -> int:
        """Conta gli slave con errore."""
        return sum(1 for s in self.slaves if s.has_error)


@dataclass
class SystemInfo:
    """Informazioni di sistema."""
    hostname: str = ""
    os_version: str = ""
    kernel_version: str = ""
    python_version: str = ""
    pysoem_version: str = ""
    codesys_running: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "hostname": self.hostname,
            "os_version": self.os_version,
            "kernel_version": self.kernel_version,
            "python_version": self.python_version,
            "pysoem_version": self.pysoem_version,
            "codesys_running": self.codesys_running,
        }

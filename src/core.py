"""
EtherCAT Diagnostic Tool - Core Module
Logica principale per la diagnostica EtherCAT.
Questo modulo è indipendente dall'interfaccia (CLI/Web).
"""

import os
import sys
import time
import socket
import platform
import subprocess
from typing import List, Optional, Dict, Any, Tuple
from datetime import datetime

from .models import (
    ECState, LinkStatus, NetworkInterface, SlaveInfo,
    RingStatus, DiagnosticResult, NetworkScanResult, SystemInfo
)

# Prova a importare pysoem
try:
    import pysoem
    PYSOEM_AVAILABLE = True
except ImportError:
    PYSOEM_AVAILABLE = False


def to_str(value) -> str:
    """Converte bytes in stringa se necessario."""
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode('utf-8', errors='replace')
    return str(value)


class EtherCATCore:
    """
    Core per la diagnostica EtherCAT.
    Contiene tutta la logica di scansione e test.
    Può essere usato sia da CLI che da interfaccia web.
    """
    
    def __init__(self, primary_interface: str = "eth1", 
                 redundancy_interface: str = "eth2"):
        """
        Inizializza il core diagnostico.
        
        Args:
            primary_interface: Interfaccia EtherCAT primaria
            redundancy_interface: Interfaccia EtherCAT ridondanza
        """
        self.primary_interface = primary_interface
        self.redundancy_interface = redundancy_interface
        self._master = None
        self._last_scan: Optional[NetworkScanResult] = None
    
    @property
    def is_pysoem_available(self) -> bool:
        """Verifica se pysoem è disponibile."""
        return PYSOEM_AVAILABLE
    
    @property
    def is_root(self) -> bool:
        """Verifica se siamo root."""
        return os.geteuid() == 0
    
    # =========================================================================
    # SYSTEM INFO
    # =========================================================================
    
    def get_system_info(self) -> SystemInfo:
        """Raccoglie informazioni di sistema."""
        info = SystemInfo()
        
        try:
            info.hostname = to_str(socket.gethostname())
        except:
            info.hostname = "unknown"
        
        try:
            info.os_version = to_str(platform.platform())
        except:
            info.os_version = "unknown"
        
        try:
            info.kernel_version = to_str(platform.release())
        except:
            info.kernel_version = "unknown"
        
        info.python_version = to_str(sys.version.split()[0])
        
        if PYSOEM_AVAILABLE:
            try:
                info.pysoem_version = to_str(pysoem.__version__)
            except:
                info.pysoem_version = "installed"
        else:
            info.pysoem_version = "not installed"
        
        # Verifica se CODESYS è in esecuzione
        info.codesys_running = self._is_codesys_running()
        
        return info
    
    def _is_codesys_running(self) -> bool:
        """Verifica se CODESYS runtime è in esecuzione."""
        try:
            result = subprocess.run(
                ["pgrep", "-f", "codesys"],
                capture_output=True,
                timeout=5
            )
            return result.returncode == 0
        except:
            return False
    
    # =========================================================================
    # NETWORK INTERFACES
    # =========================================================================
    
    def list_network_interfaces(self) -> List[NetworkInterface]:
        """Elenca tutte le interfacce di rete."""
        interfaces = []
        
        try:
            net_path = "/sys/class/net"
            for iface_name in os.listdir(net_path):
                if iface_name == "lo":  # Salta loopback
                    continue
                
                iface = NetworkInterface(name=to_str(iface_name))
                
                # MAC address
                try:
                    with open(f"{net_path}/{iface_name}/address", "r") as f:
                        mac = f.read().strip()
                        iface.mac_address = to_str(mac) if mac else None
                except:
                    iface.mac_address = None
                
                # Stato operativo
                try:
                    with open(f"{net_path}/{iface_name}/operstate", "r") as f:
                        iface.oper_state = to_str(f.read().strip())
                except:
                    iface.oper_state = "unknown"
                
                # Link status
                iface.link_status = self._get_link_status(iface_name)
                
                # È usata per EtherCAT?
                iface.is_ethercat = iface_name in [
                    self.primary_interface, 
                    self.redundancy_interface
                ]
                
                interfaces.append(iface)
                
        except Exception as e:
            print(f"[ERROR] list_network_interfaces: {e}")
        
        return interfaces
    
    def _get_link_status(self, interface: str) -> LinkStatus:
        """Ottiene lo stato del link di un'interfaccia."""
        try:
            with open(f"/sys/class/net/{interface}/carrier", "r") as f:
                carrier = f.read().strip()
                return LinkStatus.UP if carrier == "1" else LinkStatus.DOWN
        except FileNotFoundError:
            return LinkStatus.UNKNOWN
        except Exception:
            return LinkStatus.DOWN
    
    def interface_exists(self, interface: str) -> bool:
        """Verifica se un'interfaccia esiste."""
        return os.path.exists(f"/sys/class/net/{interface}")
    
    def bring_interface_up(self, interface: str) -> Tuple[bool, str]:
        """Porta un'interfaccia UP."""
        try:
            result = subprocess.run(
                ["ip", "link", "set", interface, "up"],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                return True, f"Interfaccia {interface} portata UP"
            else:
                return False, f"Errore: {result.stderr}"
        except Exception as e:
            return False, str(e)
    
    # =========================================================================
    # ETHERCAT ADAPTERS (pysoem)
    # =========================================================================
    
    def list_ethercat_adapters(self) -> List[Dict[str, str]]:
        """Elenca gli adapter disponibili per EtherCAT (via pysoem)."""
        if not PYSOEM_AVAILABLE:
            return []
        
        adapters = []
        try:
            for adapter in pysoem.find_adapters():
                # Converti bytes in str se necessario
                name = to_str(adapter.name)
                desc = to_str(adapter.desc)
                adapters.append({
                    "name": name,
                    "description": desc
                })
        except Exception as e:
            print(f"[ERROR] list_ethercat_adapters: {e}")
        
        return adapters
    
    def detect_ethercat_interface(self) -> Dict[str, Any]:
        """
        Rileva automaticamente quale interfaccia ha dispositivi EtherCAT.
        Prova a scansionare ogni interfaccia e trova quella con slave.
        """
        result = {
            "detected_interface": None,
            "slave_count": 0,
            "tested_interfaces": [],
            "recommended_primary": None,
            "recommended_redundancy": None
        }
        
        if not PYSOEM_AVAILABLE or not self.is_root:
            result["error"] = "pysoem non disponibile o non root"
            return result
        
        adapters = self.list_ethercat_adapters()
        
        for adapter in adapters:
            iface_name = adapter["name"]
            test_result = {
                "interface": iface_name,
                "slave_count": 0,
                "has_slaves": False
            }
            
            try:
                master = pysoem.Master()
                master.open(iface_name)
                num_slaves = master.config_init()
                master.close()
                
                test_result["slave_count"] = num_slaves
                test_result["has_slaves"] = num_slaves > 0
                
                if num_slaves > 0 and result["detected_interface"] is None:
                    result["detected_interface"] = iface_name
                    result["slave_count"] = num_slaves
                    result["recommended_primary"] = iface_name
                    
            except Exception as e:
                test_result["error"] = to_str(str(e))
            
            result["tested_interfaces"].append(test_result)
        
        # Cerca una possibile interfaccia di ridondanza (link up ma senza slave)
        interfaces = self.list_network_interfaces()
        for iface in interfaces:
            if (iface.link_status == LinkStatus.UP and 
                iface.name != result["detected_interface"] and
                iface.name != "lo"):
                # Potrebbe essere la ridondanza
                if result["recommended_redundancy"] is None:
                    result["recommended_redundancy"] = iface.name
        
        return result
    
    # =========================================================================
    # NETWORK SCAN
    # =========================================================================
    
    def scan_network(self, interface: Optional[str] = None) -> NetworkScanResult:
        """
        Scansiona la rete EtherCAT e trova tutti gli slave.
        
        Args:
            interface: Interfaccia da usare (default: primary_interface)
            
        Returns:
            NetworkScanResult con tutti i dati della scansione
        """
        iface = interface or self.primary_interface
        result = NetworkScanResult(interface=to_str(iface))
        
        # Verifica prerequisiti
        if not PYSOEM_AVAILABLE:
            result.success = False
            result.error_message = "pysoem non installato"
            return result
        
        if not self.is_root:
            result.success = False
            result.error_message = "Richiesti permessi root"
            return result
        
        if not self.interface_exists(iface):
            result.success = False
            result.error_message = f"Interfaccia {iface} non esiste"
            return result
        
        # Raccogli info interfacce
        result.interfaces = self.list_network_interfaces()
        
        # Crea master e scansiona
        try:
            master = pysoem.Master()
            master.open(iface)
            
            # Config init - trova tutti gli slave
            num_slaves = master.config_init()
            
            if num_slaves == 0:
                result.success = True
                result.error_message = "Nessuno slave trovato"
                master.close()
                return result
            
            result.slave_count = num_slaves
            result.success = True
            
            # Raccogli info su ogni slave
            for i, slave in enumerate(master.slaves):
                slave_info = SlaveInfo(
                    index=i + 1,
                    name=to_str(slave.name),
                    manufacturer=int(slave.man) if slave.man else 0,
                    product_code=int(slave.id) if slave.id else 0,
                    revision=int(slave.rev) if slave.rev else 0,
                    serial=int(getattr(slave, 'serial', 0) or 0),
                    state_raw=int(slave.state) if slave.state else 0,
                    state=ECState.from_value(int(slave.state) if slave.state else 0),
                    has_error=bool(slave.state & ECState.ERROR.value) if slave.state else False,
                    al_status_code=int(getattr(slave, 'al_status', 0) or 0),
                )
                result.slaves.append(slave_info)
            
            # Analizza stato anello
            result.ring_status = self._analyze_ring_status(result)
            
            master.close()
            
        except Exception as e:
            result.success = False
            result.error_message = to_str(str(e))
            print(f"[ERROR] scan_network: {e}")
        
        self._last_scan = result
        return result
    
    def _analyze_ring_status(self, scan: NetworkScanResult) -> RingStatus:
        """Analizza lo stato dell'anello di ridondanza."""
        status = RingStatus()
        
        # Stato link porte
        status.primary_link = self._get_link_status(self.primary_interface)
        status.redundancy_link = self._get_link_status(self.redundancy_interface)
        
        # Anello chiuso?
        status.is_closed = (
            status.primary_link == LinkStatus.UP and
            status.redundancy_link == LinkStatus.UP
        )
        
        # Anello rotto?
        if not status.is_closed:
            status.is_broken = True
            
            # Trova punto di rottura
            first_offline = None
            last_online = None
            
            for slave in scan.slaves:
                if slave.state.is_operational:
                    last_online = slave.index
                elif first_offline is None:
                    first_offline = slave.index
            
            status.first_offline_slave = first_offline
            status.last_online_slave = last_online
            
            # Descrizione
            if status.primary_link == LinkStatus.DOWN:
                status.break_location = "Cavo primario (eth1 → primo slave)"
            elif status.redundancy_link == LinkStatus.DOWN:
                if first_offline and last_online:
                    status.break_location = f"Tra slave #{last_online} e #{first_offline}"
                else:
                    status.break_location = "Cavo ritorno (ultimo slave → eth2)"
        
        return status
    
    # =========================================================================
    # STATE TRANSITION TEST
    # =========================================================================
    
    def test_state_transition(self, target_state: ECState = ECState.OP,
                              interface: Optional[str] = None,
                              timeout_ms: int = 5000) -> DiagnosticResult:
        """
        Testa la transizione di stato degli slave.
        
        Args:
            target_state: Stato target (default: OP)
            interface: Interfaccia da usare
            timeout_ms: Timeout in millisecondi
            
        Returns:
            DiagnosticResult con esito del test
        """
        iface = interface or self.primary_interface
        result = DiagnosticResult(
            test_name="State Transition Test",
            success=False,
            message=""
        )
        
        if not PYSOEM_AVAILABLE or not self.is_root:
            result.message = "Prerequisiti non soddisfatti"
            return result
        
        try:
            master = pysoem.Master()
            master.open(iface)
            
            num_slaves = master.config_init()
            if num_slaves == 0:
                result.message = "Nessuno slave trovato"
                master.close()
                return result
            
            # Configura mappatura (richiesta per alcuni stati)
            master.config_map()
            
            # Richiedi transizione
            master.state = target_state.value
            master.write_state()
            
            # Attendi
            actual_state = master.state_check(target_state.value, timeout_ms)
            
            if actual_state == target_state.value:
                result.success = True
                result.message = f"Tutti gli slave in {target_state.display_name}"
            else:
                # Trova chi non ha raggiunto lo stato
                failed_slaves = []
                for i, slave in enumerate(master.slaves):
                    if (slave.state & 0x0F) != target_state.value:
                        failed_slaves.append({
                            "index": i + 1,
                            "name": to_str(slave.name),
                            "state": ECState.from_value(slave.state).display_name
                        })
                
                result.message = f"{len(failed_slaves)} slave non hanno raggiunto {target_state.display_name}"
                result.details["failed_slaves"] = failed_slaves
            
            master.close()
            
        except Exception as e:
            result.message = f"Errore: {to_str(str(e))}"
            print(f"[ERROR] test_state_transition: {e}")
        
        return result
    
    # =========================================================================
    # LINK TEST
    # =========================================================================
    
    def test_links(self) -> DiagnosticResult:
        """Testa lo stato dei link fisici."""
        result = DiagnosticResult(
            test_name="Link Status Test",
            success=False,
            message=""
        )
        
        primary_exists = self.interface_exists(self.primary_interface)
        redundancy_exists = self.interface_exists(self.redundancy_interface)
        
        primary_link = self._get_link_status(self.primary_interface) if primary_exists else LinkStatus.UNKNOWN
        redundancy_link = self._get_link_status(self.redundancy_interface) if redundancy_exists else LinkStatus.UNKNOWN
        
        result.details = {
            "primary_interface": to_str(self.primary_interface),
            "primary_exists": primary_exists,
            "primary_link": primary_link.value,
            "redundancy_interface": to_str(self.redundancy_interface),
            "redundancy_exists": redundancy_exists,
            "redundancy_link": redundancy_link.value,
        }
        
        if primary_link == LinkStatus.UP and redundancy_link == LinkStatus.UP:
            result.success = True
            result.message = "Anello chiuso - entrambi i link attivi"
        elif primary_link == LinkStatus.UP and redundancy_link == LinkStatus.DOWN:
            result.success = False
            result.message = "Anello aperto - manca link ridondanza (eth2)"
        elif primary_link == LinkStatus.DOWN and redundancy_link == LinkStatus.UP:
            result.success = False
            result.message = "Problema critico - manca link primario (eth1)"
        else:
            result.success = False
            result.message = "Nessun link attivo"
        
        return result
    
    # =========================================================================
    # CABLE TEST
    # =========================================================================
    
    def test_return_cable(self) -> DiagnosticResult:
        """
        Test specifico per il cavo di ritorno (ridondanza).
        """
        result = DiagnosticResult(
            test_name="Return Cable Test",
            success=False,
            message=""
        )
        
        # Verifica interfaccia esiste
        if not self.interface_exists(self.redundancy_interface):
            result.message = f"Interfaccia {self.redundancy_interface} non esiste"
            result.details["suggestion"] = "Verifica nome interfaccia con 'ip link show'"
            return result
        
        # Porta UP se necessario
        oper_state = "down"
        try:
            with open(f"/sys/class/net/{self.redundancy_interface}/operstate", "r") as f:
                oper_state = f.read().strip()
        except:
            pass
        
        if oper_state != "up":
            success, msg = self.bring_interface_up(self.redundancy_interface)
            result.details["bring_up"] = to_str(msg)
            time.sleep(1)  # Attendi stabilizzazione
        
        # Verifica link
        link = self._get_link_status(self.redundancy_interface)
        result.details["link_status"] = link.value
        
        if link == LinkStatus.UP:
            result.success = True
            result.message = "Cavo di ritorno OK - Link attivo su " + to_str(self.redundancy_interface)
        else:
            result.success = False
            result.message = "Cavo di ritorno PROBLEMA - Nessun link su " + to_str(self.redundancy_interface)
            result.details["suggestions"] = [
                "Verificare che il cavo sia collegato alla porta OUT dell'ultimo slave",
                "Verificare che il cavo non sia difettoso",
                "Verificare che sia un cavo straight-through (non crossover)",
                "Verificare che l'ultimo slave sia alimentato",
            ]
        
        return result
    
    # =========================================================================
    # FULL DIAGNOSTIC
    # =========================================================================
    
    def run_full_diagnostic(self) -> Dict[str, Any]:
        """
        Esegue una diagnostica completa.
        
        Returns:
            Dizionario con tutti i risultati
        """
        results = {
            "timestamp": datetime.now().isoformat(),
            "system_info": self.get_system_info().to_dict(),
            "tests": {}
        }
        
        # Test link
        link_test = self.test_links()
        results["tests"]["link_status"] = link_test.to_dict()
        
        # Test cavo ritorno
        cable_test = self.test_return_cable()
        results["tests"]["return_cable"] = cable_test.to_dict()
        
        # Scansione rete (se possibile)
        if PYSOEM_AVAILABLE and self.is_root:
            scan = self.scan_network()
            results["network_scan"] = scan.to_dict()
            
            # Test transizione stato (solo se ci sono slave)
            if scan.slave_count > 0:
                state_test = self.test_state_transition(ECState.PREOP)
                results["tests"]["state_transition"] = state_test.to_dict()
        
        return results

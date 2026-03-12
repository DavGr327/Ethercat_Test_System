#!/usr/bin/env python3
"""
EtherCAT Diagnostic Tool - Main Entry Point
Esegui con: sudo python3 run.py

Uso:
    sudo python3 run.py                      # Menu interattivo
    sudo python3 run.py --web                # Avvia interfaccia web
    sudo python3 run.py --scan               # Solo scansione
    sudo python3 run.py --test-ring          # Solo test anello
    sudo python3 run.py --full               # Diagnostica completa (JSON)
    sudo python3 run.py --list-interfaces    # Lista interfacce
"""

import os
import sys
import json
import argparse

# Aggiungi src al path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.core import EtherCATCore
from src.cli import EtherCATCLI, run_cli
from src.models import ECState


def check_root():
    """Verifica permessi root."""
    if os.geteuid() != 0:
        print("❌ Questo script richiede permessi root.")
        print("   Esegui con: sudo python3 run.py")
        print("   Oppure usa: ./start.sh")
        sys.exit(1)


def cmd_web(args):
    """Avvia il server web."""
    check_root()
    
    from src.web.app import run_server
    run_server(host=args.host, port=args.port, debug=args.debug)


def cmd_scan(args):
    """Esegue solo la scansione."""
    check_root()
    
    from rich.console import Console
    from rich.table import Table
    from rich import box
    
    console = Console()
    core = EtherCATCore(args.primary, args.redundancy)
    
    console.print("\n[bold]📡 Scansione EtherCAT...[/bold]\n")
    result = core.scan_network()
    
    if not result.success:
        console.print(f"[red]❌ Errore: {result.error_message}[/red]")
        sys.exit(1)
    
    if result.slave_count == 0:
        console.print("[yellow]⚠️  Nessuno slave trovato[/yellow]")
        sys.exit(0)
    
    # Tabella
    table = Table(title=f"Dispositivi EtherCAT ({result.slave_count})", box=box.ROUNDED)
    table.add_column("#", style="dim")
    table.add_column("Nome", style="cyan")
    table.add_column("Stato")
    table.add_column("Produttore", style="dim")
    
    for slave in result.slaves:
        state = "[green]OP[/green]" if slave.state.is_operational else f"[yellow]{slave.state.display_name}[/yellow]"
        table.add_row(str(slave.index), slave.name, state, slave.manufacturer_name)
    
    console.print(table)
    
    # Output JSON se richiesto
    if args.json:
        print(json.dumps(result.to_dict(), indent=2))


def cmd_test_ring(args):
    """Test anello ridondanza."""
    check_root()
    
    from rich.console import Console
    console = Console()
    core = EtherCATCore(args.primary, args.redundancy)
    
    console.print("\n[bold]🔗 Test Anello Ridondanza[/bold]\n")
    
    # Test link
    link_result = core.test_links()
    console.print(f"Link: {'[green]✅ OK[/green]' if link_result.success else '[red]❌ PROBLEMA[/red]'}")
    console.print(f"   {link_result.message}")
    
    # Test cavo
    cable_result = core.test_return_cable()
    console.print(f"\nCavo ritorno: {'[green]✅ OK[/green]' if cable_result.success else '[red]❌ PROBLEMA[/red]'}")
    console.print(f"   {cable_result.message}")
    
    if not cable_result.success:
        console.print("\n[yellow]Suggerimenti:[/yellow]")
        for s in cable_result.details.get("suggestions", []):
            console.print(f"   • {s}")
    
    # JSON
    if args.json:
        print(json.dumps({
            "link_test": link_result.to_dict(),
            "cable_test": cable_result.to_dict()
        }, indent=2))


def cmd_full(args):
    """Diagnostica completa con output JSON."""
    check_root()
    
    core = EtherCATCore(args.primary, args.redundancy)
    results = core.run_full_diagnostic()
    
    if args.output:
        with open(args.output, "w") as f:
            json.dump(results, f, indent=2)
        print(f"✅ Risultati salvati in: {args.output}")
    else:
        print(json.dumps(results, indent=2))


def cmd_list_interfaces(args):
    """Lista interfacce disponibili."""
    from rich.console import Console
    from rich.table import Table
    from rich import box
    
    console = Console()
    core = EtherCATCore()
    
    interfaces = core.list_network_interfaces()
    
    table = Table(title="Interfacce di Rete", box=box.ROUNDED)
    table.add_column("Nome", style="cyan")
    table.add_column("MAC")
    table.add_column("Stato")
    table.add_column("Link")
    
    for iface in interfaces:
        link = "[green]UP[/green]" if iface.link_status.value == "up" else "[red]DOWN[/red]"
        table.add_row(iface.name, iface.mac_address or "-", iface.oper_state, link)
    
    console.print(table)
    
    # Adattatori EtherCAT
    if core.is_pysoem_available:
        console.print("\n[bold]Adattatori EtherCAT (pysoem):[/bold]")
        adapters = core.list_ethercat_adapters()
        for a in adapters:
            console.print(f"   • {a['name']}: {a['description']}")


def cmd_interactive(args):
    """Menu interattivo."""
    check_root()
    run_cli(args.primary, args.redundancy)


def main():
    parser = argparse.ArgumentParser(
        description="EtherCAT Diagnostic Tool per Raspberry Pi + CODESYS",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Esempi:
    sudo python3 run.py                    # Menu interattivo CLI
    sudo python3 run.py --web              # Avvia interfaccia web
    sudo python3 run.py --web --port 8080  # Web su porta 8080
    sudo python3 run.py --scan             # Scansiona slave
    sudo python3 run.py --scan --json      # Scansiona con output JSON
    sudo python3 run.py --test-ring        # Testa anello ridondanza
    sudo python3 run.py --full -o diag.json # Diagnostica completa
        """
    )
    
    # Opzioni globali
    parser.add_argument("-p", "--primary", default="eth1",
                        help="Interfaccia primaria EtherCAT (default: eth1)")
    parser.add_argument("-r", "--redundancy", default="eth2",
                        help="Interfaccia ridondanza EtherCAT (default: eth2)")
    parser.add_argument("--json", action="store_true",
                        help="Output in formato JSON")
    
    # Comandi
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--web", action="store_true",
                       help="Avvia interfaccia web")
    group.add_argument("--scan", action="store_true",
                       help="Scansiona dispositivi EtherCAT")
    group.add_argument("--test-ring", action="store_true",
                       help="Testa anello ridondanza")
    group.add_argument("--full", action="store_true",
                       help="Esegui diagnostica completa")
    group.add_argument("--list-interfaces", action="store_true",
                       help="Lista interfacce di rete")
    
    # Opzioni web
    parser.add_argument("--host", default="0.0.0.0",
                        help="Host per server web (default: 0.0.0.0)")
    parser.add_argument("--port", type=int, default=5000,
                        help="Porta per server web (default: 5000)")
    parser.add_argument("--debug", action="store_true",
                        help="Abilita modalità debug per web server")
    
    parser.add_argument("-o", "--output",
                        help="File output per --full (default: stdout)")
    
    args = parser.parse_args()
    
    # Esegui comando appropriato
    if args.web:
        cmd_web(args)
    elif args.scan:
        cmd_scan(args)
    elif args.test_ring:
        cmd_test_ring(args)
    elif args.full:
        cmd_full(args)
    elif args.list_interfaces:
        cmd_list_interfaces(args)
    else:
        cmd_interactive(args)


if __name__ == "__main__":
    main()
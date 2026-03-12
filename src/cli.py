"""
EtherCAT Diagnostic Tool - CLI Interface
Interfaccia a linea di comando interattiva.
"""

import sys
import json
from typing import Optional

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich import box
import questionary
from questionary import Style

from .core import EtherCATCore
from .models import ECState, LinkStatus


# Stile personalizzato per questionary
CUSTOM_STYLE = Style([
    ('qmark', 'fg:yellow bold'),
    ('question', 'bold'),
    ('answer', 'fg:green bold'),
    ('pointer', 'fg:yellow bold'),
    ('highlighted', 'fg:yellow bold'),
    ('selected', 'fg:green'),
])

# Console Rich
console = Console()


class EtherCATCLI:
    """Interfaccia CLI interattiva per la diagnostica EtherCAT."""
    
    def __init__(self, primary_interface: str = "eth1",
                 redundancy_interface: str = "eth2"):
        self.core = EtherCATCore(primary_interface, redundancy_interface)
        self.console = console
    
    def print_header(self):
        """Stampa l'header dell'applicazione."""
        header = Text()
        header.append("╔══════════════════════════════════════════════════════╗\n", style="blue")
        header.append("║     ", style="blue")
        header.append("🔧 EtherCAT Diagnostic Tool", style="bold yellow")
        header.append("                   ║\n", style="blue")
        header.append("║     ", style="blue")
        header.append("Raspberry Pi + CODESYS", style="cyan")
        header.append("                         ║\n", style="blue")
        header.append("╚══════════════════════════════════════════════════════╝", style="blue")
        self.console.print(header)
        self.console.print()
    
    def print_system_info(self):
        """Stampa le informazioni di sistema."""
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=self.console,
            transient=True,
        ) as progress:
            progress.add_task("Raccolta info sistema...", total=None)
            info = self.core.get_system_info()
        
        table = Table(title="📋 Informazioni Sistema", box=box.ROUNDED)
        table.add_column("Parametro", style="cyan")
        table.add_column("Valore", style="green")
        
        table.add_row("Hostname", info.hostname)
        table.add_row("OS", info.os_version)
        table.add_row("Kernel", info.kernel_version)
        table.add_row("Python", info.python_version)
        table.add_row("pysoem", info.pysoem_version)
        
        codesys_status = "[red]⚠️  IN ESECUZIONE[/red]" if info.codesys_running else "[green]✅ Non attivo[/green]"
        table.add_row("CODESYS Runtime", codesys_status)
        
        self.console.print(table)
        self.console.print()
        
        if info.codesys_running:
            self.console.print(Panel(
                "[yellow]⚠️  CODESYS è in esecuzione!\n"
                "Per una scansione completa EtherCAT, fermalo con:\n"
                "[bold]sudo systemctl stop codesyscontrol[/bold][/yellow]",
                title="Avviso",
                border_style="yellow"
            ))
    
    def print_interfaces(self):
        """Stampa le interfacce di rete."""
        interfaces = self.core.list_network_interfaces()
        
        table = Table(title="🔌 Interfacce di Rete", box=box.ROUNDED)
        table.add_column("Nome", style="cyan")
        table.add_column("MAC Address", style="dim")
        table.add_column("Stato", style="white")
        table.add_column("Link", style="white")
        table.add_column("EtherCAT", style="white")
        
        for iface in interfaces:
            # Stato
            if iface.oper_state == "up":
                state = "[green]UP[/green]"
            elif iface.oper_state == "down":
                state = "[red]DOWN[/red]"
            else:
                state = f"[yellow]{iface.oper_state}[/yellow]"
            
            # Link
            if iface.link_status == LinkStatus.UP:
                link = "[green]✅ UP[/green]"
            elif iface.link_status == LinkStatus.DOWN:
                link = "[red]❌ DOWN[/red]"
            else:
                link = "[yellow]? UNKNOWN[/yellow]"
            
            # EtherCAT
            if iface.is_ethercat:
                ec = "[green]✓ Sì[/green]"
                if iface.name == self.core.primary_interface:
                    ec += " (Primaria)"
                elif iface.name == self.core.redundancy_interface:
                    ec += " (Ridondanza)"
            else:
                ec = "[dim]-[/dim]"
            
            table.add_row(
                iface.name,
                iface.mac_address or "-",
                state,
                link,
                ec
            )
        
        self.console.print(table)
        self.console.print()
    
    def scan_ethercat(self):
        """Esegue la scansione EtherCAT."""
        if not self.core.is_pysoem_available:
            self.console.print("[red]❌ pysoem non installato![/red]")
            return None
        
        if not self.core.is_root:
            self.console.print("[red]❌ Richiesti permessi root (sudo)![/red]")
            return None
        
        # Mostra interfacce disponibili e permetti selezione
        self.console.print("\n[bold]📡 Scansione EtherCAT[/bold]\n")
        
        # Lista interfacce
        interfaces = self.core.list_network_interfaces()
        adapters = self.core.list_ethercat_adapters()
        
        self.console.print("[bold]Interfacce di rete disponibili:[/bold]")
        for iface in interfaces:
            link = "[green]UP[/green]" if iface.link_status == LinkStatus.UP else "[red]DOWN[/red]"
            self.console.print(f"   • {iface.name}: {link} ({iface.oper_state})")
        
        if adapters:
            self.console.print("\n[bold]Adattatori EtherCAT (pysoem):[/bold]")
            for a in adapters:
                self.console.print(f"   • {a['name']}: {a['description']}")
        
        self.console.print()
        
        # Selezione interfaccia
        iface_names = [i.name for i in interfaces if i.name != "lo"]
        iface_names.append("⬅️  Torna al menu")
        
        selected = questionary.select(
            "Seleziona interfaccia per la scansione EtherCAT:",
            choices=iface_names,
            style=CUSTOM_STYLE
        ).ask()
        
        if selected is None or "Torna" in selected:
            return None
        
        self.console.print(f"\n[cyan]Scansione su interfaccia: {selected}[/cyan]")
        
        # Verifica link
        selected_iface = next((i for i in interfaces if i.name == selected), None)
        if selected_iface and selected_iface.link_status != LinkStatus.UP:
            self.console.print(f"[yellow]⚠️  Attenzione: {selected} non ha link attivo![/yellow]")
            if not questionary.confirm("Continuare comunque?", style=CUSTOM_STYLE).ask():
                return None
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=self.console,
            transient=True,
        ) as progress:
            progress.add_task(f"Scansione rete EtherCAT su {selected}...", total=None)
            result = self.core.scan_network(interface=selected)
        
        if not result.success:
            self.console.print(f"[red]❌ Errore scansione: {result.error_message}[/red]")
            return result
        
        if result.slave_count == 0:
            self.console.print("[yellow]⚠️  Nessuno slave EtherCAT trovato![/yellow]")
            self.console.print("\n[bold]Possibili cause:[/bold]")
            self.console.print("   1. L'interfaccia selezionata non è quella collegata agli slave")
            self.console.print("   2. Gli slave non sono alimentati")
            self.console.print("   3. Il cavo Ethernet non è collegato o è difettoso")
            self.console.print("   4. CODESYS runtime sta usando l'interfaccia (fermalo con: sudo systemctl stop codesyscontrol)")
            self.console.print("   5. L'interfaccia non è configurata per EtherCAT")
            
            # Verifica se CODESYS è attivo
            if self.core.get_system_info().codesys_running:
                self.console.print("\n[red]⚠️  CODESYS è IN ESECUZIONE! Questo potrebbe bloccare la scansione.[/red]")
                self.console.print("[yellow]   Prova: sudo systemctl stop codesyscontrol[/yellow]")
            
            return result
        
        # Tabella slave
        table = Table(
            title=f"📡 Dispositivi EtherCAT Rilevati ({result.slave_count})",
            box=box.ROUNDED
        )
        table.add_column("#", style="dim", width=4)
        table.add_column("Nome", style="cyan", min_width=20)
        table.add_column("Stato", style="white", width=10)
        table.add_column("Produttore", style="dim")
        table.add_column("Product Code", style="dim")
        
        for slave in result.slaves:
            # Stato con icona
            if slave.state.is_operational:
                state = "[green]✅ OP[/green]"
            elif slave.state == ECState.SAFEOP:
                state = "[yellow]⚠️ SAFE-OP[/yellow]"
            elif slave.state == ECState.PREOP:
                state = "[yellow]⚠️ PRE-OP[/yellow]"
            elif slave.state == ECState.INIT:
                state = "[blue]🔄 INIT[/blue]"
            else:
                state = f"[red]❌ {slave.state.display_name}[/red]"
            
            if slave.has_error:
                state += " [red]ERR[/red]"
            
            table.add_row(
                str(slave.index),
                slave.name,
                state,
                slave.manufacturer_name,
                f"0x{slave.product_code:08X}"
            )
        
        self.console.print(table)
        self.console.print()
        
        # Riepilogo
        summary = f"[green]✅ {result.slaves_in_op}[/green] in OP"
        if result.slaves_with_error > 0:
            summary += f" | [red]❌ {result.slaves_with_error}[/red] con errore"
        self.console.print(f"Riepilogo: {summary}")
        self.console.print()
        
        return result
    
    def test_ring(self):
        """Testa l'anello di ridondanza."""
        self.console.print("\n[bold]🔗 Test Anello EtherCAT[/bold]\n")
        
        # Test link
        link_result = self.core.test_links()
        
        # Visualizza risultato
        if link_result.success:
            self.console.print(Panel(
                f"[green]✅ {link_result.message}[/green]\n\n"
                f"Porta primaria ({self.core.primary_interface}): [green]LINK UP[/green]\n"
                f"Porta ridondanza ({self.core.redundancy_interface}): [green]LINK UP[/green]",
                title="Stato Anello",
                border_style="green"
            ))
        else:
            details = link_result.details
            primary_status = "[green]UP[/green]" if details.get("primary_link") == "up" else "[red]DOWN[/red]"
            redundancy_status = "[green]UP[/green]" if details.get("redundancy_link") == "up" else "[red]DOWN[/red]"
            
            self.console.print(Panel(
                f"[red]❌ {link_result.message}[/red]\n\n"
                f"Porta primaria ({self.core.primary_interface}): {primary_status}\n"
                f"Porta ridondanza ({self.core.redundancy_interface}): {redundancy_status}",
                title="Stato Anello",
                border_style="red"
            ))
        
        # Test cavo ritorno
        cable_result = self.core.test_return_cable()
        
        if not cable_result.success:
            self.console.print("\n[bold yellow]💡 Suggerimenti per il cavo di ritorno:[/bold yellow]")
            for suggestion in cable_result.details.get("suggestions", []):
                self.console.print(f"   • {suggestion}")
        
        self.console.print()
    
    def find_break_point(self):
        """Trova il punto di rottura dell'anello."""
        self.console.print("\n[bold]🔍 Ricerca Punto di Rottura[/bold]\n")
        
        # Prima scansiona
        result = self.core.scan_network()
        
        if not result.success:
            self.console.print(f"[red]❌ Errore: {result.error_message}[/red]")
            return
        
        if result.slave_count == 0:
            self.console.print("[yellow]⚠️ Nessuno slave trovato[/yellow]")
            return
        
        ring = result.ring_status
        
        if ring.is_closed:
            self.console.print(Panel(
                "[green]✅ Anello integro - tutti gli slave raggiungibili![/green]",
                title="Risultato",
                border_style="green"
            ))
            return
        
        # Trova il punto di rottura
        if ring.break_location:
            self.console.print(Panel(
                f"[red]❌ ROTTURA RILEVATA[/red]\n\n"
                f"Posizione probabile:\n"
                f"[bold yellow]{ring.break_location}[/bold yellow]\n\n"
                f"Ultimo slave raggiungibile: #{ring.last_online_slave or 'N/A'}\n"
                f"Primo slave non raggiungibile: #{ring.first_offline_slave or 'N/A'}",
                title="Diagnosi Rottura",
                border_style="red"
            ))
            
            self.console.print("\n[bold]🔧 Azioni consigliate:[/bold]")
            self.console.print("   1. Verificare il cavo nel punto indicato")
            self.console.print("   2. Controllare che sia collegato alla porta corretta (OUT → IN)")
            self.console.print("   3. Provare con un cavo diverso")
            self.console.print("   4. Verificare che i dispositivi siano alimentati")
        
        self.console.print()
    
    def run_full_diagnostic(self):
        """Esegue diagnostica completa."""
        self.console.print("\n[bold]🔬 Diagnostica Completa[/bold]\n")
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=self.console,
        ) as progress:
            task = progress.add_task("Esecuzione diagnostica...", total=4)
            
            progress.update(task, description="Test link fisici...")
            results = {"tests": {}}
            results["tests"]["links"] = self.core.test_links().to_dict()
            progress.advance(task)
            
            progress.update(task, description="Test cavo ritorno...")
            results["tests"]["cable"] = self.core.test_return_cable().to_dict()
            progress.advance(task)
            
            progress.update(task, description="Scansione rete...")
            if self.core.is_pysoem_available and self.core.is_root:
                scan = self.core.scan_network()
                results["scan"] = scan.to_dict()
            progress.advance(task)
            
            progress.update(task, description="Analisi risultati...")
            progress.advance(task)
        
        # Mostra risultati
        self.console.print("\n[bold]📊 Risultati Diagnostica[/bold]\n")
        
        # Links
        link_ok = results["tests"]["links"]["success"]
        self.console.print(f"Link fisici: {'[green]✅ OK[/green]' if link_ok else '[red]❌ PROBLEMA[/red]'}")
        
        # Cable
        cable_ok = results["tests"]["cable"]["success"]
        self.console.print(f"Cavo ritorno: {'[green]✅ OK[/green]' if cable_ok else '[red]❌ PROBLEMA[/red]'}")
        
        # Scan
        if "scan" in results:
            scan_ok = results["scan"]["success"]
            slave_count = results["scan"]["slave_count"]
            self.console.print(f"Scansione: {'[green]✅ OK[/green]' if scan_ok else '[red]❌ PROBLEMA[/red]'} ({slave_count} slave)")
        
        self.console.print()
        
        # Chiedi se esportare
        if questionary.confirm("Vuoi esportare i risultati in JSON?", style=CUSTOM_STYLE).ask():
            filename = f"diagnostic_{int(__import__('time').time())}.json"
            with open(filename, "w") as f:
                json.dump(results, f, indent=2)
            self.console.print(f"[green]✅ Salvato in {filename}[/green]")
    
    def main_menu(self):
        """Menu principale interattivo."""
        while True:
            self.console.clear()
            self.print_header()
            
            choices = [
                "📋 Mostra info sistema",
                "🔌 Mostra interfacce di rete",
                "📡 Scansiona dispositivi EtherCAT",
                "🔗 Test anello ridondanza",
                "🔍 Trova punto di rottura",
                "🔬 Diagnostica completa",
                "⚙️  Configura interfacce",
                "❌ Esci"
            ]
            
            choice = questionary.select(
                "Seleziona un'opzione:",
                choices=choices,
                style=CUSTOM_STYLE
            ).ask()
            
            if choice is None or "Esci" in choice:
                self.console.print("\n[yellow]Arrivederci! 👋[/yellow]\n")
                break
            
            self.console.print()
            
            if "info sistema" in choice:
                self.print_system_info()
            elif "interfacce" in choice:
                self.print_interfaces()
            elif "Scansiona" in choice:
                self.scan_ethercat()
            elif "anello" in choice:
                self.test_ring()
            elif "rottura" in choice:
                self.find_break_point()
            elif "Diagnostica completa" in choice:
                self.run_full_diagnostic()
            elif "Configura" in choice:
                self.configure_interfaces()
            
            if "Esci" not in choice:
                questionary.press_any_key_to_continue(
                    message="\nPremi un tasto per continuare..."
                ).ask()
    
    def configure_interfaces(self):
        """Configura le interfacce EtherCAT."""
        self.console.print("\n[bold]⚙️ Configurazione Interfacce[/bold]\n")
        
        # Mostra interfacce disponibili
        interfaces = self.core.list_network_interfaces()
        iface_names = [i.name for i in interfaces]
        
        if not iface_names:
            self.console.print("[red]Nessuna interfaccia trovata![/red]")
            return
        
        self.console.print(f"Configurazione attuale:")
        self.console.print(f"   Primaria: [cyan]{self.core.primary_interface}[/cyan]")
        self.console.print(f"   Ridondanza: [cyan]{self.core.redundancy_interface}[/cyan]\n")
        
        # Seleziona primaria
        primary = questionary.select(
            "Seleziona interfaccia PRIMARIA:",
            choices=iface_names,
            default=self.core.primary_interface if self.core.primary_interface in iface_names else None,
            style=CUSTOM_STYLE
        ).ask()
        
        if primary:
            remaining = [i for i in iface_names if i != primary]
            redundancy = questionary.select(
                "Seleziona interfaccia RIDONDANZA:",
                choices=remaining,
                default=self.core.redundancy_interface if self.core.redundancy_interface in remaining else None,
                style=CUSTOM_STYLE
            ).ask()
            
            if redundancy:
                self.core.primary_interface = primary
                self.core.redundancy_interface = redundancy
                self.console.print(f"\n[green]✅ Configurazione aggiornata![/green]")
                self.console.print(f"   Primaria: {primary}")
                self.console.print(f"   Ridondanza: {redundancy}")


def run_cli(primary_interface: str = "eth1", redundancy_interface: str = "eth2"):
    """Entry point per la CLI."""
    cli = EtherCATCLI(primary_interface, redundancy_interface)
    cli.main_menu()
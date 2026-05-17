from lib.config import Config
from utils.ui import Colors, clear
from art import tprint
from time import sleep
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()

class Settings:
    def __init__(self, db):
        self.db = db
        self.config = Config()

    def show(self):
        clear()
        print(Colors.Cy)
        tprint("Settings")
        
        table = Table(show_header=False, box=None)
        table.add_column("Number", style="bold cyan")
        table.add_column("Option", style="bold white")
        
        options = ["Change Account Status", "Toggle Auto Save History (on/off)", "Clear History", "Back to Main Menu"]
        for i, option in enumerate(options, 1):
            table.add_row(f"[{i}]", option)
        
        console.print(Panel(table, title="Settings Menu", border_style="cyan", expand=False))

        selector = input("\n==> ")
        self.handle_selection(selector)

    def handle_selection(self, selector):
        if selector == "1":
            status = self.config.set_account_status()
            if status:
                console.print("[bold green]Account status changed successfully![/]")
            else:
                console.print("[bold red]Failed to change account status.[/]")
            sleep(2)
        elif selector == "2":
            auto_save_status = self.config.toggle_auto_save()
            if auto_save_status:
                console.print(f"[bold green]Auto Save History toggled successfully! Now: {self.config.get_auto_save()}[/]")
            else:
                console.print("[bold red]Failed to toggle Auto Save History.[/]")
            input("Press Enter to return to settings menu...")
            sleep(1)
        elif selector == "3":
            console.print("[bold white]Clearing history...[/]")
            result = self.db.clear_history()
            if result:
                console.print("[bold green]History cleared successfully![/]")
            else:
                console.print("[bold red]Failed to clear history.[/]")
            sleep(2)
        elif selector == "4":
            console.print("[bold yellow]Returning to Main Menu...[/]")
            sleep(2)
        else:
            console.print("[bold red]Invalid selection. Please try again.[/]")
            sleep(2)

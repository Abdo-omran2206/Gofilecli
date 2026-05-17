from lib.config import Config
from utils.ui import Colors, clear
from art import tprint
from time import sleep
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()

class AccountMenu:
    def __init__(self, db):
        self.db = db
        self.config = Config()

    def show(self):
        clear()
        print(Colors.Ye)
        tprint("Account")

        table = Table(show_header=False, box=None)
        table.add_column("Number", style="bold cyan")
        table.add_column("Option", style="bold white")

        if self.config.get_account_status() == "active" and self.config.get_token() is not None:
            console.print(Panel(f"[bold green]Status: Logged In[/]\n[bold cyan]Token:[/] {self.config.get_token()}", title="Account Info", border_style="green", expand=False))
            table.add_row("[1]", "Logout")
            table.add_row("[2]", "Back to Main Menu")
            console.print(Panel(table, title="Account Menu", border_style="yellow", expand=False))
            
            selector = input("\n==> ")
            if selector == "1":
                is_removed = self.config.remove_token()
                if is_removed:
                    console.print("[bold green]Logged out successfully![/]")
                else:
                    console.print("[bold red]Failed to log out.[/]")
                sleep(1)
            else:
                console.print("[bold yellow]Returning to Main Menu...[/]")
                sleep(1)
        else:
            console.print(Panel("[bold red]Status: Guest[/]", title="Account Info", border_style="red", expand=False))
            table.add_row("[1]", "Login")
            table.add_row("[2]", "Back to Main Menu")
            console.print(Panel(table, title="Account Menu", border_style="yellow", expand=False))
            
            select = input("\n==> ")
            if select == "1":
                token = input("Enter your token: ")
                is_added = self.config.add_token(token)
                if is_added:
                    console.print("[bold green]Token added successfully![/]")
                else:
                    console.print("[bold red]Failed to add token.[/]")
                sleep(1)
            else:
                console.print("[bold yellow]Returning to Main Menu...[/]")
                sleep(1)

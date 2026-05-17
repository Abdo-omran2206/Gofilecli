from cli.parser import create_parser
from lib.db import Database
from lib.config import Config
from utils.ui import Colors, clear
from screens.account_menu import AccountMenu
from screens.settings_menu import Settings
from screens.upload_menu import UploadFile
from screens.history_menu import History
from art import tprint
import os
from time import sleep

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()

# 1. Setup
Config()
db = Database()
db.initDataBase()

def GUI():
    clear()
    print(Colors.Cy)
    tprint("Gofile", font="slant")
    
    table = Table(show_header=False, box=None)
    table.add_column("Number", style="bold cyan")
    table.add_column("Option", style="bold white")
    
    options = ["Upload File(s)", "View History", "Account", "Settings", "Exit"]
    for i, option in enumerate(options, 1):
        table.add_row(f"[{i}]", option)
    
    console.print(Panel(table, title="Main Menu", border_style="cyan", expand=False))

def main():
    try:
        while True:
            GUI()
            selector = input("\nSelect an option: ")
            print()
            if selector == "1":
                UploadFile(db).show()
            elif selector == "2":
                History(db).show()
            elif selector == "3":
                AccountMenu(db).show()
            elif selector == "4":
                Settings(db).show()
            elif selector == "5":
                console.print("[bold red]Exiting the program. Goodbye![/]")
                break
            else:
                console.print("[bold red]Invalid option. Please select a valid number from the menu.[/]")
                sleep(2)
    except KeyboardInterrupt:
        console.print("\n[bold red]Interrupted by user. Exiting...[/]")
    finally:
        db.close()

if __name__ == "__main__":
    parser = create_parser()
    args = parser.parse_args()
    if hasattr(args,"func"):
        args.func(args)
    else:
        GUI()
        main()
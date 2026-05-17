from screens.history_menu import History
from lib.config import Config
from lib.db import Database
from utils.ui import Colors , clear
from screens.upload_menu import UploadFile
from art import tprint
from rich.console import Console
from rich.panel import Panel
from rich.text import Text

console = Console()

clear()
print(Colors.Cy)
tprint("GoFile CLI")
config = Config()
db = Database()  # Initialize the database connection

def handle_version(args):
    version_text = Text("GoFile CLI version 1.0", style="bold cyan")
    console.print(Panel(version_text, title="Version", border_style="cyan"))

def handle_history(args):
    console.print("\n")

    if args.show:
        History(db).view_details(number=args.show)
    if args.delete:
        db.delete_file_from_history(args.delete)
    if args.clear:
        db.clear_history()
    if not (args.show or args.delete or args.clear):
        History(db).show()
    console.print("\n")

def handle_token(args):
    if args.remove:
        result = config.remove_token()
        if result:
            success_msg = Text("✓ API token removed successfully.", style="bold green")
            console.print(Panel(success_msg, title="✅ Success", border_style="green"))
        else:
            error_msg = Text("Failed to remove API token.", style="bold red")
            console.print(Panel(error_msg, title="❌ Error", border_style="red"))
        return
    
    if args.set:
        result = config.add_token(args.set)
        if result:
            success_msg = Text("✓ API token added successfully.", style="bold green")
            console.print(Panel(success_msg, title="✅ Success", border_style="green"))
        else:
            error_msg = Text("Failed to add API token.", style="bold red")
            console.print(Panel(error_msg, title="❌ Error", border_style="red"))
    
    if not (args.set or args.remove):
        current_token = config.get_token()
        if current_token:
            token_msg = Text(f"Current API Token: {current_token}", style="bold cyan")
            console.print(Panel(token_msg, title="API Token", border_style="cyan"))
        else:
            no_token_msg = Text("No API token is currently set.", style="bold yellow")
            console.print(Panel(no_token_msg, title="API Token", border_style="yellow"))

def handle_upload(args):
    upload_screen = UploadFile(db)
    
    console.print("\n")
    if not upload_screen.api_check():
        return
        
    for file_path in args.file_path:
        console.print(f"\n[bold magenta]Processing:[/] [white]{file_path}[/]")
        status_of_save_data_db = False
        
        if file_path.strip() == "":
            error_msg = Text("No file path provided. Please provide a valid file path.", style="bold")
            console.print(Panel(error_msg, title="⚠️  Warning", border_style="yellow"))
            continue
        
        path_type = upload_screen.Check_path(file_path)
        
        if path_type is None:
            error_msg = Text(f"Invalid path. Please provide a valid file or directory path.", style="bold")
            console.print(Panel(error_msg, title="❌ Error", border_style="red"))
            continue
        
        if path_type == "file":
            data = upload_screen.gofile_client.upload_file(file_path)
            if args.no_save:
                status_of_save_data_db = False
            else:
                status_of_save_data_db = upload_screen.save_uploaded_data_core(data, file_path, "file")
        elif path_type == "directory":
            if upload_screen.Token is not None and upload_screen.config.get_account_status() == "active":
                data = upload_screen.gofile_client.upload_folder(file_path)
                if args.no_save:
                    status_of_save_data_db = False
                else:
                    status_of_save_data_db = upload_screen.save_uploaded_data_core(data, file_path, "directory")
            else:
                error_msg = Text("Directory upload requires an active account with a valid API token.", style="bold")
                console.print(Panel(error_msg, title="❌ Error", border_style="red"))
                continue
        else:
            error_msg = Text("Unexpected error occurred while checking the path.", style="bold")
            console.print(Panel(error_msg, title="❌ Error", border_style="red"))
            continue
        
        # Status message
        if status_of_save_data_db and upload_screen.auto_save.lower() == 'true':
            status_msg = Text("✓ File uploaded and data saved to database successfully.", style="bold green")
        else:        
            status_msg = Text("✓ File uploaded successfully", style="bold yellow")
        
        console.print(Panel(status_msg, title="📤 Upload Status", border_style="cyan"))
        
        # Display upload details
        console.print("\n")
        if path_type == "directory":
            console.print(f"[bold cyan]📁 Directory Name:[/] {data[0]['name']}")
            console.print(f"[bold cyan]🔗 Download Link:[/] {data[0]['downloadPage']}")
        else:
            console.print(f"[bold cyan]📄 File Name:[/] {data['name']}")
            console.print(f"[bold cyan]🔗 Download Link:[/] {data['downloadPage']}")
        
        console.print("\n")
        upload_screen.show_download_options(data)

def handle_config(args):
    config = Config()
    
    if args.toggle_autosave:
        result = config.toggle_auto_save()
        if result:
            new_status = config.get_auto_save()
            if new_status.lower() == 'true':
                new_status = "OFF"
            else:
                new_status = "ON"
            status_msg = Text(f"✓ Auto Save History toggled successfully! New status: {new_status}", style="bold green")
            console.print(Panel(status_msg, title="✅ Success", border_style="green"))
        else:
            error_msg = Text("Failed to toggle Auto Save History.", style="bold red")
            console.print(Panel(error_msg, title="❌ Error", border_style="red"))
    
    elif args.get_autosave:
        auto_save_status = config.get_auto_save()
        if auto_save_status.lower() == 'true':
            auto_save_status = "ON"
        else:
            auto_save_status = "OFF"
        status_msg = Text(f"Current Auto Save History setting: {auto_save_status}", style="bold cyan")
        console.print(Panel(status_msg, title="Auto Save History", border_style="cyan"))
    
    elif args.toggle_account_status:
        result = config.set_account_status()
        if result:
            new_status = config.get_account_status()
            if new_status == "active":
                new_status = "guest"
            else:
                new_status = "active"
            status_msg = Text(f"✓ Account status toggled successfully! New status: {new_status}", style="bold green")
            console.print(Panel(status_msg, title="✅ Success", border_style="green"))
        else:
            error_msg = Text("Failed to toggle account status.", style="bold red")
            console.print(Panel(error_msg, title="❌ Error", border_style="red"))
    
    elif args.get_account_status:
        account_status = config.get_account_status()
        status_msg = Text(f"Current account status: {account_status}", style="bold cyan")
        console.print(Panel(status_msg, title="Account Status", border_style="cyan"))
    
    else:
        error_msg = Text("No valid configuration option provided. Please use --help for available options.", style="bold yellow")
        console.print(Panel(error_msg, title="⚠️  Warning", border_style="yellow"))
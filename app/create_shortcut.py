import os
import win32com.client

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))  # COACH_BOT/app/
app_dir    = SCRIPT_DIR                                   # COACH_BOT/app/
pythonw = os.path.join(app_dir, ".coach_env", "Scripts", "python.exe")
main_py    = os.path.join(app_dir, "app", "main.py")
icon       = os.path.join(app_dir, "assets", "coach_icon.ico")
desktop    = os.path.join(os.environ["USERPROFILE"], "Desktop")
lnk_path   = os.path.join(desktop, "Coach AI.lnk")

shell    = win32com.client.Dispatch("WScript.Shell")
shortcut = shell.CreateShortcut(lnk_path)
shortcut.TargetPath       = pythonw
shortcut.Arguments        = f'"{main_py}"'
shortcut.WorkingDirectory = app_dir
shortcut.IconLocation     = icon
shortcut.Description      = "Coach AI"
shortcut.Save()

print(f"Shortcut created: {lnk_path}")
print(f"icon path: {icon}")
print(f"exists: {os.path.exists(icon)}")
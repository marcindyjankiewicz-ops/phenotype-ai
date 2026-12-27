import os
import sys
import threading
import tkinter as tk
from ui_app import FenotypApp

try:
    os.environ["USERPROFILE"] = os.path.expanduser("~")
    if sys.platform == "win32":
        threading.stack_size(2 * 1024 * 1024)
except Exception:
    pass

if __name__ == "__main__":
    root = tk.Tk()
    app = FenotypApp(root, app_mode="research")
    root.mainloop()

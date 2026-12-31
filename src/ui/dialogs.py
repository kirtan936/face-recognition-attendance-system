import tkinter as tk
from tkinter import ttk

class NameInputDialog:
    def __init__(self, parent):
        self.result = None
        
        # Create dialog window
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Enter Name")
        self.dialog.geometry("300x100")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # Center the dialog
        self.dialog.update_idletasks()
        width = self.dialog.winfo_width()
        height = self.dialog.winfo_height()
        x = (self.dialog.winfo_screenwidth() // 2) - (width // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (height // 2)
        self.dialog.geometry(f'{width}x{height}+{x}+{y}')
        
        # Create and pack widgets
        frame = ttk.Frame(self.dialog, padding="10")
        frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(frame, text="Enter name:").pack(pady=5)
        
        self.name_var = tk.StringVar()
        self.name_entry = ttk.Entry(frame, textvariable=self.name_var)
        self.name_entry.pack(pady=5, fill=tk.X)
        self.name_entry.focus_set()
        
        button_frame = ttk.Frame(frame)
        button_frame.pack(pady=5)
        
        ttk.Button(button_frame, text="OK", command=self.on_ok).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Cancel", command=self.on_cancel).pack(side=tk.LEFT)
        
        # Bind Enter key to OK button
        self.name_entry.bind('<Return>', lambda e: self.on_ok())
        
        # Wait for dialog to close
        parent.wait_window(self.dialog)
    
    def on_ok(self):
        """Handle OK button click"""
        name = self.name_var.get().strip()
        if name:
            self.result = name
            self.dialog.destroy()
    
    def on_cancel(self):
        """Handle Cancel button click"""
        self.dialog.destroy() 
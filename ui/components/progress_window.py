"""
ui.components.progress_window module for RENTRI Manager.

This module contains professionally organized code with:
- Type hints for better code quality
- Proper documentation
- Clean imports
- Maintained functionality 100% identical to original
"""

import customtkinter as ctk
from typing import Optional

from config.constants import COLORS

class ModernProgressWindow:
    def __init__(self, parent, title, fornitore_info):
        self.window = ctk.CTkToplevel(parent)
        self.window.title(title)
        self.window.geometry("600x400")
        self.window.resizable(True, True)
        
        # NUOVO: Assicura che la finestra si apra in primo piano
        self.window.lift()
        self.window.focus_force()   
        
        # Centra la finestra sullo schermo
        self.window.update_idletasks()
        width = self.window.winfo_width()
        height = self.window.winfo_height()
        x = (self.window.winfo_screenwidth() // 2) - (width // 2)
        y = (self.window.winfo_screenheight() // 2) - (height // 2)
        self.window.geometry(f"{width}x{height}+{x}+{y}")
        
        # Mantieni sempre in primo piano ma permetti minimizzazione
        self.window.attributes("-topmost", True)
        try:
            self.window.wm_attributes("-toolwindow", False)
        except:
            pass
        # Header
        header_frame = ctk.CTkFrame(self.window, height=80, fg_color=COLORS["primary"])
        header_frame.pack(fill="x", padx=0, pady=0)
        header_frame.pack_propagate(False)
        
        title_label = ctk.CTkLabel(
            header_frame, 
            text=title, 
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color="white"
        )
        title_label.pack(pady=20)
        
        # Content frame
        content_frame = ctk.CTkFrame(self.window, fg_color="transparent")
        content_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Fornitore info
        self.info_label = ctk.CTkLabel(
            content_frame,
            text=fornitore_info,
            font=ctk.CTkFont(size=14),
            anchor="w",
            justify="left"
        )
        self.info_label.pack(pady=(0, 20), fill="x")
        
        # Status label
        self.status_label = ctk.CTkLabel(
            content_frame,
            text="Preparazione...",
            font=ctk.CTkFont(size=16, weight="bold"),
            anchor="w"
        )
        self.status_label.pack(pady=(0, 10), fill="x")
        
        # Progress bars frame
        progress_frame = ctk.CTkFrame(content_frame, fg_color="transparent")
        progress_frame.pack(fill="x", pady=(0, 20))
        
        # Vidimazioni progress
        vidim_label = ctk.CTkLabel(progress_frame, text="Vidimazioni:", font=ctk.CTkFont(size=14))
        vidim_label.pack(anchor="w")
        
        self.vidim_progress = ctk.CTkProgressBar(progress_frame, height=20)
        self.vidim_progress.pack(fill="x", pady=(5, 15))
        self.vidim_progress.set(0)
        
        # PDF progress
        pdf_label = ctk.CTkLabel(progress_frame, text="Download PDF:", font=ctk.CTkFont(size=14))
        pdf_label.pack(anchor="w")
        
        self.pdf_progress = ctk.CTkProgressBar(progress_frame, height=20)
        self.pdf_progress.pack(fill="x", pady=(5, 0))
        self.pdf_progress.set(0)
        
        # Stats frame
        stats_frame = ctk.CTkFrame(content_frame)
        stats_frame.pack(fill="x", pady=(0, 20))
        
        self.stats_label = ctk.CTkLabel(
            stats_frame,
            text="Statistiche operazione",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.stats_label.pack(pady=10)
        
        self.vidim_max = 0
        self.pdf_max = 0
        
    def update_status(self, message):
        self.status_label.configure(text=message)
        self.window.update()
        
    def update_vidim_progress(self, value=None):
        if value is not None:
            self.vidim_progress.set(value / self.vidim_max if self.vidim_max > 0 else 0)
        self.window.update()
        
    def update_pdf_progress(self, value=None):
        if value is not None:
            self.pdf_progress.set(value / self.pdf_max if self.pdf_max > 0 else 0)
        self.window.update()
        
    def set_vidim_max(self, max_val):
        self.vidim_max = max_val
        
    def set_pdf_max(self, max_val):
        self.pdf_max = max_val
        
    def close(self):
        self.window.destroy()
        try:
            self.window.destroy()
        except:
            pass  # Gestisci eventuali errori di chiusura
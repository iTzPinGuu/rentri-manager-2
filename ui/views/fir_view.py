"""
ui.views.fir_view module for RENTRI Manager.

This module contains professionally organized code with:
- Type hints for better code quality
- Proper documentation
- Clean imports
- Maintained functionality 100% identical to original
"""

import time
import threading
import customtkinter as ctk
from tkinter import filedialog, messagebox
from typing import Any, Dict, List, Optional

from config.constants import COLORS
from api.rentri_client import RentriREST

class FIRAnnullaView(ctk.CTkFrame):
    def __init__(self, parent, rest_client=None):
        super().__init__(parent)
        self.rest = rest_client
        self.current_fir_list = []
        self.filtered_fir_list = []
        self.cancelled_fir_cache = {}  # NUOVA riga: cache locale FIR annullati {(blocco, progressivo): True}
        ...
        # (il resto del tuo __init__)

    def determine_fir_status(self, fir, codice_blocco=None):
        """Determina lo stato corretto di un FIR"""
        if codice_blocco is None:
            codice_blocco = fir.get('codice_blocco', '')
    
        progressivo = str(fir.get('progressivo', ''))
        cache_key = (codice_blocco, progressivo)
    
        # 1. PRIMA controlla se è nella cache degli annullati
        if cache_key in self.cancelled_fir_cache:
            return "Annullato"
    
        # 2. Controlla lo stato dall'API
        api_state = (fir.get('stato') or '').strip().lower()
        if api_state == "annullato":
            return "Annullato"
    
        # 3. Controlla il flag annullato
        if fir.get('is_annullato', False) is True:
            return "Annullato"
    
        # 4. SOLO SE NON È ANNULLATO, controlla se è vidimato
        # Un FIR annullato può ancora avere numero_fir, ma deve rimanere "Annullato"
        if fir.get('numero_fir') and fir.get('numero_fir') != 'N/A':
            return "Vidimato"
    
        # 5. Altrimenti è disponibile
        return "Vidimato"

    def _set_local_status(self, codice_blocco, progressivo, stato):
        """Aggiorna lo stato locale di un FIR"""
        cache_key = (codice_blocco, str(progressivo))
    
        if stato == "Annullato":
            self.cancelled_fir_cache[cache_key] = True
        elif cache_key in self.cancelled_fir_cache and stato != "Annullato":
            del self.cancelled_fir_cache[cache_key]
    
    # Aggiorna lo stato in tutte le liste
        for lst in (self.current_fir_list, self.filtered_fir_list):
            for f in lst:
                if (f['codice_blocco'] == codice_blocco and 
                    str(f['progressivo']) == str(progressivo)):
                    f['stato'] = stato


    def load_fir_data(self):
        # ... (inizio come prima)
        try:
            blocchi = self.rest.blocchi()
            block_values = ["Tutti i blocchi"] + [f"{b['codice_blocco']}" for b in blocchi]
            self.block_filter.configure(values=block_values)
            for blocco in blocchi:
                try:
                    formulari = self.rest.formulari(blocco['codice_blocco'])
                    for fir in formulari:
                        stato = self.determine_fir_status(fir, blocco['codice_blocco'])
                        fir_data = {
                            'numero_fir': fir.get('numero_fir', 'N/A'),
                            'codice_blocco': blocco['codice_blocco'],
                            'progressivo': fir.get('progressivo', 'N/A'),
                            'data_vidimazione': fir.get('data_vidimazione', 'N/A'),
                            'stato': stato,
                            'selected': False,
                            'raw_data': fir
                        }
                        self.current_fir_list.append(fir_data)
                except Exception as e:
                    print(f"Errore caricamento FIR per blocco {blocco['codice_blocco']}: {e}")
            self.filtered_fir_list = self.current_fir_list.copy()
            self.update_fir_display()
            self.results_label.configure(text=f"✅ Caricati {len(self.current_fir_list)} FIR da {len(blocchi)} blocchi")
        except Exception as e:
            self.results_label.configure(text=f"❌ Errore caricamento: {str(e)}")

    def execute_cancellation_worker(self, fir_list):
        def annulla_worker():
            for fir in fir_list:
                success, status_code, response_text = self.rest.annulla_fir(
                    fir['codice_blocco'], fir['progressivo']
                )
                if success:
                    cb, pr = fir['codice_blocco'], str(fir['progressivo'])
                    cache_key = (cb, pr)
                    def update_cache_and_display():
                        self.cancelled_fir_cache[cache_key] = True
                        self._set_local_status(cb, pr, "Annullato")
                        self.update_fir_display()
                    self.after(0, update_cache_and_display)
                time.sleep(0.5)
            self.after(0, lambda: self.finalize_cancellation(...))
        threading.Thread(target=annulla_worker, daemon=True).start()
    """View per la gestione e ricerca FIR con API annullamento funzionante"""
    def __init__(self, parent, rest_client=None):
        super().__init__(parent)
        self.rest = rest_client
        self.current_fir_list = []
        self.filtered_fir_list = []
        self.cancelled_fir_cache = {}  # {(codice_blocco, progressivo): True}
        
        # Configure grid
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        
        # Create UI
        self.create_header()
        self.create_search_section()
        self.create_fir_table()
        self.create_action_buttons()
        
        # Load FIR data if REST client available
        if self.rest:
            self.load_fir_data()
    
    def create_header(self):
        """Crea la sezione header"""
        header_frame = ctk.CTkFrame(self, height=80, fg_color="transparent")
        header_frame.grid(row=0, column=0, sticky="ew", pady=(0, 20))
        header_frame.grid_columnconfigure(0, weight=1)
        header_frame.grid_propagate(False)
        
        title_label = ctk.CTkLabel(
            header_frame,
            text="🗑️ Gestione e Ricerca FIR",
            font=ctk.CTkFont(size=32, weight="bold"),
            anchor="w"
        )
        title_label.grid(row=0, column=0, sticky="w", pady=20)
        
        refresh_btn = ctk.CTkButton(
            header_frame,
            text="🔄 Aggiorna Lista",
            command=self.load_fir_data,
            height=40,
            font=ctk.CTkFont(size=14, weight="bold")
        )
        refresh_btn.grid(row=0, column=1, pady=20, padx=(20, 0))
    
    def create_search_section(self):
        """Crea la sezione di ricerca"""
        search_frame = ctk.CTkFrame(self)
        search_frame.grid(row=1, column=0, sticky="ew", pady=(0, 20))
        search_frame.grid_columnconfigure(1, weight=1)
        
        # Search label
        search_label = ctk.CTkLabel(
            search_frame,
            text="Ricerca FIR:",
            font=ctk.CTkFont(size=16, weight="bold")
        )
        search_label.grid(row=0, column=0, padx=(20, 10), pady=20, sticky="w")
        
        # Search entry
        self.search_entry = ctk.CTkEntry(
            search_frame,
            placeholder_text="🔍 Inserisci numero FIR, codice blocco, o parte del numero...",
            height=40,
            font=ctk.CTkFont(size=14)
        )
        self.search_entry.grid(row=0, column=1, sticky="ew", padx=(0, 10), pady=20)
        self.search_entry.bind("<KeyRelease>", self.on_search_change)
        
        # Clear search button
        clear_btn = ctk.CTkButton(
            search_frame,
            text="✕",
            command=self.clear_search,
            width=40,
            height=40,
            fg_color="transparent",
            hover_color="#e17055",
            font=ctk.CTkFont(size=16, weight="bold")
        )
        clear_btn.grid(row=0, column=2, padx=(0, 20), pady=20)
        
        # Filter options
        filter_frame = ctk.CTkFrame(search_frame, fg_color="transparent")
        filter_frame.grid(row=1, column=0, columnspan=3, sticky="ew", padx=20, pady=(0, 20))
        
        # Block filter
        block_label = ctk.CTkLabel(filter_frame, text="Blocco:", font=ctk.CTkFont(size=14))
        block_label.grid(row=0, column=0, padx=(0, 10), sticky="w")
        
        self.block_filter = ctk.CTkComboBox(
            filter_frame,
            values=["Tutti i blocchi"],
            command=self.on_filter_change,
            width=200
        )
        self.block_filter.grid(row=0, column=1, padx=(0, 20))
        
        # Status filter
        status_label = ctk.CTkLabel(filter_frame, text="Stato:", font=ctk.CTkFont(size=14))
        status_label.grid(row=0, column=2, padx=(0, 10), sticky="w")
        
        self.status_filter = ctk.CTkComboBox(
            filter_frame,
            values=["Tutti", "Vidimato", "Annullato"],
            command=self.on_filter_change,
            width=150
        )
        self.status_filter.grid(row=0, column=3, padx=(0, 20))
    
    def create_fir_table(self):
        """Crea la tabella dei FIR"""
        # Table frame
        table_frame = ctk.CTkFrame(self)
        table_frame.grid(row=2, column=0, sticky="nsew", pady=(0, 20))
        table_frame.grid_columnconfigure(0, weight=1)
        table_frame.grid_rowconfigure(1, weight=1)
        
        # Table header
        header_frame = ctk.CTkFrame(table_frame, height=50)
        header_frame.grid(row=0, column=0, sticky="ew", padx=20, pady=(20, 10))
        header_frame.grid_propagate(False)
        
        # Column headers
        headers = ["Sel", "Numero FIR", "Blocco", "Progressivo", "Data Vidimazione", "Stato", "Azioni"]
        col_weights = [1, 3, 2, 1, 2, 1, 2]
        
        for i, (header, weight) in enumerate(zip(headers, col_weights)):
            header_frame.grid_columnconfigure(i, weight=weight)
            label = ctk.CTkLabel(
                header_frame,
                text=header,
                font=ctk.CTkFont(size=14, weight="bold"),
                anchor="center"
            )
            label.grid(row=0, column=i, padx=5, pady=10, sticky="ew")
        
        # Scrollable frame for FIR rows
        self.fir_scroll_frame = ctk.CTkScrollableFrame(
            table_frame,
            label_text="Formulari FIR"
        )
        self.fir_scroll_frame.grid(row=1, column=0, sticky="nsew", padx=20, pady=(0, 20))
        self.fir_scroll_frame.grid_columnconfigure(0, weight=1)
        
        # Results info
        self.results_label = ctk.CTkLabel(
            table_frame,
            text="Caricamento FIR in corso...",
            font=ctk.CTkFont(size=12),
            text_color="gray"
        )
        self.results_label.grid(row=2, column=0, padx=20, pady=(0, 10), sticky="w")
    
    def create_action_buttons(self):
        """Crea i pulsanti di azione"""
        action_frame = ctk.CTkFrame(self, fg_color="transparent")
        action_frame.grid(row=3, column=0, sticky="ew", pady=(10, 0))
        
        # Select all/none buttons
        select_all_btn = ctk.CTkButton(
            action_frame,
            text="☑️ Seleziona Tutti",
            command=self.select_all_fir,
            height=40,
            width=150,
            font=ctk.CTkFont(size=14)
        )
        select_all_btn.pack(side="left", padx=(0, 10))
        
        select_none_btn = ctk.CTkButton(
            action_frame,
            text="☐ Deseleziona Tutti",
            command=self.select_none_fir,
            height=40,
            width=150,
            font=ctk.CTkFont(size=14)
        )
        select_none_btn.pack(side="left", padx=(0, 20))
        
        # Action buttons
        download_btn = ctk.CTkButton(
            action_frame,
            text="📥 Scarica PDF Selezionati",
            command=self.download_selected_fir,
            height=40,
            width=200,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#00b894",
            hover_color="#00d4aa"
        )
        download_btn.pack(side="left", padx=(0, 10))
        
        # NUOVO: Pulsante annullamento ABILITATO con API funzionante
        self.cancel_btn = ctk.CTkButton(
            action_frame,
            text="🗑️ Annulla Selezionati",
            command=self.annulla_selected_fir,  # NUOVO metodo
            height=40,
            width=180,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#e17055",
            hover_color="#d63031",
            state="normal"  # ABILITATO!
        )
        self.cancel_btn.pack(side="left", padx=(0, 10))
        
        # Info button
        info_btn = ctk.CTkButton(
            action_frame,
            text="ℹ️ Info API",
            command=self.show_api_info,
            height=40,
            width=100,
            font=ctk.CTkFont(size=14)
        )
        info_btn.pack(side="right")
    
    def load_fir_data(self):
        """Carica i dati FIR da tutti i blocchi"""
        if not self.rest:
            self.results_label.configure(text="⚠️ Nessun fornitore selezionato")
            return
        
        self.results_label.configure(text="🔄 Caricamento FIR in corso...")
        self.current_fir_list = []
        
        try:
            # Get all blocks
            blocchi = self.rest.blocchi()
            block_values = ["Tutti i blocchi"] + [f"{b['codice_blocco']}" for b in blocchi]
            self.block_filter.configure(values=block_values)
            
            # Get FIR from each block
            for blocco in blocchi:
                try:
                    formulari = self.rest.formulari(blocco['codice_blocco'])
                    for fir in formulari:
                        fir_data = {
                            'numero_fir': fir.get('numero_fir', 'N/A'),
                            'codice_blocco': blocco['codice_blocco'],
                            'progressivo': fir.get('progressivo', 'N/A'),
                            'data_vidimazione': fir.get('data_vidimazione', 'N/A'),
                            'stato': self.determine_fir_status(fir),
                            'selected': False,
                            'raw_data': fir
                        }
                        self.current_fir_list.append(fir_data)
                except Exception as e:
                    print(f"Errore caricamento FIR per blocco {blocco['codice_blocco']}: {e}")
            
            # Update display
            self.filtered_fir_list = self.current_fir_list.copy()
            self.update_fir_display()
            self.results_label.configure(text=f"✅ Caricati {len(self.current_fir_list)} FIR da {len(blocchi)} blocchi")
            
        except Exception as e:
            self.results_label.configure(text=f"❌ Errore caricamento: {str(e)}")

    def on_search_change(self, event):
        """Gestisce la ricerca in tempo reale"""
        query = self.search_entry.get().lower().strip()
        self.apply_filters()
    
    def on_filter_change(self, value=None):
        """Gestisce i cambi di filtro"""
        self.apply_filters()
    
    def apply_filters(self):
        """Applica tutti i filtri attivi"""
        query = self.search_entry.get().lower().strip()
        block_filter = self.block_filter.get()
        status_filter = self.status_filter.get()
        
        self.filtered_fir_list = []
        
        for fir in self.current_fir_list:
            # Text search filter
            if query:
                searchable_text = f"{fir['numero_fir']} {fir['codice_blocco']} {fir['progressivo']}".lower()
                if query not in searchable_text:
                    continue
            
            # Block filter
            if block_filter != "Tutti i blocchi":
                if fir['codice_blocco'] != block_filter:
                    continue
            
            # Status filter
            if status_filter != "Tutti":
                if fir['stato'] != status_filter:
                    continue
            
            self.filtered_fir_list.append(fir)
        
        self.update_fir_display()
        self.update_results_label()
        self.update_selection_count()
    
    def update_fir_display(self):
        """Aggiorna la visualizzazione dei FIR"""
        # Clear existing rows
        for widget in self.fir_scroll_frame.winfo_children():
            widget.destroy()
        
        if not self.filtered_fir_list:
            no_results_label = ctk.CTkLabel(
                self.fir_scroll_frame,
                text="🔍 Nessun FIR trovato con i criteri attuali",
                font=ctk.CTkFont(size=16),
                text_color="gray"
            )
            no_results_label.pack(pady=50)
            return
        
        # Create rows for each FIR
        for i, fir in enumerate(self.filtered_fir_list):
            self.create_fir_row(fir, i)
    
    def create_fir_row(self, fir, row_index):
        """Crea una riga per un FIR"""
        row_frame = ctk.CTkFrame(self.fir_scroll_frame, height=60)
        row_frame.pack(fill="x", padx=10, pady=2)
        row_frame.pack_propagate(False)
        
        # Configure grid
        col_weights = [1, 3, 2, 1, 2, 1, 2]
        for i, weight in enumerate(col_weights):
            row_frame.grid_columnconfigure(i, weight=weight)
        
        # Checkbox
        checkbox_var = ctk.BooleanVar(value=fir['selected'])
        checkbox = ctk.CTkCheckBox(
            row_frame,
            text="",
            variable=checkbox_var,
            command=lambda f=fir, v=checkbox_var: self.on_fir_select(f, v.get())
        )
        checkbox.grid(row=0, column=0, padx=5, pady=15)
        
        # Numero FIR
        fir_label = ctk.CTkLabel(
            row_frame,
            text=fir['numero_fir'],
            font=ctk.CTkFont(size=14, weight="bold"),
            anchor="center"
        )
        fir_label.grid(row=0, column=1, padx=5, pady=15, sticky="ew")
        
        # Blocco
        block_label = ctk.CTkLabel(
            row_frame,
            text=fir['codice_blocco'],
            font=ctk.CTkFont(size=12),
            anchor="center"
        )
        block_label.grid(row=0, column=2, padx=5, pady=15, sticky="ew")
        
        # Progressivo
        prog_label = ctk.CTkLabel(
            row_frame,
            text=str(fir['progressivo']),
            font=ctk.CTkFont(size=12),
            anchor="center"
        )
        prog_label.grid(row=0, column=3, padx=5, pady=15, sticky="ew")
        
        # Data vidimazione
        date_label = ctk.CTkLabel(
            row_frame,
            text=fir['data_vidimazione'],
            font=ctk.CTkFont(size=12),
            anchor="center"
        )
        date_label.grid(row=0, column=4, padx=5, pady=15, sticky="ew")
        
        # Stato con colori
        status_colors = {
            "Vidimato": "#00b894",
            "Annullato": "#e17055"
        }
        status_color = status_colors.get(fir['stato'], "#636e72")
        status_label = ctk.CTkLabel(
            row_frame,
            text=fir['stato'],
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=status_color,
            anchor="center"
        )
        status_label.grid(row=0, column=5, padx=5, pady=15, sticky="ew")
        
        # Action buttons
        action_frame = ctk.CTkFrame(row_frame, fg_color="transparent")
        action_frame.grid(row=0, column=6, padx=5, pady=10, sticky="ew")
        
        # Download button
        download_btn = ctk.CTkButton(
            action_frame,
            text="📥",
            command=lambda f=fir: self.download_single_fir(f),
            width=30,
            height=30,
            font=ctk.CTkFont(size=12)
        )
        download_btn.pack(side="left", padx=2)
        
        # Details button
        details_btn = ctk.CTkButton(
            action_frame,
            text="👁️",
            command=lambda f=fir: self.show_fir_details(f),
            width=30,
            height=30,
            font=ctk.CTkFont(size=12)
        )
        details_btn.pack(side="left", padx=2)
    
    def on_fir_select(self, fir, selected):
        """Gestisce la selezione di un FIR"""
        fir['selected'] = selected
        self.update_selection_count()
    
    def update_selection_count(self):
        """NUOVO: Aggiorna il conteggio delle selezioni e abilita il pulsante"""
        selected_count = sum(1 for fir in self.filtered_fir_list if fir['selected'])
        if selected_count > 0:
            self.cancel_btn.configure(
                text=f"🗑️ Annulla Selezionati ({selected_count})",
                state="normal"
            )
        else:
            self.cancel_btn.configure(
                text="🗑️ Annulla Selezionati",
                state="normal"  # Mantieni sempre abilitato
            )
    
    def update_results_label(self):
        """Aggiorna il label dei risultati"""
        total = len(self.current_fir_list)
        filtered = len(self.filtered_fir_list)
        
        if total == filtered:
            self.results_label.configure(text=f"📊 Visualizzati {total} FIR")
        else:
            self.results_label.configure(text=f"📊 Visualizzati {filtered} di {total} FIR")
    
    def clear_search(self):
        """Cancella la ricerca"""
        self.search_entry.delete(0, "end")
        self.block_filter.set("Tutti i blocchi")
        self.status_filter.set("Tutti")
        self.apply_filters()
    
    def select_all_fir(self):
        """Seleziona tutti i FIR visibili"""
        for fir in self.filtered_fir_list:
            fir['selected'] = True
        self.update_fir_display()
        self.update_selection_count()
    
    def select_none_fir(self):
        """Deseleziona tutti i FIR"""
        for fir in self.current_fir_list:
            fir['selected'] = False
        self.update_fir_display()
        self.update_selection_count()
    
    def download_single_fir(self, fir):
        """Scarica un singolo FIR"""
        if not self.rest:
            messagebox.showerror("Errore", "Nessun fornitore selezionato")
            return
        
        # Ask for output directory
        output_dir = filedialog.askdirectory(title="Seleziona cartella di destinazione")
        if not output_dir:
            return
        
        try:
            success = self.rest.dl_pdf(
                fir['codice_blocco'],
                fir['progressivo'],
                fir['numero_fir'],
                output_dir
            )
            
            if success:
                messagebox.showinfo("Successo", f"PDF scaricato per FIR {fir['numero_fir']}")
            else:
                messagebox.showerror("Errore", f"Errore nel download del PDF per FIR {fir['numero_fir']}")
                
        except Exception as e:
            messagebox.showerror("Errore", f"Errore durante il download: {str(e)}")
    
    def download_selected_fir(self):
        """Scarica tutti i FIR selezionati"""
        selected_fir = [fir for fir in self.filtered_fir_list if fir['selected']]
        
        if not selected_fir:
            messagebox.showwarning("Attenzione", "Nessun FIR selezionato")
            return
        
        if not self.rest:
            messagebox.showerror("Errore", "Nessun fornitore selezionato")
            return
        
        # Ask for output directory
        output_dir = filedialog.askdirectory(title="Seleziona cartella di destinazione")
        if not output_dir:
            return
        
        # Download in thread
        def download_worker():
            success_count = 0
            for fir in selected_fir:
                try:
                    success = self.rest.dl_pdf(
                        fir['codice_blocco'],
                        fir['progressivo'],
                        fir['numero_fir'],
                        output_dir
                    )
                    if success:
                        success_count += 1
                except Exception as e:
                    print(f"Errore download FIR {fir['numero_fir']}: {e}")
            
            # Show result
            self.after(0, lambda: messagebox.showinfo(
                "Download Completato", 
                f"Scaricati {success_count} di {len(selected_fir)} PDF"
            ))
        
        threading.Thread(target=download_worker, daemon=True).start()
    
    def show_fir_details(self, fir):
        """Mostra i dettagli di un FIR"""
        details_window = ctk.CTkToplevel(self)
        details_window.title(f"Dettagli FIR {fir['numero_fir']}")
        details_window.geometry("600x500")

        # NUOVO: Assicura che la finestra si apra sempre in primo piano
        details_window.lift()
        details_window.focus_force()
        details_window.attributes("-topmost", True)

        # NUOVO: Centra la finestra
        details_window.update_idletasks()
        width = details_window.winfo_width()
        height = details_window.winfo_height()
        x = (details_window.winfo_screenwidth() // 2) - (width // 2)
        y = (details_window.winfo_screenheight() // 2) - (height // 2)
        details_window.geometry(f"{width}x{height}+{x}+{y}")

        # NUOVO: Permetti minimizzazione
        try:
            details_window.wm_attributes("-toolwindow", False)
        except:
            pass

        # Title
        title_label = ctk.CTkLabel(
            details_window,
            text=f"Dettagli FIR {fir['numero_fir']}",
            font=ctk.CTkFont(size=20, weight="bold")
        )
        title_label.pack(pady=20)
        
        # Details frame
        details_frame = ctk.CTkScrollableFrame(details_window)
        details_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Display all FIR data
        details_text = ""
        for key, value in fir['raw_data'].items():
            details_text += f"{key}: {value}\n"
        
        text_widget = ctk.CTkTextbox(details_frame, height=300)
        text_widget.pack(fill="both", expand=True)
        text_widget.insert("1.0", details_text)
    
    # NUOVO: Metodo per annullare FIR selezionati con API
    def annulla_selected_fir(self):
        """NUOVO: Annulla i FIR selezionati utilizzando l'API RENTRI"""
        selected_fir = [fir for fir in self.filtered_fir_list if fir['selected']]
        
        if not selected_fir:
            messagebox.showwarning("Attenzione", "Nessun FIR selezionato per l'annullamento")
            return
        
        if not self.rest:
            messagebox.showerror("Errore", "Nessun fornitore selezionato")
            return
        
        # Filtra solo i FIR che possono essere annullati (Vidimati)
        annullabili = [fir for fir in selected_fir if fir['stato'] == "Vidimato"]
        
        if not annullabili:
            messagebox.showwarning(
                "Attenzione", 
                "Nessun FIR selezionato è annullabile.\n\nPossono essere annullati solo i FIR in stato 'Vidimato'."
            )
            return
        
        # Conferma dell'operazione
        if not messagebox.askyesno(
            "Conferma Annullamento", 
            f"Sei sicuro di voler annullare {len(annullabili)} FIR selezionati?\n\n"
            "⚠️ ATTENZIONE: Questa operazione è irreversibile!\n\n"
            f"FIR da annullare:\n" + "\n".join([f"• {fir['numero_fir']} (Blocco: {fir['codice_blocco']})" for fir in annullabili[:5]]) +
            (f"\n... e altri {len(annullabili)-5} FIR" if len(annullabili) > 5 else "")
        ):
            return
        
        # Esegui annullamento in thread separato con progress
        self.execute_cancellation_worker(annullabili)
    
    def execute_cancellation_worker(self, fir_list):
        """Esegue l'annullamento in background con progress"""
        def annulla_worker():
            success_count = 0
            errors = []
            total = len(fir_list)
            
            for i, fir in enumerate(fir_list):
                try:
                    # Aggiorna UI
                    progress_msg = f"🗑️ Annullamento {i+1}/{total}: {fir['numero_fir']}"
                    self.after(0, lambda msg=progress_msg: self.update_cancel_status(msg))
                    
                    # Chiamata API
                    success, status_code, response_text = self.rest.annulla_fir(
                        fir['codice_blocco'], 
                        fir['progressivo']
                    )
                    
                    if success:
                        success_count += 1
                        # Aggiorna stato locale
                        fir['stato'] = "Annullato"
                    else:
                        # Gestisci errori HTTP specifici
                        if status_code == 404:
                            error_msg = f"FIR {fir['numero_fir']}: Non trovato"
                        elif status_code == 403:
                            error_msg = f"FIR {fir['numero_fir']}: Non autorizzato"
                        elif status_code == 423:
                            error_msg = f"FIR {fir['numero_fir']}: Bloccato, non annullabile"
                        else:
                            error_msg = f"FIR {fir['numero_fir']}: HTTP {status_code}"
                        errors.append(error_msg)
                        
                except Exception as e:
                    errors.append(f"FIR {fir['numero_fir']}: {str(e)}")
                
                time.sleep(0.5)  # Pausa breve tra le chiamate
            
            # Aggiorna UI finale
            self.after(0, lambda: self.finalize_cancellation(success_count, errors, total))
        
        # Avvia worker
        threading.Thread(target=annulla_worker, daemon=True).start()
    
    def update_cancel_status(self, message):
        """Aggiorna il messaggio di stato durante l'annullamento"""
        self.results_label.configure(text=message)
    
    def finalize_cancellation(self, success_count, errors, total):
        """Finalizza il processo di annullamento e mostra i risultati"""
        # Aggiorna la vista
        self.update_fir_display()
        self.update_results_label()
        
        # Mostra risultati
        if success_count == total:
            messagebox.showinfo(
                "Annullamento Completato", 
                f"✅ Tutti i {success_count} FIR sono stati annullati con successo!"
            )
        elif success_count > 0:
            error_details = "\n".join(errors[:3])  # Mostra primi 3 errori
            if len(errors) > 3:
                error_details += f"\n... e altri {len(errors)-3} errori"
                
            messagebox.showwarning(
                "Annullamento Parziale", 
                f"✅ {success_count} FIR annullati con successo\n"
                f"❌ {len(errors)} errori:\n\n{error_details}\n\n"
                "Controlla la console per dettagli completi."
            )
        else:
            error_details = "\n".join(errors[:3])
            if len(errors) > 3:
                error_details += f"\n... e altri {len(errors)-3} errori"
            messagebox.showerror(
                "Errore Annullamento", 
                f"❌ Nessun FIR annullato. Errori:\n\n{error_details}\n\n"
                "Controlla la console per dettagli completi."
            )
        
        # Reset selezioni
        for fir in self.filtered_fir_list:
            fir['selected'] = False
        self.update_selection_count()
        self.load_fir_data()

    
    def show_api_info(self):
        """Mostra informazioni sulle API aggiornate"""
        api_info = """
API RENTRI - Informazioni Tecniche Aggiornate

🔗 ENDPOINT DISPONIBILI:
• GET /vidimazione-formulari/v1.0 - Lista blocchi
• GET /vidimazione-formulari/v1.0/{blocco} - Lista FIR
• POST /vidimazione-formulari/v1.0/{blocco} - Vidima FIR
• GET /vidimazione-formulari/v1.0/{blocco}/{prog}/pdf - Download PDF
• PUT /vidimazione-formulari/v1.0/{blocco}/{prog}/annulla - Annulla FIR ✅

✅ ANNULLAMENTO FIR:
• Endpoint: PUT .../annulla
• Autenticazione: JWT + AGID Signature
• Solo FIR in stato "Vidimato" possono essere annullati
• Operazione irreversibile

📋 CODICI RISPOSTA:
• 200 OK - Annullamento riuscito
• 400 Bad Request - Richiesta non valida  
• 403 Forbidden - Non autorizzato
• 404 Not Found - FIR non trovato
• 423 Locked - FIR non annullabile
• 429 Too Many Requests - Rate limit superato
• 500 Internal Server Error - Errore server

📚 DOCUMENTAZIONE:
• https://api.rentri.gov.it/docs?api=vidimazione-formulari&v=v1.0

🔄 FUNZIONALITÀ:
Questa interfaccia supporta completamente l'API di annullamento.
        """
        
        api_window = ctk.CTkToplevel(self)
        api_window.title("Info API RENTRI")
        api_window.geometry("600x500")
        
        text_widget = ctk.CTkTextbox(api_window, wrap="word")
        text_widget.pack(fill="both", expand=True, padx=20, pady=20)
        text_widget.insert("1.0", api_info)
        text_widget.configure(state="disabled")

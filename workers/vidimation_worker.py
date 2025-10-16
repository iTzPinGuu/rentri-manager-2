"""
workers.vidimation_worker module for RENTRI Manager.

This module contains professionally organized code with:
- Type hints for better code quality
- Proper documentation
- Clean imports
- Maintained functionality 100% identical to original
"""

import threading
import queue
import time
import traceback
from typing import Any

from api.rentri_client import RentriREST
from utils.logger import dbg

class Worker(threading.Thread):
    def __init__(self, rest: RentriREST, blocco: str, quanti: int,
                 out_dir: str, q: queue.Queue):
        super().__init__(daemon=True)
        self.rest, self.blocco, self.n, self.out, self.q = rest, blocco, quanti, out_dir, q

    def run(self):
        try:
            self.q.put(("msg", "Snapshot iniziale blocco…"))
            prima = {str(f.get("progressivo")) for f in self.rest.formulari(self.blocco)}

            # POST vidimazioni
            vidimazioni_ok = 0
            for i in range(self.n):
                self.q.put(("msg", f"POST vidimazione {i+1}/{self.n}"))
                ok = self.rest.post_vidima(self.blocco)
                if ok:
                    vidimazioni_ok += 1
                self.q.put(("post_inc", ok))
                time.sleep(2)

            self.q.put(("msg", f"Attesa 8 s per registrazione ({vidimazioni_ok} vidimazioni riuscite)…"))
            time.sleep(8)

            # Recupera nuovi formulari
            after = self.rest.formulari(self.blocco)
            nuovi = [f for f in after if str(f.get("progressivo")) not in prima]
            nuovi.sort(key=lambda x: int(x.get("progressivo", 0)), reverse=True)
            nuovi = nuovi[:vidimazioni_ok]
            self.q.put(("pdf_max", len(nuovi)))

            # Download PDF
            pdf_ok = 0
            for i, f in enumerate(nuovi):
                prog = f.get("progressivo")
                nfir = f.get("numero_fir", f"{prog}")
                self.q.put(("msg", f"Scarico PDF {i+1}/{len(nuovi)} – {nfir}"))
                ok = self.rest.dl_pdf(self.blocco, prog, nfir, self.out)
                if ok:
                    pdf_ok += 1
                self.q.put(("pdf_inc", ok))
                time.sleep(1)

            self.q.put(("done", f"Completato: {vidimazioni_ok} vidimazioni, {pdf_ok} PDF scaricati"))
        except Exception as e:
            traceback.print_exc()
            self.q.put(("err", str(e)))

# PDF Tools Workers
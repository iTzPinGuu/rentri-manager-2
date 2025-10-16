"""
api.rentri_client module for RENTRI Manager.

This module contains professionally organized code with:
- Type hints for better code quality
- Proper documentation
- Clean imports
- Maintained functionality 100% identical to original
"""

import base64
import hashlib
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import jwt
import requests
from cryptography import x509
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives.asymmetric import rsa, ec
from cryptography.hazmat.primitives.serialization import (
    pkcs12, Encoding, PrivateFormat, NoEncryption
)

from config.constants import BASE_URL, AUDIENCE, RATE_WINDOW_SEC, RATE_MAX_5S
from utils.logger import dbg

class RentriREST:
    def __init__(self, cfg: dict):
        self.p12 = cfg["p12"]
        self.pwd = cfg["pwd"]
        self.rag = cfg["ragione_sociale"]
        self.cf = cfg["codice_fiscale"]
        self.req_t = []
        self.jwt_alg = None
        self.pk = None
        self.cert = None
        self._load_p12()

    def _load_p12(self):
        for enc in ('utf-8', 'latin-1', None):
            try:
                pw = self.pwd.encode(enc) if (enc and self.pwd) else None
                pk, cert, _ = pkcs12.load_key_and_certificates(
                    Path(self.p12).read_bytes(), pw, backend=default_backend())
                self.pk, self.cert = pk, cert
                self.jwt_alg = "RS256" if isinstance(pk, rsa.RSAPrivateKey) else "ES256"
                dbg(f"Certificato caricato per CF: {self.cf}")
                return
            except Exception:
                continue
        raise RuntimeError("Certificato P12 non valido")

    def _jwt_auth(self):
        now = datetime.now(timezone.utc)
        hdr = {"alg": self.jwt_alg, "typ": "JWT",
               "x5c": [base64.b64encode(self.cert.public_bytes(Encoding.DER)).decode()]}
        pay = {"aud": AUDIENCE, "iss": self.cf, "sub": self.cf,
               "iat": int(now.timestamp()), "nbf": int(now.timestamp()),
               "exp": int((now+timedelta(minutes=5)).timestamp()),
               "jti": f"auth-{int(now.timestamp()*1000)}"}
        key = self.pk.private_bytes(Encoding.PEM, PrivateFormat.PKCS8, NoEncryption()).decode()
        return jwt.encode(pay, key, algorithm=self.jwt_alg, headers=hdr)

    def _jwt_sig(self, body: bytes, ctype: str):
        dig = base64.b64encode(hashlib.sha256(body).digest()).decode()
        now = datetime.now(timezone.utc)
        hdr = {"alg": self.jwt_alg, "typ": "JWT",
               "x5c": [base64.b64encode(self.cert.public_bytes(Encoding.DER)).decode()]}
        pay = {"aud": AUDIENCE, "iss": self.cf, "sub": self.cf,
               "iat": int(now.timestamp()), "nbf": int(now.timestamp()),
               "exp": int((now+timedelta(minutes=5)).timestamp()),
               "jti": f"sig-{int(now.timestamp()*1000)}",
               "signed_headers":[{"digest":f"SHA-256={dig}"},{"content-type":ctype}]}
        key = self.pk.private_bytes(Encoding.PEM, PrivateFormat.PKCS8, NoEncryption()).decode()
        return jwt.encode(pay, key, algorithm=self.jwt_alg, headers=hdr), f"SHA-256={dig}"

    def _slot(self):
        t = time.time()
        self.req_t = [x for x in self.req_t if t-x < RATE_WINDOW_SEC]
        if len(self.req_t) >= RATE_MAX_5S:
            time.sleep(RATE_WINDOW_SEC - (t-self.req_t[0]) + 0.05)
        self.req_t.append(time.time())

    def _call(self, meth, url, **kw):
        self._slot()
        r = meth(url, **kw, timeout=30)
        if r.status_code == 429:
            dbg("HTTP 429 – sleep 10s")
            time.sleep(10)
            self._slot()
            r = meth(url, **kw, timeout=30)
        return r

    def blocchi(self):
        h = {"Authorization": f"Bearer {self._jwt_auth()}"}
        r = self._call(requests.get, f"{BASE_URL}/vidimazione-formulari/v1.0",
                       headers=h, params={"identificativo": self.cf})
        return r.json() if r.ok else []

    def formulari(self, blocco):
        h = {"Authorization": f"Bearer {self._jwt_auth()}"}
        r = self._call(requests.get, f"{BASE_URL}/vidimazione-formulari/v1.0/{blocco}",
                       headers=h)
        return r.json() if r.ok else []

    def post_vidima(self, blocco):
        tok = self._jwt_auth()
        sig,dig = self._jwt_sig(b"", "application/json; charset=utf-8")
        h = {"Authorization": f"Bearer {tok}", "Agid-JWT-Signature": sig,
             "Digest": dig, "Content-Type": "application/json; charset=utf-8"}
        r = self._call(requests.post,
                       f"{BASE_URL}/vidimazione-formulari/v1.0/{blocco}",
                       headers=h)
        return r.ok

    def dl_pdf(self, blocco, prog, nfir, outdir):
        h = {"Authorization": f"Bearer {self._jwt_auth()}", "Accept": "application/json"}
        r = self._call(requests.get,
                       f"{BASE_URL}/vidimazione-formulari/v1.0/{blocco}/{prog}/pdf",
                       headers=h)
        if not r.ok:
            dbg(f"Errore download PDF: {r.status_code} - {r.text}")
            return False
        
        try:
            json_resp = r.json()
            b64 = json_resp.get("content", "")
            if not b64:
                dbg("Nessun contenuto base64 nel PDF")
                return False
            
            filename = f"{nfir.replace('/','-').replace(' ','_')}.pdf"
            Path(outdir, filename).write_bytes(base64.b64decode(b64))
            dbg(f"PDF salvato: {filename}")
            return True
        except Exception as e:
            dbg(f"Errore parsing PDF: {e}")
            return False

    def annulla_fir(self, codice_blocco, progressivo):
        """NUOVO: Annulla un FIR specifico utilizzando l'API RENTRI"""
        try:
            tok = self._jwt_auth()
            sig, dig = self._jwt_sig(b"", "application/json; charset=utf-8")
            h = {
                "Authorization": f"Bearer {tok}",
                "Agid-JWT-Signature": sig,
                "Digest": dig,
                "Content-Type": "application/json; charset=utf-8",
                "Accept": "application/problem+json, application/json"
            }
            
            r = self._call(
                requests.put,
                f"{BASE_URL}/vidimazione-formulari/v1.0/{codice_blocco}/{progressivo}/annulla",
                headers=h
            )
            
            dbg(f"Annullamento FIR {codice_blocco}/{progressivo}: {r.status_code}")
            return r.ok, r.status_code, r.text
            
        except Exception as e:
            dbg(f"Errore annullamento FIR {codice_blocco}/{progressivo}: {e}")
            return False, 500, str(e)

    def verify_fir_exists(self, numero_fir):
        """Verifica l'esistenza di un numero FIR"""
        try:
            h = {"Authorization": f"Bearer {self._jwt_auth()}"}
            r = self._call(requests.get, f"{BASE_URL}/vidimazione-formulari/v1.0/verifica/{numero_fir}",
                           headers=h)
            return r.json() if r.ok else None
        except Exception as e:
            dbg(f"Errore verifica FIR {numero_fir}: {e}")
            return None

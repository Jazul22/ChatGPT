#!/usr/bin/env python3
"""scanner_bot.py

Bot de escritorio que:
1) Consulta list_files.php para detectar imágenes nuevas.
2) Descarga cada imagen temporalmente.
3) Ejecuta OCR con EasyOCR.
4) Extrae monto y número de operación (y otros campos opcionales).
5) Envía el resultado a Google Apps Script (doPost).
"""

from __future__ import annotations

import json
import os
import re
import tempfile
import time
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import requests

try:
    import easyocr
except ImportError as exc:  # pragma: no cover
    raise SystemExit(
        "EasyOCR no está instalado. Instala dependencias con: pip install easyocr requests"
    ) from exc


# ========== CONFIGURACIÓN ==========
BASE_WEB_URL = os.getenv("BASE_WEB_URL", "https://tudominio.com/")
LIST_ENDPOINT = os.getenv("LIST_ENDPOINT", "list_files.php")
GOOGLE_SCRIPT_URL = os.getenv("GOOGLE_SCRIPT_URL", "https://script.google.com/macros/s/TU_WEBAPP_ID/exec")
POLL_SECONDS = int(os.getenv("POLL_SECONDS", "20"))
STATE_FILE = Path(os.getenv("STATE_FILE", "processed_files.json"))
REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "30"))
LANGS = os.getenv("OCR_LANGS", "es,en").split(",")


@dataclass
class OcrResult:
    filename: str
    amount: str | None
    operation_number: str | None
    sender: str | None
    date: str | None
    extracted_text: str
    confidence: float
    processed_at: str


class ScannerBot:
    def __init__(self) -> None:
        self.reader = easyocr.Reader(LANGS, gpu=False)
        self.session = requests.Session()
        self.processed = self._load_processed_set()

    def _load_processed_set(self) -> set[str]:
        if not STATE_FILE.exists():
            return set()
        try:
            data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
            return set(data.get("processed", []))
        except (json.JSONDecodeError, OSError):
            return set()

    def _save_processed_set(self) -> None:
        payload = {
            "processed": sorted(self.processed),
            "updated_at": datetime.now().isoformat(),
        }
        STATE_FILE.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def _fetch_new_files(self) -> list[dict[str, Any]]:
        known = ",".join(sorted(self.processed))
        url = urljoin(BASE_WEB_URL, LIST_ENDPOINT)
        response = self.session.get(
            url,
            params={"known": known},
            timeout=REQUEST_TIMEOUT,
        )
        response.raise_for_status()
        payload = response.json()

        if not payload.get("success", False):
            raise RuntimeError(payload.get("error", "Respuesta inválida de list_files.php"))

        return payload.get("files", [])

    def _download_image(self, file_url: str) -> Path:
        absolute_url = urljoin(BASE_WEB_URL, file_url)
        response = self.session.get(absolute_url, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()

        suffix = Path(file_url).suffix or ".jpg"
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(response.content)
            return Path(tmp.name)

    @staticmethod
    def _extract_data(full_text: str) -> tuple[str | None, str | None, str | None, str | None]:
        amount_match = re.search(r"(?:S\/?\s*|PEN\s*)(\d+[\.,]\d{2})", full_text, flags=re.IGNORECASE)
        op_match = re.search(r"(?:operaci[oó]n|nro\.?\s*op\.?|cod(?:igo)?)[^\d]{0,12}(\d{6,12})", full_text, flags=re.IGNORECASE)
        date_match = re.search(r"(\d{2}[\/-]\d{2}[\/-]\d{2,4})", full_text)

        sender = None
        sender_match = re.search(r"(?:de|remitente)\s*:?\s*([A-ZÁÉÍÓÚÑa-záéíóúñ ]{4,})", full_text)
        if sender_match:
            sender = " ".join(sender_match.group(1).split())

        amount = f"S/ {amount_match.group(1).replace(',', '.')}" if amount_match else None
        operation_number = op_match.group(1) if op_match else None
        date_str = date_match.group(1) if date_match else None

        return amount, operation_number, sender, date_str

    def _run_ocr(self, image_path: Path, filename: str) -> OcrResult:
        raw_results = self.reader.readtext(str(image_path), detail=1)

        text_chunks: list[str] = []
        confidences: list[float] = []
        for _, text, confidence in raw_results:
            text_chunks.append(text)
            confidences.append(float(confidence))

        full_text = "\n".join(text_chunks)
        amount, operation_number, sender, date_str = self._extract_data(full_text)
        confidence_avg = round((sum(confidences) / len(confidences)) * 100, 2) if confidences else 0.0

        return OcrResult(
            filename=filename,
            amount=amount,
            operation_number=operation_number,
            sender=sender,
            date=date_str,
            extracted_text=full_text,
            confidence=confidence_avg,
            processed_at=datetime.now().isoformat(),
        )

    def _send_to_google_sheets(self, result: OcrResult) -> None:
        payload = asdict(result)
        response = self.session.post(
            GOOGLE_SCRIPT_URL,
            json=payload,
            timeout=REQUEST_TIMEOUT,
        )
        response.raise_for_status()

    def run_forever(self) -> None:
        print(f"[INFO] Escuchando nuevas imágenes en: {urljoin(BASE_WEB_URL, LIST_ENDPOINT)}")
        print(f"[INFO] Enviando resultados a: {GOOGLE_SCRIPT_URL}")
        print(f"[INFO] Intervalo: {POLL_SECONDS}s")

        while True:
            try:
                files = self._fetch_new_files()
                if files:
                    print(f"[INFO] {len(files)} archivo(s) nuevo(s) detectado(s).")

                for file_info in files:
                    filename = file_info.get("filename")
                    file_url = file_info.get("url")
                    if not filename or not file_url:
                        continue

                    print(f"[OCR] Procesando: {filename}")
                    tmp_path = self._download_image(file_url)

                    try:
                        result = self._run_ocr(tmp_path, filename)
                        self._send_to_google_sheets(result)
                        self.processed.add(filename)
                        self._save_processed_set()
                        print(
                            f"[OK] {filename} -> monto={result.amount}, op={result.operation_number}, conf={result.confidence}%"
                        )
                    finally:
                        tmp_path.unlink(missing_ok=True)

            except requests.RequestException as exc:
                print(f"[ERROR] Problema HTTP: {exc}")
            except Exception as exc:  # noqa: BLE001
                print(f"[ERROR] Falla inesperada: {exc}")

            time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    bot = ScannerBot()
    bot.run_forever()

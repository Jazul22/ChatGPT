# TransferScan - Buzón Web + Bot OCR

Implementación mínima para el flujo:

1. `index.html` + `upload.php` + `list_files.php` en Hostinger (`public_html`).
2. `scanner_bot.py` en tu PC con EasyOCR.
3. `Codigo.gs` como Web App de Google Apps Script para escribir en Google Sheets.

## Estructura sugerida en Hostinger

- `/public_html/index.html`
- `/public_html/upload.php`
- `/public_html/list_files.php`
- `/public_html/uploads/` (con permisos de escritura)

## Requisitos del bot Python

```bash
pip install requests easyocr
```

## Variables de entorno útiles

- `BASE_WEB_URL` (ej. `https://tudominio.com/`)
- `LIST_ENDPOINT` (por defecto `list_files.php`)
- `GOOGLE_SCRIPT_URL` (URL final del Web App de Apps Script)
- `POLL_SECONDS` (por defecto `20`)
- `OCR_LANGS` (por defecto `es,en`)

## Ejecución

```bash
python3 scanner_bot.py
```

## Nota de seguridad

- Si puedes, usa `755` para la carpeta `uploads` y evita `777` en producción.
- Protege tu dominio con HTTPS para proteger datos sensibles.

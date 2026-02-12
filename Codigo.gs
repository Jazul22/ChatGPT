/**
 * Google Apps Script - Web App endpoint para recibir OCR desde scanner_bot.py
 *
 * Columnas esperadas en la hoja (fila 1):
 * A: timestamp
 * B: filename
 * C: amount
 * D: operation_number
 * E: sender
 * F: date
 * G: confidence
 * H: extracted_text
 */
function doPost(e) {
  try {
    if (!e || !e.postData || !e.postData.contents) {
      return jsonResponse({ success: false, error: 'Body vacío.' }, 400);
    }

    var payload = JSON.parse(e.postData.contents);
    var sheet = SpreadsheetApp.getActiveSpreadsheet().getSheetByName('TransferScan') || SpreadsheetApp.getActiveSpreadsheet().getSheets()[0];

    sheet.appendRow([
      new Date(),
      payload.filename || '',
      payload.amount || '',
      payload.operation_number || '',
      payload.sender || '',
      payload.date || '',
      payload.confidence || '',
      payload.extracted_text || ''
    ]);

    return jsonResponse({ success: true, message: 'Fila agregada correctamente.' }, 200);
  } catch (err) {
    return jsonResponse({ success: false, error: String(err) }, 500);
  }
}

function doGet() {
  return jsonResponse({ success: true, message: 'TransferScan Web App activo.' }, 200);
}

function jsonResponse(obj, status) {
  var output = ContentService
    .createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);

  // Apps Script no permite setear status code HTTP real desde ContentService.
  // Lo devolvemos dentro del cuerpo por compatibilidad del cliente.
  return output;
}

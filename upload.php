<?php
declare(strict_types=1);

header('Content-Type: application/json; charset=utf-8');

$uploadDir = __DIR__ . '/uploads';
$maxSizeBytes = 10 * 1024 * 1024; // 10 MB
$allowedMimeTypes = [
    'image/jpeg' => 'jpg',
    'image/png' => 'png',
    'image/webp' => 'webp',
    'image/gif' => 'gif',
];

if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    http_response_code(405);
    echo json_encode(['success' => false, 'error' => 'Método no permitido']);
    exit;
}

if (!is_dir($uploadDir) && !mkdir($uploadDir, 0755, true) && !is_dir($uploadDir)) {
    http_response_code(500);
    echo json_encode(['success' => false, 'error' => 'No se pudo crear carpeta uploads']);
    exit;
}

if (!isset($_FILES['image'])) {
    http_response_code(400);
    echo json_encode(['success' => false, 'error' => 'No se recibió el campo image']);
    exit;
}

$file = $_FILES['image'];

if (!isset($file['error']) || is_array($file['error'])) {
    http_response_code(400);
    echo json_encode(['success' => false, 'error' => 'Estructura de archivo inválida']);
    exit;
}

if ($file['error'] !== UPLOAD_ERR_OK) {
    http_response_code(400);
    echo json_encode(['success' => false, 'error' => 'Error al subir archivo: ' . $file['error']]);
    exit;
}

if ($file['size'] > $maxSizeBytes) {
    http_response_code(413);
    echo json_encode(['success' => false, 'error' => 'Archivo excede 10 MB']);
    exit;
}

$finfo = new finfo(FILEINFO_MIME_TYPE);
$detectedMime = $finfo->file($file['tmp_name']);

if (!isset($allowedMimeTypes[$detectedMime])) {
    http_response_code(415);
    echo json_encode(['success' => false, 'error' => 'Formato no permitido']);
    exit;
}

$extension = $allowedMimeTypes[$detectedMime];
$timestamp = date('Ymd_His');
$random = bin2hex(random_bytes(4));
$filename = sprintf('transfer_%s_%s.%s', $timestamp, $random, $extension);
$targetPath = $uploadDir . '/' . $filename;

if (!move_uploaded_file($file['tmp_name'], $targetPath)) {
    http_response_code(500);
    echo json_encode(['success' => false, 'error' => 'No se pudo mover el archivo subido']);
    exit;
}

chmod($targetPath, 0644);

echo json_encode([
    'success' => true,
    'filename' => $filename,
    'url' => 'uploads/' . $filename,
]);

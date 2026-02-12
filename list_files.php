<?php
declare(strict_types=1);

header('Content-Type: application/json; charset=utf-8');

$uploadDir = __DIR__ . '/uploads';
$baseUrlPath = rtrim(dirname($_SERVER['SCRIPT_NAME']), '/\\');
$knownRaw = $_GET['known'] ?? '';
$knownSet = [];

if ($knownRaw !== '') {
    foreach (explode(',', $knownRaw) as $item) {
        $trim = trim($item);
        if ($trim !== '') {
            $knownSet[$trim] = true;
        }
    }
}

if (!is_dir($uploadDir)) {
    echo json_encode([
        'success' => true,
        'files' => [],
        'count' => 0,
    ]);
    exit;
}

$entries = scandir($uploadDir);
if ($entries === false) {
    http_response_code(500);
    echo json_encode(['success' => false, 'error' => 'No se pudo leer uploads']);
    exit;
}

$files = [];
foreach ($entries as $entry) {
    if ($entry === '.' || $entry === '..') {
        continue;
    }

    $fullPath = $uploadDir . '/' . $entry;
    if (!is_file($fullPath)) {
        continue;
    }

    $ext = strtolower(pathinfo($entry, PATHINFO_EXTENSION));
    if (!in_array($ext, ['jpg', 'jpeg', 'png', 'webp', 'gif'], true)) {
        continue;
    }

    if (isset($knownSet[$entry])) {
        continue;
    }

    $size = filesize($fullPath) ?: 0;
    $mtime = filemtime($fullPath) ?: 0;

    $files[] = [
        'filename' => $entry,
        'url' => ($baseUrlPath === '' ? '' : $baseUrlPath . '/') . 'uploads/' . rawurlencode($entry),
        'size_bytes' => $size,
        'size_human' => formatBytes($size),
        'timestamp' => $mtime,
        'created_at' => date('Y-m-d H:i:s', $mtime),
    ];
}

usort($files, static fn(array $a, array $b): int => $b['timestamp'] <=> $a['timestamp']);

echo json_encode([
    'success' => true,
    'files' => $files,
    'count' => count($files),
]);

function formatBytes(int $bytes): string
{
    if ($bytes < 1024) {
        return $bytes . ' B';
    }

    $units = ['KB', 'MB', 'GB'];
    $value = $bytes / 1024;
    foreach ($units as $unit) {
        if ($value < 1024 || $unit === 'GB') {
            return number_format($value, 2) . ' ' . $unit;
        }
        $value /= 1024;
    }

    return number_format($value, 2) . ' GB';
}

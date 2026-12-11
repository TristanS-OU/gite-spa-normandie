<?php
/*
 * Disponibilités du gîte, pour le calendrier du site (section #disponibilites, assets/app.js).
 *
 * Lit le calendrier Gîtes de France du gîte (lien d'export iCal de l'espace propriétaire), fusionne les nuits réservées
 * et renvoie : { "updated": "...", "booked": [["2027-04-10", "2027-04-12"], ...] }  (date de départ exclue).
 *
 * Le lien iCal est privé : ils vont dans dispo-config.php, déposé seulement sur l'hébergement IONOS
 * et jamais publié sur GitHub (voir dispo-config.exemple.php et .gitignore).
 * Résultat gardé 30 minutes en cache.
 * Si le calendrier ne répond pas, on renvoie le dernier résultat lu, sinon une erreur : la section reste alors cachée
 * et les boutons mènent à l'annonce Gîtes de France. Aucune date n'est jamais inventée.
 */
header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store');
header('X-Robots-Tag: noindex');

$config = __DIR__ . '/dispo-config.php';
$cache  = __DIR__ . '/dispo-cache.json';
$ttl    = 1800;

function fail($cache) {
    if (is_file($cache)) { readfile($cache); exit; }
    http_response_code(503);
    echo '{"error":"calendrier indisponible"}';
    exit;
}

if (!is_file($config)) { http_response_code(503); echo '{"error":"calendrier non configuré"}'; exit; }
if (is_file($cache) && time() - filemtime($cache) < $ttl) { readfile($cache); exit; }

$urls = require $config;
if (!is_array($urls) || !$urls) fail($cache);

$ctx = stream_context_create(['http' => ['timeout' => 8, 'user_agent' => 'gite-spa-normandie-calendrier/1.0'],
                              'ssl'  => ['verify_peer' => true, 'verify_peer_name' => true]]);
$ranges = [];
$today  = gmdate('Y-m-d');

foreach ($urls as $url) {
    $ics = @file_get_contents($url, false, $ctx);
    if ($ics === false || stripos($ics, 'BEGIN:VCALENDAR') === false) fail($cache);
    $ics = preg_replace("/\r?\n[ \t]/", '', $ics);               // lignes repliées (RFC 5545)
    preg_match_all('/BEGIN:VEVENT(.*?)END:VEVENT/s', $ics, $events);
    foreach ($events[1] as $ev) {
        if (!preg_match('/^DTSTART[^:\r\n]*:(\d{8})/m', $ev, $s)) continue;
        $start = substr($s[1], 0, 4) . '-' . substr($s[1], 4, 2) . '-' . substr($s[1], 6, 2);
        if (preg_match('/^DTEND[^:\r\n]*:(\d{8})/m', $ev, $e)) {
            $end = substr($e[1], 0, 4) . '-' . substr($e[1], 4, 2) . '-' . substr($e[1], 6, 2);
        } else {
            $end = gmdate('Y-m-d', strtotime($start . ' +1 day'));
        }
        if ($end <= $today || $end <= $start) continue;
        $ranges[] = [$start, $end];
    }
}

usort($ranges, function ($a, $b) { return strcmp($a[0], $b[0]); });
$merged = [];
foreach ($ranges as $r) {
    $n = count($merged);
    if ($n && $r[0] <= $merged[$n - 1][1]) {
        if ($r[1] > $merged[$n - 1][1]) $merged[$n - 1][1] = $r[1];
    } else {
        $merged[] = $r;
    }
}

$json = json_encode(['updated' => gmdate('c'), 'booked' => $merged]);
@file_put_contents($cache . '.tmp', $json) !== false && @rename($cache . '.tmp', $cache);
echo $json;

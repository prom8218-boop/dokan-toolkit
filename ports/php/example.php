<?php

declare(strict_types=1);

/**
 * Example: links and numbers for a small lodge's web page.
 * Offline only — these builders never send a message and never
 * touch money; the customer taps and approves in their own app.
 *
 * STAGED: not run yet (no PHP on the authoring machine).
 * Run with: php ports/php/example.php
 */

require __DIR__ . '/src/Dokan.php';

use DokanToolkit\Dokan;

echo Dokan::normalizePhone('+91-98765-43210'), PHP_EOL;
// 9876543210

echo Dokan::whatsappLink('+91 98765 43210', 'Hello, is a room available?'), PHP_EOL;
// https://wa.me/919876543210?text=Hello%2C%20is%20a%20room%20available%3F

echo Dokan::upiLink('digha.lodge@okaxis', 'Digha Lodge', '1500', 'Room booking'), PHP_EOL;
// upi://pay?pa=digha.lodge%40okaxis&pn=Digha+Lodge&am=1500.00&cu=INR&tn=Room+booking

print_r(Dokan::gstBreakdown('1180', '18', inclusive: true));
// base_amount 1000.00, gst_amount 180.00, total_amount 1180.00,
// cgst 90.00, sgst 90.00 (rate_percent 18)

echo Dokan::slugify('Digha Lodge — Sea Facing Room!'), PHP_EOL;
// digha-lodge-sea-facing-room

$tone = Dokan::toneCheck('Hello, the room price is 1500 rupees. Thank you!');
echo "tone: {$tone['score']} ({$tone['grade']})", PHP_EOL;
// tone: 100 (warm)

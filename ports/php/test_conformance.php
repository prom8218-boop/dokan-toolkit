<?php

declare(strict_types=1);

/**
 * Conformance test for the PHP port.
 *
 * Reads ../../conformance/fixtures.json (the shared contract,
 * generated from the Python core) and asserts every case exactly,
 * including error cases. Prints a pass count and exits non-zero on
 * any failure.
 *
 * STAGED: this file has not been run yet — there was no PHP
 * toolchain on the authoring machine. Run it with:
 *   php ports/php/test_conformance.php
 */

require __DIR__ . '/src/Dokan.php';

use DokanToolkit\Dokan;

$fixturesPath = __DIR__ . '/../../conformance/fixtures.json';
$json = file_get_contents($fixturesPath);
if ($json === false) {
    fwrite(STDERR, "cannot read {$fixturesPath}\n");
    exit(1);
}
$fixtures = json_decode($json, true, 512, JSON_THROW_ON_ERROR);

$passed = 0;
$failed = 0;

/** Assert $actual === $expected for one named case. */
function check(string $name, mixed $actual, mixed $expected): void
{
    global $passed, $failed;
    if ($actual === $expected) {
        $passed++;
    } else {
        $failed++;
        fwrite(STDERR, sprintf(
            "FAIL %s\n  expected: %s\n  actual:   %s\n",
            $name,
            var_export($expected, true),
            var_export($actual, true)
        ));
    }
}

/** Assert that $fn throws InvalidArgumentException. */
function checkError(string $name, callable $fn): void
{
    global $passed, $failed;
    try {
        $result = $fn();
        $failed++;
        fwrite(STDERR, sprintf(
            "FAIL %s\n  expected: InvalidArgumentException\n  actual:   %s\n",
            $name,
            var_export($result, true)
        ));
    } catch (InvalidArgumentException) {
        $passed++;
    } catch (Throwable $e) {
        $failed++;
        fwrite(STDERR, sprintf(
            "FAIL %s\n  expected: InvalidArgumentException\n  actual:   %s: %s\n",
            $name,
            $e::class,
            $e->getMessage()
        ));
    }
}

foreach ($fixtures['normalize_phone'] as $i => $case) {
    $name = "normalize_phone[{$i}]";
    if (($case['error'] ?? false) === true) {
        checkError($name, fn () => Dokan::normalizePhone($case['input']));
    } else {
        check($name, Dokan::normalizePhone($case['input']), $case['output']);
    }
}

foreach ($fixtures['whatsapp_link'] as $i => $case) {
    $name = "whatsapp_link[{$i}]";
    if (($case['error'] ?? false) === true) {
        checkError($name, fn () => Dokan::whatsappLink($case['phone'], $case['message']));
    } else {
        check($name, Dokan::whatsappLink($case['phone'], $case['message']), $case['output']);
    }
}

foreach ($fixtures['upi_link'] as $i => $case) {
    $name = "upi_link[{$i}]";
    $run = fn () => Dokan::upiLink(
        $case['vpa'],
        $case['payee_name'],
        $case['amount'] ?? null,
        $case['note'] ?? ''
    );
    if (($case['error'] ?? false) === true) {
        checkError($name, $run);
    } else {
        check($name, $run(), $case['output']);
    }
}

foreach ($fixtures['gst_breakdown'] as $i => $case) {
    $result = Dokan::gstBreakdown(
        $case['amount'],
        $case['rate_percent'],
        $case['inclusive']
    );
    foreach ($case['output'] as $key => $expected) {
        check("gst_breakdown[{$i}].{$key}", $result[$key] ?? null, $expected);
    }
}

foreach ($fixtures['slugify'] as $i => $case) {
    $name = "slugify[{$i}]";
    if (($case['error'] ?? false) === true) {
        checkError($name, fn () => Dokan::slugify($case['input']));
    } else {
        check($name, Dokan::slugify($case['input']), $case['output']);
    }
}

foreach ($fixtures['tone_check'] as $i => $case) {
    $result = Dokan::toneCheck($case['message']);
    check("tone_check[{$i}].score", $result['score'], $case['score']);
    check("tone_check[{$i}].grade", $result['grade'], $case['grade']);
}

$total = $passed + $failed;
echo "PHP conformance: {$passed}/{$total} checks passed\n";
exit($failed === 0 ? 0 : 1);

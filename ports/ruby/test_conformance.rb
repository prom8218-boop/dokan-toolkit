# frozen_string_literal: true

# Conformance test for the Ruby port.
#
# Reads ../../conformance/fixtures.json (the shared contract,
# generated from the Python core) and asserts every case exactly,
# including error cases. Prints a pass count and exits non-zero on
# any failure.
#
# STAGED: this file has not been run yet — there was no Ruby
# toolchain on the authoring machine. Run it with:
#   ruby ports/ruby/test_conformance.rb

require 'json'
require_relative 'lib/dokan'

fixtures_path = File.expand_path('../../conformance/fixtures.json', __dir__)
fixtures = JSON.parse(File.read(fixtures_path))

$passed = 0
$failed = 0

# Assert actual == expected for one named case.
def check(name, actual, expected)
  if actual == expected
    $passed += 1
  else
    $failed += 1
    warn "FAIL #{name}\n  expected: #{expected.inspect}\n  actual:   #{actual.inspect}"
  end
end

# Assert that the block raises ArgumentError.
def check_error(name)
  result = yield
  $failed += 1
  warn "FAIL #{name}\n  expected: ArgumentError\n  actual:   #{result.inspect}"
rescue ArgumentError
  $passed += 1
rescue StandardError => e
  $failed += 1
  warn "FAIL #{name}\n  expected: ArgumentError\n  actual:   #{e.class}: #{e.message}"
end

fixtures['normalize_phone'].each_with_index do |c, i|
  name = "normalize_phone[#{i}]"
  if c['error']
    check_error(name) { Dokan.normalize_phone(c['input']) }
  else
    check(name, Dokan.normalize_phone(c['input']), c['output'])
  end
end

fixtures['whatsapp_link'].each_with_index do |c, i|
  name = "whatsapp_link[#{i}]"
  if c['error']
    check_error(name) { Dokan.whatsapp_link(c['phone'], c['message']) }
  else
    check(name, Dokan.whatsapp_link(c['phone'], c['message']), c['output'])
  end
end

fixtures['upi_link'].each_with_index do |c, i|
  name = "upi_link[#{i}]"
  run = -> { Dokan.upi_link(c['vpa'], c['payee_name'], c['amount'], c['note'] || '') }
  if c['error']
    check_error(name, &run)
  else
    check(name, run.call, c['output'])
  end
end

fixtures['gst_breakdown'].each_with_index do |c, i|
  result = Dokan.gst_breakdown(c['amount'], c['rate_percent'], inclusive: c['inclusive'])
  c['output'].each do |key, expected|
    check("gst_breakdown[#{i}].#{key}", result[key.to_sym], expected)
  end
end

fixtures['slugify'].each_with_index do |c, i|
  name = "slugify[#{i}]"
  if c['error']
    check_error(name) { Dokan.slugify(c['input']) }
  else
    check(name, Dokan.slugify(c['input']), c['output'])
  end
end

fixtures['tone_check'].each_with_index do |c, i|
  result = Dokan.tone_check(c['message'])
  check("tone_check[#{i}].score", result[:score], c['score'])
  check("tone_check[#{i}].grade", result[:grade], c['grade'])
end

total = $passed + $failed
puts "Ruby conformance: #{$passed}/#{total} checks passed"
exit($failed.zero? ? 0 : 1)

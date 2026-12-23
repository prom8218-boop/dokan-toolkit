# frozen_string_literal: true

# Example: links and numbers for a small lodge's web page.
# Offline only — these builders never send a message and never
# touch money; the customer taps and approves in their own app.
#
# STAGED: not run yet (no Ruby on the authoring machine).
# Run with: ruby ports/ruby/example.rb

require_relative 'lib/dokan'

puts Dokan.normalize_phone('+91-98765-43210')
# 9876543210

puts Dokan.whatsapp_link('+91 98765 43210', 'Hello, is a room available?')
# https://wa.me/919876543210?text=Hello%2C%20is%20a%20room%20available%3F

puts Dokan.upi_link('digha.lodge@okaxis', 'Digha Lodge', '1500', 'Room booking')
# upi://pay?pa=digha.lodge%40okaxis&pn=Digha+Lodge&am=1500.00&cu=INR&tn=Room+booking

p Dokan.gst_breakdown('1180', '18', inclusive: true)
# { base_amount: "1000.00", gst_amount: "180.00", total_amount: "1180.00",
#   rate_percent: "18", cgst: "90.00", sgst: "90.00" }

puts Dokan.slugify('Digha Lodge — Sea Facing Room!')
# digha-lodge-sea-facing-room

tone = Dokan.tone_check('Hello, the room price is 1500 rupees. Thank you!')
puts "tone: #{tone[:score]} (#{tone[:grade]})"
# tone: 100 (warm)

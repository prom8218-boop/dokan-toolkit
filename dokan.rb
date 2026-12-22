# frozen_string_literal: true

# dokan-toolkit — Ruby port (STAGED, not yet verified: see ../README.md).
#
# Offline ethical helpers for Indian small businesses. Link builders
# only: this library never sends a message and never touches money.
# The customer taps the link and approves in their own app.
#
# Behaviour is defined by ../../conformance/fixtures.json, generated
# from the Python core. Money is integer paise throughout — no float
# ever decides a paise result.
#
# Requires Ruby 3+. Standard library only, no gems.
module Dokan
  PRESSURE_WORDS = [
    'hurry', 'last chance', 'only today', 'offer ends', 'buy now',
    'limited offer', 'act fast', 'jaldi', 'taratari',
    'ajkei', 'shesh sujog', 'miss korben na', 'ekhuni kinun'
  ].freeze

  GREETINGS = [
    'namaskar', 'namaste', 'hello', 'hi', 'assalamu', 'salaam',
    'good morning', 'good evening', 'dhonnobad', 'thank'
  ].freeze

  SHAME_WORDS = [
    'shame', 'lojja', 'chor', 'fraud', 'police', 'court',
    'threat', 'baje lok'
  ].freeze

  VPA_PATTERN = /\A[A-Za-z0-9][A-Za-z0-9._-]{1,}@[A-Za-z][A-Za-z0-9]{1,}\z/

  class << self
    # Return a 10-digit Indian mobile number, or raise ArgumentError.
    #
    # Accepts "98765 43210", "+91-98765-43210", "09876543210",
    # "919876543210". Must end up 10 digits starting 6/7/8/9.
    def normalize_phone(phone)
      raise ArgumentError, 'phone must be a non-empty string' if phone.nil? || phone.strip.empty?

      digits = phone.gsub(/\D+/, '')
      if digits.length == 12 && digits.start_with?('91')
        digits = digits[2..]
      elsif digits.length == 11 && digits.start_with?('0')
        digits = digits[1..]
      end
      unless digits.length == 10
        raise ArgumentError, "expected a 10-digit Indian mobile number, got #{phone.inspect}"
      end
      unless %w[6 7 8 9].include?(digits[0])
        raise ArgumentError, 'Indian mobile numbers start with 6, 7, 8 or 9'
      end

      digits
    end

    # Build a https://wa.me/91... link with optional prefilled text.
    #
    # Encoding matches Python urllib.parse.quote with its default
    # safe='/': unreserved A-Za-z0-9_.-~ and '/' stay as-is, space
    # is %20 (never +), everything else is %XX uppercase hex of
    # UTF-8.
    def whatsapp_link(phone, message = '')
      link = "https://wa.me/91#{normalize_phone(phone)}"
      message = message.strip
      link += "?text=#{percent_encode(message, keep_slash: true, space_as_plus: false)}" unless message.empty?
      link
    end

    # Build a UPI deep link (upi://pay). The customer approves the
    # payment in their own UPI app; this never touches money.
    #
    # Parameter order: pa, pn, then am + cu=INR if an amount is
    # given, then tn if a note is given. Values are form-encoded
    # (Python urlencode/quote_plus): space is +, unreserved
    # A-Za-z0-9_.-~ '*' encoded %2A, the rest is %XX uppercase
    # hex of UTF-8. Amount must be > 0 with at most 2 decimal
    # places and is formatted to 2dp from integer paise.
    def upi_link(vpa, payee_name, amount = nil, note = '')
      vpa = vpa.strip
      raise ArgumentError, "invalid UPI id (VPA): #{vpa.inspect}" unless VPA_PATTERN.match?(vpa)

      payee_name = payee_name.strip
      raise ArgumentError, 'payee_name must not be empty' if payee_name.empty?

      params = [
        "pa=#{percent_encode(vpa, keep_slash: false, space_as_plus: true)}",
        "pn=#{percent_encode(payee_name, keep_slash: false, space_as_plus: true)}"
      ]
      unless amount.nil?
        params << "am=#{format_paise(amount_to_paise_exact(amount))}"
        params << 'cu=INR'
      end
      note = note.strip
      params << "tn=#{percent_encode(note, keep_slash: false, space_as_plus: true)}" unless note.empty?
      "upi://pay?#{params.join('&')}"
    end

    # Split an amount into base + GST (CGST/SGST halves, intra-state).
    #
    # Integer paise with ROUND_HALF_UP, mirroring the Python Decimal
    # core: exclusive base=round(amount), gst=round(base*rate/100),
    # total=base+gst; inclusive total=round(amount),
    # base=round(total*100/(100+rate)), gst=total-base;
    # cgst=round_half_up(gst/2), sgst=gst-cgst.
    #
    # Returns a Hash with symbol keys and 2dp String amounts:
    #   { base_amount:, gst_amount:, total_amount:, rate_percent:,
    #     cgst:, sgst: }
    def gst_breakdown(amount, rate_percent = 18, inclusive: false)
      amount_scaled, amount_scale = parse_decimal(amount, 'amount')
      rate_scaled, rate_scale = parse_decimal(rate_percent, 'rate_percent')
      raise ArgumentError, 'amount must not be negative' if amount_scaled.negative?
      if rate_scaled.negative? || rate_scaled > 100 * (10**rate_scale)
        raise ArgumentError, 'rate_percent must be between 0 and 100'
      end

      # Amount in paise, ROUND_HALF_UP from the exact decimal.
      amount_paise = round_half_up_div(amount_scaled * 100, 10**amount_scale)

      if inclusive
        total_paise = amount_paise
        # base = total * 100 / (100 + rate), rate = rate_scaled / 10^rate_scale
        base_paise = round_half_up_div(
          total_paise * 100 * (10**rate_scale),
          (100 * (10**rate_scale)) + rate_scaled
        )
        gst_paise = total_paise - base_paise
      else
        base_paise = amount_paise
        # gst = base * rate / 100
        gst_paise = round_half_up_div(base_paise * rate_scaled, 100 * (10**rate_scale))
        total_paise = base_paise + gst_paise
      end

      cgst_paise = round_half_up_div(gst_paise, 2)
      sgst_paise = gst_paise - cgst_paise

      {
        base_amount: format_paise(base_paise),
        gst_amount: format_paise(gst_paise),
        total_amount: format_paise(total_paise),
        rate_percent: format_decimal(rate_scaled, rate_scale),
        cgst: format_paise(cgst_paise),
        sgst: format_paise(sgst_paise)
      }
    end

    # Turn a page/product title into a clean lowercase URL slug.
    #
    # Unicode NFKD, drop non-ASCII, lowercase, replace each run of
    # non [a-z0-9] with one '-', trim '-'. Raises ArgumentError if
    # nothing slug-able remains (e.g. a Bengali-only title), exactly
    # like the Python core.
    def slugify(text)
      ascii = text.unicode_normalize(:nfkd)
                  .encode(Encoding::ASCII, invalid: :replace, undef: :replace, replace: '')
      slug = ascii.downcase.gsub(/[^a-z0-9]+/, '-').gsub(/\A-|-\z/, '')
      raise ArgumentError, "cannot make a slug from #{text.inspect}" if slug.empty?

      slug
    end

    # Check a customer message for pressure, shouting and missing
    # respect. Score starts at 100; grade warm/okay/pushy/harmful.
    # Score and grade match the Python core exactly; warning wording
    # may be localised.
    #
    # Returns { score:, grade:, warnings:, suggestions: }.
    def tone_check(message)
      text = (message || '').strip
      raise ArgumentError, 'message must not be empty' if text.empty?

      low = text.downcase
      score = 100
      warnings = []
      suggestions = []

      letters = text.scan(/\p{L}/).length
      caps = text.scan(/\p{Lu}/).length
      if letters > 12 && (caps.to_f / letters) > 0.4
        score -= 25
        warnings << 'Mostly CAPITAL letters — reads as shouting.'
        suggestions << 'Write normally; use one short headline if needed.'
      end
      if text.count('!') > 2
        score -= 15
        warnings << 'Too many exclamation marks — reads as pressure.'
        suggestions << "One '!' is enough for a friendly message."
      end
      pressure = PRESSURE_WORDS.select { |word| low.include?(word) }
      unless pressure.empty?
        score -= [30, 12 * pressure.length].min
        warnings << "Pressure words found: #{pressure.join(', ')}."
        suggestions << 'Replace pressure with a real reason + a real date, or drop it.'
      end
      shame = SHAME_WORDS.select { |word| low.include?(word) }
      unless shame.empty?
        score -= 40
        warnings << "Shaming/threatening words found: #{shame.join(', ')}."
        suggestions << 'Never shame a customer; reputation travels faster than ads.'
      end
      if GREETINGS.none? { |word| low.include?(word) }
        score -= 10
        warnings << 'No greeting or thanks.'
        suggestions << 'Start with Namaskar/Hello and end with Dhonnobad/Thank you.'
      end
      if text.length > 600
        score -= 10
        warnings << 'Very long message; most people will not finish it.'
        suggestions << 'Keep the first message short: need, price, next step.'
      end
      unless text.include?('₹') || low.include?('rs') || low.include?('taka') ||
             low.include?('price') || low.include?('dam')
        suggestions << 'If this is an offer, add a clear starting price.'
      end

      score = [0, score].max
      grade =
        if score >= 80 then 'warm'
        elsif score >= 55 then 'okay'
        elsif score >= 30 then 'pushy'
        else 'harmful'
        end

      { score: score, grade: grade, warnings: warnings, suggestions: suggestions }
    end

    private

    # Percent-encode UTF-8 bytes. Unreserved A-Za-z0-9_.-~ always
    # stay; '/' stays only when keep_slash (WhatsApp), '*' encoded
    # only in form mode (UPI); space is %20 or '+' per space_as_plus.
    def percent_encode(value, keep_slash:, space_as_plus:)
      value.each_byte.map do |byte|
        unreserved = (0x41..0x5A).cover?(byte) || # A-Z
                     (0x61..0x7A).cover?(byte) || # a-z
                     (0x30..0x39).cover?(byte) || # 0-9
                     byte == 0x5F ||              # _
                     byte == 0x2E ||              # .
                     byte == 0x2D ||              # -
                     byte == 0x7E                 # ~
        if unreserved || (keep_slash && byte == 0x2F)
          byte.chr
        elsif space_as_plus && byte == 0x20
          '+'
        else
          format('%%%02X', byte)
        end
      end.join
    end

    # Parse a plain decimal String/Integer into [scaled Integer,
    # scale], e.g. "10.5" -> [105, 1], "-3" -> [-3, 0]. No floats.
    def parse_decimal(value, field)
      text = value.is_a?(Integer) ? value.to_s : value.to_s.strip
      unless /\A[+-]?(?:\d+(?:\.\d*)?|\.\d+)\z/.match?(text)
        raise ArgumentError, "#{field} must be a number, got #{value.inspect}"
      end

      negative = text.start_with?('-')
      int_part, _dot, frac_part = text.sub(/\A[+-]/, '').partition('.')
      scaled = (int_part.empty? ? 0 : int_part.to_i) * (10**frac_part.length) +
               (frac_part.empty? ? 0 : frac_part.to_i)
      [negative ? -scaled : scaled, frac_part.length]
    end

    # UPI amount: > 0, at most 2 decimal places, as integer paise.
    def amount_to_paise_exact(amount)
      scaled, scale = parse_decimal(amount, 'amount')
      raise ArgumentError, 'amount must be greater than zero' if scaled <= 0

      numerator = scaled * 100
      denominator = 10**scale
      unless (numerator % denominator).zero?
        raise ArgumentError, 'amount can have at most two decimal places'
      end

      numerator / denominator
    end

    # ROUND_HALF_UP division for non-negative numerator.
    def round_half_up_div(numerator, denominator)
      quotient, remainder = numerator.divmod(denominator)
      remainder * 2 >= denominator ? quotient + 1 : quotient
    end

    def format_paise(paise)
      format('%d.%02d', paise / 100, paise % 100)
    end

    # Plain decimal string for a scaled integer, trailing zeros trimmed.
    def format_decimal(scaled, scale)
      return scaled.to_s if scale.zero?

      digits = scaled.abs.to_s.rjust(scale + 1, '0')
      int_part = digits[0...-scale]
      frac_part = digits[-scale..].sub(/0+\z/, '')
      sign = scaled.negative? ? '-' : ''
      frac_part.empty? ? "#{sign}#{int_part}" : "#{sign}#{int_part}.#{frac_part}"
    end
  end
end

// Conformance harness for the dokan-toolkit C# port (STAGED, see README.md).
//
// Plain console harness, standard library only (System.Text.Json).
// Reads ../../conformance/fixtures.json (relative to ports/csharp/;
// an explicit path may be passed, and the harness also walks up from
// the executable location so `dotnet run` works from other folders).
// Every fixture case must match exactly, including error cases.
// Exit code 0 only if every case passes; 1 otherwise.

using System;
using System.Globalization;
using System.IO;
using System.Text.Json;

namespace DokanToolkit
{
    public static class Conformance
    {
        private static int _passed;
        private static int _failed;

        public static int Run(string? fixturesPath)
        {
            string path = fixturesPath ?? FindFixtures();
            if (!File.Exists(path))
            {
                Console.Error.WriteLine("fixtures not found: " + path);
                Console.Error.WriteLine(
                    "Run from ports/csharp/ or pass the path: " +
                    "dotnet run -- --conformance ../../conformance/fixtures.json");
                return 1;
            }

            using JsonDocument doc = JsonDocument.Parse(File.ReadAllText(path));
            JsonElement root = doc.RootElement;

            foreach (JsonElement c in root.GetProperty("normalize_phone").EnumerateArray())
            {
                string input = GetString(c, "input");
                Check("normalize_phone '" + input + "'", c,
                    () => Dokan.NormalizePhone(input));
            }

            foreach (JsonElement c in root.GetProperty("whatsapp_link").EnumerateArray())
            {
                string phone = GetString(c, "phone");
                string message = GetString(c, "message");
                Check("whatsapp_link '" + phone + "'", c,
                    () => Dokan.WhatsAppLink(phone, message));
            }

            foreach (JsonElement c in root.GetProperty("upi_link").EnumerateArray())
            {
                string vpa = GetString(c, "vpa");
                string payee = GetString(c, "payee_name");
                string note = GetString(c, "note");
                decimal? amount = null;
                JsonElement amountEl = c.GetProperty("amount");
                if (amountEl.ValueKind != JsonValueKind.Null)
                    amount = decimal.Parse(amountEl.GetString()!,
                        CultureInfo.InvariantCulture);
                Check("upi_link '" + vpa + "'", c,
                    () => Dokan.UpiLink(vpa, payee, amount, note));
            }

            foreach (JsonElement c in root.GetProperty("gst_breakdown").EnumerateArray())
            {
                decimal amount = decimal.Parse(GetString(c, "amount"),
                    CultureInfo.InvariantCulture);
                decimal rate = decimal.Parse(GetString(c, "rate_percent"),
                    CultureInfo.InvariantCulture);
                bool inclusive = c.GetProperty("inclusive").GetBoolean();
                JsonElement expected = c.GetProperty("output");
                string label = "gst_breakdown " + GetString(c, "amount")
                    + " @ " + GetString(c, "rate_percent")
                    + (inclusive ? " inclusive" : " exclusive");
                try
                {
                    GstBreakdownResult r = Dokan.GstBreakdown(amount, rate, inclusive);
                    bool ok =
                        GstBreakdownResult.Format(r.BaseAmount) == GetString(expected, "base_amount") &&
                        GstBreakdownResult.Format(r.GstAmount) == GetString(expected, "gst_amount") &&
                        GstBreakdownResult.Format(r.TotalAmount) == GetString(expected, "total_amount") &&
                        GstBreakdownResult.Format(r.Cgst) == GetString(expected, "cgst") &&
                        GstBreakdownResult.Format(r.Sgst) == GetString(expected, "sgst");
                    if (ok)
                    {
                        Pass(label);
                    }
                    else
                    {
                        Fail(label, "got base " + GstBreakdownResult.Format(r.BaseAmount)
                            + " gst " + GstBreakdownResult.Format(r.GstAmount)
                            + " total " + GstBreakdownResult.Format(r.TotalAmount)
                            + " cgst " + GstBreakdownResult.Format(r.Cgst)
                            + " sgst " + GstBreakdownResult.Format(r.Sgst));
                    }
                }
                catch (Exception ex)
                {
                    Fail(label, "unexpected exception: " + ex.Message);
                }
            }

            foreach (JsonElement c in root.GetProperty("slugify").EnumerateArray())
            {
                string input = GetString(c, "input");
                Check("slugify '" + input + "'", c, () => Dokan.Slugify(input));
            }

            foreach (JsonElement c in root.GetProperty("tone_check").EnumerateArray())
            {
                string message = GetString(c, "message");
                int expectedScore = c.GetProperty("score").GetInt32();
                string expectedGrade = GetString(c, "grade");
                string label = "tone_check '" + message + "'";
                try
                {
                    ToneReport r = Dokan.ToneCheck(message);
                    if (r.Score == expectedScore && r.Grade == expectedGrade)
                        Pass(label);
                    else
                        Fail(label, "got " + r.Score + "/" + r.Grade
                            + ", expected " + expectedScore + "/" + expectedGrade);
                }
                catch (Exception ex)
                {
                    Fail(label, "unexpected exception: " + ex.Message);
                }
            }

            Console.WriteLine();
            Console.WriteLine(_passed + " passed, " + _failed + " failed");
            return _failed == 0 ? 0 : 1;
        }

        private static string FindFixtures()
        {
            string relative = Path.Combine("..", "..", "conformance", "fixtures.json");
            if (File.Exists(relative))
                return relative;
            // Walk up from bin/<config>/net8.0/ towards the repo root.
            DirectoryInfo? dir = new DirectoryInfo(AppContext.BaseDirectory);
            for (int i = 0; i < 8 && dir != null; i++)
            {
                string candidate = Path.Combine(dir.FullName,
                    "conformance", "fixtures.json");
                if (File.Exists(candidate))
                    return candidate;
                dir = dir.Parent;
            }
            return relative;
        }

        private static string GetString(JsonElement element, string property)
        {
            return element.GetProperty(property).GetString() ?? "";
        }

        private static bool IsErrorCase(JsonElement c)
        {
            return c.TryGetProperty("error", out JsonElement error)
                && error.ValueKind == JsonValueKind.True;
        }

        private static void Check(string label, JsonElement c, Func<string> run)
        {
            if (IsErrorCase(c))
            {
                try
                {
                    string got = run();
                    Fail(label, "expected an error, got '" + got + "'");
                }
                catch (ArgumentException)
                {
                    Pass(label + " (error as expected)");
                }
                catch (Exception ex)
                {
                    Fail(label, "wrong exception type: " + ex.GetType().Name);
                }
                return;
            }

            string expected = GetString(c, "output");
            try
            {
                string got = run();
                if (got == expected)
                    Pass(label);
                else
                    Fail(label, "got '" + got + "', expected '" + expected + "'");
            }
            catch (Exception ex)
            {
                Fail(label, "unexpected exception: " + ex.Message);
            }
        }

        private static void Pass(string label)
        {
            _passed++;
            Console.WriteLine("PASS " + label);
        }

        private static void Fail(string label, string detail)
        {
            _failed++;
            Console.WriteLine("FAIL " + label + " — " + detail);
        }
    }
}

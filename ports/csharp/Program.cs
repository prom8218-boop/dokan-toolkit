// Example program for the dokan-toolkit C# port (STAGED, see README.md).
//
//   dotnet run                        -> this example
//   dotnet run -- --conformance       -> conformance harness against
//                                        ../../conformance/fixtures.json
//
// Link builders only: nothing is sent and no money moves. The customer
// taps a link and approves in their own app.

using System;

namespace DokanToolkit
{
    public static class Program
    {
        public static int Main(string[] args)
        {
            if (args.Length > 0 && args[0] == "--conformance")
                return Conformance.Run(args.Length > 1 ? args[1] : null);

            Console.WriteLine("Phone:    " + Dokan.NormalizePhone("+91-98765-43210"));
            Console.WriteLine("WhatsApp: " + Dokan.WhatsAppLink(
                "+91 98765 43210", "Hello, is a room available?"));
            Console.WriteLine("UPI:      " + Dokan.UpiLink(
                "myshop@okhdfcbank", "My Shop", 499m, "Invoice 12"));

            GstBreakdownResult gst = Dokan.GstBreakdown(499m, 5m);
            Console.WriteLine("GST:      base " + GstBreakdownResult.Format(gst.BaseAmount)
                + " + gst " + GstBreakdownResult.Format(gst.GstAmount)
                + " (cgst " + GstBreakdownResult.Format(gst.Cgst)
                + " + sgst " + GstBreakdownResult.Format(gst.Sgst) + ")"
                + " = " + GstBreakdownResult.Format(gst.TotalAmount));

            Console.WriteLine("Slug:     " + Dokan.Slugify("Digha Lodge — Sea Facing Room!"));

            ToneReport tone = Dokan.ToneCheck("Hello, the room price is 1500 rupees. Thank you!");
            Console.WriteLine("Tone:     " + tone.Score + " (" + tone.Grade + ")");
            return 0;
        }
    }
}

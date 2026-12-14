using System.Text;
var mode = args.Length > 0 ? args[0] : "";
switch (mode)
{
    case "exit": Console.Error.WriteLine("err line"); Console.WriteLine("out line"); return int.Parse(args[1]);
    case "utf":
        Console.OutputEncoding = new UTF8Encoding(false);
        Console.WriteLine("caf\u00e9 \u20ac \u65e5\u672c \U0001F600");
        return 0;
    case "inenc": Console.WriteLine(Console.InputEncoding.WebName + "/" + Console.OutputEncoding.WebName); return 0;
    case "stdin": Console.WriteLine("redirected=" + Console.IsInputRedirected); return 0;
    case "env": Console.WriteLine("MYV=" + Environment.GetEnvironmentVariable("MYV")); return 0;
    case "throw": throw new InvalidOperationException("planted");
    case "exitnow": Environment.Exit(int.Parse(args[1])); return 0;
    case "interleave":
        for (int i = 0; i < 3; i++) { Console.WriteLine("o" + i); Console.Out.Flush(); Console.Error.WriteLine("e" + i); Console.Error.Flush(); }
        return 0;
    default: return 99;
}

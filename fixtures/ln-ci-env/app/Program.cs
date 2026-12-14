var v = System.Reflection.Assembly.GetExecutingAssembly().GetCustomAttributes(typeof(System.Reflection.AssemblyInformationalVersionAttribute), false);
Console.WriteLine(((System.Reflection.AssemblyInformationalVersionAttribute)v[0]).InformationalVersion);

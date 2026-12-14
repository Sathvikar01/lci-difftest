using System;
using System.Collections.Generic;
using Newtonsoft.Json;

var o = JsonConvert.DeserializeObject<Dictionary<string, int>>("{\"a\":1,\"b\":2}")!;
Console.WriteLine("DIFF::app_sum=" + (o["a"] + o["b"]));
Console.WriteLine("DIFF::app_nj=" + typeof(JsonConvert).Assembly.GetName().Version);

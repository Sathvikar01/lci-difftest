int unused;
#pragma warning disable CS0219
int assigned = 3;
#pragma warning restore CS0219
string? s = null;
string t = s;
#pragma warning disable CS0618
Old();
#pragma warning restore CS0618
Console.WriteLine("warn ok " + t);
[Obsolete("use New")] static void Old() { }

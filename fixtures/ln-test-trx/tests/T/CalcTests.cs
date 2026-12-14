using Lib;
using Xunit;
namespace T;
public class CalcTests
{
    [Fact, Trait("Category", "ok")] public void AddsSmall() => Assert.Equal(4, Calc.Add(2, 2));
    [Theory, Trait("Category", "ok")]
    [InlineData(1, 1, 2)]
    [InlineData(2, 3, 5)]
    public void AddsTheory(int a, int b, int s) => Assert.Equal(s, Calc.Add(a, b));
    [Fact, Trait("Category", "bad")] public void AddWrong() => Assert.Equal(5, Calc.Add(2, 2));
    [Fact(Skip = "later"), Trait("Category", "ok")] public void Skipped() { }
    [Fact, Trait("Category", "crash")] public void Crashes() { Console.Error.WriteLine("about to crash"); Environment.FailFast("boom"); }
}

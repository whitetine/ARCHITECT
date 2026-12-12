// expect: CS0272, CS0122
// expect-cross-assembly: CS0200, CS1061
// Wiki 對照：O03 練習（wiki:O03-exercise-access）。預期 (2) 產生 CS0272（set 存取子無法存取），(4) 產生 CS0122（因保護層級而無法存取）。
using Architect.Oop.O03;

public static class CompileFailO03
{
    public static void Run()
    {
        #region wiki:O03-exercise-access
        var g = new Guestbooks("小明", "哈囉");
        string a = g.Content;      // (1)
        g.Content = "改掉";        // (2)
        g.Edit("改掉");            // (3)
        var t = g._content;        // (4)
        #endregion
    }
}

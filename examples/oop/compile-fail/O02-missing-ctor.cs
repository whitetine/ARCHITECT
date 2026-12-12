// expect: CS1729
// Wiki 對照：O02 練習（wiki:O02-exercise-ctor）。預期無法編譯：O02 的 Guestbooks 沒有無參數建構式。
using Architect.Oop.O02;

public static class CompileFailO02
{
    public static void Run()
    {
        #region wiki:O02-exercise-ctor
        var c = new Guestbooks();
        var d = new Guestbooks("小美", "嗨");
        #endregion
    }
}

// expect: CS0506, CS0114
// Wiki 對照：O04 練習 2（wiki:O04-exercise-nonvirtual）與常見誤解 2。
// 預期：覆寫非 virtual 方法 → 錯誤 CS0506；同名方法沒寫 override 也沒寫 new → 警告 CS0114（視為隱藏）。
namespace CompileFailO04
{
    #region wiki:O04-exercise-nonvirtual
    public abstract class EntryFormatter
    {
        public string Title() { return "留言"; }                 // 沒有 virtual
    }

    public class PreviewFormatter : EntryFormatter
    {
        public override string Title() { return "留言預覽"; }    // 無法覆寫：基底方法不是 virtual
    }
    #endregion

    public class Animal
    {
        public virtual string Speak() { return "……"; }
    }

    public class Cat : Animal
    {
        public string Speak() { return "喵"; }                    // 忘了寫 override：編譯器警告，並當成隱藏（new）
    }
}

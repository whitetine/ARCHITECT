// Wiki 對照：O04（wiki:O04-overload-override）
namespace Architect.Oop.O04.Overloads
{
    #region wiki:O04-overload-override
    // 自製範例：多載（overloading）在編譯時依「參數」選方法；覆寫（overriding）在執行時依「物件實際型別」選方法
    using System;

    public class Notice
    {
        // 多載：同一個類別、同名、參數不同
        public string Describe(int count) { return "int 版本：" + count; }
        public string Describe(string text) { return "string 版本：" + text; }

        // 可被覆寫的方法
        public virtual string Kind() { return "一般公告"; }
    }

    public class UrgentNotice : Notice
    {
        // 覆寫：衍生類別、同名、同參數，取代基底的實作
        public override string Kind() { return "緊急公告"; }
    }

    public static class Program
    {
        public static void Main()
        {
            Notice n = new UrgentNotice();
            Console.WriteLine(n.Describe(3));        // 編譯器依引數型別 int 選擇 Describe(int)
            Console.WriteLine(n.Describe("三"));     // 依引數型別 string 選擇 Describe(string)
            Console.WriteLine(n.Kind());             // 執行時依物件實際型別 UrgentNotice → 緊急公告
        }
    }
    #endregion
}

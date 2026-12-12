// Wiki 對照：O04（wiki:O04-override-new）
namespace Architect.Oop.O04.Hiding
{
    #region wiki:O04-override-new
    // 自製範例：override 與 new（隱藏）的差別
    using System;

    public class Animal
    {
        public virtual string Speak() { return "……"; }
        public string Name() { return "動物"; }
    }

    public class Dog : Animal
    {
        public override string Speak() { return "汪"; }   // 覆寫
        public new string Name() { return "狗"; }          // 隱藏
    }

    public static class Program
    {
        public static void Main()
        {
            Animal a = new Dog();                    // 變數型別 Animal，物件實際型別 Dog
            Console.WriteLine(a.Speak());            // 汪：override 依物件實際型別
            Console.WriteLine(a.Name());             // 動物：new 依變數宣告型別
            Console.WriteLine(((Dog)a).Name());      // 狗：轉型成 Dog 後呼叫 Dog 的版本
        }
    }
    #endregion
}

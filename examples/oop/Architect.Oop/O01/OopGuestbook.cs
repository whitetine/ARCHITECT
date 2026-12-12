// Wiki 對照：O01（wiki:O01-oop、wiki:O01-alias）
namespace Architect.Oop.O01.ObjectOriented
{
    #region wiki:O01-oop
    // 自製範例：物件導向寫法（資料與行為放在同一個類別）
    using System;

    public class Guestbooks
    {
        public string Name;      // 欄位：留言者名稱（O03 會改成屬性並加上保護）
        public string Content;   // 欄位：留言內容

        public string MakePreview()
        {
            string text = Content.Length > 10 ? Content.Substring(0, 10) + "…" : Content;
            return Name + "：" + text;
        }
    }

    public static class Program
    {
        public static void Main()
        {
            Guestbooks first = new Guestbooks();   // 實例化：建立第一個物件
            first.Name = "小明";
            first.Content = "大家好，這是我的第一則留言！";

            Guestbooks second = new Guestbooks();  // 同一個類別，再建立另一個物件
            second.Name = "小華";
            second.Content = "Hi";

            Console.WriteLine(first.MakePreview());
            Console.WriteLine(second.MakePreview());
        }
    }
    #endregion

    public static class AliasExercise
    {
        // O01 練習：兩個變數參考同一個物件
        public static void Run()
        {
            #region wiki:O01-alias
            Guestbooks a = new Guestbooks();
            a.Name = "A";
            a.Content = "1234567890123";
            Guestbooks b = a;
            b.Name = "B";
            Console.WriteLine(a.MakePreview());
            #endregion
        }
    }
}

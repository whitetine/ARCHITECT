// Wiki 對照：O02（wiki:O02-guestbooks）
namespace Architect.Oop.O02
{
    #region wiki:O02-guestbooks
    // 自製範例：Guestbook 演進第 1 步（純 C#，尚無驗證；驗證在 O03 加入）
    using System;

    public class Guestbooks
    {
        // 屬性（自動實作）：外部可以讀，也可以寫
        public string Name { get; set; }
        public string Content { get; set; }

        // 屬性：外部只能讀，只能在類別內部設定
        public DateTime CreatedAt { get; private set; }

        // static 欄位：屬於類別，所有物件共用（用來數「總共建立了幾則」）
        public static int CreatedCount;

        // 建構式 1：呼叫者給名稱與內容
        public Guestbooks(string name, string content)
        {
            this.Name = name;          // this.Name 是屬性；name 是參數
            this.Content = content;
            this.CreatedAt = DateTime.Now;
            CreatedCount++;            // static 成員不需要 this
        }

        // 建構式 2（多載）：沒給名稱時當作「匿名」，交給建構式 1 處理
        public Guestbooks(string content) : this("匿名", content)
        {
        }

        // 方法：產生預覽文字
        public string MakePreview(int maxLength)
        {
            string text = Content.Length > maxLength ? Content.Substring(0, maxLength) + "…" : Content;
            return Name + "：" + text;
        }

        // 多載的方法：不給長度時預設 10
        public string MakePreview()
        {
            return MakePreview(10);
        }
    }

    public static class Program
    {
        public static void Main()
        {
            var a = new Guestbooks("小明", "大家好，這是我的第一則留言！");
            var b = new Guestbooks("路過看看");

            Console.WriteLine(a.MakePreview());      // 小明：大家好，這是我的第一…
            Console.WriteLine(b.MakePreview(20));    // 匿名：路過看看
            Console.WriteLine(Guestbooks.CreatedCount); // 2
        }
    }
    #endregion
}

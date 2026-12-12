// Wiki 對照：O04（wiki:O04-formatters）。Guestbooks 使用 O03 的版本。
using Architect.Oop.O03;

namespace Architect.Oop.O04
{
    #region wiki:O04-formatters
    // 自製範例：抽象類別 + virtual / override
    using System;

    public abstract class EntryFormatter
    {
        // 抽象方法：每種格式都必須提供
        public abstract string Format(Guestbooks entry);

        // virtual 方法：提供預設行為，衍生類別可以選擇改寫
        public virtual string Title()
        {
            return "留言";
        }
    }

    public class FullFormatter : EntryFormatter
    {
        public override string Format(Guestbooks entry)
        {
            return entry.Name + "（" + entry.CreatedAt.ToString("yyyy-MM-dd") + "）：" + entry.Content;
        }
    }

    public class PreviewFormatter : EntryFormatter
    {
        private readonly int _maxLength;

        public PreviewFormatter(int maxLength)
        {
            _maxLength = maxLength;
        }

        public override string Format(Guestbooks entry)
        {
            string c = entry.Content;
            return entry.Name + "：" + (c.Length > _maxLength ? c.Substring(0, _maxLength) + "…" : c);
        }

        public override string Title()
        {
            return "留言預覽";
        }
    }

    public static class Program
    {
        public static void Main()
        {
            var entry = new Guestbooks("小明", "大家好，這是我的第一則留言！");

            EntryFormatter[] formatters = { new FullFormatter(), new PreviewFormatter(5) };

            foreach (EntryFormatter f in formatters)   // 變數型別是基底類別
            {
                Console.WriteLine(f.Title() + " → " + f.Format(entry));
            }
        }
    }
    #endregion
}

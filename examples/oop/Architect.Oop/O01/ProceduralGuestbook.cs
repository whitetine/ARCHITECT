// Wiki 對照：O01（程式碼區塊 wiki:O01-procedural）。命名空間只用來隔開各單元的同名類別，不屬於教學內容。
namespace Architect.Oop.O01.Procedural
{
    #region wiki:O01-procedural
    // 自製範例：程序式寫法（資料與函式分開）
    using System;

    public static class ProceduralGuestbook
    {
        public static string MakePreview(string name, string content)
        {
            if (content.Length > 10)
            {
                content = content.Substring(0, 10) + "…";
            }
            return name + "：" + content;
        }

        public static void Main()
        {
            string[] names = { "小明", "小華" };
            string[] contents = { "大家好，這是我的第一則留言！", "Hi" };

            for (int i = 0; i < names.Length; i++)
            {
                Console.WriteLine(MakePreview(names[i], contents[i]));
            }
        }
    }
    #endregion
}

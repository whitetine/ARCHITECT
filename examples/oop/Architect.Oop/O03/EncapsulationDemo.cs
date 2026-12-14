// Wiki 對照：O03、K-encapsulation（wiki:O03-encapsulation-demo）。Visual Debugger「封裝」實驗逐行播放這段程式碼。
namespace Architect.Oop.O03.Demo
{
    #region wiki:O03-encapsulation-demo
    // 自製範例：所有修改都經過 Guestbooks 自己的檢查；不合法的修改被拒絕，物件維持原本的狀態
    using System;
    using Architect.Oop.O03;

    public static class Program
    {
        public static void Main()
        {
            var entry = new Guestbooks("小明", "第一版內容");
            entry.Edit("第二版內容");                       // 合法：內容與修改時間一起更新
            Console.WriteLine(entry.Content);               // 第二版內容

            try
            {
                entry.Edit("   ");                         // 不合法：set 存取子丟出 ArgumentException
            }
            catch (ArgumentException)
            {
                Console.WriteLine("空白內容被拒絕");
            }
            Console.WriteLine(entry.Content);               // 仍是「第二版內容」
        }
    }
    #endregion
}

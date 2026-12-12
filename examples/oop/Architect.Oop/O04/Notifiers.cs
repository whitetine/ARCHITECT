// Wiki 對照：O04、K-interface（wiki:O04-interface）
namespace Architect.Oop.O04.Interfaces
{
    #region wiki:O04-interface
    // 自製範例：介面（interface）描述「能做什麼」；不同類別各自實作，呼叫端只依賴介面
    using System;
    using System.Collections.Generic;

    public interface INotifier
    {
        string Notify(string message);
    }

    public class EmailNotifier : INotifier
    {
        public string Notify(string message) { return "寄信：" + message; }
    }

    public class SmsNotifier : INotifier
    {
        public string Notify(string message) { return "簡訊：" + message; }
    }

    public static class Program
    {
        public static void Main()
        {
            var notifiers = new List<INotifier> { new EmailNotifier(), new SmsNotifier() };
            foreach (INotifier n in notifiers)       // 呼叫端只知道 INotifier
            {
                Console.WriteLine(n.Notify("有新留言"));
            }
        }
    }
    #endregion
}

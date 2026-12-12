// Wiki 對照：O02 練習 2 的解答（wiki:O02-exercise-chain）。只編譯並由 Checks（KV-OOP-20）驗證，不在 Runner 中輸出。
namespace Architect.Oop.O02.Answers
{
    using System;

    public class Guestbooks
    {
        public string Name { get; set; }
        public string Content { get; set; }
        public DateTime CreatedAt { get; private set; }
        public static int CreatedCount;

        #region wiki:O02-exercise-chain
        public Guestbooks(string name, string content) : this(name, content, DateTime.Now) { }

        public Guestbooks(string name, string content, DateTime createdAt)
        {
            Name = name;
            Content = content;
            CreatedAt = createdAt;
            CreatedCount++;
        }
        #endregion
    }
}

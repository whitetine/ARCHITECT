// Wiki 對照：O03 練習 3 的解答（wiki:O03-exercise-memory-store）。只編譯並由 Checks（KV-OOP-21）驗證。
namespace Architect.Oop.O03.Answers
{
    using System.Collections.Generic;
    using Architect.Oop.O03;

    #region wiki:O03-exercise-memory-store
    public class MemoryGuestbookStore : IGuestbookStore
    {
        private readonly List<Guestbooks> _items = new List<Guestbooks>();

        public void Add(Guestbooks entry) { _items.Add(entry); }

        public IList<Guestbooks> GetAll() { return _items.AsReadOnly(); }
    }
    #endregion
}

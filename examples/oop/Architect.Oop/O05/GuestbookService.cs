// Wiki 對照：O05（wiki:O05-service）。Guestbooks、IGuestbookStore 來自 O03；PreviewFormatter 來自 O04。
using Architect.Oop.O03;
using Architect.Oop.O04;

namespace Architect.Oop.O05
{
    #region wiki:O05-service
    // 自製範例：Guestbook 演進第 3、4 步（組合 + 職責拆分）
    using System;
    using System.Collections.Generic;
    using System.Linq;

    // 職責 1：留言本身的規則 → Guestbooks（O03 已完成，略）

    // 職責 2：儲存 → 介面 + 實作（O03 已定義 IGuestbookStore）
    public class MemoryGuestbookStore : IGuestbookStore
    {
        private readonly List<Guestbooks> _items = new List<Guestbooks>();
        public void Add(Guestbooks entry) { _items.Add(entry); }
        public IList<Guestbooks> GetAll() { return _items.AsReadOnly(); }
    }

    // 職責 3：使用情境（新增、列出）→ GuestbookService，以「組合」持有儲存元件
    public class GuestbookService
    {
        private readonly IGuestbookStore _store;   // has-a：Service 有一個 store

        public GuestbookService(IGuestbookStore store)  // 由外部把實作傳進來
        {
            if (store == null) throw new ArgumentNullException(nameof(store));
            _store = store;
        }

        public Guestbooks Post(string name, string content)
        {
            var entry = new Guestbooks(name, content);  // 規則由 Guestbooks 自己檢查
            _store.Add(entry);
            return entry;
        }

        public IList<Guestbooks> ListNewestFirst()
        {
            // 不用 CreatedAt 排序：連續建立的兩則留言，DateTime.Now 可能相同，排序結果會維持舊的在前
            return _store.GetAll().Reverse().ToList();   // GetAll 依新增順序傳回，反轉後最新的在前
        }
    }

    public static class Program
    {
        public static void Main()
        {
            IGuestbookStore store = new MemoryGuestbookStore();
            var service = new GuestbookService(store);   // 手動「組裝」物件，不使用 DI 框架

            service.Post("小明", "第一則");
            service.Post("小華", "第二則");

            var formatter = new PreviewFormatter(10);   // O04 的顯示職責
            foreach (var e in service.ListNewestFirst())
            {
                Console.WriteLine(formatter.Format(e));
            }
        }
    }
    #endregion
}

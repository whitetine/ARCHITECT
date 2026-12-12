// Wiki 對照：M03（列表、新增）、M04（Find、CanModify、Update）、P01（CreateReply、Delete）、M06（ListReplies）
namespace Guestbook.Mvc5.Services
{
    using System;
    using System.Collections.Generic;
    using System.Data.Entity;
    using System.Linq;
    using Guestbook.Mvc5.Data;
    using Guestbook.Mvc5.Models;
    using Guestbook.Mvc5.ViewModels;

    /// <summary>
    /// 商業規則與資料存取的協調者。Controller 只呼叫這裡的方法，不直接碰 DbContext（本課程的設計選擇，I20）。
    /// </summary>
    public class GuestbookService
    {
        public const int PreviewLength = 30;

        private readonly GuestbookContext _db;

        public GuestbookService(GuestbookContext db)
        {
            _db = db;
        }

        #region wiki:Service-ListForUser
        public List<GuestbookListItemViewModel> ListForUser(string currentUserId)
        {
            List<Guestbooks> topLevel = _db.Guestbooks
                .AsNoTracking()                              // 列表只讀，不需要變更追蹤 [MS26]
                .Include(g => g.Replies)                     // 一起載入回覆（同一次查詢）
                .Where(g => g.ParentId == null)              // 只取主留言
                .OrderByDescending(g => g.CreatedAt)
                .ThenByDescending(g => g.Id)                 // 建立時間相同時，Id 大的（較晚新增）在前
                .ToList();                                   // 這一行才真正送出 SQL [MS44]

            return topLevel.Select(g => new GuestbookListItemViewModel
            {
                Id = g.Id,
                Name = g.Name,
                Preview = g.Content.Length > PreviewLength ? g.Content.Substring(0, PreviewLength) + "…" : g.Content,
                CreatedAtText = g.CreatedAt.ToString("yyyy-MM-dd HH:mm"),
                CanEdit = g.OwnerId == currentUserId,
                Replies = g.Replies
                    .OrderBy(r => r.CreatedAt).ThenBy(r => r.Id)   // 回覆：舊的在前
                    .Select(r => ToReplyItem(r, currentUserId))
                    .ToList()
            }).ToList();
        }
        #endregion

        public List<ReplyItemViewModel> ListReplies(int parentId, string currentUserId)
        {
            return _db.Guestbooks
                .AsNoTracking()
                .Where(g => g.ParentId == parentId)
                .OrderBy(g => g.CreatedAt).ThenBy(g => g.Id)
                .ToList()
                .Select(g => ToReplyItem(g, currentUserId))
                .ToList();
        }

        public ReplyItemViewModel ToReplyItem(Guestbooks reply, string currentUserId)
        {
            return new ReplyItemViewModel
            {
                Id = reply.Id,
                ParentId = reply.ParentId ?? 0,
                Name = reply.Name,
                Content = reply.Content,
                CreatedAtText = reply.CreatedAt.ToString("yyyy-MM-dd HH:mm"),
                CanEdit = reply.OwnerId == currentUserId
            };
        }

        #region wiki:Service-Create
        public int Create(GuestbookFormViewModel input, string currentUserId)
        {
            var entity = new Guestbooks
            {
                Name = input.Name,              // 只從 ViewModel 複製允許的欄位
                Content = input.Content,
                CreatedAt = DateTime.Now,       // 由伺服器決定，不由表單提供
                OwnerId = currentUserId
            };
            _db.Guestbooks.Add(entity);         // 狀態：Added（還沒寫入資料庫）
            _db.SaveChanges();                  // 這時才送出 INSERT [MS11]
            return entity.Id;                   // SaveChanges 後，資料庫產生的 Id 已填回物件
        }
        #endregion

        #region wiki:Service-Find-CanModify-Update
        public Guestbooks Find(int id)
        {
            return _db.Guestbooks.Find(id);     // 依主鍵查詢；找不到回傳 null [MS16]
        }

        public bool CanModify(Guestbooks entry, string currentUserId)
        {
            return entry.OwnerId == currentUserId;   // 授權規則：只有留言者本人可以修改（模擬使用者）
        }

        public void Update(Guestbooks entry, GuestbookFormViewModel input)
        {
            entry.Name = input.Name;            // entry 由同一個 context 查出，已被追蹤
            entry.Content = input.Content;      // 修改屬性 → SaveChanges 時 EF6 偵測到變更
            entry.UpdatedAt = DateTime.Now;
            _db.SaveChanges();                  // UPDATE 只包含有變更的欄位（UT-EF-07、HT-13 的 SQL 紀錄）
        }
        #endregion

        #region wiki:Service-CreateReply-Delete
        public Guestbooks CreateReply(Guestbooks parent, GuestbookFormViewModel input, string currentUserId)
        {
            if (parent.ParentId != null)
            {
                // 規則（D10）：只能回覆一層。Controller 已經檢查過，Service 再守一次，
                // 這樣其他呼叫者也無法繞過規則。
                throw new ReplyNotAllowedException("只能回覆主留言。");
            }
            var reply = new Guestbooks
            {
                Name = input.Name,              // 只從 ViewModel 複製允許的欄位（防 overposting）
                Content = input.Content,
                CreatedAt = DateTime.Now,       // 伺服器決定
                OwnerId = currentUserId,        // 伺服器決定，不從表單來
                ParentId = parent.Id            // 由網址中的 id 決定，不從表單來
            };
            _db.Guestbooks.Add(reply);          // 狀態：Added
            _db.SaveChanges();                  // INSERT；完成後 reply.Id 有值
            return reply;
        }

        public void Delete(Guestbooks entry)
        {
            // 先找出這則留言的回覆，與留言本身在「同一次」SaveChanges 中刪除：
            // EF6 把一次 SaveChanges 包在一個交易中 [MS25]，任一筆失敗就全部復原。
            List<Guestbooks> replies = _db.Guestbooks.Where(g => g.ParentId == entry.Id).ToList();
            _db.Guestbooks.RemoveRange(replies);
            _db.Guestbooks.Remove(entry);       // 狀態：Deleted（還沒刪除）
            _db.SaveChanges();                  // 送出 DELETE：先刪回覆，再刪主留言
        }
        #endregion
    }
}

// Wiki 對照：D01（wiki:GuestbookContext）
namespace Guestbook.Mvc5.Data
{
    #region wiki:GuestbookContext
    // 自製範例：DbContext——一個工作單位（unit of work），負責查詢、追蹤變更、SaveChanges
    using System.Data.Entity;
    using Guestbook.Mvc5.Models;

    public class GuestbookContext : DbContext
    {
        public GuestbookContext() : base("name=GuestbookContext")   // 連線字串名稱，寫在 Web.config
        {
        }

        public DbSet<Guestbooks> Guestbooks { get; set; }           // 代表 Guestbooks 資料表

        protected override void OnModelCreating(DbModelBuilder modelBuilder)
        {
            // 自我參照：ParentId 指向同一張表的 Id。
            // 刪除主留言時不讓資料庫自動級聯刪除；由 GuestbookService.Delete 明確刪除回覆（P01）。
            modelBuilder.Entity<Guestbooks>()
                .HasOptional(g => g.Parent)
                .WithMany(g => g.Replies)
                .HasForeignKey(g => g.ParentId)
                .WillCascadeOnDelete(false);
        }
    }
    #endregion
}

// Wiki 對照：D01（wiki:GuestbookDbInitializer）
namespace Guestbook.Mvc5.Data
{
    #region wiki:GuestbookDbInitializer
    // 自製範例：資料庫初始化——資料庫不存在時由 Code First 建立，並放入示範資料。
    // 正式專案通常改用 Code First Migrations 管理結構變更（D01、MS09）。
    using System;
    using System.Data.Entity;
    using Guestbook.Mvc5.Models;

    public class GuestbookDbInitializer : CreateDatabaseIfNotExists<GuestbookContext>
    {
        protected override void Seed(GuestbookContext context)
        {
            var now = DateTime.Now;
            var first = new Guestbooks
            {
                Name = "小明", Content = "大家好，這是我的第一則留言！", CreatedAt = now.AddMinutes(-30), OwnerId = "demo-user-1"
            };
            var second = new Guestbooks
            {
                Name = "小華", Content = "這則留言屬於另一位使用者，目前使用者不能編輯或刪除。", CreatedAt = now.AddMinutes(-20), OwnerId = "demo-user-2"
            };
            context.Guestbooks.Add(first);
            context.Guestbooks.Add(second);
            context.Guestbooks.Add(new Guestbooks
            {
                Name = "小明", Content = "歡迎！", CreatedAt = now.AddMinutes(-10), OwnerId = "demo-user-1", Parent = second
            });
            context.SaveChanges();
        }
    }
    #endregion
}

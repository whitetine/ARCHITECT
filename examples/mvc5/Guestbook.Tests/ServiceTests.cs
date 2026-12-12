// GuestbookService 的行為驗證（直接呼叫服務層，不經過 MVC 管線：不含 Routing、Model Binding、Filter）。
namespace Guestbook.Tests
{
    using System;
    using System.Collections.Generic;
    using System.ComponentModel.DataAnnotations;
    using System.Linq;
    using Guestbook.Mvc5.Data;
    using Guestbook.Mvc5.Models;
    using Guestbook.Mvc5.Services;
    using Guestbook.Mvc5.ViewModels;

    public static class ServiceTests
    {
        private const string Me = "demo-user-1";
        private const string Other = "demo-user-2";

        public static void Register(List<KeyValuePair<string, Action>> tests)
        {
            tests.Add(Pair("UT-SVC-01 Create：伺服器設定 OwnerId/CreatedAt，SaveChanges 後 Id 回填", Create_SetsServerFields));
            tests.Add(Pair("UT-SVC-02 ListForUser：主留言新到舊（時間相同以 Id 決定）、回覆舊到新、沒有回覆時為空清單", ListForUser_Ordering));
            tests.Add(Pair("UT-SVC-03 ListForUser：CanEdit 依目前使用者決定；預覽截斷 30 字", ListForUser_CanEditAndPreview));
            tests.Add(Pair("UT-SVC-04 CanModify：只有 OwnerId 相同才可修改", CanModify_OnlyOwner));
            tests.Add(Pair("UT-SVC-05 Update：只改 Name/Content/UpdatedAt，OwnerId/CreatedAt/ParentId 不變", Update_OnlyAllowedFields));
            tests.Add(Pair("UT-SVC-06 CreateReply：ParentId 由參數決定、OwnerId 由伺服器決定", CreateReply_SetsParent));
            tests.Add(Pair("UT-SVC-07 CreateReply：回覆的回覆丟出 ReplyNotAllowedException，且未新增任何資料", CreateReply_RejectsSecondLevel));
            tests.Add(Pair("UT-SVC-08 Delete：刪除主留言連同回覆，不影響其他留言", Delete_RemovesRepliesOnly));
            tests.Add(Pair("UT-SVC-09 Delete：刪除回覆只刪那一則", Delete_ReplyOnly));
            tests.Add(Pair("UT-SVC-10 ListReplies：只列出指定主留言的回覆", ListReplies_FiltersByParent));
            tests.Add(Pair("UT-VM-01 GuestbookFormViewModel 的 DataAnnotations：必填與長度", FormViewModel_Validation));
        }

        private static KeyValuePair<string, Action> Pair(string name, Action action)
        {
            return new KeyValuePair<string, Action>(name, action);
        }

        private static void Create_SetsServerFields()
        {
            DateTime before = DateTime.Now.AddSeconds(-1);
            int id;
            using (var db = new GuestbookContext())
            {
                id = new GuestbookService(db).Create(new GuestbookFormViewModel { Name = "小明", Content = "你好" }, Me);
            }
            Assert.True(id > 0, "SaveChanges 後 Id 應由資料庫產生並回填");
            using (var db = new GuestbookContext())
            {
                Guestbooks saved = db.Guestbooks.Find(id);
                Assert.Equal(Me, saved.OwnerId, "OwnerId 由伺服器設定");
                Assert.True(saved.CreatedAt >= before, "CreatedAt 由伺服器設定為現在時間");
                Assert.Equal<int?>(null, saved.ParentId, "Create 建立的是主留言");
            }
        }

        private static void ListForUser_Ordering()
        {
            var t = new DateTime(2026, 12, 8, 10, 0, 0);
            Guestbooks a = TestDb.Insert("A", "first", Me, t);
            Guestbooks b = TestDb.Insert("B", "second-same-time", Me, t);      // 與 A 同一時間
            Guestbooks c = TestDb.Insert("C", "older", Other, t.AddMinutes(-5));
            TestDb.Insert("R2", "reply later", Other, t.AddMinutes(2), a.Id);
            TestDb.Insert("R1", "reply earlier", Me, t.AddMinutes(1), a.Id);
            using (var db = new GuestbookContext())
            {
                List<GuestbookListItemViewModel> list = new GuestbookService(db).ListForUser(Me);
                Assert.Equal("B,A,C", string.Join(",", list.Select(x => x.Name)), "主留言順序");
                GuestbookListItemViewModel itemA = list.Single(x => x.Id == a.Id);
                Assert.Equal("R1,R2", string.Join(",", itemA.Replies.Select(r => r.Name)), "回覆順序");
                Assert.True(list.Single(x => x.Id == b.Id).Replies != null, "沒有回覆時 Replies 不應為 null");
                Assert.Equal(0, list.Single(x => x.Id == c.Id).Replies.Count, "沒有回覆時為空清單");
            }
        }

        private static void ListForUser_CanEditAndPreview()
        {
            string longText = new string('字', 40);
            TestDb.Insert("Mine", longText, Me, DateTime.Now);
            TestDb.Insert("Theirs", "短", Other, DateTime.Now.AddMinutes(-1));
            using (var db = new GuestbookContext())
            {
                List<GuestbookListItemViewModel> list = new GuestbookService(db).ListForUser(Me);
                GuestbookListItemViewModel mine = list.Single(x => x.Name == "Mine");
                Assert.True(mine.CanEdit, "自己的留言 CanEdit = true");
                Assert.True(!list.Single(x => x.Name == "Theirs").CanEdit, "別人的留言 CanEdit = false");
                Assert.Equal(new string('字', 30) + "…", mine.Preview, "預覽截斷為 30 字加省略號");
            }
        }

        private static void CanModify_OnlyOwner()
        {
            var service = new GuestbookService(null);
            var entry = new Guestbooks { OwnerId = Me };
            Assert.True(service.CanModify(entry, Me), "作者本人可修改");
            Assert.True(!service.CanModify(entry, Other), "非作者不可修改");
        }

        private static void Update_OnlyAllowedFields()
        {
            var created = new DateTime(2026, 1, 2, 3, 4, 5);
            Guestbooks original = TestDb.Insert("舊名", "舊內容", Me, created);
            using (var db = new GuestbookContext())
            {
                var service = new GuestbookService(db);
                Guestbooks entry = service.Find(original.Id);
                service.Update(entry, new GuestbookFormViewModel { Name = "新名", Content = "新內容" });
            }
            using (var db = new GuestbookContext())
            {
                Guestbooks saved = db.Guestbooks.Find(original.Id);
                Assert.Equal("新名", saved.Name, "Name 已更新");
                Assert.Equal("新內容", saved.Content, "Content 已更新");
                Assert.True(saved.UpdatedAt.HasValue, "UpdatedAt 已設定");
                Assert.Equal(Me, saved.OwnerId, "OwnerId 不變");
                Assert.Equal(created, saved.CreatedAt, "CreatedAt 不變");
            }
        }

        private static void CreateReply_SetsParent()
        {
            Guestbooks parent = TestDb.Insert("主", "主留言", Other, DateTime.Now);
            using (var db = new GuestbookContext())
            {
                var service = new GuestbookService(db);
                Guestbooks reply = service.CreateReply(service.Find(parent.Id), new GuestbookFormViewModel { Name = "回", Content = "回覆" }, Me);
                Assert.True(reply.Id > 0, "回覆已寫入");
                Assert.Equal<int?>(parent.Id, reply.ParentId, "ParentId 指向主留言");
                Assert.Equal(Me, reply.OwnerId, "OwnerId 是目前使用者，不是主留言作者");
            }
        }

        private static void CreateReply_RejectsSecondLevel()
        {
            Guestbooks parent = TestDb.Insert("主", "主留言", Me, DateTime.Now);
            Guestbooks reply = TestDb.Insert("回", "回覆", Me, DateTime.Now, parent.Id);
            int before = TestDb.Count();
            using (var db = new GuestbookContext())
            {
                var service = new GuestbookService(db);
                Guestbooks target = service.Find(reply.Id);
                Assert.Throws<ReplyNotAllowedException>(
                    () => service.CreateReply(target, new GuestbookFormViewModel { Name = "x", Content = "y" }, Me),
                    "回覆的回覆應被拒絕");
            }
            Assert.Equal(before, TestDb.Count(), "被拒絕時不應新增資料");
        }

        private static void Delete_RemovesRepliesOnly()
        {
            Guestbooks target = TestDb.Insert("刪我", "主留言", Me, DateTime.Now);
            TestDb.Insert("r1", "回覆1", Other, DateTime.Now, target.Id);
            TestDb.Insert("r2", "回覆2", Me, DateTime.Now, target.Id);
            Guestbooks keep = TestDb.Insert("保留", "其他主留言", Me, DateTime.Now);
            Guestbooks keepReply = TestDb.Insert("保留回覆", "其他回覆", Other, DateTime.Now, keep.Id);
            using (var db = new GuestbookContext())
            {
                var service = new GuestbookService(db);
                service.Delete(service.Find(target.Id));
            }
            Assert.Equal(2, TestDb.Count(), "只剩其他主留言與它的回覆");
            Assert.Equal(1, (int)TestDb.Scalar("SELECT COUNT(*) FROM dbo.Guestbooks WHERE Id = " + keepReply.Id), "其他留言的回覆未受影響");
        }

        private static void Delete_ReplyOnly()
        {
            Guestbooks parent = TestDb.Insert("主", "主留言", Me, DateTime.Now);
            Guestbooks r1 = TestDb.Insert("r1", "回覆1", Me, DateTime.Now, parent.Id);
            TestDb.Insert("r2", "回覆2", Me, DateTime.Now, parent.Id);
            using (var db = new GuestbookContext())
            {
                var service = new GuestbookService(db);
                service.Delete(service.Find(r1.Id));
            }
            Assert.Equal(2, TestDb.Count(), "只刪除那一則回覆");
        }

        private static void ListReplies_FiltersByParent()
        {
            Guestbooks p1 = TestDb.Insert("p1", "主1", Me, DateTime.Now);
            Guestbooks p2 = TestDb.Insert("p2", "主2", Me, DateTime.Now);
            TestDb.Insert("a", "回覆 p1", Me, DateTime.Now, p1.Id);
            TestDb.Insert("b", "回覆 p2", Other, DateTime.Now, p2.Id);
            using (var db = new GuestbookContext())
            {
                List<ReplyItemViewModel> replies = new GuestbookService(db).ListReplies(p1.Id, Me);
                Assert.Equal(1, replies.Count, "只有 p1 的回覆");
                Assert.Equal(p1.Id, replies[0].ParentId, "ParentId 正確");
                Assert.True(replies[0].CanEdit, "自己的回覆 CanEdit = true");
            }
        }

        private static void FormViewModel_Validation()
        {
            Assert.Equal(2, Validate(new GuestbookFormViewModel()).Count, "Name 與 Content 都必填");
            List<ValidationResult> tooLong = Validate(new GuestbookFormViewModel { Name = new string('a', 21), Content = new string('b', 501) });
            Assert.True(tooLong.Any(r => r.ErrorMessage == "名稱最多 20 字"), "名稱長度訊息");
            Assert.True(tooLong.Any(r => r.ErrorMessage == "留言最多 500 字"), "內容長度訊息");
            Assert.Equal(0, Validate(new GuestbookFormViewModel { Name = new string('a', 20), Content = new string('b', 500) }).Count, "邊界值通過");
        }

        private static List<ValidationResult> Validate(object model)
        {
            var results = new List<ValidationResult>();
            Validator.TryValidateObject(model, new ValidationContext(model), results, validateAllProperties: true);
            return results;
        }
    }
}

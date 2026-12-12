// EF6 行為驗證：以實際資料庫與 Database.Log 擷取的 SQL 為證據 [MS11][MS25][MS26][MS27][MS29][MS44]。
namespace Guestbook.Tests
{
    using System;
    using System.Collections.Generic;
    using System.Data.Common;
    using System.Data.Entity;
    using System.Data.Entity.Infrastructure;
    using System.Data.Entity.Infrastructure.Interception;
    using System.Data.Entity.Validation;
    using System.Data.SqlClient;
    using System.Linq;
    using System.Text;
    using Guestbook.Mvc5.Data;
    using Guestbook.Mvc5.Models;
    using Guestbook.Mvc5.Services;
    using Guestbook.Mvc5.ViewModels;

    public static class EfBehaviorTests
    {
        private const string Me = "demo-user-1";

        public static void Register(List<KeyValuePair<string, Action>> tests)
        {
            tests.Add(Pair("UT-EF-01 Code First 慣例：Id 為識別主鍵；字串長度；OwnerId 必填；ParentId 可為 null", Schema_FollowsConventions));
            tests.Add(Pair("UT-EF-02 自我參照外鍵存在，且刪除規則為 NO ACTION（不級聯）", Schema_SelfReferenceNoCascade));
            tests.Add(Pair("UT-EF-03 Add 只改變追蹤狀態（Added），SaveChanges 前資料庫沒有資料", Add_IsNotSavedUntilSaveChanges));
            tests.Add(Pair("UT-EF-04 延遲執行：建立查詢不送 SQL，ToList 才送出 SELECT", Query_DeferredExecution));
            tests.Add(Pair("UT-EF-05 Find：同一個 context 第二次 Find 同一主鍵不再查詢資料庫", Find_UsesTrackedEntity));
            tests.Add(Pair("UT-EF-06 AsNoTracking：修改查出的物件後 SaveChanges 不會寫入", AsNoTracking_ChangesNotSaved));
            tests.Add(Pair("UT-EF-07 追蹤中的實體：UPDATE 只包含有變更的欄位", Update_TrackedSendsChangedColumnsOnly));
            tests.Add(Pair("UT-EF-08 對照：Attach 後設為 Modified，UPDATE 包含所有欄位（含 OwnerId、CreatedAt）", Update_ModifiedStateSendsAllColumns));
            tests.Add(Pair("UT-EF-09 Delete 的 SQL：一次交易內，先刪回覆再刪主留言", Delete_SqlOrderInOneTransaction));
            tests.Add(Pair("UT-EF-10 只刪主留言（不刪回覆）→ 外鍵衝突，什麼都沒刪除", Delete_ParentOnly_FailsAndKeepsData));
            tests.Add(Pair("UT-EF-11 交易一致性：刪除中途失敗時，已送出的回覆 DELETE 也被復原", Delete_FailureMidway_RollsBack));
            tests.Add(Pair("UT-EF-12 SaveChanges 會檢查實體的 DataAnnotations（超過長度丟出 DbEntityValidationException）", SaveChanges_ValidatesEntity));
        }

        private static KeyValuePair<string, Action> Pair(string name, Action action)
        {
            return new KeyValuePair<string, Action>(name, action);
        }

        private static object Column(string column, string property)
        {
            return TestDb.Scalar("SELECT " + property + " FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = 'Guestbooks' AND COLUMN_NAME = '" + column + "'");
        }

        private static void Schema_FollowsConventions()
        {
            Assert.Equal(1, (int)TestDb.Scalar("SELECT COLUMNPROPERTY(OBJECT_ID('dbo.Guestbooks'), 'Id', 'IsIdentity')"), "Id 是識別欄位");
            Assert.Equal("Id", (string)TestDb.Scalar(
                "SELECT c.name FROM sys.index_columns ic JOIN sys.indexes i ON i.object_id = ic.object_id AND i.index_id = ic.index_id " +
                "JOIN sys.columns c ON c.object_id = ic.object_id AND c.column_id = ic.column_id " +
                "WHERE i.is_primary_key = 1 AND i.object_id = OBJECT_ID('dbo.Guestbooks')"), "主鍵是 Id");
            Assert.Equal(20, (int)Column("Name", "CHARACTER_MAXIMUM_LENGTH"), "Name 為 nvarchar(20)");
            Assert.Equal(500, (int)Column("Content", "CHARACTER_MAXIMUM_LENGTH"), "Content 為 nvarchar(500)");
            Assert.Equal("NO", (string)Column("OwnerId", "IS_NULLABLE"), "OwnerId 不可為 null（[Required]）");
            Assert.Equal("YES", (string)Column("ParentId", "IS_NULLABLE"), "ParentId 可為 null（int?）");
            Assert.Equal("YES", (string)Column("UpdatedAt", "IS_NULLABLE"), "UpdatedAt 可為 null（DateTime?）");
            Console.WriteLine("  evidence: table=dbo.Guestbooks, Id identity PK, Name nvarchar(20), Content nvarchar(500), OwnerId NOT NULL, ParentId NULL");
        }

        private static void Schema_SelfReferenceNoCascade()
        {
            string rule = (string)TestDb.Scalar(
                "SELECT fk.delete_referential_action_desc FROM sys.foreign_keys fk " +
                "JOIN sys.foreign_key_columns fkc ON fkc.constraint_object_id = fk.object_id " +
                "WHERE fk.parent_object_id = OBJECT_ID('dbo.Guestbooks') AND fk.referenced_object_id = OBJECT_ID('dbo.Guestbooks') " +
                "AND COL_NAME(fkc.parent_object_id, fkc.parent_column_id) = 'ParentId'");
            Assert.Equal("NO_ACTION", rule, "ParentId 外鍵的刪除規則");
            Console.WriteLine("  evidence: FK Guestbooks.ParentId -> Guestbooks.Id, delete rule = " + rule);
        }

        private static void Add_IsNotSavedUntilSaveChanges()
        {
            using (var db = new GuestbookContext())
            {
                var entity = new Guestbooks { Name = "n", Content = "c", OwnerId = Me, CreatedAt = DateTime.Now };
                db.Guestbooks.Add(entity);
                Assert.Equal(EntityState.Added, db.Entry(entity).State, "Add 後狀態為 Added");
                Assert.Equal(0, TestDb.Count(), "SaveChanges 前資料庫仍沒有資料");
                Assert.Equal(0, entity.Id, "SaveChanges 前 Id 仍是 0");
                db.SaveChanges();
                Assert.Equal(EntityState.Unchanged, db.Entry(entity).State, "SaveChanges 後狀態為 Unchanged");
                Assert.Equal(1, TestDb.Count(), "SaveChanges 後才寫入");
            }
        }

        private static void Query_DeferredExecution()
        {
            TestDb.Insert("n", "c", Me, DateTime.Now);
            using (var db = new GuestbookContext())
            {
                StringBuilder log = TestDb.CaptureSql(db);
                IQueryable<Guestbooks> query = db.Guestbooks.Where(g => g.ParentId == null).OrderBy(g => g.Id);
                Assert.Equal(0, TestDb.CountCommands(log), "只建立查詢時沒有送出 SQL");
                List<Guestbooks> list = query.ToList();
                Assert.Equal(1, TestDb.CountCommands(log), "ToList 時送出一次 SQL");
                Assert.True(log.ToString().Contains("WHERE [Extent1].[ParentId] IS NULL"), "Where 條件被翻譯成 SQL");
                Assert.Equal(1, list.Count, "查詢結果");
            }
        }

        private static void Find_UsesTrackedEntity()
        {
            Guestbooks e = TestDb.Insert("n", "c", Me, DateTime.Now);
            using (var db = new GuestbookContext())
            {
                StringBuilder log = TestDb.CaptureSql(db);
                Guestbooks first = db.Guestbooks.Find(e.Id);
                Guestbooks second = db.Guestbooks.Find(e.Id);
                Assert.Equal(1, TestDb.CountCommands(log), "第二次 Find 沒有送出 SQL");
                Assert.True(ReferenceEquals(first, second), "兩次 Find 取得同一個物件");
                Assert.True(db.Guestbooks.Find(-1) == null, "找不到時回傳 null");
            }
        }

        private static void AsNoTracking_ChangesNotSaved()
        {
            Guestbooks e = TestDb.Insert("原名", "c", Me, DateTime.Now);
            using (var db = new GuestbookContext())
            {
                Guestbooks untracked = db.Guestbooks.AsNoTracking().Single(g => g.Id == e.Id);
                untracked.Name = "改名";
                Assert.Equal(0, db.ChangeTracker.Entries().Count(), "AsNoTracking 查出的物件不在 ChangeTracker 中");
                Assert.Equal(0, db.SaveChanges(), "SaveChanges 沒有寫入任何資料");
            }
            Assert.Equal("原名", (string)TestDb.Scalar("SELECT Name FROM dbo.Guestbooks WHERE Id = " + e.Id), "資料庫沒有變");
        }

        private static string UpdateStatement(StringBuilder log)
        {
            string text = log.ToString();
            int start = text.IndexOf("UPDATE [dbo].[Guestbooks]", StringComparison.Ordinal);
            Assert.True(start >= 0, "應送出 UPDATE");
            int end = text.IndexOf("WHERE", start, StringComparison.Ordinal);
            return text.Substring(start, end - start);
        }

        private static void Update_TrackedSendsChangedColumnsOnly()
        {
            Guestbooks e = TestDb.Insert("舊", "舊內容", Me, DateTime.Now);
            using (var db = new GuestbookContext())
            {
                var service = new GuestbookService(db);
                Guestbooks entry = service.Find(e.Id);
                StringBuilder log = TestDb.CaptureSql(db);
                service.Update(entry, new GuestbookFormViewModel { Name = "新", Content = "舊內容" });   // Content 沒變
                string update = UpdateStatement(log);
                Console.WriteLine("  evidence: " + update.Replace("\r", " ").Replace("\n", " ").Trim());
                Assert.True(update.Contains("[Name]") && update.Contains("[UpdatedAt]"), "包含有變更的欄位");
                Assert.True(!update.Contains("[Content]"), "值相同的 Content 不在 UPDATE 中");
                Assert.True(!update.Contains("[OwnerId]") && !update.Contains("[CreatedAt]"), "OwnerId、CreatedAt 不在 UPDATE 中");
            }
        }

        private static void Update_ModifiedStateSendsAllColumns()
        {
            Guestbooks e = TestDb.Insert("舊", "舊內容", Me, new DateTime(2026, 1, 1));
            using (var db = new GuestbookContext())
            {
                // 常見的舊寫法：把表單繫結出的實體直接 Attach 並設為 Modified（本課程不採用）
                var detached = new Guestbooks { Id = e.Id, Name = "新", Content = "新內容", OwnerId = "attacker", CreatedAt = DateTime.Now };
                StringBuilder log = TestDb.CaptureSql(db);
                db.Entry(detached).State = EntityState.Modified;
                db.SaveChanges();
                string update = UpdateStatement(log);
                Console.WriteLine("  evidence: " + update.Replace("\r", " ").Replace("\n", " ").Trim());
                Assert.True(update.Contains("[OwnerId]") && update.Contains("[CreatedAt]"), "Modified 狀態會更新所有欄位");
            }
            Assert.Equal("attacker", (string)TestDb.Scalar("SELECT OwnerId FROM dbo.Guestbooks WHERE Id = " + e.Id),
                "示範 overposting 風險：OwnerId 被覆寫");
        }

        private static void Delete_SqlOrderInOneTransaction()
        {
            Guestbooks parent = TestDb.Insert("主", "主留言", Me, DateTime.Now);
            TestDb.Insert("r1", "回覆1", Me, DateTime.Now, parent.Id);
            TestDb.Insert("r2", "回覆2", Me, DateTime.Now, parent.Id);
            using (var db = new GuestbookContext())
            {
                var service = new GuestbookService(db);
                Guestbooks entry = service.Find(parent.Id);
                StringBuilder log = TestDb.CaptureSql(db);
                service.Delete(entry);
                string text = log.ToString();
                int began = text.IndexOf("Started transaction", StringComparison.Ordinal);
                int committed = text.IndexOf("Committed transaction", StringComparison.Ordinal);
                var deletes = new List<int>();
                int i = 0;
                while ((i = text.IndexOf("DELETE [dbo].[Guestbooks]", i, StringComparison.Ordinal)) >= 0)
                {
                    deletes.Add(i);
                    i++;
                }
                Console.WriteLine("  evidence: transaction started=" + (began >= 0) + ", DELETE count=" + deletes.Count + ", committed=" + (committed >= 0));
                Assert.Equal(3, deletes.Count, "送出三個 DELETE");
                Assert.True(began >= 0 && committed > began, "SaveChanges 包在一個交易中");
                Assert.True(deletes.All(d => d > began && d < committed), "所有 DELETE 都在交易內");
                // 最後一個 DELETE 應該是主留言
                string lastDelete = text.Substring(deletes[2]);
                Assert.True(lastDelete.Contains("@0: '" + parent.Id + "'"), "最後刪除的是主留言");
            }
            Assert.Equal(0, TestDb.Count(), "全部刪除");
        }

        private static void Delete_ParentOnly_FailsAndKeepsData()
        {
            Guestbooks parent = TestDb.Insert("主", "主留言", Me, DateTime.Now);
            TestDb.Insert("r1", "回覆1", Me, DateTime.Now, parent.Id);
            using (var db = new GuestbookContext())
            {
                // 不經過 GuestbookService.Delete：只刪主留言。資料庫外鍵為 NO ACTION，所以會失敗。
                db.Database.ExecuteSqlCommand("SELECT 1");   // 先開啟模型，避免把模型建立誤認為失敗原因
                var stub = new Guestbooks { Id = parent.Id };
                db.Guestbooks.Attach(stub);
                db.Guestbooks.Remove(stub);
                DbUpdateException ex = Assert.Throws<DbUpdateException>(() => db.SaveChanges(), "外鍵衝突");
                SqlException sql = ex.GetBaseException() as SqlException;
                Console.WriteLine("  evidence: " + ex.GetType().Name + " / SqlException number=" + (sql == null ? "?" : sql.Number.ToString()));
                Assert.True(sql != null && sql.Number == 547, "SQL Server 錯誤 547（外鍵衝突）");
            }
            Assert.Equal(2, TestDb.Count(), "主留言與回覆都還在");
        }

        private static void Delete_FailureMidway_RollsBack()
        {
            Guestbooks parent = TestDb.Insert("主", "主留言", Me, DateTime.Now);
            TestDb.Insert("r1", "回覆1", Me, DateTime.Now, parent.Id);
            TestDb.Insert("r2", "回覆2", Me, DateTime.Now, parent.Id);
            var interceptor = new InsertReplyBeforeFirstDelete(parent.Id);
            DbInterception.Add(interceptor);
            try
            {
                using (var db = new GuestbookContext())
                {
                    var service = new GuestbookService(db);
                    Guestbooks entry = service.Find(parent.Id);
                    StringBuilder log = TestDb.CaptureSql(db);
                    Assert.Throws<DbUpdateException>(() => service.Delete(entry), "主留言 DELETE 因新回覆而失敗");
                    string text = log.ToString();
                    Console.WriteLine("  evidence: replyDeletesSent=" + interceptor.DeletesSeen + ", rolledBack=" + text.Contains("Rolled back transaction") + ", log mentions failure=" + text.Contains("Failed"));
                    Assert.True(interceptor.DeletesSeen >= 2, "回覆的 DELETE 確實已送出");
                }
            }
            finally
            {
                DbInterception.Remove(interceptor);
            }
            // 原本 2 則回覆 + 干擾插入的 1 則 + 主留言 = 4：先送出的兩個回覆 DELETE 已被交易復原
            Assert.Equal(4, TestDb.Count(), "交易復原：原本的回覆仍在");
        }

        private static void SaveChanges_ValidatesEntity()
        {
            using (var db = new GuestbookContext())
            {
                db.Guestbooks.Add(new Guestbooks { Name = new string('a', 21), Content = "c", OwnerId = Me, CreatedAt = DateTime.Now });
                DbEntityValidationException ex = Assert.Throws<DbEntityValidationException>(() => db.SaveChanges(), "長度超過 20");
                Console.WriteLine("  evidence: " + ex.EntityValidationErrors.First().ValidationErrors.First().PropertyName + " -> " + ex.EntityValidationErrors.First().ValidationErrors.First().ErrorMessage);
            }
            Assert.Equal(0, TestDb.Count(), "沒有送出 INSERT");
        }

        /// <summary>
        /// 在第一個 DELETE 送出前，用另一條連線新增一則回覆（模擬另一位使用者同時回覆），
        /// 讓之後刪除主留言時發生外鍵衝突，藉此驗證交易復原。只用於測試。
        /// </summary>
        private sealed class InsertReplyBeforeFirstDelete : DbCommandInterceptor
        {
            private readonly int _parentId;
            private bool _inserted;

            public InsertReplyBeforeFirstDelete(int parentId)
            {
                _parentId = parentId;
            }

            public int DeletesSeen { get; private set; }

            public override void NonQueryExecuting(DbCommand command, DbCommandInterceptionContext<int> interceptionContext)
            {
                OnCommand(command);
            }

            public override void ReaderExecuting(DbCommand command, DbCommandInterceptionContext<DbDataReader> interceptionContext)
            {
                OnCommand(command);
            }

            private void OnCommand(DbCommand command)
            {
                if (!command.CommandText.StartsWith("DELETE", StringComparison.Ordinal))
                {
                    return;
                }
                if (!_inserted)
                {
                    _inserted = true;
                    TestDb.Scalar("INSERT INTO dbo.Guestbooks (Name, Content, CreatedAt, OwnerId, ParentId) VALUES (N'late', N'並行回覆', GETDATE(), 'demo-user-2', " + _parentId + "); SELECT 1;");
                }
                DeletesSeen++;
            }
        }
    }
}

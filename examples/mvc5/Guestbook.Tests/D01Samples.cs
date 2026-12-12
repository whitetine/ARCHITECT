// Wiki 對照：D01 的「查詢與變更追蹤」範例（wiki:D01-walkthrough）與練習 1（wiki:D01-exercise-query-count）。
// 這兩段程式碼由 UT-EF-13、UT-EF-14 實際執行，並以 EF6 的 DbCommandInterceptor 記錄送出的 SQL。
namespace Guestbook.Tests
{
    using System;
    using System.Collections.Generic;
    using System.Data.Common;
    using System.Data.Entity;
    using System.Data.Entity.Infrastructure.Interception;
    using System.Linq;
    using Guestbook.Mvc5.Data;
    using Guestbook.Mvc5.Models;

    public static class D01Samples
    {
        #region wiki:D01-walkthrough
        // 自製範例：追蹤一則留言從查詢到寫回的過程（Guestbook.Tests 實際執行：UT-EF-13）
        public static void Walkthrough(int id)
        {
            using (var db = new GuestbookContext())                  // 建立 context；using 結束時自動 Dispose
            {
                IQueryable<Guestbooks> query = db.Guestbooks
                    .Where(g => g.ParentId == null)
                    .OrderByDescending(g => g.CreatedAt);            // (1) 只是「描述」查詢，還沒執行

                List<Guestbooks> list = query.Take(10).ToList();     // (2) 這一行才送出 SELECT

                Guestbooks entry = db.Guestbooks.Find(id);           // (3) 先找 context，沒有才查資料庫
                if (entry != null)
                {
                    entry.Content = "修改後的內容";                    // (4) 只改了記憶體中的物件
                    entry.UpdatedAt = DateTime.Now;

                    var added = new Guestbooks
                    {
                        Name = "小華", Content = "新留言", CreatedAt = DateTime.Now, OwnerId = "demo-user-2"
                    };
                    db.Guestbooks.Add(added);                         // (5) 狀態 Added，尚未寫入

                    db.SaveChanges();                                 // (6) 一次送出 UPDATE 與 INSERT
                    // (7) entry 與 added 的狀態都變回 Unchanged；added.Id 已有資料庫產生的值
                }
            }
        }
        #endregion

        public static void Exercise1(GuestbookContext db)
        {
            #region wiki:D01-exercise-query-count
            var q = db.Guestbooks.Where(g => g.Name == "小明");
            int n = q.Count();
            var first = q.FirstOrDefault();
            foreach (var g in q) { Console.WriteLine(g.Content); }
            #endregion
        }
    }

    /// <summary>D01 練習 2、4 的程式碼（UT-EF-16 執行）。</summary>
    public class D01ExerciseService
    {
        private readonly GuestbookContext _db;

        public D01ExerciseService(GuestbookContext db)
        {
            _db = db;
        }

        #region wiki:D01-exercise-rename
        public void Rename(int id, string name)
        {
            var g = _db.Guestbooks.Find(id);
            g.Name = name;
        }
        #endregion

        #region wiki:D01-exercise-delete
        public bool Delete(int id)
        {
            var g = _db.Guestbooks.Find(id);
            if (g == null) return false;
            _db.Guestbooks.Remove(g);   // 狀態 Deleted
            _db.SaveChanges();          // 執行 DELETE，之後實體被分離 [MS11]
            return true;
        }
        #endregion
    }

    /// <summary>記錄 EF6 送出的每一個命令（全域攔截器；測試結束時移除）。</summary>
    public sealed class RecordingInterceptor : DbCommandInterceptor, IDisposable
    {
        public readonly List<string> Commands = new List<string>();

        public RecordingInterceptor()
        {
            DbInterception.Add(this);
        }

        public void Dispose()
        {
            DbInterception.Remove(this);
        }

        public int CountStartingWith(string keyword)
        {
            return Commands.Count(c => c.TrimStart().StartsWith(keyword, StringComparison.OrdinalIgnoreCase));
        }

        public override void NonQueryExecuting(DbCommand command, DbCommandInterceptionContext<int> interceptionContext)
        {
            Commands.Add(command.CommandText);
        }

        public override void ReaderExecuting(DbCommand command, DbCommandInterceptionContext<DbDataReader> interceptionContext)
        {
            Commands.Add(command.CommandText);
        }

        public override void ScalarExecuting(DbCommand command, DbCommandInterceptionContext<object> interceptionContext)
        {
            Commands.Add(command.CommandText);
        }
    }

    public static class D01Tests
    {
        public static void Register(List<KeyValuePair<string, Action>> tests)
        {
            tests.Add(new KeyValuePair<string, Action>("UT-EF-13 D01 範例：ToList 才送 SELECT；已載入的實體 Find 不再查詢；SaveChanges 一次送出 UPDATE（只含變更欄位）與 INSERT", Walkthrough_Sql));
            tests.Add(new KeyValuePair<string, Action>("UT-EF-15 回覆已被 context 載入時只 Remove 主留言：EF6 把回覆的 ParentId 設為 null（回覆變成主留言），不會出現外鍵錯誤", Delete_ParentWithLoadedReplies_NullsForeignKey));
            tests.Add(new KeyValuePair<string, Action>("UT-EF-16 D01 練習 2、4：Rename 沒有 SaveChanges，資料庫不變；Delete 可刪除沒有回覆的留言，找不到時傳回 false", Exercise2And4));
            tests.Add(new KeyValuePair<string, Action>("UT-EF-17 Find 找不到時傳回 null；把 null 交給 Remove 會丟出 ArgumentNullException", RemoveNull_Throws));
            tests.Add(new KeyValuePair<string, Action>("UT-EF-14 D01 練習 1：Count、FirstOrDefault、foreach 各送出一次查詢，共 3 次", Exercise1_ThreeQueries));
        }

        private static void Walkthrough_Sql()
        {
            Guestbooks top = TestDb.Insert("小明", "原本的內容", "demo-user-1", new DateTime(2026, 1, 1));
            Guestbooks reply = TestDb.Insert("小華", "一則回覆", "demo-user-2", new DateTime(2026, 1, 2), top.Id);

            List<string> loaded, notLoaded;
            using (var rec = new RecordingInterceptor())
            {
                D01Samples.Walkthrough(top.Id);                       // top 在第 (2) 步已被查出
                loaded = rec.Commands.ToList();
            }
            using (var rec = new RecordingInterceptor())
            {
                D01Samples.Walkthrough(reply.Id);                     // 回覆不在第 (2) 步的結果中
                notLoaded = rec.Commands.ToList();
            }

            Func<List<string>, string, int> count = (list, kw) => list.Count(c => c.TrimStart().StartsWith(kw, StringComparison.OrdinalIgnoreCase));
            string update = loaded.FirstOrDefault(c => c.TrimStart().StartsWith("UPDATE", StringComparison.OrdinalIgnoreCase)) ?? "";
            Console.WriteLine("  evidence: 主留言 id（已載入）→ SELECT " + count(loaded, "SELECT") + " 次、UPDATE " + count(loaded, "UPDATE")
                + " 次、INSERT " + count(loaded, "INSERT") + " 次；回覆 id（未載入）→ SELECT " + count(notLoaded, "SELECT") + " 次");
            Console.WriteLine("  evidence: 第一個 SELECT 含 TOP (10)=" + loaded[0].Contains("TOP (10)") + "；UPDATE 欄位：" + update.Replace("\r", " ").Replace("\n", " "));

            Assert.True(loaded[0].Contains("TOP (10)") && loaded[0].Contains("ORDER BY"), "第 (2) 步的 SELECT 含 TOP 10 與 ORDER BY");
            Assert.Equal(1, count(loaded, "SELECT"), "實體已在 context 中，Find 不再查詢");
            Assert.Equal(2, count(notLoaded, "SELECT"), "實體不在 context 中，Find 送出第二個 SELECT");
            Assert.Equal(1, count(loaded, "UPDATE"), "一個 UPDATE");
            Assert.Equal(1, count(loaded, "INSERT"), "一個 INSERT");
            Assert.True(update.Contains("[Content]") && update.Contains("[UpdatedAt]") && !update.Contains("[Name]") && !update.Contains("[OwnerId]"),
                "UPDATE 只含被修改的 Content、UpdatedAt");
            Assert.Equal<object>("修改後的內容", TestDb.Scalar("SELECT Content FROM dbo.Guestbooks WHERE Id=" + top.Id), "資料庫已更新");
            Assert.Equal(4, TestDb.Count(), "兩次各新增一筆");
        }

        private static void Delete_ParentWithLoadedReplies_NullsForeignKey()
        {
            Guestbooks parent = TestDb.Insert("主", "主留言", "demo-user-1", new DateTime(2026, 1, 1));
            Guestbooks reply = TestDb.Insert("r1", "回覆1", "demo-user-2", new DateTime(2026, 1, 2), parent.Id);
            List<string> commands;
            using (var db = new GuestbookContext())
            using (var rec = new RecordingInterceptor())
            {
                Guestbooks loaded = db.Guestbooks.Include(g => g.Replies).Single(g => g.Id == parent.Id);
                db.Guestbooks.Remove(loaded);
                db.SaveChanges();
                commands = rec.Commands.ToList();
            }
            object parentIdAfter = TestDb.Scalar("SELECT ParentId FROM dbo.Guestbooks WHERE Id=" + reply.Id);
            Console.WriteLine("  evidence: 送出 " + string.Join("｜", commands.Select(c => c.TrimStart().Split(' ')[0])) + "；剩餘筆數=" + TestDb.Count()
                + "；回覆的 ParentId=" + (parentIdAfter == null || parentIdAfter is DBNull ? "NULL" : parentIdAfter.ToString()));
            Assert.Equal(1, TestDb.Count(), "主留言被刪除，回覆仍在");
            Assert.True(parentIdAfter == null || parentIdAfter is DBNull, "回覆的 ParentId 被設為 NULL");
        }

        private static void Exercise2And4()
        {
            Guestbooks g = TestDb.Insert("小明", "內容", "demo-user-1", new DateTime(2026, 1, 1));
            using (var db = new GuestbookContext())
            {
                new D01ExerciseService(db).Rename(g.Id, "改名");
            }
            object nameAfter = TestDb.Scalar("SELECT Name FROM dbo.Guestbooks WHERE Id=" + g.Id);
            bool deleted, missing;
            using (var db = new GuestbookContext())
            {
                var service = new D01ExerciseService(db);
                deleted = service.Delete(g.Id);
                missing = service.Delete(g.Id);
            }
            Console.WriteLine("  evidence: Rename 之後資料庫的 Name=" + nameAfter + "；Delete=" + deleted + "、再刪一次=" + missing + "；剩餘筆數=" + TestDb.Count());
            Assert.Equal<object>("小明", nameAfter, "沒有 SaveChanges，資料庫不變");
            Assert.True(deleted && !missing && TestDb.Count() == 0, "Delete 的回傳值與結果");
        }

        private static void RemoveNull_Throws()
        {
            using (var db = new GuestbookContext())
            {
                Guestbooks missing = db.Guestbooks.Find(999999);
                var ex = Assert.Throws<ArgumentNullException>(() => db.Guestbooks.Remove(missing), "Remove(null)");
                Console.WriteLine("  evidence: Find(999999)=" + (missing == null ? "null" : "物件") + "；Remove(null) → " + ex.GetType().Name);
            }
        }

        private static void Exercise1_ThreeQueries()
        {
            TestDb.Insert("小明", "第一則", "demo-user-1", new DateTime(2026, 1, 1));
            TestDb.Insert("小明", "第二則", "demo-user-1", new DateTime(2026, 1, 2));
            using (var db = new GuestbookContext())
            using (var rec = new RecordingInterceptor())
            {
                D01Samples.Exercise1(db);
                Console.WriteLine("  evidence: 送出的命令數=" + rec.Commands.Count + "（" + string.Join("｜", rec.Commands.Select(c => c.TrimStart().Split(' ')[0] + "…")) + "）");
                Assert.Equal(3, rec.Commands.Count, "三次查詢");
            }
        }
    }
}

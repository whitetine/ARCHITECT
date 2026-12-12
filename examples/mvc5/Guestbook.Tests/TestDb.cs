// 測試資料庫工具：名稱防護、重建、清空、建立測試資料、擷取 EF6 送出的 SQL。
namespace Guestbook.Tests
{
    using System;
    using System.Configuration;
    using System.Data.Entity;
    using System.Data.SqlClient;
    using System.Linq;
    using System.Text;
    using Guestbook.Mvc5.Data;
    using Guestbook.Mvc5.Models;

    public static class TestDb
    {
        public const string RequiredPrefix = "ArchitectGuestbook_";

        public static string ConnectionString
        {
            get { return ConfigurationManager.ConnectionStrings["GuestbookContext"].ConnectionString; }
        }

        /// <summary>只允許操作名稱以 ArchitectGuestbook_ 開頭的資料庫，避免誤刪使用者原有資料庫。</summary>
        public static void GuardDatabaseName()
        {
            string catalog = new SqlConnectionStringBuilder(ConnectionString).InitialCatalog;
            if (string.IsNullOrEmpty(catalog) || !catalog.StartsWith(RequiredPrefix, StringComparison.Ordinal))
            {
                throw new InvalidOperationException("拒絕操作資料庫「" + catalog + "」：名稱必須以 " + RequiredPrefix + " 開頭。");
            }
        }

        public static void RecreateDatabase()
        {
            GuardDatabaseName();
            Database.SetInitializer<GuestbookContext>(null);   // 測試自行建立資料，不使用網站的種子資料
            using (var db = new GuestbookContext())
            {
                if (db.Database.Exists())
                {
                    db.Database.Delete();
                }
                db.Database.Create();                          // Code First：依模型建立資料庫與資料表
            }
            Console.WriteLine("INFO database=" + new SqlConnectionStringBuilder(ConnectionString).InitialCatalog + " recreated");
        }

        public static void ClearTable()
        {
            GuardDatabaseName();
            using (var db = new GuestbookContext())
            {
                db.Database.ExecuteSqlCommand("DELETE FROM dbo.Guestbooks WHERE ParentId IS NOT NULL; DELETE FROM dbo.Guestbooks;");
            }
        }

        public static Guestbooks Insert(string name, string content, string ownerId, DateTime createdAt, int? parentId = null)
        {
            using (var db = new GuestbookContext())
            {
                var entity = new Guestbooks { Name = name, Content = content, OwnerId = ownerId, CreatedAt = createdAt, ParentId = parentId };
                db.Guestbooks.Add(entity);
                db.SaveChanges();
                return entity;
            }
        }

        public static int Count()
        {
            using (var db = new GuestbookContext())
            {
                return db.Database.SqlQuery<int>("SELECT COUNT(*) FROM dbo.Guestbooks").Single();
            }
        }

        public static object Scalar(string sql)
        {
            using (var connection = new SqlConnection(ConnectionString))
            using (var command = new SqlCommand(sql, connection))
            {
                connection.Open();
                return command.ExecuteScalar();
            }
        }

        /// <summary>以 Database.Log 擷取 EF6 送出的 SQL [MS29]。</summary>
        public static StringBuilder CaptureSql(GuestbookContext db)
        {
            var sb = new StringBuilder();
            db.Database.Log = s => sb.Append(s);
            return sb;
        }

        public static int CountCommands(StringBuilder log)
        {
            int count = 0, index = 0;
            string text = log.ToString();
            while ((index = text.IndexOf("-- Executing", index, StringComparison.Ordinal)) >= 0)
            {
                count++;
                index++;
            }
            return count;
        }
    }
}

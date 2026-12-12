// ARCHITECT Phase 3：Guestbook 服務層與 EF6 行為驗證（自製測試程式，教學用）。
// 不使用測試框架：每個測試是一個方法，失敗時丟出例外；結束碼 = 失敗數（0 表示全部通過）。
namespace Guestbook.Tests
{
    using System;
    using System.Collections.Generic;

    public static class Program
    {
        public static int Main(string[] args)
        {
            Console.OutputEncoding = System.Text.Encoding.UTF8;
            TestDb.RecreateDatabase();   // 只會刪除/重建名稱以 ArchitectGuestbook_ 開頭的資料庫

            var tests = new List<KeyValuePair<string, Action>>();
            ServiceTests.Register(tests);
            EfBehaviorTests.Register(tests);
            ModelBindingTests.Register(tests);
            RoutingTests.Register(tests);
            D01Tests.Register(tests);
            ControllerPipelineTests.Register(tests);

            int passed = 0, failed = 0;
            foreach (var test in tests)
            {
                TestDb.ClearTable();
                try
                {
                    test.Value();
                    passed++;
                    Console.WriteLine("PASS " + test.Key);
                }
                catch (Exception ex)
                {
                    failed++;
                    Console.WriteLine("FAIL " + test.Key + " :: " + ex.GetType().Name + ": " + ex.Message);
                }
            }
            Console.WriteLine("RESULT passed=" + passed + " failed=" + failed);
            return failed;
        }
    }

    public static class Assert
    {
        public static void True(bool condition, string message)
        {
            if (!condition)
            {
                throw new Exception("斷言失敗：" + message);
            }
        }

        public static void Equal<T>(T expected, T actual, string message)
        {
            if (!EqualityComparer<T>.Default.Equals(expected, actual))
            {
                throw new Exception("斷言失敗：" + message + "（預期 " + expected + "，實際 " + actual + "）");
            }
        }

        public static TException Throws<TException>(Action action, string message) where TException : Exception
        {
            try
            {
                action();
            }
            catch (TException ex)
            {
                return ex;
            }
            catch (Exception ex)
            {
                throw new Exception("斷言失敗：" + message + "（丟出了 " + ex.GetType().Name + "：" + ex.Message + "）");
            }
            throw new Exception("斷言失敗：" + message + "（沒有丟出例外）");
        }
    }
}

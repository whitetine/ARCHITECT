using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;

namespace Architect.Oop
{
    /// <summary>
    /// 以斷言驗證 Wiki 中的 OOP 敘述。每一項都對應 reports/knowledge-validation.md 的驗證項目 ID。
    /// 不使用測試框架，以免為教學範例引入 NuGet 套件；結果以 PASS / FAIL 行輸出，失敗時結束碼為 1。
    /// </summary>
    public static class Checks
    {
        private static int _pass;
        private static int _fail;

        public static int RunAll()
        {
            Check("KV-OOP-01 class 與 object：同一類別建立的兩個物件各自保存資料", () =>
            {
                var a = new O01.ObjectOriented.Guestbooks { Name = "甲", Content = "1" };
                var b = new O01.ObjectOriented.Guestbooks { Name = "乙", Content = "2" };
                return a.Name == "甲" && b.Name == "乙" && !ReferenceEquals(a, b);
            });

            Check("KV-OOP-02 參考型別：b = a 之後兩個變數指向同一個物件（O01 練習答案為 B：1234567890…）", () =>
            {
                var a = new O01.ObjectOriented.Guestbooks { Name = "A", Content = "1234567890123" };
                var b = a;
                b.Name = "B";
                return a.MakePreview() == "B：1234567890…";
            });

            Check("KV-OOP-03 值型別：struct 指派時複製整個值", () =>
            {
                var v1 = new O02.Types.PointValue { X = 1 };
                var v2 = v1;
                v2.X = 99;
                var o1 = new O02.Types.PointObject { X = 1 };
                var o2 = o1;
                o2.X = 99;
                return v1.X == 1 && o1.X == 99;
            });

            Check("KV-OOP-04 建構順序：衍生欄位初始設定式 → 基底欄位初始設定式 → 基底建構式 → 衍生建構式 → 物件初始設定式", () =>
            {
                O02.Ctor.Trace.Steps.Clear();
                var r = new O02.Ctor.ReplyEntry { Note = "x" };
                var expected = new[]
                {
                    "衍生類別的欄位初始設定式", "基底類別的欄位初始設定式", "基底類別建構式", "衍生類別建構式", "物件初始設定式（設定 Note）"
                };
                return r.Note == "x" && O02.Ctor.Trace.Steps.SequenceEqual(expected);
            });

            Check("KV-OOP-05 建構式多載與 this(...) 串接：只給內容時名稱為「匿名」，static 計數每次 +1", () =>
            {
                int before = O02.Guestbooks.CreatedCount;
                var g = new O02.Guestbooks("只有內容");
                return g.Name == "匿名" && O02.Guestbooks.CreatedCount == before + 1;
            });

            Check("KV-OOP-06 屬性 vs 欄位：O02 的 Name 是屬性（有 get/set 存取子），O01 的 Name 是欄位", () =>
            {
                return typeof(O02.Guestbooks).GetProperty("Name") != null
                    && typeof(O01.ObjectOriented.Guestbooks).GetField("Name") != null
                    && typeof(O01.ObjectOriented.Guestbooks).GetProperty("Name") == null;
            });

            Check("KV-OOP-07 存取修飾詞：O03 的 Content set 存取子是 private，_content 欄位是 private", () =>
            {
                PropertyInfo p = typeof(O03.Guestbooks).GetProperty("Content");
                FieldInfo f = typeof(O03.Guestbooks).GetField("_content", BindingFlags.NonPublic | BindingFlags.Instance);
                return p.GetSetMethod() == null && p.GetSetMethod(true) != null && f != null && f.IsPrivate;
            });

            Check("KV-OOP-08 封裝：空白內容被拒絕", () => Throws<ArgumentException>(() => new O03.Guestbooks("小明", "   ")));

            Check("KV-OOP-09 封裝：500 字可接受、501 字被拒絕（邊界）", () =>
            {
                var ok = new O03.Guestbooks("小明", new string('a', 500));
                return ok.Content.Length == 500 && Throws<ArgumentException>(() => new O03.Guestbooks("小明", new string('a', 501)));
            });

            Check("KV-OOP-10 封裝：Edit 失敗時 Content 與 UpdatedAt 都不變", () =>
            {
                var g = new O03.Guestbooks("小明", "原內容");
                bool threw = Throws<ArgumentException>(() => g.Edit(""));
                return threw && g.Content == "原內容" && g.UpdatedAt == null;
            });

            Check("KV-OOP-11 抽象類別不能被實例化", () =>
            {
                return typeof(O04.EntryFormatter).IsAbstract
                    && Throws<MemberAccessException>(() => Activator.CreateInstance(typeof(O04.EntryFormatter)));
            });

            Check("KV-OOP-12 多型：以基底型別變數呼叫 virtual / abstract 方法時，執行物件實際型別的版本", () =>
            {
                O04.EntryFormatter full = new O04.FullFormatter();
                O04.EntryFormatter preview = new O04.PreviewFormatter(5);
                var e = new O03.Guestbooks("小明", "大家好，這是我的第一則留言！");
                return full.Title() == "留言" && preview.Title() == "留言預覽" && preview.Format(e) == "小明：大家好，這…";
            });

            Check("KV-OOP-13 override 依物件實際型別；new 依變數宣告型別", () =>
            {
                O04.Hiding.Animal a = new O04.Hiding.Dog();
                return a.Speak() == "汪" && a.Name() == "動物" && ((O04.Hiding.Dog)a).Name() == "狗";
            });

            Check("KV-OOP-14 多載在編譯時依引數型別選擇；覆寫在執行時依物件型別選擇", () =>
            {
                O04.Overloads.Notice n = new O04.Overloads.UrgentNotice();
                return n.Describe(3) == "int 版本：3" && n.Describe("三") == "string 版本：三" && n.Kind() == "緊急公告";
            });

            Check("KV-OOP-15 介面：不同類別實作同一介面，呼叫端只依賴介面", () =>
            {
                var list = new List<O04.Interfaces.INotifier> { new O04.Interfaces.EmailNotifier(), new O04.Interfaces.SmsNotifier() };
                return typeof(O04.Interfaces.INotifier).IsInterface
                    && list.Select(x => x.Notify("m")).SequenceEqual(new[] { "寄信：m", "簡訊：m" });
            });

            Check("KV-OOP-16 組合：GuestbookService 可搭配任何 IGuestbookStore 實作（以測試替身驗證）", () =>
            {
                var fake = new RecordingStore();
                var service = new O05.GuestbookService(fake);
                service.Post("小明", "測試");
                return fake.Added.Count == 1 && fake.Added[0].Name == "小明";
            });

            Check("KV-OOP-17 組合：建構式拒絕 null 的 store", () => Throws<ArgumentNullException>(() => new O05.GuestbookService(null)));

            Check("KV-OOP-18 AsReadOnly：GetAll 傳回的清單不能被外部新增", () =>
            {
                var store = new O05.MemoryGuestbookStore();
                IList<O03.Guestbooks> all = store.GetAll();
                return all.IsReadOnly && Throws<NotSupportedException>(() => all.Add(new O03.Guestbooks("x", "y")));
            });

            Check("KV-OOP-19 ListNewestFirst：連續快速新增兩則時，較新的一則排在前面", () =>
            {
                var service = new O05.GuestbookService(new O05.MemoryGuestbookStore());
                service.Post("小明", "第一則");
                service.Post("小華", "第二則");
                return service.ListNewestFirst()[0].Name == "小華";
            });

            Check("KV-OOP-20 O02 練習 2 解答：兩個參數的建構式經 this(...) 串接到三個參數的版本，計數只加一次", () =>
            {
                int before = O02.Answers.Guestbooks.CreatedCount;
                var imported = new O02.Answers.Guestbooks("舊資料", "匯入", new DateTime(2020, 1, 1));
                var now = new O02.Answers.Guestbooks("小明", "嗨");
                return imported.CreatedAt.Year == 2020 && now.CreatedAt.Year >= 2026
                    && O02.Answers.Guestbooks.CreatedCount == before + 2;
            });

            Check("KV-OOP-21 O03 練習 3 解答：GetAll 傳回唯讀包裝，外部呼叫 Add 會丟出 NotSupportedException", () =>
            {
                var store = new O03.Answers.MemoryGuestbookStore();
                store.Add(new O03.Guestbooks("小明", "嗨"));
                IList<O03.Guestbooks> all = store.GetAll();
                return all.Count == 1 && Throws<NotSupportedException>(() => all.Add(new O03.Guestbooks("小華", "偷加")));
            });

            Console.WriteLine();
            Console.WriteLine("RESULT pass=" + _pass + " fail=" + _fail);
            return _fail == 0 ? 0 : 1;
        }

        private sealed class RecordingStore : O03.IGuestbookStore
        {
            public readonly List<O03.Guestbooks> Added = new List<O03.Guestbooks>();
            public void Add(O03.Guestbooks entry) { Added.Add(entry); }
            public IList<O03.Guestbooks> GetAll() { return Added; }
        }

        private static bool Throws<T>(Action action) where T : Exception
        {
            try
            {
                action();
                return false;
            }
            catch (T)
            {
                return true;
            }
            catch (TargetInvocationException ex) when (ex.InnerException is T)
            {
                return true;
            }
        }

        private static void Check(string name, Func<bool> test)
        {
            bool ok;
            string detail = "";
            try
            {
                ok = test();
            }
            catch (Exception ex)
            {
                ok = false;
                detail = "（例外：" + ex.GetType().Name + "：" + ex.Message + "）";
            }
            if (ok) _pass++; else _fail++;
            Console.WriteLine((ok ? "PASS " : "FAIL ") + name + detail);
        }
    }
}

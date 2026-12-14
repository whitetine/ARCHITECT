using System;
using System.Text;

namespace Architect.Oop
{
    /// <summary>
    /// 程式進入點。
    ///   Architect.Oop.exe          依單元順序執行每個 Wiki 範例的 Main，輸出與 expected-output.txt 比對。
    ///   Architect.Oop.exe --check  執行 Checks 中的行為斷言；有任何失敗時結束碼為 1。
    /// </summary>
    public static class Runner
    {
        public static int Main(string[] args)
        {
            Console.OutputEncoding = new UTF8Encoding(false);

            if (args.Length > 0 && args[0] == "--check")
            {
                return Checks.RunAll();
            }

            Section("O01 程序式（wiki:O01-procedural）", O01.Procedural.ProceduralGuestbook.Main);
            Section("O01 物件導向（wiki:O01-oop）", O01.ObjectOriented.Program.Main);
            Section("O01 練習：兩個變數參考同一個物件（wiki:O01-alias）", O01.ObjectOriented.AliasExercise.Run);
            Section("O02 類別與物件（wiki:O02-guestbooks）", O02.Program.Main);
            Section("O02 值型別與參考型別（wiki:O02-value-reference）", O02.Types.Program.Main);
            Section("K-constructor 建構順序（wiki:K-constructor-order）", O02.Ctor.Program.Main);
            Section("O03 封裝（wiki:O03-encapsulation-demo）", O03.Demo.Program.Main);
            Section("O04 抽象類別與多型（wiki:O04-formatters）", O04.Program.Main);
            Section("O04 override 與 new（wiki:O04-override-new）", O04.Hiding.Program.Main);
            Section("O04 多載與覆寫（wiki:O04-overload-override）", O04.Overloads.Program.Main);
            Section("O04 介面（wiki:O04-interface）", O04.Interfaces.Program.Main);
            Section("O05 組合與職責分離（wiki:O05-service）", O05.Program.Main);
            return 0;
        }

        private static void Section(string title, Action run)
        {
            Console.WriteLine("== " + title + " ==");
            run();
            Console.WriteLine();
        }
    }
}

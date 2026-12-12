// Wiki 對照：K-constructor、O04（wiki:K-constructor-order）
namespace Architect.Oop.O02.Ctor
{
    #region wiki:K-constructor-order
    // 自製範例：建立衍生類別物件時，欄位初始設定式與建構式的執行順序
    using System;
    using System.Collections.Generic;

    public static class Trace
    {
        public static readonly List<string> Steps = new List<string>();

        public static int Log(string step)
        {
            Steps.Add(step);
            return 0;
        }
    }

    public class BaseEntry
    {
        protected readonly int BaseMarker = Trace.Log("基底類別的欄位初始設定式");

        public BaseEntry()
        {
            Trace.Log("基底類別建構式");
        }
    }

    public class ReplyEntry : BaseEntry
    {
        protected readonly int ReplyMarker = Trace.Log("衍生類別的欄位初始設定式");

        public ReplyEntry() : base()
        {
            Trace.Log("衍生類別建構式");
        }

        private string _note;

        public string Note
        {
            get { return _note; }
            set
            {
                Trace.Log("物件初始設定式（設定 Note）");
                _note = value;
            }
        }
    }

    public static class Program
    {
        public static void Main()
        {
            Trace.Steps.Clear();
            var reply = new ReplyEntry { Note = "嗨" };   // { Note = ... } 是物件初始設定式

            foreach (string step in Trace.Steps)
            {
                Console.WriteLine(step);
            }
        }
    }
    #endregion
}

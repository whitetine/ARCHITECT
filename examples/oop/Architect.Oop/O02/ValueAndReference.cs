// Wiki 對照：O02、K-class-object（wiki:O02-value-reference）
namespace Architect.Oop.O02.Types
{
    #region wiki:O02-value-reference
    // 自製範例：值型別（struct）與參考型別（class）的指派差異
    using System;

    public struct PointValue          // struct：值型別
    {
        public int X;
    }

    public class PointObject          // class：參考型別
    {
        public int X;
    }

    public static class Program
    {
        public static void Main()
        {
            PointValue v1 = new PointValue();
            v1.X = 1;
            PointValue v2 = v1;        // 複製整個值：v2 是另一份資料
            v2.X = 99;
            Console.WriteLine("struct：v1.X = " + v1.X + "，v2.X = " + v2.X);

            PointObject o1 = new PointObject();
            o1.X = 1;
            PointObject o2 = o1;       // 複製的是「參考」：o1、o2 指向同一個物件
            o2.X = 99;
            Console.WriteLine("class：o1.X = " + o1.X + "，o2.X = " + o2.X);
        }
    }
    #endregion
}

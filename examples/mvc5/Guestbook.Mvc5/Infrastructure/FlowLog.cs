namespace Guestbook.Mvc5.Infrastructure
{
    using System;
    using System.Configuration;
    using System.IO;
    using System.Web.Hosting;

    /// <summary>
    /// 教學用的流程紀錄（不是正式的記錄框架）。Web.config 的 FlowLog:Enabled 為 true 時，
    /// 把「請求進入 → 篩選器 → Action → EF6 SQL → 結果 → 回應」寫入 App_Data/flow-log.txt，
    /// 用來產生 Phase 3 的執行流程證據。預設關閉；它不改變任何程式行為。
    /// </summary>
    public static class FlowLog
    {
        private static readonly object Gate = new object();

        public static readonly bool Enabled =
            string.Equals(ConfigurationManager.AppSettings["FlowLog:Enabled"], "true", StringComparison.OrdinalIgnoreCase);

        public static void Write(string actor, string message)
        {
            if (!Enabled)
            {
                return;
            }
            string line = DateTime.Now.ToString("HH:mm:ss.fff") + " [" + actor + "] " + message.Replace("\r", "").Replace("\n", " ⏎ ");
            string path = HostingEnvironment.MapPath("~/App_Data/flow-log.txt");
            lock (Gate)
            {
                Directory.CreateDirectory(Path.GetDirectoryName(path));
                File.AppendAllText(path, line + Environment.NewLine);
            }
        }

        /// <summary>給 EF6 的 DatabaseLogFormatter 使用（MS29）。</summary>
        public static void WriteSql(string text)
        {
            if (!string.IsNullOrWhiteSpace(text))
            {
                Write("EF6", text.Trim());
            }
        }
    }
}

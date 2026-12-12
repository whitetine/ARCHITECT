// Wiki 對照：O05（wiki:O05-manager）。反例：只編譯、不在 Runner 中執行（它會寫入 log.txt）。
namespace Architect.Oop.O05.AntiExample
{
    using System.Collections.Generic;

    #region wiki:O05-manager
    // 自製範例：反例——一個類別包辦所有事
    public class GuestbookManager
    {
        private readonly List<string> _names = new List<string>();
        private readonly List<string> _contents = new List<string>();

        public string Post(string name, string content)
        {
            if (string.IsNullOrWhiteSpace(content)) return "<p>錯誤：內容空白</p>"; // 驗證
            _names.Add(name);                                                   // 儲存
            _contents.Add(content);
            System.IO.File.AppendAllText("log.txt", name + " posted\n");        // 記錄
            return "<p>" + name + "：" + content + "</p>";                       // 產生 HTML（還沒編碼，有 XSS 風險）
        }
    }
    #endregion
}

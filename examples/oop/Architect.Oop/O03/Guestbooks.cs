// Wiki 對照：O03（wiki:O03-guestbooks）。O04、O05 的範例沿用這個版本的 Guestbooks。
namespace Architect.Oop.O03
{
    #region wiki:O03-guestbooks
    // 自製範例：Guestbook 演進第 2 步（封裝與驗證）
    using System;

    public class Guestbooks
    {
        public const int NameMaxLength = 20;
        public const int ContentMaxLength = 500;

        private string _content;   // 私有欄位：外部無法直接存取

        public string Name { get; private set; }
        public DateTime CreatedAt { get; private set; }
        public DateTime? UpdatedAt { get; private set; }  // 可為 null 的實值型別：尚未修改過時為 null

        public string Content
        {
            get { return _content; }
            private set
            {
                if (string.IsNullOrWhiteSpace(value))
                {
                    throw new ArgumentException("留言內容不可空白", nameof(value));
                }
                if (value.Length > ContentMaxLength)   // 長度剛好 500 可以接受；501 才拒絕
                {
                    throw new ArgumentException("留言內容最多 " + ContentMaxLength + " 字", nameof(value));
                }
                _content = value;
            }
        }

        public Guestbooks(string name, string content)
        {
            if (string.IsNullOrWhiteSpace(name) || name.Length > NameMaxLength)
            {
                throw new ArgumentException("名稱必填，最多 " + NameMaxLength + " 字", nameof(name));
            }
            Name = name;
            Content = content;          // 經過 set 存取子的檢查
            CreatedAt = DateTime.Now;
        }

        // 修改內容的唯一入口：同時記錄修改時間
        public void Edit(string newContent)
        {
            Content = newContent;       // 不合法時會丟出例外，UpdatedAt 不會被改
            UpdatedAt = DateTime.Now;
        }
    }
    #endregion
}

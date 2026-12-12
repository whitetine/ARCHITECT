// Wiki 對照：M03、D01、P01（wiki:Guestbooks-entity）
namespace Guestbook.Mvc5.Models
{
    #region wiki:Guestbooks-entity
    // 自製範例：Entity——對應資料表的一列。類別名稱 Guestbooks 是本課程的命名，不是 MVC 或 EF6 的規定。
    using System;
    using System.Collections.Generic;
    using System.ComponentModel.DataAnnotations;

    public class Guestbooks
    {
        public int Id { get; set; }                        // Code First 慣例：名為 Id 的屬性是主鍵（識別欄位）[MS27]

        [Required, StringLength(20)]
        public string Name { get; set; }

        [Required, StringLength(500)]
        public string Content { get; set; }

        public DateTime CreatedAt { get; set; }
        public DateTime? UpdatedAt { get; set; }

        [Required, StringLength(50)]
        public string OwnerId { get; set; }                // 留言者（由伺服器設定，不從表單來）

        public int? ParentId { get; set; }                 // null = 主留言；有值 = 回覆（只允許一層）
        public Guestbooks Parent { get; set; }             // 導覽屬性：回覆 → 主留言
        public List<Guestbooks> Replies { get; set; }      // 導覽屬性：主留言 → 回覆
    }
    #endregion
}

// Wiki 對照：M06、P01（wiki:ReplyItemViewModel）
namespace Guestbook.Mvc5.ViewModels
{
    #region wiki:ReplyItemViewModel
    // 自製範例：一則回覆在畫面上需要的資料
    public class ReplyItemViewModel
    {
        public int Id { get; set; }
        public int ParentId { get; set; }
        public string Name { get; set; }
        public string Content { get; set; }
        public string CreatedAtText { get; set; }
        public bool CanEdit { get; set; }
    }
    #endregion
}

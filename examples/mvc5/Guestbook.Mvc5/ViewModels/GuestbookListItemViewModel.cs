// Wiki 對照：M03、M05（wiki:GuestbookListItemViewModel）
namespace Guestbook.Mvc5.ViewModels
{
    #region wiki:GuestbookListItemViewModel
    // 自製範例：列表畫面需要的資料（輸出邊界）——沒有 OwnerId，只有算好的 CanEdit
    using System.Collections.Generic;

    public class GuestbookListItemViewModel
    {
        public int Id { get; set; }
        public string Name { get; set; }
        public string Preview { get; set; }
        public string CreatedAtText { get; set; }
        public bool CanEdit { get; set; }
        public List<ReplyItemViewModel> Replies { get; set; }
    }
    #endregion
}

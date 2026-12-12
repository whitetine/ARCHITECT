// Wiki 對照：M03、M04（wiki:GuestbookFormViewModel）
namespace Guestbook.Mvc5.ViewModels
{
    #region wiki:GuestbookFormViewModel
    // 自製範例：表單的輸入邊界——只有使用者可以填的欄位，沒有 Id、OwnerId、ParentId、CreatedAt
    using System.ComponentModel.DataAnnotations;

    public class GuestbookFormViewModel
    {
        [Display(Name = "名稱")]
        [Required(ErrorMessage = "請輸入名稱")]
        [StringLength(20, ErrorMessage = "名稱最多 20 字")]
        public string Name { get; set; }

        [Display(Name = "留言內容")]
        [Required(ErrorMessage = "請輸入留言內容")]
        [StringLength(500, ErrorMessage = "留言最多 500 字")]
        public string Content { get; set; }
    }
    #endregion
}

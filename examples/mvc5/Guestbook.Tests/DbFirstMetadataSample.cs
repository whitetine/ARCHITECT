// Wiki 對照：K-code-first-vs-database-first（wiki:K-dbfirst-metadata）。
// 模擬 Database First 產生的類別，驗證「partial class + MetadataType」能讓 MVC 5 的 Model Binding 套用驗證屬性（UT-MB-07）。
// 本專案沒有建立 EDMX；第一段 partial class 是手寫的「產生器輸出」示意。
namespace Guestbook.Tests.DbFirst
{
    using System.ComponentModel.DataAnnotations;

    #region wiki:K-dbfirst-metadata
    // ── 檔案一：Guestbooks.cs（Database First 由 .tt 範本產生；重新產生時會被覆寫，不要手改）
    public partial class Guestbooks
    {
        public int Id { get; set; }
        public string Name { get; set; }
        public string Content { get; set; }
    }

    // ── 檔案二：GuestbooksMetadata.cs（開發者自己的檔案，重新產生時不受影響）
    [MetadataType(typeof(GuestbooksMetadata))]
    public partial class Guestbooks
    {
    }

    public class GuestbooksMetadata
    {
        [Required(ErrorMessage = "請輸入名稱")]
        [StringLength(20, ErrorMessage = "名稱最多 20 字")]
        public string Name { get; set; }
    }
    #endregion
}

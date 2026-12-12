// Wiki 對照：M04、P01（wiki:SimulatedCurrentUser）
namespace Guestbook.Mvc5.Infrastructure
{
    #region wiki:SimulatedCurrentUser
    // 自製範例：Infrastructure/SimulatedCurrentUser.cs
    // 【模擬方案，不可用於正式環境】這裡沒有任何登入機制，只是假裝目前使用者是固定的 ID，
    // 用來示範「授權檢查」該寫在哪裡。正式環境應使用 ASP.NET Identity / OWIN。
    // 這個值只存在伺服器端程式中：表單欄位、Query String、Cookie 都無法改變它。
    public static class SimulatedCurrentUser
    {
        public const string UserId = "demo-user-1";
    }
    #endregion
}

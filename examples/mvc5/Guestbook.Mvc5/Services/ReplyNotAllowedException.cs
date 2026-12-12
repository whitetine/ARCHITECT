namespace Guestbook.Mvc5.Services
{
    using System;

    /// <summary>違反「只能回覆一層」規則時由 GuestbookService 丟出。</summary>
    public class ReplyNotAllowedException : InvalidOperationException
    {
        public ReplyNotAllowedException(string message) : base(message)
        {
        }
    }
}

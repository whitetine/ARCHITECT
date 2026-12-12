// Wiki 對照：O03（wiki:O03-store-interface）
namespace Architect.Oop.O03
{
    #region wiki:O03-store-interface
    // 自製範例：抽象——描述「能儲存與讀取留言」這件事，不談怎麼存
    using System.Collections.Generic;

    public interface IGuestbookStore
    {
        void Add(Guestbooks entry);
        IList<Guestbooks> GetAll();   // 依新增順序傳回
    }
    #endregion
}

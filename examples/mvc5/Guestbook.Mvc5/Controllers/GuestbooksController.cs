// Wiki 對照：M01（Index）、M04（Create、Edit）、P01（Delete）、M06（Reply、Replies）
namespace Guestbook.Mvc5.Controllers
{
    using System.Net;
    using System.Web.Mvc;
    using Guestbook.Mvc5.Data;
    using Guestbook.Mvc5.Infrastructure;
    using Guestbook.Mvc5.Models;
    using Guestbook.Mvc5.Services;
    using Guestbook.Mvc5.ViewModels;

    public class GuestbooksController : Controller
    {
        #region wiki:Controller-ctor
        private readonly GuestbookContext _db = new GuestbookContext();  // 每個請求建立一個 Controller，也就一個 context
        private readonly GuestbookService _service;

        public GuestbooksController()
        {
            _service = new GuestbookService(_db);   // 組合：Controller 有一個 Service，Service 有一個 context
        }
        #endregion

        #region wiki:Controller-Index
        // GET /Guestbooks 或 /：列出主留言與回覆
        public ActionResult Index()
        {
            var model = _service.ListForUser(SimulatedCurrentUser.UserId);
            return View(model);                       // 找 Views/Guestbooks/Index.cshtml
        }
        #endregion

        #region wiki:Controller-Create
        // GET /Guestbooks/Create：顯示空白表單
        public ActionResult Create()
        {
            return View(new GuestbookFormViewModel());
        }

        // POST /Guestbooks/Create：接收表單
        [HttpPost]
        [ValidateAntiForgeryToken]
        public ActionResult Create(GuestbookFormViewModel input)
        {
            if (!ModelState.IsValid)
            {
                return View(input);                       // 帶著使用者輸入與錯誤訊息，重新顯示表單
            }
            _service.Create(input, SimulatedCurrentUser.UserId);
            return RedirectToAction("Index");             // PRG
        }
        #endregion

        #region wiki:Controller-Edit
        // GET /Guestbooks/Edit/5：讀取既有資料，填入表單（不修改任何資料）
        public ActionResult Edit(int? id)
        {
            if (id == null)
            {
                return new HttpStatusCodeResult(HttpStatusCode.BadRequest);
            }
            Guestbooks entry = _service.Find(id.Value);
            if (entry == null)
            {
                return HttpNotFound();
            }
            if (!_service.CanModify(entry, SimulatedCurrentUser.UserId))
            {
                return new HttpStatusCodeResult(HttpStatusCode.Forbidden);   // 授權失敗（模擬）
            }
            var input = new GuestbookFormViewModel { Name = entry.Name, Content = entry.Content };
            return View(input);
        }

        // POST /Guestbooks/Edit/5：接收表單、授權、驗證、更新、重新導向
        [HttpPost]
        [ValidateAntiForgeryToken]
        public ActionResult Edit(int id, GuestbookFormViewModel input)
        {
            Guestbooks entry = _service.Find(id);
            if (entry == null)
            {
                return HttpNotFound();
            }
            if (!_service.CanModify(entry, SimulatedCurrentUser.UserId))
            {
                return new HttpStatusCodeResult(HttpStatusCode.Forbidden);
            }
            if (!ModelState.IsValid)
            {
                return View(input);
            }
            _service.Update(entry, input);                 // 只改 Name、Content、UpdatedAt，再 SaveChanges
            return RedirectToAction("Index");
        }
        #endregion

        #region wiki:Controller-Delete
        // GET /Guestbooks/Delete/5：顯示確認頁，不刪除任何資料
        public ActionResult Delete(int? id)
        {
            if (id == null)
            {
                return new HttpStatusCodeResult(HttpStatusCode.BadRequest);
            }
            Guestbooks entry = _service.Find(id.Value);
            if (entry == null)
            {
                return HttpNotFound();
            }
            if (!_service.CanModify(entry, SimulatedCurrentUser.UserId))
            {
                return new HttpStatusCodeResult(HttpStatusCode.Forbidden);   // 授權失敗（模擬）
            }
            return View(entry);
        }

        // POST /Guestbooks/Delete/5：真正刪除
        [HttpPost]
        [ValidateAntiForgeryToken]
        public ActionResult Delete(int id)
        {
            Guestbooks entry = _service.Find(id);
            if (entry == null)
            {
                return HttpNotFound();
            }
            if (!_service.CanModify(entry, SimulatedCurrentUser.UserId))   // POST 也要再檢查一次
            {
                return new HttpStatusCodeResult(HttpStatusCode.Forbidden);
            }
            _service.Delete(entry);
            return RedirectToAction("Index");                               // PRG
        }
        #endregion

        #region wiki:Controller-Replies
        // GET /Guestbooks/Replies/5：回傳某則主留言的回覆清單（Partial View）。
        // 瀏覽器直接開這個網址也會得到同一段 HTML 片段：PartialView 本身不是 AJAX。
        public ActionResult Replies(int id)
        {
            Guestbooks parent = _service.Find(id);
            if (parent == null || parent.ParentId != null)
            {
                return HttpNotFound();
            }
            return PartialView("_ReplyList", _service.ListReplies(id, SimulatedCurrentUser.UserId));
        }
        #endregion

        #region wiki:Controller-Reply
        // POST /Guestbooks/Reply/5：新增回覆（由 Scripts/guestbook.js 以 AJAX 送出）
        [HttpPost]
        [ValidateAntiForgeryToken]
        public ActionResult Reply(int id, GuestbookFormViewModel input)
        {
            Guestbooks parent = _service.Find(id);
            if (parent == null)
            {
                return HttpNotFound();
            }
            if (parent.ParentId != null)
            {
                // 規則（D10）：只能回覆一層，回覆的回覆由伺服器拒絕
                return new HttpStatusCodeResult(HttpStatusCode.BadRequest, "Only top-level entries can be replied to");
            }
            if (!ModelState.IsValid)
            {
                ViewBag.ParentId = id;                                  // _ReplyForm 用它組出表單網址
                Response.StatusCode = 400;                              // 讓前端知道失敗
                Response.TrySkipIisCustomErrors = true;                 // 避免 IIS 以預設錯誤頁取代片段 [MS33]
                return PartialView("_ReplyForm", input);               // 回傳含錯誤訊息的表單片段
            }
            Guestbooks reply = _service.CreateReply(parent, input, SimulatedCurrentUser.UserId);
            if (Request.IsAjaxRequest())                                // 看 X-Requested-With 標頭 [MS32]
            {
                return PartialView("_ReplyItem", _service.ToReplyItem(reply, SimulatedCurrentUser.UserId));
            }
            return RedirectToAction("Index");                           // 沒有 JavaScript 時的一般表單送出：PRG
        }
        #endregion

        protected override void Dispose(bool disposing)
        {
            if (disposing)
            {
                _db.Dispose();                             // 釋放 DbContext（D01）
            }
            base.Dispose(disposing);
        }
    }
}

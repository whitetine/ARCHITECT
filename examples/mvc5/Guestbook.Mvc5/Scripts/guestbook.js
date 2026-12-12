// #region wiki:Script-guestbook
// 自製範例：Scripts/guestbook.js（瀏覽器端）。
// 這裡才是「AJAX」：JavaScript 用 fetch 送出請求，再把伺服器回傳的 HTML 片段放進頁面。
// 伺服器端的 PartialView 只負責產生 HTML 片段，它不會自己發出請求。

// 1. 送出回覆表單（POST，AJAX）
document.addEventListener("submit", async function (event) {
  const form = event.target;
  if (!form.classList.contains("reply-form")) return;
  event.preventDefault();                       // 阻止瀏覽器整頁送出

  const response = await fetch(form.action, {
    method: "POST",
    body: new FormData(form),                   // 包含 Name、Content 與 __RequestVerificationToken
    headers: { "X-Requested-With": "XMLHttpRequest" }   // 讓伺服器的 Request.IsAjaxRequest() 為 true
  });
  const html = await response.text();          // 伺服器回傳的是 HTML 片段

  if (response.ok) {
    const replies = form.closest(".replies");
    replies.querySelector(".reply-list").insertAdjacentHTML("beforeend", html); // 把新回覆加到清單最後
    const empty = replies.querySelector(".empty");    // 第一則回覆：移除「尚無回覆。」提示
    if (empty) empty.remove();
    form.reset();
  } else if (response.status === 400 && html.indexOf("reply-form") >= 0) {
    form.outerHTML = html;                      // 用含錯誤訊息的表單取代原表單
  } else {
    alert("回覆失敗（HTTP " + response.status + "）");
  }
});

// 2. 重新載入回覆（GET，AJAX）
document.addEventListener("click", async function (event) {
  const button = event.target;
  if (!button.classList.contains("load-replies")) return;

  const response = await fetch(button.dataset.url, {
    headers: { "X-Requested-With": "XMLHttpRequest" }
  });
  if (response.ok) {
    document.getElementById(button.dataset.target).innerHTML = await response.text();
  }
});
// #endregion

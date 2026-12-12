"""Guestbook.Mvc5 的實際建置與 HTTP 整合驗證（由 scripts/verify_examples.py mvc5 呼叫）。

流程：
1. NuGet restore + Rebuild（Release）整個方案；Guestbook.Mvc5 的 MvcBuildViews 以 aspnet_compiler 編譯所有 Razor View。
2. 執行 Guestbook.Tests.exe（服務層 + EF6 行為，資料庫 ArchitectGuestbook_UnitTest）。
3. 把網站複製到暫存資料夾，改寫 Web.config：連線字串改為 ArchitectGuestbook_HttpTest、開啟 FlowLog。
4. 以獨立的 applicationhost.config 啟動 IIS Express（不修改使用者的 IIS Express 設定）。
5. 以 http.client 送出真實 HTTP 請求（含 Cookie 與 AntiForgery token），檢查狀態碼、標頭、HTML 與資料庫結果。
6. 保存 GET Edit / POST Edit 的流程紀錄（FlowLog）作為 M04 的執行證據。

安全：只會刪除名稱以 ArchitectGuestbook_ 開頭的資料庫；不碰使用者原有資料庫。
"""
from __future__ import annotations

import html
import http.client
import re
import shutil
import subprocess
import tempfile
import time
import urllib.parse
from pathlib import Path

PREFIX = "ArchitectGuestbook_"
HTTP_DB = "ArchitectGuestbook_HttpTest"
PORT = 18080
IIS = Path(r"C:\Program Files\IIS Express")
SQLCMD = Path(r"C:\Program Files\Microsoft SQL Server\Client SDK\ODBC\170\Tools\Binn\sqlcmd.exe")
SERVER = r"(localdb)\MSSQLLocalDB"
TOKEN_RE = re.compile(r'name="__RequestVerificationToken" type="hidden" value="([^"]+)"')


# ------------------------------------------------------------------ 資料庫
def guard(db: str):
    if not db.startswith(PREFIX):
        raise RuntimeError(f"拒絕操作資料庫 {db}：名稱必須以 {PREFIX} 開頭")


def sql(query: str, db: str = HTTP_DB) -> str:
    guard(db)
    proc = subprocess.run([str(SQLCMD), "-S", SERVER, "-d", db, "-f", "65001", "-h", "-1", "-W", "-b", "-Q",
                           "SET NOCOUNT ON; " + query], capture_output=True, timeout=120)
    out = proc.stdout.decode("utf-8", "replace").strip()
    if proc.returncode != 0:
        raise RuntimeError(f"sqlcmd 失敗：{out} {proc.stderr.decode('utf-8', 'replace')}")
    return out


def scalar(query: str) -> str:
    return sql(query).splitlines()[0].strip()


def drop_database(log, db: str):
    guard(db)
    q = (f"IF DB_ID('{db}') IS NOT NULL BEGIN ALTER DATABASE [{db}] SET SINGLE_USER WITH ROLLBACK IMMEDIATE; "
         f"DROP DATABASE [{db}]; END")
    log.run(f"刪除舊的測試資料庫 {db}（名稱防護：{PREFIX}*）",
            [str(SQLCMD), "-S", SERVER, "-d", "master", "-b", "-Q", q])


# ------------------------------------------------------------------ HTTP
class Client:
    """極簡 HTTP 用戶端：手動管理 Cookie，不自動跟隨重新導向（才能看到 302）。"""

    def __init__(self, port: int):
        self.port = port
        self.cookies: dict[str, str] = {}

    def request(self, method: str, path: str, form: dict | None = None, ajax: bool = False):
        conn = http.client.HTTPConnection("localhost", self.port, timeout=120)
        headers = {}
        body = None
        if self.cookies:
            headers["Cookie"] = "; ".join(f"{k}={v}" for k, v in self.cookies.items())
        if form is not None:
            body = urllib.parse.urlencode(form).encode("utf-8")
            headers["Content-Type"] = "application/x-www-form-urlencoded; charset=utf-8"
        if ajax:
            headers["X-Requested-With"] = "XMLHttpRequest"
        conn.request(method, path, body=body, headers=headers)
        resp = conn.getresponse()
        text = resp.read().decode("utf-8", "replace")
        for key, value in resp.getheaders():
            if key.lower() == "set-cookie":
                name, _, rest = value.partition("=")
                self.cookies[name.strip()] = rest.split(";")[0]
        conn.close()
        return resp.status, dict((k.lower(), v) for k, v in resp.getheaders()), text

    def token(self, path: str) -> str:
        status, _, text = self.request("GET", path)
        m = TOKEN_RE.search(text)
        if status != 200 or not m:
            raise RuntimeError(f"無法從 {path} 取得 AntiForgery token（HTTP {status}）")
        return html.unescape(m.group(1))


def wait_for_server(port: int, seconds: int = 90) -> bool:
    end = time.time() + seconds
    while time.time() < end:
        try:
            conn = http.client.HTTPConnection("localhost", port, timeout=5)
            conn.request("HEAD", "/Content/site.css")
            conn.getresponse().read()
            conn.close()
            return True
        except OSError:
            time.sleep(1)
    return False


def write_iis_config(tmp: Path, site: Path) -> Path:
    template = IIS / "config" / "templates" / "PersonalWebServer"
    home = tmp / "iisexpress"
    (home / "config").mkdir(parents=True)
    shutil.copy(template / "aspnet.config", home / "config" / "aspnet.config")
    shutil.copy(template / "redirection.config", home / "config" / "redirection.config")
    text = (template / "applicationhost.config").read_text(encoding="utf-8-sig")
    text = text.replace("%IIS_USER_HOME%", str(home))
    site_xml = (f'<site name="ArchitectHttpTest" id="1" serverAutoStart="true">'
                  f'<application path="/" applicationPool="Clr4IntegratedAppPool">'
                  f'<virtualDirectory path="/" physicalPath="{site}" /></application>'
                  f'<bindings><binding protocol="http" bindingInformation=":{PORT}:localhost" /></bindings></site>')
    text = re.sub(r'<site name="WebSite1".*?</site>', lambda _m: site_xml, text, flags=re.S)
    cfg = home / "config" / "applicationhost.config"
    cfg.write_text(text, encoding="utf-8")
    return cfg


def prepare_site(src: Path, tmp: Path) -> Path:
    site = tmp / "site"
    shutil.copytree(src, site, ignore=shutil.ignore_patterns("obj", "*.user", "flow-log.txt"))
    cfg = site / "Web.config"
    text = cfg.read_text(encoding="utf-8-sig")
    text = text.replace("Initial Catalog=ArchitectGuestbook_Dev", f"Initial Catalog={HTTP_DB}")
    text = text.replace('<add key="FlowLog:Enabled" value="false" />', '<add key="FlowLog:Enabled" value="true" />')
    if HTTP_DB not in text or 'FlowLog:Enabled" value="true"' not in text:
        raise RuntimeError("改寫暫存 Web.config 失敗")
    cfg.write_text(text, encoding="utf-8")
    return site


# ------------------------------------------------------------------ 測試案例
def http_cases(log, c: Client, flow: Path, evidence: Path):
    results = []

    def check(case_id: str, title: str, ok: bool, detail: str = ""):
        results.append((case_id, ok))
        log.note(f"{case_id} {title}", ok, detail or ("符合預期" if ok else "不符合預期"))

    def count() -> int:
        return int(scalar("SELECT COUNT(*) FROM dbo.Guestbooks"))

    # HT-01 首頁（第一次請求：Code First 建立資料庫與種子資料、Razor 執行時期編譯）
    status, _, page = c.request("GET", "/")
    check("HT-01", "GET / 顯示主留言與回覆（含沒有回覆的留言）", status == 200 and "小明" in page and "小華" in page
          and "歡迎！" in page and "模擬" in page, f"HTTP {status}")
    mine = int(scalar("SELECT TOP 1 Id FROM dbo.Guestbooks WHERE OwnerId='demo-user-1' AND ParentId IS NULL ORDER BY Id"))
    other = int(scalar("SELECT TOP 1 Id FROM dbo.Guestbooks WHERE OwnerId='demo-user-2' AND ParentId IS NULL ORDER BY Id"))
    seed_reply = int(scalar("SELECT TOP 1 Id FROM dbo.Guestbooks WHERE ParentId IS NOT NULL ORDER BY Id"))
    check("HT-02", "Code First 依初始器建立資料庫與種子資料", count() == 3,
          f"資料數 {count()}；我的={mine}、別人的={other}、回覆={seed_reply}")

    # HT-03 Create GET/POST + PRG + 防 overposting（OwnerId 表單欄位、userId 查詢字串都被忽略）
    token = c.token("/Guestbooks/Create")
    before = count()
    status, headers, _ = c.request("POST", "/Guestbooks/Create?userId=demo-user-2",
                                   {"__RequestVerificationToken": token, "Name": "測試者", "Content": "第一則 HTTP 測試留言",
                                    "OwnerId": "demo-user-2", "CreatedAt": "2000-01-01", "Id": "999"})
    new_id = int(scalar("SELECT MAX(Id) FROM dbo.Guestbooks"))
    owner = scalar(f"SELECT OwnerId FROM dbo.Guestbooks WHERE Id={new_id}")
    year = scalar(f"SELECT YEAR(CreatedAt) FROM dbo.Guestbooks WHERE Id={new_id}")
    check("HT-03", "POST Create：302 重新導向（PRG），新增一筆", status == 302 and count() == before + 1,
          f"HTTP {status}，Location: {headers.get('location')}")
    check("HT-04", "POST Create：表單的 OwnerId/CreatedAt/Id 與查詢字串 userId 不影響資料", owner == "demo-user-1"
          and year != "2000" and new_id != 999, f"OwnerId={owner}，CreatedAt 年={year}，Id={new_id}")
    status, _, page = c.request("GET", headers.get("location", "/"))
    check("HT-05", "PRG 第二步：瀏覽器以 GET 取得列表，看到新留言", status == 200 and "第一則 HTTP 測試留言" in page, f"HTTP {status}")

    # HT-06 沒有 AntiForgery token
    before = count()
    status, _, page = c.request("POST", "/Guestbooks/Create", {"Name": "x", "Content": "y"})
    check("HT-06", "POST Create 缺少 AntiForgery token → 被拒絕，未新增", status == 500 and "__RequestVerificationToken" in page
          and count() == before, f"HTTP {status}（ValidateAntiForgeryToken 擲出 HttpAntiForgeryException）")

    # HT-07 驗證失敗
    token = c.token("/Guestbooks/Create")
    before = count()
    status, _, page = c.request("POST", "/Guestbooks/Create",
                                {"__RequestVerificationToken": token, "Name": "", "Content": "x" * 501})
    check("HT-07", "POST Create 驗證失敗 → 200 重新顯示表單與錯誤訊息，未新增",
          status == 200 and "請輸入名稱" in page and "留言最多 500 字" in page and count() == before,
          f"HTTP {status}")
    check("HT-08", "驗證失敗時保留使用者輸入（ModelState 的嘗試值）", "x" * 501 in page, "")

    # HT-28 View 產生的 HTML：Layout 標題（ViewBag.Title）、BeginForm、helper 產生的 name/id/label、AntiForgery 隱藏欄位、未啟用用戶端驗證
    status, _, page = c.request("GET", "/Guestbooks/Create")
    html_checks = {
        "title": "<title>新增留言 - Guestbook" in page,
        "form": '<form action="/Guestbooks/Create" method="post">' in page,
        "label": '<label for="Name">名稱</label>' in page,
        "input": re.search(r'<input[^>]*\bid="Name"[^>]*\bname="Name"', page) is not None,
        "textarea": re.search(r'<textarea[^>]*\bname="Content"', page) is not None,
        "token": re.search(r'<input name="__RequestVerificationToken" type="hidden"', page) is not None,
        "no-data-val": "data-val" not in page,
        "layout-once": page.count("<!DOCTYPE html>") == 1,
    }
    check("HT-28", "GET Create 的 HTML：Layout 標題、form action/method、Label/TextBox/TextArea 的 name、AntiForgery 欄位、無 data-val",
          status == 200 and all(html_checks.values()),
          f"HTTP {status}；" + "、".join(k + ("✓" if v else "✗") for k, v in html_checks.items()))

    # HT-09 請求驗證（ASP.NET）：含 <script> 的表單值在 Model Binding 讀取時被拒絕
    token = c.token("/Guestbooks/Create")
    before = count()
    status, _, page = c.request("POST", "/Guestbooks/Create",
                                {"__RequestVerificationToken": token, "Name": "XSS", "Content": "<script>alert(1)</script>"})
    check("HT-09", "POST 含 <script> 的內容 → ASP.NET 請求驗證拒絕（HttpRequestValidationException），未新增",
          status == 500 and "HttpRequestValidationException" in page and count() == before, f"HTTP {status}")

    # HT-26 Razor 輸出編碼：通過請求驗證的特殊字元（< 後接空白、&、引號）在輸出時被編碼
    token = c.token("/Guestbooks/Create")
    c.request("POST", "/Guestbooks/Create", {"__RequestVerificationToken": token, "Name": "編碼", "Content": "1 < 2 & \"3\" > 0"})
    _, _, page = c.request("GET", "/")
    check("HT-26", "Razor @ 輸出自動 HTML 編碼（< & \" > 被編碼）",
          "1 &lt; 2 &amp; &quot;3&quot; &gt; 0" in page and '1 < 2 & "3"' not in page, "")

    # HT-10 Edit GET：400 / 404 / 403 / 200
    s1, _, _ = c.request("GET", "/Guestbooks/Edit")
    s2, _, _ = c.request("GET", "/Guestbooks/Edit/99999")
    s3, _, _ = c.request("GET", f"/Guestbooks/Edit/{other}")
    check("HT-10", "GET Edit：缺少 id → 400；不存在 → 404；別人的留言 → 403", (s1, s2, s3) == (400, 404, 403), f"{s1}/{s2}/{s3}")

    # HT-27 型別轉換失敗：id=abc 無法轉成 int? → 參數為 null，ModelState 記錄錯誤（DefaultModelBinder.ConvertProviderResult）
    flow.write_text("", encoding="utf-8")
    s4, _, _ = c.request("GET", "/Guestbooks/Edit/abc")
    bound = [ln for ln in flow.read_text(encoding="utf-8").splitlines() if "Model Binding 完成" in ln]
    check("HT-27", "GET /Guestbooks/Edit/abc → id 繫結為 null、ModelState.IsValid=False，Action 回應 400",
          s4 == 400 and bool(bound) and "id=null" in bound[0] and "ModelState.IsValid=False" in bound[0],
          f"HTTP {s4}；{bound[0][bound[0].find('Model Binding'):] if bound else '無繫結紀錄'}")

    name_before = scalar(f"SELECT Name FROM dbo.Guestbooks WHERE Id={mine}")
    flow.write_text("", encoding="utf-8")
    status, _, page = c.request("GET", f"/Guestbooks/Edit/{mine}")
    get_flow = flow.read_text(encoding="utf-8")
    (evidence / "mvc5-flow-get-edit.log").write_text(get_flow, encoding="utf-8")
    m = TOKEN_RE.search(page)
    check("HT-11", "GET Edit：200，表單帶入既有資料，資料庫未變更",
          status == 200 and f'value="{name_before}"' in page and scalar(f"SELECT Name FROM dbo.Guestbooks WHERE Id={mine}") == name_before
          and "UPDATE" not in get_flow, f"HTTP {status}；流程紀錄 {len(get_flow.splitlines())} 行")

    # HT-12 Edit POST：PRG + 欄位白名單
    created_before = scalar(f"SELECT CONVERT(varchar(23), CreatedAt, 121) FROM dbo.Guestbooks WHERE Id={mine}")
    flow.write_text("", encoding="utf-8")
    status, headers, _ = c.request("POST", f"/Guestbooks/Edit/{mine}",
                                   {"__RequestVerificationToken": html.unescape(m.group(1)) if m else "", "Name": "改過的名字",
                                    "Content": "改過的內容", "OwnerId": "demo-user-2", "CreatedAt": "2000-01-01", "Id": str(mine)})
    post_flow = flow.read_text(encoding="utf-8")
    (evidence / "mvc5-flow-post-edit.log").write_text(post_flow, encoding="utf-8")
    row = sql(f"SELECT Name + '|' + OwnerId + '|' + CONVERT(varchar(23), CreatedAt, 121) + '|' + "
              f"CASE WHEN UpdatedAt IS NULL THEN 'null' ELSE 'set' END FROM dbo.Guestbooks WHERE Id={mine}")
    other_name = scalar(f"SELECT Name FROM dbo.Guestbooks WHERE Id={other}")
    check("HT-12", "POST Edit：302 重新導向；只改 Name/Content/UpdatedAt",
          status == 302 and row == f"改過的名字|demo-user-1|{created_before}|set" and other_name == "小華",
          f"HTTP {status}，Location: {headers.get('location')}；資料列 {row}")
    update_lines = [ln for ln in post_flow.splitlines() if "UPDATE [dbo].[Guestbooks]" in ln]
    check("HT-13", "POST Edit 的 SQL：UPDATE 只包含 Name、Content、UpdatedAt",
          len(update_lines) == 1 and "[OwnerId]" not in update_lines[0] and "[CreatedAt]" not in update_lines[0],
          update_lines[0][:200] if update_lines else "沒有 UPDATE")

    token = c.token(f"/Guestbooks/Edit/{mine}")
    s1, _, _ = c.request("POST", f"/Guestbooks/Edit/{other}", {"__RequestVerificationToken": token, "Name": "a", "Content": "b"})
    s2, _, page2 = c.request("POST", f"/Guestbooks/Edit/{mine}", {"__RequestVerificationToken": token, "Name": "", "Content": "b"})
    check("HT-14", "POST Edit：別人的留言 → 403；驗證失敗 → 200 重新顯示且未更新",
          s1 == 403 and s2 == 200 and "請輸入名稱" in page2 and scalar(f"SELECT Name FROM dbo.Guestbooks WHERE Id={other}") == "小華"
          and scalar(f"SELECT Name FROM dbo.Guestbooks WHERE Id={mine}") == "改過的名字", f"{s1}/{s2}")
    # HT-25 value provider 順序：表單欄位 Id 優先於網址中的 {id}（MVC 5 預設 Form 在 RouteData 之前）
    flow.write_text("", encoding="utf-8")
    s4, _, _ = c.request("POST", f"/Guestbooks/Edit/{mine}",
                         {"__RequestVerificationToken": token, "Id": str(other), "Name": "偷改", "Content": "b"})
    bound = [ln for ln in flow.read_text(encoding="utf-8").splitlines() if "Model Binding 完成" in ln]
    (evidence / "mvc5-flow-post-edit-id-precedence.log").write_text(flow.read_text(encoding="utf-8"), encoding="utf-8")
    check("HT-25", "POST /Edit/{自己的 id} 附表單 Id={別人的 id} → Action 收到表單的 id；授權以實際 id 判斷 → 403，未修改",
          s4 == 403 and bool(bound) and f"id={other}," in bound[0] and scalar(f"SELECT Name FROM dbo.Guestbooks WHERE Id={other}") == "小華",
          f"HTTP {s4}；{bound[0][bound[0].find('id='):][:40] if bound else '無繫結紀錄'}")
    s3, _, _ = c.request("POST", "/Guestbooks/Edit/99999", {"__RequestVerificationToken": token, "Name": "a", "Content": "b"})
    check("HT-15", "POST Edit：不存在的 id → 404", s3 == 404, f"HTTP {s3}")

    # HT-16 Reply
    token = c.token("/")
    before = count()
    status, _, frag = c.request("POST", f"/Guestbooks/Reply/{mine}",
                                {"__RequestVerificationToken": token, "Name": "回覆者", "Content": "AJAX 回覆",
                                 "ParentId": str(other), "OwnerId": "demo-user-2"}, ajax=True)
    reply_id = int(scalar("SELECT MAX(Id) FROM dbo.Guestbooks"))
    parent_of = scalar(f"SELECT ParentId FROM dbo.Guestbooks WHERE Id={reply_id}")
    owner = scalar(f"SELECT OwnerId FROM dbo.Guestbooks WHERE Id={reply_id}")
    check("HT-16", "POST Reply（AJAX）：200，回傳 _ReplyItem 片段（沒有 Layout）",
          status == 200 and "AJAX 回覆" in frag and "<html" not in frag.lower() and count() == before + 1, f"HTTP {status}")
    check("HT-17", "Reply 的 ParentId 由網址決定、OwnerId 由伺服器決定（忽略表單欄位）",
          parent_of == str(mine) and owner == "demo-user-1", f"ParentId={parent_of}，OwnerId={owner}")
    status, headers, _ = c.request("POST", f"/Guestbooks/Reply/{mine}",
                                   {"__RequestVerificationToken": token, "Name": "一般表單", "Content": "沒有 JavaScript"})
    check("HT-18", "POST Reply（非 AJAX）：302 重新導向（PRG）", status == 302, f"HTTP {status}，Location: {headers.get('location')}")
    before = count()
    s1, _, _ = c.request("POST", f"/Guestbooks/Reply/{seed_reply}",
                         {"__RequestVerificationToken": token, "Name": "a", "Content": "b"}, ajax=True)
    s2, _, frag2 = c.request("POST", f"/Guestbooks/Reply/{mine}",
                             {"__RequestVerificationToken": token, "Name": "", "Content": ""}, ajax=True)
    s3, _, _ = c.request("POST", "/Guestbooks/Reply/99999", {"__RequestVerificationToken": token, "Name": "a", "Content": "b"}, ajax=True)
    s4, _, _ = c.request("POST", f"/Guestbooks/Reply/{mine}", {"Name": "a", "Content": "b"}, ajax=True)
    check("HT-19", "Reply：回覆的回覆 → 400；驗證失敗 → 400 + 表單片段；主留言不存在 → 404；缺 token → 500；皆未新增",
          (s1, s2, s3, s4) == (400, 400, 404, 500) and "reply-form" in frag2 and "請輸入名稱" in frag2 and count() == before,
          f"{s1}/{s2}/{s3}/{s4}")

    # HT-20 Replies（PartialView，GET）：有無 X-Requested-With 都得到同一段 HTML
    sa, _, fa = c.request("GET", f"/Guestbooks/Replies/{mine}", ajax=True)
    sb, _, fb = c.request("GET", f"/Guestbooks/Replies/{mine}")
    sc, _, _ = c.request("GET", f"/Guestbooks/Replies/{seed_reply}")
    check("HT-20", "GET Replies：PartialView 片段（無 Layout）；不帶 AJAX 標頭也相同；對回覆查詢 → 404",
          sa == 200 and sb == 200 and fa == fb and "AJAX 回覆" in fa and "<html" not in fa.lower() and sc == 404, f"{sa}/{sb}/{sc}")

    # HT-21 Delete
    s1, _, _ = c.request("GET", "/Guestbooks/Delete")
    before = count()
    s2, _, page = c.request("GET", f"/Guestbooks/Delete/{mine}")
    check("HT-21", "GET Delete：缺少 id → 400；確認頁 200 且未刪除", s1 == 400 and s2 == 200 and "確定刪除" in page and count() == before, f"{s1}/{s2}")
    token = TOKEN_RE.search(page)
    token = html.unescape(token.group(1)) if token else ""
    s3, _, _ = c.request("POST", f"/Guestbooks/Delete/{other}", {"__RequestVerificationToken": token})
    s4, _, _ = c.request("POST", f"/Guestbooks/Delete/{mine}", {})
    check("HT-22", "POST Delete：別人的留言 → 403；缺 token → 500；皆未刪除", (s3, s4) == (403, 500) and count() == before, f"{s3}/{s4}")
    replies_of_mine = int(scalar(f"SELECT COUNT(*) FROM dbo.Guestbooks WHERE ParentId={mine}"))
    other_rows = int(scalar(f"SELECT COUNT(*) FROM dbo.Guestbooks WHERE Id<>{mine} AND (ParentId IS NULL OR ParentId<>{mine})"))
    s5, headers, _ = c.request("POST", f"/Guestbooks/Delete/{mine}", {"__RequestVerificationToken": token})
    left_mine = int(scalar(f"SELECT COUNT(*) FROM dbo.Guestbooks WHERE Id={mine} OR ParentId={mine}"))
    check("HT-23", "POST Delete：302；主留言與它的回覆一起刪除，其他資料不變",
          s5 == 302 and left_mine == 0 and count() == other_rows and replies_of_mine >= 2,
          f"HTTP {s5}；刪除前回覆 {replies_of_mine} 則；其他資料 {other_rows} 筆，剩下 {count()} 筆")
    s7, _, _ = c.request("GET", "/Guestbooks/NoSuchAction")
    check("HT-24", "不存在的 Action → 404", s7 == 404, f"HTTP {s7}")
    return results


def run(log, root: Path, msbuild: Path) -> bool:
    base = root / "examples" / "mvc5"
    sln = base / "Guestbook.Mvc5.sln"
    log.run("NuGet restore（PackageReference）", [str(msbuild), str(sln), "/t:Restore", "/nologo", "/v:minimal"])
    log.run("Rebuild 方案（Release；含 MvcBuildViews / aspnet_compiler 編譯 Razor）",
            [str(msbuild), str(sln), "/t:Rebuild", "/p:Configuration=Release", "/nologo", "/v:minimal"])
    tests = base / "Guestbook.Tests" / "bin" / "Release" / "Guestbook.Tests.exe"
    if not tests.exists():
        log.note("單元測試", False, "找不到 Guestbook.Tests.exe")
        return log.save()
    log.run("服務層與 EF6 行為測試（ArchitectGuestbook_UnitTest）", [str(tests)], cwd=tests.parent)

    for tool in (IIS / "iisexpress.exe", SQLCMD):
        if not tool.exists():
            log.note("HTTP 整合測試", False, f"找不到 {tool}（未安裝；依規範不自動安裝）")
            return log.save()

    evidence = root / "reports" / "evidence"
    evidence.mkdir(parents=True, exist_ok=True)
    drop_database(log, HTTP_DB)
    with tempfile.TemporaryDirectory(prefix="architect-mvc5-") as tmp_name:
        tmp = Path(tmp_name)
        site = prepare_site(base / "Guestbook.Mvc5", tmp)
        cfg = write_iis_config(tmp, site)
        iis_out = (tmp / "iisexpress.out").open("wb")
        cmd = [str(IIS / "iisexpress.exe"), f"/config:{cfg}", "/site:ArchitectHttpTest", "/systray:false"]
        log.lines.append("\n$ " + " ".join(f'"{x}"' if " " in x else x for x in cmd) + "   （背景執行）")
        proc = subprocess.Popen(cmd, stdout=iis_out, stderr=subprocess.STDOUT, stdin=subprocess.PIPE)
        try:
            started = wait_for_server(PORT)
            log.note("IIS Express 啟動", started, f"http://localhost:{PORT}/（暫存網站：{site.name}，資料庫 {HTTP_DB}）")
            if started:
                try:
                    results = http_cases(log, Client(PORT), site / "App_Data" / "flow-log.txt", evidence)
                    passed = sum(1 for _, ok in results if ok)
                    log.lines.append(f"\n# HTTP 整合測試：{passed}/{len(results)} 通過")
                except Exception as ex:  # noqa: BLE001 — 任何例外都要記錄成失敗
                    log.note("HTTP 整合測試", False, f"{type(ex).__name__}: {ex}")
                try:
                    from mvc5_browser import browser_cases   # Phase 4：Playwright 瀏覽器測試（未安裝時記錄 NOT_RUN）
                    browser_cases(log, PORT, scalar, evidence)
                except Exception as ex:  # noqa: BLE001
                    log.note("瀏覽器測試", False, f"{type(ex).__name__}: {str(ex).splitlines()[0] if str(ex) else ''}")
                flow = site / "App_Data" / "flow-log.txt"
                if flow.exists():
                    shutil.copy(flow, evidence / "mvc5-flow-last.log")
        finally:
            try:
                proc.stdin.write(b"q")
                proc.stdin.flush()
                proc.wait(timeout=15)
            except Exception:  # noqa: BLE001
                proc.kill()
                proc.wait(timeout=15)
            iis_out.close()
            log.lines.append("\n# IIS Express 輸出（節錄）\n" + (tmp / "iisexpress.out").read_text("utf-8", "replace")[-1500:])
    return log.save()

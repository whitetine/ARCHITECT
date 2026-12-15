# 網站瀏覽器測試（PASS，25/25）

- 時間：2026-12-15T14:32:56+0800
- Chromium 159.0.8154.6；Playwright unknown；子路徑 /architect/
- 自動測試只涵蓋部分 WCAG 2.1 AA 準則（對比估算、焦點、鍵盤、語意結構），不代表完整符合 WCAG；未使用螢幕閱讀器實測。

| ID | 項目 | 結果 | 說明 |
|---|---|---|---|
| ST-01 | 所有頁面在 1920/1440/768/390 寬度載入 200、無 console error、無頁面水平溢出 | PASS | 52 頁 × 4 視窗 |
| ST-02 | 長文章 M04、P01：程式碼在區塊內水平捲動，頁面不溢出 | PASS | mobile M04: 頁面不溢出、可水平捲動的程式碼 8 個；mobile P01: 頁面不溢出、可水平捲動的程式碼 3 個；tablet M04: 頁面不溢出、可水平捲動的程式碼 7 個；tablet P01: 頁面不溢出、可水平捲動的程式碼 2 個 |
| ST-03 | GitHub Pages 子路徑（/architect/）：深層網址、重新整理、導覽皆不跳出子路徑 | PASS | 深層網址重新整理 True、導覽 True、子路徑首頁 True、跳出子路徑的請求 [] |
| ST-04 | 斷鏈檢查：所有站內連結、資源與錨點存在 | PASS | 站內連結 3569 個，全部有效 |
| ST-05 | 搜尋 12 個指定詞：都有結果，結果含標題、分類、片段（標記位置正確）與連結；M04 第一筆為 M04 | PASS | MVC→12 筆（第一筆 M01）；物件導向→11 筆（第一筆 O01）；封裝→12 筆（第一筆 O03）；Controller→12 筆（第一筆 M04）；Model Binding→12 筆（第一筆 K-model-binding）；資料庫→12 筆（第一筆 D01）；DbContext→12 筆（第一筆 K-dbcontext-change-tracking）；Entity Framework→4 筆（第一筆 D01）；PartialView→7 筆（第一筆 K-partialview-ajax）；RedirectToAction→11 筆（第一筆 K-prg-redirecttoaction）；UpdateData→3 筆（第一筆 M04）；M04→12 筆（第一筆 M04） |
| ST-06 | 搜尋邊界：空白、特殊字元、HTML 注入、大小寫、無結果、方向鍵與 Enter | PASS | 空白：輸入關鍵字，例如：MVC、封裝、Mode；符號：請輸入中文、英文或數字；只有符號無法搜尋；HTML 注入 img=0；mvc=12、MVC=12；無結果：找不到「zzqqxxnotfound」。；鍵盤選擇 sr-0 並以 Enter 前往 True |
| ST-07 | 搜尋頁：?q= 參數與表單送出 | PASS | ?q=封裝 → 12 筆；表單 DbContext → 14 筆；網址更新 True |
| ST-08 | 搜尋對話框的焦點管理（開啟、Esc、焦點返回） | PASS | 開啟後焦點在輸入框 True；Esc 關閉 True；焦點回到觸發按鈕 True |
| ST-09 | 主題切換：依系統偏好、localStorage 保存、換頁保持、aria-pressed | PASS | 系統深色→預設深色 True；切換後 ['light', 'light', 'false']；換頁保持 True |
| ST-10 | 行動版抽屜導覽（390×844）：開啟、焦點陷阱、Esc、焦點返回 | PASS | 開啟 True、aria-expanded=true、焦點進入 True、Tab 留在抽屜 True、Esc 關閉 True、焦點返回 True、非文章頁可用 True |
| ST-11 | 程式碼複製：內容與原始碼一致、不含行號、有文字回饋 | PASS | 剪貼簿與原始碼一致 True（288 字元）、按鈕回饋「已複製」、不含行號 True |
| ST-12 | 本頁目錄：高亮目前章節、回到頁首、平板以下改為可收合目錄 | PASS | 目錄 14 項；點選 #逐步解說 後高亮 #逐步解說；回到頁首 True/True；平板收合目錄 True/True |
| ST-13 | 章節樹收合、目前頁高亮、麵包屑、上一篇/下一篇、相關文章與來源 | PASS | 側欄高亮「M04
Controller 深入」、麵包屑 3 層、展開分類後 2 個開啟、下一篇 M05.html True、相關連結 25 個有效 True、來源 17 |
| ST-14 | 來源頁：錨點定位、blocked 來源列出 | PASS | #S08 定位 S08；來源列 71；blocked 透明列出 3 |
| ST-15 | 知識庫篩選：關鍵字、類型、空結果狀態 | PASS | 全部 37；binding 3；只看概念頁 2；無結果提示 True |
| ST-16 | 鍵盤操作：跳到主要內容、所有可聚焦元素有可見焦點 | PASS | 第一個 Tab：skip-link（outline solid）；跳到主要內容 → #main；首頁依序 Tab 經過 33 個元素，無焦點樣式的元素 []；pre 可聚焦 True |
| ST-17 | 文字對比（WCAG 2.1 AA 1.4.3，自動估算）：淺色與深色主題 | PASS | 檢查文字元素 7236 個（淺色、深色），全部達 AA |
| ST-18 | prefers-reduced-motion：關閉轉場與平滑捲動 | PASS | transition-duration=1e-05s、scroll-behavior=auto |
| ST-19 | 語意結構：h1、main、lang、可存取名稱、重複 id | PASS | 52 頁：每頁一個 h1 與 main、lang=zh-Hant、按鈕與連結皆有名稱、圖片有 alt、無重複 id |
| ST-23 | 最小字級：所有可見文字實際渲染尺寸 ≥ 10 CSS px（computed style × transform／SVG 縮放） | PASS | 12 頁 × 3 種視窗 × 深淺色：檢查可見文字 44146 個（含 SVG、::before/::after、表單控制項、展開的 details、手機抽屜），最小實際字級 11.98px，小於 12px 共 4 個；無小於 10px 的文字 |
| ST-24 | 首頁書架（預設狀態）：五冊、章節對應、學習階段按鈕、深淺色、重疊與遮擋、溢出 | PASS | 3 種視窗 × 深淺色：5 冊皆闔上（aria-expanded=false、目錄 inert 且隱藏）、章節與 curriculum.yaml 一致、學習階段連結指向 learn.html 的現有階段且 ≥ 44×44、封面標題未超出、書本與說明互不重疊、書本與按鈕未被遮擋、無水平溢出、無 console error |
| ST-25 | 書本完整攤開：滑鼠移入、保持開啟、章節點擊、切換、闔上、鍵盤、觸控、reduced-motion、字級、對比、遮擋 | PASS | 桌面與平板 × 深淺色，以實際滑鼠移動逐冊測試：移入後完整攤開（封面翻到 180°）、只開一冊、雙頁在書架與視窗內、章節數與 curriculum 一致且每個章節連結都沒有被遮擋、學習階段按鈕未被遮住、書頁文字 ≥ 12px、書頁對比達 AA、翻開途中可見文字 ≥ 10px、滑鼠移到左頁／右頁／章節時保持開啟、章節 hover 有回饋；切換書本（移到另一冊露出的封面、或被雙頁蓋住的書的書名）、離開後闔上並回到原姿勢；點章節前往 M04、學習階段按鈕前往 #stage-01／#stage-05；鍵盤 Tab／Enter／Space／Tab 進章節／Esc（焦點回到書本）／Tab 離開後闔上／Enter 開章節；手機觸控展開（左右頁上下排列）、切換、闔上、點章節；平板觸控原地攤開；reduced-motion 轉場 1e-05s 仍可展開與點擊 |
| ST-20 | 截圖（首頁、章節、手機、深淺色、程式碼、搜尋、抽屜） | PASS | 14 張：site-home-desktop-light、site-home-desktop-dark、site-home-mobile-light、site-chapter-desktop-light、site-chapter-desktop-dark、site-chapter-xl-light、site-chapter-tablet-light、site-chapter-mobile-dark、site-learn-desktop-light、site-explore-desktop-dark、site-lab-desktop-light、site-code-block-light、site-search-dialog-light、site-mobile-drawer |
| ST-21 | 正式站（docs/）：只含已發布文章；書內章節、搜尋、知識庫、學習路線可用；無 noindex、有 .nojekyll | PASS | 正式站 52 頁（index.html、.nojekyll True；無草稿橫幅與 noindex）；文章頁 37 篇＝已發布 37 篇，未發布外洩 []；書內章節連結 17（未發布 0），點擊第 2 冊第 1 章 → W01 True；搜尋 Model Binding → 12 筆，非已發布 []；知識庫 37 篇（空狀態 False）；學習路線單元連結 17（未發布 0）；問題 []；跳出子路徑 [] |
| ST-22 | 正式站首頁截圖 | PASS | site-production-home-light |

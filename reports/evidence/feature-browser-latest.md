# 功能瀏覽器測試（Playwright／Chromium）

- 開始：2026-12-15T14:42:45+0800
- 範圍：all
- 結果：PASS（43/43）

| 編號 | 項目 | 結果 | 細節 |
|---|---|---|---|
| VD-01 | 8 個實驗都能載入：第 1 步、只顯示宣告的面板、無 console error、桌面與手機無水平溢出 | PASS | 8 個實驗 × 2 寬度 |
| VD-02 | 前進與後退：每一步的狀態、程式碼高亮與說明一致；跳步（滑桿）結果相同；最後一步停用「下一步」 | PASS | 143 步：前進、後退、跳步狀態一致，高亮行與說明正確 |
| VD-03 | 重設回到第 1 步；切換情境（GET／POST、合法／驗證失敗）從第 1 步開始；切換實驗互不影響 | PASS | 重設 True、切換情境 True（['false', 'true']）、切回 True、切換實驗 True |
| VD-04 | 物件參考：兩個變數指向同一物件時，物件卡列出兩個參考、hover 標示對應物件；struct 各自保存值；封裝例外後狀態不變 | PASS | 物件卡「參考它的：o1、o2」、參考 ['→ PointObject #1', '→ PointObject #1']、hover 標示 1、struct 'v2\nPointValue\n\t{ X = 99 }'；封裝後堆疊 ['Program.Main()\n目前'] |
| VD-05 | HTTP 與資料庫面板：UPDATE 前實體 Modified 並標示已修改欄位、回應 302 與 Location；OOP 實驗不顯示 HTTP 面板 | PASS | 實體狀態與 SQL True；OOP 實驗沒有 HTTP 面板 True |
| VD-06 | 相關教材導覽：實驗頁的文章連結有效；文章頁「互動實驗」連到實驗；入口頁列出全部實驗 | PASS | 文章 O02 的實驗入口 ['類別與物件', '物件參考']、點擊抵達 True、入口頁 8 個實驗 |
| VD-07 | 鍵盤：按鈕 Enter／Space、← → 前後一步、Home 重設、程式碼分頁方向鍵切換、焦點可見、步驟以 aria-live 宣告 | PASS | Enter/Space→3、→→5、←4、Home→1；分頁 svc:true；焦點外框 True；朗讀「第 2 步，共 12 步。框架選出 GE…」 |
| VD-08 | 手機（390×844、觸控）：控制列固定於畫面底部、按鈕 ≥ 44×44、觸控操作、說明在程式碼之前、無水平溢出 | PASS | 控制列固定於底部 True／捲動後 True；按鈕尺寸 [[44, 44], [44, 44], [44, 44], [44, 44]]；觸控後第 3 步；說明在程式碼之前 True；溢出 0px |
| VD-09 | prefers-reduced-motion：轉場關閉；播放／暫停仍可用且暫停後不再前進 | PASS | transition-duration=1e-05s；播放 aria-pressed=true、2.6 秒後第 2 步；暫停後維持第 2 步 |
| VD-10 | 字級與對比：所有實驗頁與入口頁在桌面／手機、淺色／深色下，實際渲染字級 ≥ 10px、文字對比達 WCAG AA | PASS | 36 個組合；最小字級 12px；對比不足 0 處 |
| VD-11 | 輔助文字：實驗區（面板、標籤、說明）所有可見文字 ≥ 12px | PASS | 實驗區所有可見文字 ≥ 12px |
| VD-12 | 沒有 JavaScript 時：程式碼與「文字版：全部步驟」可讀，不顯示無法使用的控制項 | PASS | 文字版展開 True、27 步、控制列隱藏 True、程式碼可見 True |
| VD-13 | 不呼叫任何 API：實驗頁的所有請求都在本站（無 Azure、無外部 CDN） | PASS | 32 個請求都在本站子路徑內 |
| VD-14 | 截圖（桌面／手機、淺色／深色）與操作影片（本機） | PASS | vd-request-flow-desktop-light、vd-request-flow-desktop-dark、vd-class-object-desktop-light、vd-change-tracking-desktop-dark、vd-model-binding-mobile-light、vd-object-reference-mobile-dark、vd-lab-hub-desktop-light、vd-lab-hub-mobile-dark、vd-operation-desktop.webm、vd-operation-mobile.webm |
| KG-01 | 正式站載入：節點數等於 graph.json，文章節點＝正式站已發布文章；焦點檢視只畫中心與一階鄰居，全覽列出全部頁面；無 console error、無水平溢出 | PASS | 43 個節點（文章 37）、414 條關聯；預設焦點 O01＋3 個鄰居；全覽列出全部 37 頁；桌面與手機無 console error、無溢出 |
| KG-02 | 篩選與合併：關聯類型（先修與相關分開、線型不同）、一對頁面只畫一條線、內文連結預設不顯示；章節篩選只在多章節出現 | PASS | M04：預設 13 個鄰居、13 條線（一對頁面一條 True；內文連結預設關閉 True）；開啟內文連結 → 15 個；只看先修 → 2 個；先修＝實線箭頭、相關＝6px, 5px、內文連結＝1.5px, 4px；章節篩選 0 個（只在多章節出現） |
| KG-03 | 搜尋：中文與單元編號都能找到；Enter 前往第一筆並以它為中心；無結果有文字提示；全覽中搜尋會定位到該頁 | PASS | 「封裝」：找到 4 頁，按 Enter 前往第一個，['封裝與抽象課程單元', '封裝概念頁', 'Model、Entity、ViewModel、Service、Repository概念頁', '第 1 冊：物件導向基礎冊']；Enter → 以 O03 為中心；無結果「沒有符合「zzzz不存在」的頁面」；M04 → M04；全覽中搜尋 Routing → ['K-routing', True, True] |
| KG-04 | 選取節點：點一個鄰居就以它為中心並重新排列一階鄰居；詳細資訊顯示摘要、分組關聯與原因；可前往文章 | PASS | 點 O03 的鄰居 K-encapsulation → 以它為中心，顯示 5 個節點（應為 5，含 O03）；O03 詳細資訊分組 ['建議先學（1）', '學完可接著學（1）', '相關（3）', '只有內文連結（2）']、原因標籤 5 個；前往文章 lessons/O03.html → 到達 True |
| KG-05 | 縮放與平移：一般滾輪捲動頁面（無滾輪陷阱並提示）、Ctrl＋滾輪與按鈕縮放（縮到最小名稱仍 ≥ 12px）、拖曳背景平移、節點固定不被拖動；「重設」還原視角 | PASS | 一般滾輪：頁面捲動 141→441、縮放不變 0.986、提示 True；Ctrl＋滾輪 0.986→3；按鈕 −/+ 2.4/3；拖曳背景平移 True；拖曳節點不移動節點 True、中心仍是 M04；縮到最小時名稱 12.0px；重設 → 0.986 |
| KG-06 | 鍵盤：Tab 進入、方向鍵在節點間移動、Enter 以該頁為中心、在中心頁按 Enter 開啟文章、Esc 回到上一個中心、+／-／0 縮放、分頁方向鍵切換 | PASS | Tab 進入圖譜，焦點在中心 M04；方向鍵 ['M04', 'M03', 'M04', 'M05', 'K-bind-overposting']；Enter → 以 K-bind-overposting 為中心；+ 0.985→1.232、0 → 0.985；Esc 回到 M04（焦點 M04）；分頁方向鍵 → path；中心頁 Enter 開啟文章 True |
| KG-07 | 非圖形替代介面：文字版關聯清單列出所有節點與關聯；沒有 JavaScript 也能閱讀並前往文章 | PASS | 無 JavaScript：互動圖隱藏 True，清單 42 項（應為 42）、章節標題 ['Chapter 08：物件導向與 MVC 架構']；清單文章連結可到達 True；清單內關聯連結 → #kg-item-vol-01 |
| KG-08 | 資訊密度：焦點檢視只畫中心與鄰居，所有中心頁（桌面／手機、有無第二層）名稱不重疊也不壓在其他節點上；全覽預設不畫關聯線 | PASS | 148 個畫面（37 個中心 × 桌面／手機 × 有無第二層）：名稱重疊 0、壓在其他圖形上 0；最多同時顯示 33 個節點（K-model-entity-viewmodel＋第二層，全圖 43）；全覽預設不畫線 0，滑過一頁畫出 9 條 |
| KG-09 | 大量節點效能：約 600 個節點的合成資料（只在測試中）仍可在 1.5 秒內繪製，搜尋、展開、切換檢視流暢 | PASS | 636 個節點、1680 條關聯：初次繪製 14 ms（載入至可操作 279 ms）、搜尋 14 ms、展開第二層 37 ms、全覽 94 ms（600 頁）、學習路徑 59 ms |
| KG-10 | 字級與對比：桌面／手機 × 淺色／深色 × 焦點／第二層／學習路徑／全覽，渲染字級 ≥ 10px、圖譜文字 ≥ 12px、對比達 WCAG AA | PASS | 16 個組合；最小字級 12px；圖譜與清單的文字都 ≥ 12px；對比不足 0 處 |
| KG-11 | 手機（390×844、觸控）：直式一欄版面、控制項與節點點擊範圍 ≥ 44px、單指捲動不被攔截、點節點名稱即以它為中心、無水平溢出 | PASS | 直式版面 tall；控制項尺寸 [[116, 44], [116, 44], [116, 44], [350, 44], [101, 44], [122, 44], [101, 44]]；節點點擊範圍 [44, 44]；touch-action pan-x pan-y（單指可捲動頁面）；點名稱 K-class-object → 中心 K-class-object；詳細資訊在圖下方 True；全覽按鈕最小高度 44；溢出 0px |
| KG-12 | prefers-reduced-motion 無移動動畫；只讀取本站的靜態檔（不呼叫 API、不使用外部 CDN） | PASS | reduced-motion：重新置中立即完成 True、轉場 1e-05s；5 個請求都在本站（無 Azure、無 CDN） |
| KG-13 | 入口：從互動實驗與知識庫都能到達知識圖譜；首頁不放完整功能介面 | PASS | 互動實驗 → 圖譜 True；知識庫 → 圖譜 True；導覽標示「互動實驗」；首頁沒有完整圖譜介面 True |
| KG-16 | 學習路徑：只用「建議先學」關聯分欄（先備 → 目前 → 後續），相關不當成先修，有方向箭頭與資料限制說明；可顯示整章路線 | PASS | M04：建議先學 ['M03']、學完可接著學 ['M05']、欄位 ['更早的先修', '建議先學', '目前這一頁', '學完可接著學', '再之後']；路徑中的 15 頁＝先修鏈 15 頁（不含只是「相關」的頁面）、箭頭 5 條；說明「學習路徑只使用「建議先學」關聯（來自課程路線與文章設定）…」；整章路線 12 個階段、37 頁（應為 37） |
| KG-17 | 三種檢視與深層連結：#focus／#path／#atlas 直接開啟；全覽可收合冊、收合時關聯聚合到冊名；章名附註可見；從詳細資訊切換檢視並更新網址 | PASS | #atlas 直接開啟全覽（分頁 atlas、面板 True）；章名附註「暫定的教學分類名稱，不是課堂教材的正式章名」；收合 vol-01 True；選取 M01 時有 2 條線聚合到收合的冊名；全部展開 True；「以它為中心」→ focus／M01、網址 graph.html#focus=M01 |
| KG-14 | 截圖（桌面／手機、淺色／深色、三種檢視）與操作影片（本機） | PASS | kg-desktop-light-focus、kg-desktop-dark-focus、kg-desktop-light-path、kg-desktop-dark-atlas、kg-mobile-light-focus、kg-mobile-dark-path、kg-operation-desktop.webm、kg-operation-mobile.webm |
| KG-15 | 多章節（虛構 CH99 fixture）：跨章節先修與相關關聯、章節篩選（焦點與全覽）、draft 單元不外洩 | PASS | CH99 published：章節篩選 2 個、全覽章節 ['Chapter 08：物件導向與 MVC 架構', 'Chapter 99：測試用虛構章節']；以 CH99-O01 為中心：['CH99-O01', 'K-model-binding', 'O01']，跨章節關聯 2 條；draft 的 CH99-O02 不在 graph.json 與頁面；只看 CH99 → 焦點 ['CH99-O01']、全覽 ['CH99-O01'] |
| UX-01 | 第一次進入實驗：第一屏就看得到教學模擬標示、控制列與第 1 步的簡短說明（桌面與手機） | PASS | 8 個實驗：桌面控制列最低 403px、說明最低 480px；手機說明最低 605px（第一屏內）；每步說明 ≤ 60 字、教學模擬標示可見 |
| UX-02 | 逐步看完：以步驟按鈕從第 1 步到最後一步，每步標示目前位置並列出「之前 → 之後」的變化 | PASS | 143 步：用步驟按鈕從第 1 步走到最後，每一步都標示目前位置，並列出這一步的變化（或說明沒有變化） |
| UX-03 | 參考變化：兩個變數指向同一物件時畫出兩條指向同一物件的箭頭，並標示這一步改了哪個變數 | PASS | 「只複製參考」那一步：2 條箭頭都指向 {'p1'}；參考標籤 ['→ PointObject #1', '→ PointObject #1']；變更標示 1 處；變化「指向 PointObject #1」 |
| UX-04 | MVC 請求流程：每一步標出目前在哪一層、資料往伺服器還是回到瀏覽器、帶著什麼資料；Service 不被教成必要 | PASS | 27 步：目前所在的層、Request／Response 方向與攜帶的資料都與每一步一致（rrrrrrrrrrrrrrrrrrrrrrrrrrr）；Service 標示為可選 |
| UX-05 | Model Binding：表單、路由、查詢字串各自對應到哪個參數或屬性；同名時看得出誰優先（HT-25 情境）；驗證失敗時 ModelState 標出錯誤 | PASS | POST /Guestbooks/Edit/2＋表單 Id=1：表單的 Id 被採用 True、路由的 id 未採用 True、參數「int id = 1」、未採用的值以不同線型畫出 True、回應含 403 True；驗證失敗情境標出錯誤欄位 2 個 |
| UX-06 | EF6 變更追蹤：SaveChanges 之前標出記憶體與資料庫不同的欄位，之後一致；實體狀態看得出改變 | PASS | SaveChanges 前：記憶體 ≠ 資料庫 1 處、狀態 ['Modified', 'Added']；之後：0 處、狀態 ['Unchanged', 'Unchanged'] |
| UX-07 | 在圖譜找一個概念：以中文搜尋後直接定位到畫面中央，旁邊有摘要與前往文章 | PASS | 搜尋「模型繫結」→ Enter：Model Binding 在畫面中央 True；右側顯示「Model Binding（模型繫結）」與「前往文章」（lessons/K-model-binding.html） |
| UX-08 | 展開節點：以一頁為中心時可展開第二層、第二層與一階有區別，並可收回 | PASS | O03：一階 6 個節點 → 展開第二層 16 個（第二層 10 個以淡色標示，按鈕 aria-pressed=true）→ 收回 6 個 |
| UX-09 | 切換檢視：焦點、學習路徑與全覽之間切換時保留目前的頁面，網址可分享 | PASS | 焦點 M03 → 學習路徑仍以 M03 為目前頁 M03；全覽列出頁面 True；全覽選 O02 →「看學習路徑」→ O02（graph.html#path=O02） |
| UX-10 | 手機＋深色：以觸控走完所有實驗與情境，控制列不被推出畫面；圖譜直式、無溢出、對比合格 | PASS | 深色手機：8 個實驗的每個情境都以觸控走完，控制列一直留在畫面底部、版面寬度不超過 390px；圖譜直式 tall、無溢出、對比不足 0 |
| UX-11 | 鍵盤：直接跳到任一步（步驟按鈕）並朗讀；進階說明可用鍵盤展開 | PASS | Tab 到第 11 步的按鈕按 Enter → 第 11 步、朗讀「第 11 步，共 21 步。「:…」；進階說明可用鍵盤展開 True |
| UX-12 | 首頁與文章頁回歸：改版不影響首頁、文章頁、實驗入口與知識庫 | PASS | 首頁書本、文章頁的實驗入口、M04 文章、互動實驗入口、知識庫的圖譜入口都正常，無 console error |

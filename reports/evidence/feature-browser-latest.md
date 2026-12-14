# 功能瀏覽器測試（Playwright／Chromium）

- 開始：2026-12-14T15:25:19+0800
- 範圍：all
- 結果：PASS（29/29）

| 編號 | 項目 | 結果 | 細節 |
|---|---|---|---|
| VD-01 | 8 個實驗都能載入：第 1 步、只顯示宣告的面板、無 console error、桌面與手機無水平溢出 | PASS | 8 個實驗 × 2 寬度 |
| VD-02 | 前進與後退：每一步的狀態、程式碼高亮與說明一致；跳步（滑桿）結果相同；最後一步停用「下一步」 | PASS | 135 步：前進、後退、跳步狀態一致，高亮行與說明正確 |
| VD-03 | 重設回到第 1 步；切換情境（GET／POST、合法／驗證失敗）從第 1 步開始；切換實驗互不影響 | PASS | 重設 True、切換情境 True（['false', 'true']）、切回 True、切換實驗 True |
| VD-04 | 物件參考：兩個變數指向同一物件時，物件卡列出兩個參考、hover 標示對應物件；struct 各自保存值；封裝例外後狀態不變 | PASS | 物件卡「參考它的：o1、o2」、參考 ['→ PointObject #1', '→ PointObject #1']、hover 標示 1、struct 'v2\tPointValue\t{ X = 99 }'；封裝後堆疊 ['Program.Main()\n目前'] |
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
| KG-01 | 正式站載入：節點數等於 graph.json，課程單元與概念頁節點＝正式站的已發布文章，無 console error、無水平溢出 | PASS | 43 個節點（文章 37）、414 條關聯；桌面與手機無 console error、無溢出 |
| KG-02 | 篩選：節點類型、關聯類型（先修與相關分開、線型不同）、章節；內文連結預設不顯示 | PASS | 預設 43/188（內文連結預設關閉 True）；隱藏概念頁 → 23 個節點；開啟內文連結 +226 條；先修＝實線箭頭、相關＝5px, 4px、內文連結＝1.5px, 3.5px；章節篩選 1 個，取消後 0 個節點 |
| KG-03 | 節點搜尋：中文與單元編號都能找到；Enter 選取第一筆；無結果時有文字提示 | PASS | 「封裝」：找到 4 個節點，['封裝與抽象', '封裝', '第 1 冊：物件導向基礎', 'Model、Entity、ViewModel、Service、Repository']；Enter 選取 ['O03']；無結果提示「沒有符合「zzzz不存在」的節點」；M04 → M04 |
| KG-04 | 選取節點：標亮一階鄰居與其關聯、其餘淡化；顯示摘要與分組關聯；可前往文章 | PASS | 選取 O03：一階鄰居 6 個（應為 6）、標亮關聯 19 條、其他節點不透明度 0.28；分組 ['屬於（1）', '建議先學（1）', '學完可接著學（1）', '相關（5）', '內文提到（5）', '被這些頁面提到（6）']；文章連結 lessons/O03.html → 到達 True |
| KG-05 | 拖曳節點、平移、滾輪與按鈕縮放；「重設」還原視角與節點位置 | PASS | 滾輪 0.232→0.423；縮小 → 0.339；平移 True；拖曳節點 O01 translate(-892.6 1022.6) → translate(-634.2824817518249 1194.8116788321167)（拖曳不會選取）；重設 → translate(-892.6 1022.6)、縮放 0.232 |
| KG-06 | 鍵盤：Tab 進入、方向鍵在節點間移動、Enter 選取、再按 Enter 開啟文章、Esc 取消、+／-／0 縮放 | PASS | Tab 進入圖譜 True（焦點框 3.5px）；方向鍵 ['CH08', 'K-partialview-ajax', 'K-razor', 'K-partialview-ajax']；Enter 選取 ['K-partialview-ajax']；+ 縮放 0.232→0.29；Esc 取消 True；選取後再按 Enter 開啟文章 True |
| KG-07 | 非圖形替代介面：文字版關聯清單列出所有節點與關聯；沒有 JavaScript 也能閱讀並前往文章 | PASS | 無 JavaScript：互動圖隱藏 True，清單 42 項（應為 42）、章節標題 ['Chapter 08：物件導向與 MVC 架構']；清單文章連結可到達 True；清單內關聯連結 → #kg-item-vol-01 |
| KG-08 | 預設資訊量適中：只顯示章節與冊的名稱、關聯線低對比；放大、懸停或選取後才顯示細節 | PASS | 預設只顯示章節與冊的名稱 6 個（單元與概念 0 個）；關聯線最大不透明度 0.7；放大後顯示 37 個名稱 |
| KG-09 | 大量節點效能：約 600 個節點的合成資料（只在測試中）仍可在 1.5 秒內繪製並流暢縮放、搜尋 | PASS | 636 個節點、1680 條關聯：初次繪製 51 ms（載入至可操作 366 ms）、每次滾輪縮放 54.2 ms、搜尋 22 ms、選取 72 ms |
| KG-10 | 字級與對比：桌面／手機 × 淺色／深色 × 預設／選取，渲染字級 ≥ 10px、圖譜文字 ≥ 12px、對比達 WCAG AA | PASS | 8 個組合；最小字級 12px；圖譜與清單的文字都 ≥ 12px；對比不足 0 處 |
| KG-11 | 手機（390×844、觸控）：直式版面、控制項與節點點擊範圍 ≥ 44px、觸控選取、無水平溢出 | PASS | 直式版面 tall；控制項尺寸 [[350, 44], [85, 44], [44, 44], [44, 44], [56, 44]]；節點點擊範圍 [44, 44]；觸控選取 ['O01']；詳細資訊在圖下方 True；溢出 0px |
| KG-12 | prefers-reduced-motion 無轉場；只讀取本站的靜態檔（不呼叫 API、不使用外部 CDN） | PASS | reduced-motion 轉場 1e-05s；5 個請求都在本站（無 Azure、無 CDN） |
| KG-13 | 入口：從互動實驗與知識庫都能到達知識圖譜；首頁不放完整功能介面 | PASS | 互動實驗 → 圖譜 True；知識庫 → 圖譜 True；導覽標示「互動實驗」；首頁沒有完整圖譜介面 True |
| KG-14 | 截圖（桌面／手機、淺色／深色、選取前後）與操作影片（本機） | PASS | kg-desktop-light、kg-desktop-dark、kg-desktop-light-selected、kg-desktop-dark-selected、kg-mobile-light、kg-mobile-dark-selected、kg-operation-desktop.webm、kg-operation-mobile.webm |
| KG-15 | 多章節（虛構 CH99 fixture）：跨章節先修與相關關聯、章節篩選、draft 單元不外洩 | PASS | CH99 published：章節篩選 2 個；跨章節關聯 4 條；CH99-O01 的一階鄰居含 O01（先修）與 K-model-binding（相關） ['K-model-binding', 'O01', 'vol-ch99-01']；draft 的 CH99-O02 不在圖中；只看 CH99 → ['CH99', 'vol-ch99-01', 'CH99-O01'] |

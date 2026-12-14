# 功能瀏覽器測試（Playwright／Chromium）

- 開始：2026-12-14T14:55:23+0800
- 範圍：vd
- 結果：PASS（14/14）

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

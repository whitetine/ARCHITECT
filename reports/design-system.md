# ARCHITECT Design System

> 目前版本：**V3.0（2026-12-11）Swiss Editorial × Modern Library × Japanese Minimalism × Neo Bauhaus**，延續 V2.1 的構圖、閱讀架構與字級規範（Part 0.2 仍有效）。
> Part V3 是 V3.0 的變更；Part 0 是 V2.1（Phase 4.2）；0.4 節是 V2.1 版首頁書架（已由 V3.4 取代，保留作比較）；Part A 是 V2；Part B 是 V1。
> 單一來源：`templates/assets/style.css`（tokens 與元件）、`templates/page.html`（版型）、`templates/assets/app.js`（互動）、`scripts/build.py`（書本 HTML 與封面圖形）。build 把它們複製到 `docs/` 與 `build/preview/`，不得直接修改產物。
> 決策：decisions.md P4-D1～P4-D14（V1）、P4.1-D1～P4.1-D13（V2）、P4.2-D1～P4.2-D12（V2.1）、BS-D1～BS-D9（V2.1 書架）、V3-D1～V3-D13（V3.0）、CE-D1～CE-D6（Compact Editorial）、UI-D1～UI-D5（閱讀容器與字級，2026-12-15，推翻 CE-D3 的 16px 正文）。
> 2026-12-15 容器與字級的實測前後對照見 reports/obsidian-graph-redesign.md §8。

# Part V3：Design System V3.0

## V3.1 風格分工（以瑞士編輯風為骨架，其餘各負責一個層面）

| 權重 | 風格 | 負責的層面 | 實際做法 |
|---|---|---|---|
| 50% | Swiss Editorial | 版面、格線、字體、資訊層級 | 沿用 4/8 欄格線；Hero 字重 700、字距 -0.05em；按鈕改為直角（3px）墨色外框；導覽目前頁以 2px 底線標示；程式碼區塊頂端 2px 墨色細線；不新增大型編號 |
| 25% | Modern Library | 書籍、紙張、出版品材質 | Paper／Ivory 紙面色；書本有書脊、頁緣紋理、精裝封面板；攤開的雙頁有中縫陰影；不用木紋、仿舊或復古裝飾 |
| 15% | Japanese Minimalism | 閱讀體驗、留白、資訊減法 | 章節目錄只在使用者翻開書時出現；書頁只放冊數、書名、一句簡介、目錄；不加徽章與開發資訊 |
| 10% | Neo Bauhaus | 幾何圖形、封面插畫、視覺焦點 | 封面以圓、方、三角構圖並與主題相關；品牌標誌改為 Controller 三角、Model 方形、View 圓形；全系列共用一個訊號色 #E3A93B |

## V3.2 色彩

| Token | Light Edition | Dark Edition | 用途 |
|---|---|---|---|
| `--bg` | #F5F3ED（Paper） | #171916（Charcoal） | 頁面背景 |
| `--surface` | #FCFBF8（Ivory） | #222520（Surface） | 面板、卡片 |
| `--line-strong` | #D5D2C9（Structure） | #3D423A（Structure） | 細線、分隔 |
| `--text` | #20211F（Ink） | #F0EDE3（Warm White） | 主要文字 |
| `--text-muted` | #474A45 | #C7C9C0 | 次要文字 |
| `--text-subtle` | #666A65（Secondary） | #B3B7AD（Secondary） | 輔助文字 |
| `--accent`／`--link` | #234BB8（Cobalt） | #A5B9F2（Cobalt Light） | 強調、連結、焦點 |
| `--model` | #2557A8 | #93B6EC | Model（藍）＋方形 |
| `--view` | #2C6A5A | #8DCDB4 | View（綠）＋圓形 |
| `--controller` | #5B46A3 | #BDAFEE | Controller（紫）＋三角形 |
| `--code-bg` | #EFECE4 | #1C1E1B | 程式碼區塊 |

- 深色不是淺色的反轉：背景是帶暖調的炭黑，文字是紙本暖白，鈷藍降低飽和；陰影較深，書架層板為 Structure 色，像深色展示櫃中的精裝書。
- MVC 三色保留，且在品牌標誌與 MVC 封面上以形狀區分（方＝Model、圓＝View、三角＝Controller），不只靠顏色。
- 分類色：web #2F6966（深色 #8FCAC4）、comparisons／practice #8F4E2F（深色 #E2AE91）；oop、mvc、data-access 沿用 Model／Controller／View 語意色。
- 對比：ST-17（全站）與 ST-25（攤開的書頁）實測達 WCAG 2.1 AA。

## V3.3 五冊書的封面色（兩個主題共用）

| 冊 | 分類 | 封面 `--cover` | 封底與書頁框 `--cover-dark` | 圖形強調 `--cover-accent` | 封面圖形（自撰 SVG） |
|---|---|---|---|---|---|
| 01 | oop | #254CA5 | #1A3A80 | #D3DEF6 | 類別（三格方框）產生兩個物件（實心圓，一個為訊號色） |
| 02 | web | #3A726D | #2A5551 | #CDE6E2 | 用戶端（圓）→ Request（訊號色箭頭）→ 伺服器（實心方塊）→ Response |
| 03 | mvc | #655194 | #4B3C72 | #E0D8F3 | Controller（訊號色三角）協調 Model（方形）與 View（圓形） |
| 04 | data-access | #526B46 | #3C5033 | #DCE8D2 | 資料庫圓柱與資料表；訊號色的一列代表等待 SaveChanges 的追蹤資料 |
| 05 | comparisons／practice | #A35D3E | #7C452D | #F6DCCB | 三層式（水平分層）與 MVC（垂直分工）並排，下方的半圓是整合的成品 |

封面文字 #FAF8F2（對比 ≥ 5:1）。書頁：淺色 #FCFBF8、深色 #EDE9DE（夜間略暗的紙），書頁文字 #20211F、連結 #234BB8（深色主題 #1F43A6）。

## V3.4 互動書本（取代 0.4 節）

**HTML 結構**（`build.py` 的 `book_html()`；三個操作各自獨立，不巢狀）

```text
li.book-item.t-<分類>
├── div.book
│   ├── button.book-toggle[aria-expanded][aria-controls]   翻開／闔上（可存取名稱：「第 N 冊《…》：翻開章節目錄」）
│   │   └── span.book-obj[aria-hidden]                       立體書（裝飾）：封底、書脊、頁緣、內頁、封面鉸鏈（封面＋封面內側）
│   └── div.book-spread[role=group][inert]                   攤開的雙頁（2D，真正的內容）
│       ├── div.page-left    冊數、書名（h3）、英文名、簡介、幾何圖
│       └── div.page-right   目錄（h4）、章節連結 ol、闔上按鈕
└── div.book-caption       中文名稱、單元數、a.book-stage「前往學習階段 →」（learn.html#stage-0N）
```

- 章節目錄由 `journey_stages(curriculum.yaml)` 的單元產生：本次建置收錄的文章是連結（預覽站全部；正式站只有已發布），其他單元只顯示 curriculum 的單元名稱與「尚未發布」，與學習路線頁相同，不輸出文章標題、摘要或連結。
- 不顯示文章 ID、批次、優先級、審核徽章、先修層級；章節前的數字是目錄序號。

**尺寸**：立體書以攤開時的一頁尺寸繪製（`--pw` 16rem × `--ph` 22rem，厚度 `--bt` 2.25rem），闔上時 `scale(--s)`（桌面 0.68、≤1279px 0.64、≤639px 0.58）。所以攤開後的書頁是原尺寸，不是被放大的點陣；封面文字依縮放與角度設計，實測 ≥ 12px。每列上方保留 `--reserve`（攤開高度差＋浮起高度），攤開不會推動版面。

**動畫時序**（`--book-ease: cubic-bezier(0.22, 0.8, 0.3, 1)`）

| 階段 | 翻開 | 闔上 |
|---|---|---|
| 書本 `.book-obj` | 640ms：離開書架浮起 2.5rem、轉正（24° → 0°）、放大到原尺寸、移到攤開位置 | 延遲 180ms，620ms 回到書架 |
| 封面 `.book-hinge` | 延遲 90ms，700ms 沿書脊翻到 -180° | 延遲 60ms，600ms 闔回 |
| 封面文字 `.bc-text` | 160ms 淡出（翻轉途中不出現被壓扁的文字） | 延遲 520ms 淡入 |
| 雙頁 `.book-spread` | 延遲 560ms，220ms 淡入 | 140ms 淡出 |

**狀態管理**（`app.js`）
- 一次只開一冊；開新書時舊書同時闔上。
- 滑鼠（只在寬度 ≥ 640px 且指標為滑鼠時）：進入 140ms 後翻開；離開整個 `li`（含攤開的雙頁）300ms 後闔上，經過縫隙不會閃爍。雙頁是 `li` 的子元素，所以滑鼠在左頁、右頁、章節上都算「在書內」。
- 雙頁會蓋住相鄰的書；被蓋住的書仍可從露出的封面下緣或下方書名進入（書下方的說明永遠不被遮住）。
- 點擊／觸控／鍵盤：按 toggle 翻開（釘住，不因滑鼠離開而闔上）；再按一次、按「闔上」、按 Esc、點書本以外的地方、或焦點離開這冊時闔上。Esc 與「闔上」把焦點還給書本；焦點在書內時不會自動闔上。
- 「點外面闔上」使用 click（不是 pointerdown），避免手機上版面在手指放開前移動造成點擊落空。
- 攤開位置由 `place()` 夾在書架範圍內（`--shift`），視窗縮放時重新計算；書架 `overflow-x: clip`，隱藏的雙頁不撐寬頁面。
- 闔上的雙頁有 `inert`，不能聚焦也不能點擊；JavaScript 停用時書本不會翻開，學習階段按鈕照常可用。

**響應式**
- 桌面：5 冊一列，攤開寬 32rem。平板：3＋2，攤開在原地，觸控點一下翻開。
- 手機（≤639px）：2 欄；點一下書本，該冊改占整列，書本微微翻開，下方以上下連續的紙頁呈現左頁與右頁（不做雙頁攤開）。

**減少動態**：§1 全域規則把轉場時間歸零，書架另把分段延遲歸零；展開、目錄與導覽功能完全相同。

## V3.5 全站其他變更

| 元件 | V2.1 | V3.0 |
|---|---|---|
| 品牌標誌 | 三個圓點（M、V、C 三色） | 三角（Controller）、方形（Model）、圓形（View）＋細線三角 |
| 品牌字 | 字距 0.2em | 字距 0.12em、15px、字重 700 |
| 按鈕 | 膠囊形、淺灰框 | 直角 3px、墨色框；移入時墨色底、紙色字 |
| 導覽目前頁 | 下方小圓點 | 2px 鈷藍底線 |
| 圓角 | 4／8／12px | 3／4／6px |
| Hero | 字重 600、背景光暈 | 字重 700、字距 -0.05em、無光暈 |
| 程式碼區塊 | 12px 圓角、四邊細框 | 4px 圓角、頂端 2px 墨色線（編輯式表頭） |
| 首頁書架說明 | 「選一冊，看看它包含哪些單元。」 | 「翻開一冊，就能看到它的章節目錄。」 |

# Part 0：V2.1（Phase 4.2）

## 0.1 原則

1. **減法優先。** 每個畫面只回答三個問題：我在哪裡、現在該看什麼、下一步做什麼。其他資訊移到更適合的頁面，或收合起來。
2. **資訊分四層。**

| 層級 | 呈現方式 | 例子 |
|---|---|---|
| Primary（核心學習資訊） | 直接呈現，最大的字與最好的位置 | 標題、正文、程式碼、階段與單元名稱、下一步連結 |
| Secondary（輔助學習資訊） | 適量呈現，12–14px、次要色 | 摘要、建議先學、適用版本、程式碼驗證狀態、審核狀態、引用編號 |
| Tertiary（詳細與技術資訊） | 漸進式揭露，或移到詳細頁 | 範例檔完整路徑、來源取得方式、實驗介面規格、驗證方式說明（sources.html） |
| Internal（系統與開發管理） | 一般介面不顯示，只留在網址、資料檔、原始碼與報告 | 開發批次、P0／P1／P2、Phase 編號、概念頁 ID（K-…）、先修層級 L01…、資料檔名（curriculum.yaml） |

3. **重要限制不得因減法消失。** 審核狀態、程式碼驗證狀態、MVC 5／EF6 版本、教學模擬與真實執行的差異、安全警告、來源引用與未驗證的限制都保留，只是不重複出現。
4. **單元編號是學習者會用到的資訊。** 課程單元的編號（O01、M04）保留為次要資訊；概念頁的內部 ID 不顯示。

## 0.2 字體規範（Typography System V2.1）

| Token | 用途 | 大小 | 備註 |
|---|---|---|---|
| `--fs-display` | 首頁 Hero | 桌面 40–48px；手機 32–36px | `clamp(2rem, 1.4rem + 1.9vw, 3rem)`（CE-D4，原 48–64） |
| `--fs-h1` | 頁面與文章 H1 | 32–40px | |
| `--fs-h2`／`--fs-section` | H2、首頁區段標題 | 24–28px | V2 首頁區段標題 28–42px，改為與 H2 相同 |
| `--fs-h3` | H3、階段標題 | 18–20px | |
| `--fs-body` | 文章正文 | 17–18px（手機 17px） | 行高 1.8，正文寬 `--measure: 50rem`（UI-D1、UI-D3；CE-D3 曾為 16px／45rem） |
| `--fs-lg` | 導言 | 18–19px | UI-D3 |
| `--fs-list-title` | 清單標題（學習路線單元、知識庫、實驗、搜尋結果、圖譜詳細資訊標題） | 18–20px | UI-D3 新增 |
| `--fs-list-sum` | 清單摘要 | 16px | UI-D3 新增 |
| `--fs-code` | 程式碼 | 14.5px（手機 13px） | 行號 12px |
| `--fs-nav` | 導覽、本頁目錄 | 15px | UI-D3（原 14px） |
| `--fs-btn` | 按鈕 | 15px（大按鈕 16px） | |
| `--fs-sm`／`--fs-xs` | 輔助文字 | 15／14px | 表格 15px、圖說、來源、附註、中繼資料（UI-D3，原 14／13px）；互動書本內維持 14／13px（UI-D5） |
| `--fs-2xs` | 最小輔助文字 | 12px | 只用於程式碼語言標籤、行號、鍵盤提示 |
| `--fs-diagram-min` | SVG 圖解文字 | 實際渲染 ≥ 12px（原則） | viewBox 字級 13–16，圖解以接近 1:1 顯示 |
| `--fs-min` | 絕對下限 | 10px | 只用於檢查與文件，任何元件都不直接使用 |

- **強制規範：** 所有使用者可見文字的實際渲染尺寸 ≥ 10 CSS px。檢查的是 computed font-size × 祖先 CSS transform／zoom（SVG 再乘上 `getScreenCTM()` 的縮放），不是搜尋 CSS 原始碼（ST-23、`scripts/site_font_audit.py`）。
- 實測結果（10 頁 × 3 種視窗 × 深淺色，含 SVG、::before/::after、表單控制項、展開的 details、手機抽屜）：修改前最小 7.88px、小於 10px 354 個；修改後最小 **12px**，小於 12px **0 個**。
- 避免：全大寫英文眉標、0.08em 以上的字距、低對比灰色小字、10–11px 的「省空間」字級。V2 的等寬大寫標籤（OBJECTIVES、KEY POINTS、表頭、側欄標題、頁尾標題）全部改為一般中文字、13–14px。
- inline `<code>` 以 `max(12px, 0.86em)` 計算，放在 13px 圖說內也不會小於 12px；引用 `[S02-01]` 以 `max(12px, 0.74em)` 計算。

## 0.3 元件變更

| 元件 | V2 | V2.1 |
|---|---|---|
| 首頁 Hero | 眉標「ARCHITECT · C# / ASP.NET MVC 5 · EF6」、三個行動（含「互動實驗（規劃中）」）、五個版本標籤 | 移除眉標；兩個行動；版本列只留 ASP.NET MVC 5、.NET Framework 4.8、Entity Framework 6 |
| 首頁 MVC 圖解 | 手機上 30rem 最小寬度、水平捲動 | 手機改用直式圖（`.fig-tall`，viewBox 320×500）；寬版文字 13.5–16 |
| 首頁學習階段 | 英文大標＋中文副標、「6 個單元 · M01–M06」 | 只用中文標題；連結文字即「6 個單元 →」（已由 0.4 節的 3D 書架取代） |
| 首頁互動學習 | 8 個實驗索引（含「第 2 批」）、文字提到 Phase 5 | 移除索引與開發批次；狀態列只說「還不能操作，以 JavaScript 模擬」；Model Binding 圖手機改直式 |
| 首頁知識庫 | 五步流程＋四個原則＋四個數字＋長附註（列出資料檔名） | 一段說明＋四個數字（每個數字一行短註） |
| 頁首（各頁） | 英文眉標＋H1＋導言 | H1＋一句導言 |
| 學習路線 | 「先修：O03 · 先修層級 L04」、階段 meta、關係圖列標籤 L01…、節點內 ID、表格「層級」「狀態」欄 | 「建議先學：封裝與抽象」（可點）；無層級；節點只寫名稱、以 1:1 顯示；表格欄位改為單元、名稱、分類、範圍、建議先學 |
| 側欄章節 | 分類旁「11/11」計數；概念頁顯示 K-… ID | 移除計數；概念頁只顯示名稱 |
| 文章標頭 | 眉標「M04 · ASP.NET MVC 5 · 課程單元」；中繼資料四項（含更新日期）；提示段重複版本與區塊數 | 眉標只留單元編號（概念頁顯示「概念頁」）；中繼資料三項（適用版本、程式碼、審核）；更新日期移到文末；提示只說明驗證代表什麼 |
| 文章章節 | H2 上方細線＋01、02 編號；右側英文標籤 | 只用留白分段 |
| 程式碼區塊 | 每段下方完整狀態長句；複製鈕 36px 高 | 已驗證只寫「自製範例 · 範例檔 路徑」；示意、反例、對照、未驗證仍完整寫出限制；複製鈕 ≥ 44 × 44px |
| 知識關聯、上下篇 | 每列先顯示 ID | 只顯示標題 |
| 本頁來源 | 每條都標狀態 | 只在待處理或無法取得時標示 |
| 知識庫 | 每篇列先修／相關／被引用／來源四列 ID；分類下「課程單元 n · 概念頁 n」 | 每篇只列類型、標題、摘要；關聯在文章頁 |
| 互動實驗頁 | 英文標題、徽章、「第 n 批 · 規劃中」、證據編號、介面規格展開 | 中文標題；「教學模擬」提示在頁首；每項「規劃中」；相關文章以名稱列出；開發規格預設收合 |
| 來源頁 | 7 欄（含長說明）、狀態中英並列 | 6 欄；取得說明收合；無法取得的原因直接顯示；狀態只用中文；unknown 顯示為「未知」「未標示」 |
| 頁尾 | 四欄（含 GitHub 狀態）、版本列 | 三欄；GitHub 部署資訊只在 README |
| 預覽提示 | 「本站包含 37 篇文章（已審查、待發布 37），其中未發布的內容尚未經使用者審核；不是正式教學，請勿分享或部署。」 | 「37 篇文章尚未經使用者審核發布，請勿分享或部署。」 |

## 0.4 首頁 3D 書架（Bookshelf，2026-12-11；已由 V3.4 取代）

取代首頁「五個階段」清單。原始碼：`scripts/build.py` 的 `book_html()`、`BOOK_ART`，以及 `templates/assets/style.css` §15。資料來自 `journey_stages(curriculum)`（單元數與連結由 `wiki/curriculum.yaml` 計算，沒有新的資料來源）。

**結構**（每冊一個 `<li class="book-item t-<track>">`，內含 `<a class="book" href="learn.html#stage-0N">`）

| 面 | 類別 | 變換 |
|---|---|---|
| 封底 | `.book-back` | `translateZ(-bt/2)` |
| 書脊 | `.book-spine`（含 `.spine-band`） | `rotateY(-90deg)`，寬 `--bt` |
| 書頁側邊 | `.book-edge`（橫紋） | `rotateY(90deg)` |
| 內頁 | `.book-pages` | 封面後方，翻開時才看得到 |
| 封面 | `.book-cover` | `translateZ(bt/2)`，`transform-origin: left`；翻開時再加 `--open` |

`.book` 設 `perspective: 1100px`；`.book-3d` 設 `preserve-3d`。3D 區整塊 `aria-hidden`；連結的無障礙名稱由下方說明組成（「第 N 冊：物件導向基礎 5 個單元」）。

**變數**

| 變數 | 桌面 | ≤1279px | ≤639px |
|---|---|---|---|
| `--bw` 書寬 | 11rem | 10rem | 9.25rem |
| `--bh` 書高 | 15.5rem | 15rem | 13.5rem |
| `--bt` 厚度 | 2.25rem | 2rem | 1.75rem |
| `--rest` 靜止角度 | rotateY(24deg) | 同左 | rotateY(18deg) |
| `--lift` 浮起 | translateY(-10px) rotateY(4deg) | 同左 | 同左 |
| `--open` 封面翻開 | rotateY(-38deg) | 同左 | 同左 |

**封面內容**（只有四項）：ARCHITECT 品牌字、「Vol. 0N」、英文主題、自製 SVG 圖示。英文主題為 Object-Oriented Programming、Web Foundations、MVC Architecture、Data Access、Compare & Build。中文名稱與單元數放在書下方。

| 冊 | 分類 | 封面色 | 強調色 | 圖示含義 |
|---|---|---|---|---|
| 01 | oop（藍） | #17355F | #9CC2F2 | 類別方框 → 兩個物件實例 |
| 02 | web（青） | #0E3F4D | #92D3E8 | 用戶端與伺服器，往返的請求／回應箭頭 |
| 03 | mvc（紫） | #30266A | #C4B6FB | Model、View、Controller 三角協作 |
| 04 | data-access（綠） | #0F4238 | #8FDCC6 | 資料庫圓柱與資料表 |
| 05 | comparisons（暖棕） | #4D3116 | #EBC690 | 兩種分層結構並排（三層堆疊 vs 縱向分欄），下方一條線把它們組合起來 |

封面文字色 #F4F6FA；兩個主題使用相同書色，書架板、陰影與內頁紙色依主題切換（`--shelf`、`--shelf-shadow`、`--book-shadow`、`--paper`、`--paper-line`）：淺色為暖紙色書架，深色為深色展示櫃。

**字級**（3D 會讓封面文字因透視而縮小，以 ST-23／ST-24 量測實際渲染尺寸）：品牌與 Vol. 0.875rem（靜止時實測約 12.8px）、冊號 2.75rem（≤1279px 2.5rem、≤639px 2rem）、英文主題 0.9375rem（≤639px 0.875rem）、下方中文 `--fs-base`、單元數 ≥ 12px。

**互動**
- 移入（只在 `@media (hover: hover)`）：整本浮起並轉向讀者（650ms），封面沿書脊翻開露出內頁（750ms），地面陰影縮小；移開後以同一條曲線恢復。
- 鍵盤：`:focus-visible` 與移入效果相同，並有 10px 外距的焦點框；Enter 前往學習路線該階段。
- 觸控：不依賴 hover，點一下就是連結。
- `prefers-reduced-motion: reduce`：由全域規則把轉場縮短到 0.01ms，只保留最終狀態。
- 不自動旋轉、不彈跳；所有變換都在 `.book` 方框內，不影響版面（無 layout shift）。

**版面**：flex wrap 置中；每冊寬 20%（5 冊一列）、≤1023px 33.333%（3＋2）、≤639px 50%（2＋2＋1）。每冊下方有一段書架板（`.book-item::after`），頁面不會水平溢出。

# Part A：Design System V2（Phase 4.1；字級表已由 Part 0.2 取代）

## A1. 原則

1. **字體與留白建立層級，不靠框線。** 區塊之間用 1px 細線與間距分隔；卡片只用在圖解面板與對話框。
2. **一個區塊只有一個視覺焦點。** 首頁每段是「大標題＋一段說明＋一個主要內容」，不讓多個區塊有同樣權重。
3. **瑞士式格線：4／8 不對稱分欄。** 區段標題在左（4 欄），內容在右（8 欄）；大型章節編號（01–05）作為導覽錨點。
4. **顏色只承載語意。** Model 藍、View 綠、Controller 紫、狀態（成功、警示、危險）、連結。分類色只出現在編號、細線與小圓點。
5. **狀態要說清楚，但不重複。** 預覽站在頂部用一句話說明審核狀態；文章頁保留本頁狀態與程式碼驗證狀態。
6. **圖解必須正確。** 圖中的資料流向依 Wiki 已審查內容與 examples/ 程式碼核對，並標示為自撰示意圖。

## A2. 色彩

### A2.1 指定基準色與實際用途

| Token | 指定值 | 深色主題 | 淺色主題 |
|---|---|---|---|
| Obsidian | #0C1018 | `--bg` 頁面底色 | —（淺色底 #F7F7F5） |
| Surface | #151D2A | `--surface` 對話框、輸入框 | #FFFFFF |
| Structure | #303B4B | `--line-strong` 強調細線 | #C9CAC4 |
| Ink White | #EDF1F7 | `--text` | #0E1320（墨色） |
| Muted | #A0AEC0 | `--text-muted`（對 Obsidian 8.4:1） | #464F61 |
| Periwinkle | #A9BCFA | `--accent`、`--link`、焦點框 | #3B4FC4／連結 #3247BA |
| Model | #88B5EE | `--model` | #1F5FAE |
| View | #84D6C0 | `--view` | #0D7360 |
| Controller | #BAAAFA | `--controller` | #5E43C9 |

- 淺色主題不是反轉：底色是暖白紙面（#F7F7F5），細線是暖灰（#E3E3DF），語意色降低明度，讓文字對白底至少 5.2:1。
- 次要文字 `--text-subtle`：深色 #8693A8（對 Surface 5.4:1）；淺色 #5D6677（對底色 5.4:1）。

### A2.2 分類色（`.t-<track>` 設定 `--track`、`--track-soft`）

| 分類 | 深色 | 淺色 |
|---|---|---|
| oop | Model 藍 | Model 藍 |
| web | #8CCFE6 | #136A86 |
| mvc | Controller 紫 | Controller 紫 |
| data-access | View 綠 | View 綠 |
| comparisons | #E8C28A | #8F5208 |
| practice | #EDA7C4 | #A3286E |

### A2.3 程式碼語法色（克制：四個主要色相）

| 角色 | 深色 | 淺色 | 說明 |
|---|---|---|---|
| 底色 `--code-bg` | #0F141E | #F3F3F0 | 與頁面底色只差一階，以細框區分 |
| 文字 | #D6DDE8 | #1C2230 | |
| 註解 | #8A96AB | #5D6677 | 不用斜體（中文斜體是合成字形） |
| 行號 | #7D8AA0 | #646D7E | 對區塊底色：深色 5.28:1、淺色 4.69:1；右側細線分隔 |
| 關鍵字 | #BAAAFA | #5E43C9 | 不再粗體 |
| 型別、標籤 | #88B5EE | #1F5FAE | |
| 字串 | #84D6C0 | #0D7360 | |
| 數字、屬性、變數 | #E8C28A | #94540A | |
| Razor `@` | #F2A7CB | #A3286E | 唯一保留粗體的語法色，讓 C# 與 HTML 的切換點清楚 |

## A3. 字體

- 系統字型，不從 CDN 載入：Segoe UI Variable／Segoe UI → Noto Sans TC／PingFang TC／Microsoft JhengHei；等寬：Cascadia Code → Consolas。
- 字級（clamp 依視窗縮放）：

| 用途 | 大小 | 行高 |
|---|---|---|
| 首頁主標 `.display` | 40–104px | 0.98，字距 −0.045em |
| 首頁區段標題 | 28–42px | 1.2 |
| 頁面標題（學習路線、知識庫…） | 36–56px | 1.15 |
| 文章 H1 | 32–42px | 1.22 |
| 文章 H2 | 24–28px | 1.35，上方有兩位數章節編號 |
| H3 | 20px | 1.45 |
| 導言 | 18–19px（UI-D3） | 1.7 |
| 文章正文 | 17–18px（UI-D3） | 1.8 |
| 介面文字 | 16px | 1.6 |
| 程式碼 | 14.5px（手機 13px） | 1.75 |
| 標籤、眉標（等寬大寫） | 12px | 字距 0.12–0.14em |

- 正文寬度 `--measure: 50rem`（UI-D1，Reading 容器 800px）。
- 容器（UI-D1、UI-D2）：Reading 800px（文章）、Browse 1248px（`page-learn`／`page-explore`／`page-lab`／`page-search`）、Wide 1408px（`page-graph`／`page-debugger`／`page-sources`）；首頁 1184px。左右內距 `--gutter: clamp(1.25rem, 0.5rem + 2.2vw, 2.5rem)`（1440px 時 40px、手機 20px）。

## A4. 間距與版面

- 4px 基準：`--s-1`～`--s-24`。區段上下距 `--section-y` 64–120px；頁面左右 `--gutter` 20–40px。
- 容器 74rem；文章頁三欄 16.5rem／正文／13.5rem，最大 92rem。
- 圓角：4／8／12px；按鈕與篩選器為膠囊形。
- 斷點：1279px（右側目錄改為正文內收合目錄；首頁旅程列改成三欄）、1023px（左側導覽改為抽屜；分欄變單欄）、639px（手機）。

## A5. 元件（V2）

| 元件 | 樣式重點 |
|---|---|
| 標題列 | 64px（手機 56px）、不透明底色、底部細線；目前頁以文字色加一個 4px 小圓點標示 |
| 預覽提示 `.banner-preview` | 全站唯一的審核狀態提示：「草稿預覽」＋篇數與狀態統計；正式站不輸出 |
| 按鈕 | 膠囊形；主要按鈕 Periwinkle 底、Obsidian 字；次要按鈕只有細框；文字連結 `.text-link` 附箭頭 |
| Learning Journey `.journey-stage` | 大型編號＋英中標題＋說明＋單元數；上方 3.5rem 分類色短線 |
| 單元清單 `.units` | 縱向細線串起空心圓點（Phase 5 進度位置）；ID 等寬分類色、標題 19px |
| 先修關係圖 | 欄＝分類（彩色欄名與 2px 底線）、列＝層級 L01～L12；節點白底細框、左側 2.5px 分類色條；未發布為虛線框 |
| 圖解面板 `.figure-panel` | 唯一使用面板底色的區塊；手機上可水平捲動 |
| 統計 `.figures` | 大數字（36–52px、tabular）＋細說明；不用卡片 |
| 文章標頭 | 眉標（ID・分類・類型）→ H1 → 導言 → 中繼資料列（適用版本、更新、程式碼驗證數、審核狀態） |
| 章節標題 | 上方細線＋兩位數編號（分類色）；學習目標、常見誤解、練習、重點整理在右側有英文小標 |
| 練習解答 | 膠囊形「查看解析」按鈕；展開內容左側 View 綠細線 |
| 程式碼區塊 | 細框、標頭：語言｜檔名＋狀態（符號＋文字）＋複製；說明移到下方 figcaption |
| 知識庫列 `.kb-card` | 兩欄列：左 ID 與類型，右標題、摘要、關聯；以細線分隔 |
| 搜尋結果 | 列式、標記以底部色帶表示（不用黃底） |

## A6. V1 → V2 差異

| 項目 | V1（Phase 4） | V2（Phase 4.1） |
|---|---|---|
| 風格 | 工程藍圖：格線背景、卡片、徽章 | 瑞士編輯風：細線、留白、大字、編號 |
| 主色 | Midnight #101827、Paper #F8FAFC，MVC 為飽和色 | Obsidian #0C1018、暖白 #F7F7F5，MVC 為柔和色 |
| 淺色主題 | 冷白，MVC 深色版 | 暖白紙面與墨色，另行調整對比 |
| 首頁 | 8 個同權重區塊；17 張單元卡片（每張都有狀態徽章）；統計 8 格表 | 4 個區塊：Hero（全寬主標＋MVC 圖）、5 階段旅程、互動學習（Model Binding 圖＋8 個實驗索引）、Knowledge Base（流程、原則、4 個大數字） |
| 學習路線 | 固定四欄卡片＋寬 2,274px 的泳道圖（1440 寬時被截斷） | 縱向閱讀順序＋欄／層分層的先修圖（寬 1,088px，1440 寬時完整顯示）＋表格 |
| 正文 | 17px、行高 1.8；學習目標與重點整理包在色塊中 | 17px、行高 1.85、寬 42rem；以編號與細線分段，不包框 |
| 文章標頭 | ID 色塊＋狀態徽章＋4 個 chip | 眉標＋純標題＋中繼資料列 |
| 程式碼驗證提示 | 綠色或黃色大色塊 | 左側細線的單段說明 |
| 程式碼高亮 | 關鍵字粗體、9 種飽和色 | 4 個色相＋Razor，無粗體；行號有分隔線 |
| 程式碼狀態 | 實心色塊徽章＋標頭內的長說明 | 符號＋彩色文字；長說明在區塊下方 |
| 審核狀態 | 每張卡片、每篇標題都有「已審查、待發布」 | 預覽站頂部一句提示；文章中繼資料列一處；路線表格一欄 |
| 卡片 | 首頁、知識庫、Lab、關聯、來源、上下篇都是卡片 | 只剩圖解面板、對話框與搜尋頁輸入框 |

## A7. 可及性（V2 實測）

- `site_browser_test.py` ST-17 自動估算兩種主題 9 頁、9,840 個文字元素，全部達 WCAG 2.1 AA 對比。
- 焦點框：2px Periwinkle（淺色 #3B4FC4），offset 3px；所有可聚焦元素都有可見焦點（ST-16）。
- 點擊區：`.btn`、`.icon-btn`、解答按鈕、搜尋輸入 ≥44px；篩選按鈕、導覽連結、文字連結 40px；複製按鈕 36px（與 V1 相同，列為改善項目）。
- 圖解：`role="img"`＋`<title>`＋`<desc>`；可捲動的圖解區有 `tabindex="0"` 與 `role="region"`。
- reduced-motion：關閉所有轉場與平滑捲動（ST-18）。

---

# Part B：Design System V1（Phase 4，保留作比較；已由 Part A 取代）

> 下列內容是 Phase 4 的原始規格。顏色、元件與版面以 Part A 為準。

> **Modern Technical Editorial × Engineering Blueprint**：讀起來像技術文件，細節像工程藍圖。
> 單一來源：`templates/assets/style.css`（tokens 與元件）、`templates/page.html`（版型）、`templates/assets/app.js`（互動）。build 把它們複製到 `docs/` 與 `build/preview/`，不得直接修改產物。
> 決策：decisions.md P4-D1～P4-D14。日期：2026-12-10。

## V1-1. 原則

| 原則 | 做法 |
|---|---|
| 內容優先 | 正文寬度上限為 `--measure`（46rem）。中文行高 1.8。裝飾只放在 Hero 與頁首。 |
| 藍圖感，但克制 | 只在 `.blueprint` 用細格線（24px／96px 兩層，透明度 7%／12%）。不使用重漸層、玻璃效果或大圓角（最大 10px）。 |
| 不只靠顏色 | Model／View／Controller 與各分類都同時有文字標籤（例如「M · Model」）、色塊和位置。程式碼狀態有圖示與文字。 |
| 無外部資源 | 只用系統字型，不使用 CDN。圖示是自製的 inline SVG，favicon 也是自製 SVG。 |
| 可預期 | 所有數字由資料產生。沒有 JavaScript 也能閱讀全文。需要 JavaScript 的按鈕在停用時隱藏，不留下無作用的按鈕。 |

## V1-2. 品牌

| 項目 | 值 |
|---|---|
| 名稱 | ARCHITECT |
| 標語 | From Objects to Architecture. |
| 中文副標 | 從物件思維到 Web 架構 |
| 標誌 | 方框內有藍、綠、紫三個節點與連線，代表 M、V、C 三者的關係（`page.html` 的 inline SVG、`assets/favicon.svg`）。 |

## V1-3. 顏色 tokens

### 3.1 品牌基準色（指定值）

| Token | 值 | 用途 |
|---|---|---|
| `--brand-midnight` | #101827 | 深色主題背景、favicon 底色 |
| `--brand-paper` | #F8FAFC | 淺色主題背景 |
| `--brand-slate` | #334155 | 中性文字基準 |
| `--brand-model` | #60A5FA | Model（深色主題文字、圖示填色） |
| `--brand-view` | #34D399 | View（同上） |
| `--brand-controller` | #A78BFA | Controller（同上） |

品牌原色放在 Paper 背景上，對比只有 1.84～2.60:1，不能當作淺色主題的文字色。因此淺色主題使用同色相、較深的「墨色」（P4-D2）：

| 對比（實測公式：WCAG 2.1 相對亮度） | 淺色：背景 #F8FAFC | 深色：背景 #101827 |
|---|---|---|
| 正文 `--color-text` | #0F172A **17.06:1** | #E5EBF3 **14.81:1** |
| 次要 `--color-text-muted` | #475569 **7.24:1** | #A9B6C8 **8.64:1** |
| 輔助 `--color-text-subtle` | #5B6B80 **5.20:1** | #93A3B8 **6.91:1** |
| 連結 `--color-link` | #1D4ED8 **6.41:1** | #8EC1FF **9.49:1** |
| Model `--color-model` | #1D4ED8 **6.41:1** | #60A5FA **6.99:1** |
| View `--color-view` | #047857 **5.24:1** | #34D399 **9.24:1** |
| Controller `--color-controller` | #6D28D9 **6.79:1** | #A78BFA **6.53:1** |
| 錯誤 `--color-danger` | #B91C1C **6.18:1** | #F87171 **6.42:1** |
| 警示文字／警示底 | #92400E / #FEF3C7 **6.37:1** | #FBBF24 / #3A2C0B **8.14:1** |

### 3.2 語意 tokens（兩個主題都有定義）

`--color-bg`、`--color-surface`、`--color-surface-2`、`--color-surface-3`、`--color-border`、`--color-border-strong`、`--color-text`、`--color-text-muted`、`--color-text-subtle`、`--color-link`、`--color-link-hover`、`--color-focus`、`--color-accent(-soft)`、`--color-model(-soft)`、`--color-view(-soft)`、`--color-controller(-soft)`、`--color-ok(-soft)`、`--color-warn(-soft)`、`--color-danger(-soft)`、`--color-info(-soft)`、`--grid-line(-strong)`、`--shadow-1/2/3`。

### 3.3 分類色（`.t-<分類>` 設定 `--track` 與 `--track-soft`）

| 分類 | 類別 | 色 |
|---|---|---|
| 物件導向基礎 | `.t-oop` | Model 色 |
| Web 基礎 | `.t-web` | #0E7490／深色 #5EEAD4 |
| ASP.NET MVC 5 | `.t-mvc` | Controller 色 |
| 資料存取（EF6） | `.t-data-access` | View 色 |
| 架構比較 | `.t-comparisons` | #A0430A／深色 #FDBA74 |
| 實作與評量 | `.t-practice` | #B4237A／深色 #F9A8D4 |

分類色只用在邊框、色塊與 ID 標籤。分類名稱一律以文字顯示。

### 3.4 程式碼 tokens

| Token | 淺色（底 #F3F6FA） | 深色（底 #0B1220） |
|---|---|---|
| `--tok-keyword` | #6D28D9 6.55:1 | #C4B5FD 10.14:1 |
| `--tok-type` | #0F6E8C 5.34:1 | #67E8F9 12.92:1 |
| `--tok-string` | #047857 5.06:1 | #86EFAC 13.33:1 |
| `--tok-number` | #A0430A 5.87:1 | #FCD34D 12.98:1 |
| `--tok-comment` | #5B6B80 5.02:1 | #8E9DB3 6.80:1 |
| `--tok-razor` | #B4237A 5.60:1 | #F9A8D4 10.32:1 |
| `--code-gutter`（行號） | #5B6B80 5.02:1 | #7C8BA1 5.41:1 |

另有 `--tok-attr`、`--tok-tag`、`--tok-meta`、`--tok-variable`。註解不使用斜體，因為中文斜體是合成字形，不易閱讀。關鍵字以粗體輔助辨識，不只靠顏色。

## V1-4. 字體

| Token | 值 |
|---|---|
| `--font-sans` | Segoe UI, Noto Sans TC, PingFang TC, Microsoft JhengHei, Heiti TC, system-ui… |
| `--font-mono` | Cascadia Code, Cascadia Mono, JetBrains Mono, SFMono-Regular, Consolas… |
| 字級 | `--text-xs` 0.75rem · `sm` 0.875 · `base` 1 · `md` 1.0625（正文）· `lg` 1.25 · `xl` 1.5 · `2xl` 1.875 · `3xl` 2.375 · `4xl` clamp(2.25rem, …, 3.75rem)（Hero） |
| 行高 | `--leading-tight` 1.25（標題）· `snug` 1.45（卡片、表格）· `body` 1.8（中文正文） |
| 字重 | 400 / 500 / 600 / 700 |

英文與 ID（例如 `M04`、`K-model-binding`）使用等寬字並配合輔助色，作為工程標記。

## V1-5. 間距、圓角、陰影、動畫、層級

| 類別 | Tokens |
|---|---|
| 間距（4px 基準） | `--space-1` 0.25rem … `--space-20` 5rem（1, 2, 3, 4, 5, 6, 8, 10, 12, 16, 20） |
| 圓角 | `--radius-sm` 3px · `md` 6px · `lg` 10px · `pill`（只用於 badge 與篩選按鈕） |
| 陰影 | `--shadow-1`（卡片）、`--shadow-2`（Hero 圖、浮動按鈕）、`--shadow-3`（對話框、抽屜） |
| 動畫 | `--dur-fast` 120ms · `--dur` 200ms · `--dur-slow` 320ms · `--ease`。`prefers-reduced-motion: reduce` 時全部設為 0，並關閉平滑捲動。 |
| 版面 | `--header-h` 3.75rem（手機 3.5rem）· `--sidebar-w` 17rem · `--toc-w` 14.5rem · `--container` 76rem · `--measure` 46rem |
| 層級 | `--z-header` 40 · `--z-drawer` 60 · `--z-dialog` 80 |

## V1-6. 斷點與版面

| 寬度 | 文章頁 | 其他 |
|---|---|---|
| ≥ 1280px | 三欄：章節樹 ｜ 正文 ｜ 本頁目錄（scrollspy、回到頁首） | 主導覽列 |
| 1024–1279px | 兩欄：章節樹 ｜ 正文；目錄改為正文上方的可收合 `<details>` | 同上 |
| 640–1023px | 單欄；章節樹改為左側抽屜（選單按鈕開啟） | 主導覽移入抽屜；卡片 2 欄 |
| < 640px | 單欄；程式碼字級 13px、行號欄縮窄；上一篇／下一篇改為上下排列 | 卡片 1 欄；統計 2 欄 |

整頁不得水平捲動。只有程式碼（`pre`）、表格（`.table-wrap`）與學習路線圖（`.graph-scroll`）在自己的區塊內水平捲動，而且這些區塊都可以用鍵盤聚焦（`tabindex="0"`）。長字串（引文、網址、識別字）在窄螢幕會換行。

## V1-7. 元件

| 元件 | 類別 | 說明 |
|---|---|---|
| 頁首 | `.site-header`、`.brand`、`.primary-nav`、`.search-trigger`、`.theme-toggle`、`.menu-btn` | 頁首固定在頂端且不透明。目前頁以 `aria-current="page"` 加底線標示。搜尋入口是連到 search.html 的連結，JavaScript 會把它改成開啟對話框。 |
| 按鈕 | `.btn`、`.btn-primary`、`.btn-ghost`、`.icon-btn` | `.btn` 與 `.icon-btn` 的點擊區為 44px（複製按鈕 36px、篩選按鈕與主導覽 40px）。圖示按鈕都有 `aria-label`。 |
| 標籤 | `.badge`（狀態：planned、reviewed、draft、published、sim）、`.chip`（中繼資料） | — |
| 卡片 | `.card`、`.lesson-card`（`.is-disabled` 表示未上線）、`.cat-card`、`.lab-card`、`.kb-card` | 卡片的分類以 `--track` 的左邊框或上邊框標示。 |
| Hero | `.hero.blueprint`、`.diagram-frame` | MVC SVG 圖有 `<title>` 與 `<desc>`，各步驟以編號 ①～⑤ 標示。 |
| 統計 | `dl.stats > .stat` | 數字由 build 計算，下方註明資料來源。 |
| 章節樹 | `.sidenav`、`details.nav-track`、`.nav-list`、`.nav-off`、`.nav-sub` | 目前所在的分類預設展開。未發布的項目只是文字，並附有給螢幕閱讀器的「（尚未發布）」。 |
| 麵包屑 | `nav.breadcrumb > ol` | 首頁 / 分類 / ID |
| 文章標頭 | `.article-head`、`.id-tag`、`.meta-row`、`.summary` | 標頭顯示 ID、標題、類型、適用版本、更新日期與程式碼驗證數。 |
| 章節外框 | `section.sec-objectives`、`.sec-pitfalls`、`.sec-practice`、`.sec-summary`、`.sec-sources` | 依 H2 標題自動套用，並加上英文 eyebrow（OBJECTIVES 等）。 |
| 解答 | `details.answer` | 以「解析」或「參考解答」開頭的引用區塊會收合。列印時展開。 |
| 知識關聯 | `.relations > .rel-groups > .rel-group`、`.rel-link` | 分為先修、相關與「被這些頁面引用」三組。 |
| 來源 | `.source-list`、`.sources-table`、`.status-*` | — |
| 上一篇／下一篇 | `nav.pager`、`.pg-prev`、`.pg-next` | — |
| 目錄 | `.toc-rail`（`a.is-active` + `aria-current`）、`.toc-inline` | — |
| 程式碼 | `figure.code`、`.code-head`、`.code-lang`、`.code-status-*`、`.copy-btn`、`.code-source`、`.has-lines`、`.is-diagram` | 見第 8 節。 |
| 搜尋 | `.search-dialog`、`.search-panel`、`.search-bar`、`.search-results`、`.search-hit`（`.sh-id`、`.sh-title`、`.sh-snippet`、`mark`） | 輸入框是 combobox，以 `aria-activedescendant` 標示目前選項。 |
| 知識庫篩選 | `.explore-tools`、`.filter-btn[aria-pressed]`、`.kb-empty` | — |
| 學習路線圖 | `.graph-scroll`、`.graph-lane`、`.graph-node`（`.is-off` 為虛線框）、`.graph-edge`、`.legend` | — |
| Lab 規格 | `.spec-grid`、`.spec-region`、`.boundary`、`.badge-sim` | — |
| 空狀態／提示 | `.empty-state`、`.notice`、`.notice-code`、`.notice-code-ok`、`.banner-preview` | — |
| 其他 | `.skip-link`、`.visually-hidden`、`.drawer-overlay`、`.to-top-float` | — |

## V1-8. 程式碼區塊與驗證狀態

每個區塊的結構：

```
figure.code[.has-lines][.is-diagram]  data-lang  data-code-status
 ├─ .code-head：語言標籤 ｜ 狀態 badge ｜ 複製按鈕
 │             └─ .code-source：完整狀態說明＋範例檔路徑（src=…#region）
 └─ pre[tabindex=0] > code > span.line × N
```

- 語法上色在建置時完成（`scripts/highlight.py`），以 `span.tok-*` 標記。
- 5 行以上的區塊顯示行號。行號由 CSS counter 產生，複製時不會帶入。
- 程式碼在區塊內水平捲動。
- 複製的內容由 `.line` 的文字組成，與原始碼一致。按下後按鈕顯示「已複製」或「複製失敗」，並由 aria-live 宣告結果。

網站把狀態分為四類（P4-D4）：

| 類別 | kind | 顯示 | 色 |
|---|---|---|---|
| 已驗證 | `verified`、`verified-compile-fail`、`verified-browser` | ✔ 已驗證／已驗證（預期編譯失敗）／已驗證（瀏覽器實測） | ok |
| 依官方文件的示意 | `sketch-official` | § 依官方文件的示意 | info |
| 不可單獨執行的片段 | `sketch`、`sketch-antipattern`、`contrast` | ✎ 示意片段／✖ 反例，不可照抄／⇄ 對照用，非 MVC 5 | 中性／danger／controller |
| 尚未驗證 | `synced-unverified`、`synced-script`、`unlabeled`、`drift`、`missing` | ⚠ 未驗證／已同步，未在瀏覽器執行／✖ 與範例不同步 | warn |

既有的完整說明文字（例如「自製範例，已驗證：與範例專案同步，且該專案已實際建置與測試」）都保留在 `.code-source`。文章頂端也保留「本頁 C# / Razor 區塊 N 個：已驗證…」的統計。

## V1-9. 互動與可及性

| 項目 | 規格 |
|---|---|
| 主題 | `<head>` 的 inline script 在繪製前設定 `data-theme`，避免閃爍。優先順序為 localStorage `architect-theme`，其次是 `prefers-color-scheme`。切換按鈕的 `aria-pressed` 會同步。 |
| 焦點 | `:focus-visible` 使用 2px 的 `--color-focus` 外框。每頁第一個 Tab 停在「跳到主要內容」。 |
| 抽屜與對話框 | 有焦點陷阱。按 Esc 關閉，關閉後焦點回到觸發按鈕。開啟時鎖定背景捲動。 |
| 快速鍵 | `/` 或 Ctrl/⌘ + K 開啟搜尋。↑↓ 選擇，Enter 開啟，Esc 關閉。 |
| 動態宣告 | `#live-region`（polite）宣告複製結果與主題切換。搜尋狀態使用 `role="status"`。 |
| 減少動態 | 所有轉場與平滑捲動都會關閉。 |
| 語言 | `lang="zh-Hant"`。英文標題標示 `lang="en"`。 |
| WCAG | 目標為 2.1 AA。自動測試（ST-16～19）涵蓋對比估算、焦點、鍵盤與語意結構，但**不代表已完整符合**：尚未用螢幕閱讀器實測，也還沒以人工檢查 1.4.10、1.4.12 等全部準則。 |

## V1-10. 檔案

| 檔案 | 內容 |
|---|---|
| `templates/assets/style.css` | 1 tokens · 2 base · 3 buttons／badges · 4 header／footer · 5 containers · 6 home · 7 article · 8 code · 9 search · 10 learn／explore／lab／sources · 11 drawer · 12 responsive · 13 補充（JS 相依元件、溢出修正）· print |
| `templates/page.html` | 共用版型：主題初始化、頁首、抽屜位置、頁尾、搜尋對話框、live region |
| `templates/assets/app.js` | 主題、抽屜、目錄 scrollspy、回到頁首、複製、搜尋（斷詞規則與 `scripts/searchindex.py` 一致）、知識庫篩選 |
| `templates/assets/favicon.svg` | 標誌 |
| `scripts/highlight.py` | 建置時語法上色 |

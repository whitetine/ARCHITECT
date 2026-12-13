# 新增章節的撰寫指南（Phase 5.0 多章節架構）

適用對象：要為 ARCHITECT 加入課程其他章節（例如 Chapter 09）的作者與 agent。規範以 AGENTS.md 為準；本文件說明多章節的具體做法。

## 1. 架構：Chapter → Volume → Lesson → Concept

| 層級 | 定義 | 資料來源 | 網站呈現 |
|---|---|---|---|
| Chapter | 課程的一章 | `wiki/chapters.yaml` 的一筆 | 只有一章時不顯示章名（與 V1.0 相同）；兩章以上時，首頁每章一個書架，學習路線每章一組階段 |
| Volume（冊） | 一章內的學習階段，由一或多個 track 組成 | `chapters.yaml` 的 `volumes` | 首頁的一冊 3D 書、學習路線的一個階段 |
| Lesson | 課程單元，一篇 lesson 文章 | 該章的 curriculum（tracks、lessons） | `lessons/<ID>.html` |
| Concept | 概念頁（`K-` 開頭） | `wiki/<分類>/K-*.md` | `lessons/<ID>.html`；**全站共用、不屬於任何章**，任何章節都可以引用 |

目前只有 **CH08**：既有的 17 個單元、20 個概念頁、5 冊書。CH08 的正式章名尚未提供，`title` 為 null，網站不顯示章名。

## 2. 開始之前：不得捏造

- 只有在**實際取得該章教材**（並依 AGENTS.md §3 登錄、ingest、absorb 來源）之後，才新增章節。
- 章名、單元名稱、冊名都必須來自教材或使用者，不自行命名。
- 測試用的虛構章節（`tests/fixtures/chapter2`，CH99）只能在測試的暫存目錄中建置，**不得**複製到 `wiki/`。

## 3. 新增章節的步驟

以 Chapter 09 為例（以下名稱都是佔位，實際名稱以教材為準）：

1. **建立 curriculum**：`wiki/chapters/CH09/curriculum.yaml`

   ```yaml
   tracks:
     - id: ch09-xxx            # 全站唯一；建議以 chNN- 開頭
       title: <教材中的分類名稱>
       dir: chapters/CH09/xxx  # 文章目錄（相對 wiki/）
   lessons:
     - id: CH09-O01            # 必須以「CH09-」開頭，後接 [OWMDCP] + 兩位數
       track: ch09-xxx
       title: <教材中的單元名稱>
       scope: <範圍>
       prerequisites: []       # 可跨章節，例如 [O05]
       planned_sources: []     # 只能填 registry 中的 source_id
   ```

2. **登錄章節**：在 `wiki/chapters.yaml` 的 `chapters` 加一筆

   ```yaml
   - id: CH09
     number: 9
     label: Chapter 09
     title: <教材中的章名；未確認時填 null>
     status: draft               # 先用 draft：只出現在預覽站
     curriculum: chapters/CH09/curriculum.yaml
     lesson_id_prefix: CH09-
     anchor_prefix: ch09-
     volumes:
       - en: <英文主題>
         zh: <中文冊名>
         tracks: [ch09-xxx]
         art: oop                # 封面圖形：build.py BOOK_ART 的鍵；需要新圖形時另外設計
         color: oop              # 只能用既有分類色：oop、web、mvc、data-access、comparisons、practice
         blurb: <一句簡介>
   ```

3. **撰寫文章**：`wiki/chapters/CH09/xxx/CH09-O01-<slug>.md`，使用 `templates/wiki-article.md`。
   - 引用 CH08 的單元或概念頁時，用相對路徑 `.md` 連結，例如 `../../../mvc/K-model-binding.md`。
4. **驗證與預覽**：

   ```powershell
   .venv\Scripts\python scripts\build.py --mode preview
   .venv\Scripts\python scripts\validate.py --site build/preview
   .venv\Scripts\python -m unittest discover -s tests -t tests
   .venv\Scripts\python scripts\site_browser_test.py
   ```

5. **發布**：使用者批次核准後：
   - 把文章改為 `published`，並在 `tests/test_phase2_rules.py` 的 `APPROVED_BATCHES` 記錄。
   - 把章節 `status` 改為 `published`。
   - 執行 `build.py` 產生 docs/。

## 4. 規則與 validate 檢查

| 規則 | 代碼 |
|---|---|
| 章節 ID 為 `CH` + 兩位數，`number` 一致；ID 與編號都不重複 | CHAP_SCHEMA、CHAP_DUP_ID |
| `default_chapter` 必須存在 | CHAP_DEFAULT |
| curriculum 必須是 `wiki/` 內的 `.yaml` 檔且存在 | CHAP_CURRICULUM |
| 只有 CH08 可以使用空的 `lesson_id_prefix`／`anchor_prefix`；新章節分別為 `CHnn-`／`chnn-` | CHAP_PREFIX |
| 新章節的 lesson ID 必須帶前綴；CH08 的不帶前綴 | CHAP_LESSON_ID |
| track ID 全站不重複 | CHAP_DUP_TRACK |
| 冊的 track 必須屬於本章，且只出現在一冊；顏色必須是既有分類色 | CHAP_VOLUME |
| 文章已發布但章節仍是 draft | CHAP_ARTICLE_STATUS |
| 狀態只能是 draft／published | CHAP_STATUS |

未列入任何冊的 track 會自動成為該章的最後一冊（使用 track 名稱）。

## 5. 為什麼這樣設計

- **既有 ID 與網址不變**：`O01`、`M04`、`lessons/M04.html`、`#stage-01`、`book-01` 都保留。V1.0 已公開的網址不會失效（P50-D2、P50-D4）。
- **新章節加前綴**：課程各章都可能有自己的 O01；加上 `CH09-` 可以避免與既有 ID 衝突，而且看到 ID 就知道屬於哪一章。
- **概念頁全站共用**：同一個概念（例如 Model Binding）在不同章節都會用到，維持一份，避免重複與不一致。
- **正式站只呈現 published 章節**：draft 章節的單元名稱、冊名都不輸出，與文章的發布規則一致（P50-D3）。
- **資料庫只存 ID**：使用者的書籤、進度以 ArticleId＋ChapterId 記錄，章節增加不需要改資料表。

## 6. 尚未決定或尚未支援

- **章名：** CH08 的正式章名需要你提供。
- **首頁文案：** 「五冊書，從物件走到架構」描述的是 CH08。出現第二章時，首頁標題與說明文字需要你決定新的文案；目前的程式只會多出第二個書架。
- **視覺設計：** 多章節時章節標題（`.shelf-chapter`、`.stages-chapter`）目前沿用預設的 h3 樣式，沒有經過設計審查。只有在第二章實際上線前才需要處理。
- **側欄與知識庫分組：** 目前依 track 分組，沒有依章節分組。
- **封面：** 新章節的冊若需要新的封面圖形，要在 `build.py` 的 `BOOK_ART` 加入自製 SVG。

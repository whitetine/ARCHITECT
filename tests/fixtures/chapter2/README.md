# 測試用第二章節（CH99）

**虛構的測試資料，不是課程教材。** 只在 `tests/test_phase5_chapters.py` 的暫存專案中使用，
用來證明 `wiki/chapters.yaml` 可以加入第二個章節：

- 新章節的 lesson ID 使用章節前綴（`CH99-O01`），不影響既有的 `O01`、`M04` 等 ID 與網址。
- 新章節可以跨章節引用既有概念頁（`K-model-binding`）與既有單元（`O01`）。
- 章節為 draft 時，正式站不含任何 CH99 的內容；published 時才出現。

真正的 `wiki/` 從不包含這些檔案；`validate.py` 也只接受 `wiki/` 內的 curriculum。

# 會員登入架構審查：範圍與待決問題（決策 IL-D1）

> 2026-12-14。**這份文件只是審查清單，沒有實作任何會員功能**，也沒有建立 OAuth App、資料表或 Azure 設定。
> 使用者原則上接受 GitHub 與 Microsoft 第三方登入；開始開發（Phase 5.2 會員基礎）之前，要先依這份清單完成架構審查並經使用者核准。

## 1. 先釐清的角色分工

| 元件 | 負責 | 不負責 |
|---|---|---|
| GitHub／Microsoft（外部身分提供者） | 驗證使用者是誰。Microsoft 是 OIDC 提供者（id_token）；GitHub 是 OAuth 2.0，不提供標準 OIDC id_token，要以 access token 呼叫 GitHub API 取得使用者 ID | 我們網站的授權與工作階段 |
| ASP.NET Core Identity（在 `architect-api` 中） | 本站的使用者帳號、外部登入對應（AspNetUserLogins）、帳號連結、鎖定、刪除 | **它本身不是 OAuth/OIDC 授權伺服器**，不會替第三方用戶端簽發標準 Token |
| ASP.NET Core 的 Bearer Token 端點（.NET 8 起的 Identity API endpoints）或 OAuth/OIDC 授權伺服器（例如 OpenIddict、Duende、Entra External ID） | 簽發與更新 Token | 需要審查：內建 Bearer Token 是 ASP.NET Core 專有格式，不是 JWT，也不是 OAuth 標準；它適合「自己的前端呼叫自己的 API」，不適合開放給第三方 |
| 前端（GitHub Pages，`whitetine.github.io`） | 發起登入、保存短效 Token、呼叫 API | 保存外部提供者的 Token 或任何密鑰 |

審查要決定：在「Identity＋內建 Bearer Token」與「Identity＋標準 OIDC 授權伺服器（授權碼流程＋PKCE）」之間選擇，並寫明理由。不得自行設計 Token 格式或簽章方式。

## 2. 必須回答的問題

1. **登入流程**：外部登入的回呼（callback）落在 API 網域；登入完成後，Token 如何安全地交給位於另一個網域的前端？
   - 不得把 Token 放在網址 query string。
   - 考慮一次性代碼加 PKCE 交換。
2. **Token 簽發**：存活時間（access token 建議 ≤ 15 分鐘）、格式（不透明或 JWT）、簽章金鑰放在哪裡（App Service 設定或 Key Vault 免費層，不進 Git）、金鑰輪替方式。
3. **驗證**：API 驗證 Token 的方式（issuer、audience、到期、簽章）；時鐘偏差。
4. **更新（refresh）**：refresh token 的存放位置。
   - 跨站時第三方 Cookie 不可靠（F1 不支援自訂網域，前後端不同站）。
   - 要比較「記憶體＋輪替式 refresh token」與其他做法的 XSS 風險。
   - 要說明輪替與重用偵測。
5. **撤銷**：使用者登出、刪除帳號、懷疑外洩時如何讓 refresh token 失效；是否需要資料表（例如 RefreshTokens，存雜湊）。
6. **登出**：本站登出與外部提供者登出的差別；前端要清除哪些狀態。
7. **帳號連結**：同一人用 GitHub 與 Microsoft 登入時，是否、以及如何連結成同一個帳號。
   - **不得只憑相同 email 自動合併**，因為 email 可能未驗證或被重用。
   - 要說明連結時需要的再次驗證。
8. **CSRF／CORS／CSP**：API 的 CORS 只允許 `https://whitetine.github.io`；前端的 Content-Security-Policy；任何使用 Cookie 的端點都要有 CSRF 防護。
9. **資料最小化**：只存外部提供者的穩定使用者 ID 與顯示名稱；email 是否需要；隱私說明與刪除帳號流程。這部分與 phase5.1c-schema-proposal.md 的 UserProfiles 對齊。
10. **費用與限制**：GitHub OAuth App 與 Microsoft Entra 應用程式註冊都免費。確認不需要付費方案（例如 Entra External ID 超過免費額度、Key Vault 的交易量）。

## 3. 審查交付物（之後的階段）

- 時序圖：登入、更新、登出、帳號連結。
- 威脅模型：Token 竊取、重放、CSRF、開放式重新導向、帳號接管。
- 選定方案與替代方案比較，附 Microsoft Learn 與 GitHub 文件的出處。
- 對應的資料表變更與 Migration（依 IL-D2，與第一個會員功能一起套用）。
- 測試計畫：整合測試、失敗路徑（過期、撤銷、重用偵測）。

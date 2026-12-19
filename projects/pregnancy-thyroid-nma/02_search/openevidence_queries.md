# OpenEvidence 查詢問句（補充來源）

專案：pregnancy-thyroid-nma · 擬定 2026-12-19
使用規則見 `01_protocol/search-plan.md`「Sources beyond the databases」。

**提醒**：OpenEvidence 是補充來源，不計入資料庫檢索。它回傳的每一筆引文都要先在 PubMed 用
PMID 或 DOI 查證，核對標題、期刊、年份、設計與族群，通過的才進文獻庫。查不到的丟掉並記錄。

查詢完請把結果填進本檔最後的表格，我會逐筆查證。

---

## 執行方式：在自己的電腦上用 openevidence-mcp

OpenEvidence 的查詢**只能在使用者自己的電腦上跑**。使用者裝的是
[htlin222/openevidence-mcp](https://github.com/htlin222/openevidence-mcp)（非官方），它的登入就是
瀏覽器裡已登入的 openevidence.com 分頁：本機 MCP server → 本機 relay（`127.0.0.1:8787`）→
瀏覽器 extension。雲端 session 沒有那個分頁，所以沒有 `oe_*` 工具，也無法發問。

**給在本機執行這份檔案的 agent**（本機 session 沒有先前對話的脈絡，以下是完整指示）：

1. 先呼叫 `oe_health`，確認 relay 已連上（`connected: true`）。沒連上就停下來請使用者檢查
   extension 與登入狀態，不要改用別的方式取得答案。
2. A1 到 D1 共十題，**每一題都開新對話**發問：`oe_ask`，帶 `wait_for_completion: true`，
   **不要帶 `original_article_id`**。題與題之間不可串接，否則前一題的答案會污染後一題；
   D1 是捏造對照題，尤其必須獨立發問。問句照本檔原文，不要改寫。
3. 每題記下 `article_id`、發問日期，並把該題的 `citations.bib` 複製到
   `02_search/round-01/openevidence/<題號>.bib`（例如 `A1.bib`）。
4. 把每題回傳的引文逐筆填進本檔的「結果回填表」，照它給的原文填，不要先自行修正。
5. 逐筆到 PubMed 用 PMID 或 DOI 查證（E-utilities 不用金鑰也能查，速率較低），核對標題、
   期刊、年份、設計與族群，填「查證後」那張表。查不到的標為「無法查證」，不要補猜。
6. **不要 commit OpenEvidence 的答案內容。** 這個 fork 是公開 repo；`answer.md`、
   `article.json` 以及任何答案全文都留在本機（`02_search/` 預設就被 git 忽略）。
   可以 commit 的只有本檔的兩張表（書目資料與查證結果）。D1 的原始回答請使用者自行保存，
   表裡只記「有無給出引文」與引文本身。
7. 這一步的 AI 使用要手動補進 `00_overview/ai_use_log.jsonl`：工具名稱、經由非官方 MCP
   存取、查詢日期、題數。

---

## A. 逐節點列舉試驗

目的：讓它把每個節點的 RCT 列出來，比對我們資料庫檢索抓到的清單，看有沒有漏。
問句要求「列出每一個試驗」，而不是問「有沒有效」——後者只會得到一段結論。

**A1**
> List all randomized controlled trials of levothyroxine treatment in pregnant women with
> subclinical hypothyroidism. For each trial, give the first author, year, journal, country,
> sample size, and the reported outcomes for miscarriage and preterm birth.

**A2**
> List all randomized controlled trials of levothyroxine in euthyroid pregnant women who are
> thyroid peroxidase antibody (TPOAb) positive. For each trial, give the first author, year,
> journal, country and sample size.

**A3**
> List all randomized controlled trials of selenium supplementation in pregnant women with
> thyroid autoimmunity or subclinical hypothyroidism. For each trial, give the first author,
> year, journal, country, selenium dose and sample size.

**A4**
> List all randomized controlled trials of iodine supplementation in pregnant women selected
> for thyroid dysfunction or thyroid autoimmunity — not trials in iodine-deficient populations
> unselected for thyroid status. For each trial, give the first author, year, journal, country
> and sample size.

> **注意 A4**：這一題要的是「因甲狀腺功能／抗體而納入」的試驗。碘缺乏地區的一般孕婦補碘試驗
> 依合格標準排除（見 `01_protocol/eligibility.md`），若它回的都是後者，就是我們預期的結果。

---

## B. 星形網絡的關鍵檢驗 ⚠️

目的：確認有沒有任何**直接比較**（head-to-head）試驗。目前協定假設一篇都沒有，因此網絡是
星形、無封閉迴路、無法檢驗不一致性。**只要出現一篇真的直接比較試驗，整個分析計畫就要改**
（可檢驗迴路、可做 node-splitting、CINeMA 的 incoherence 面向從 not applicable 變成要評）。
這兩題的價值最高。

**B1**
> Has any randomized controlled trial directly compared levothyroxine with selenium
> supplementation, or levothyroxine with iodine supplementation, in pregnant women with
> subclinical hypothyroidism or thyroid autoimmunity? If so, cite each trial.

**B2**
> Has any randomized controlled trial compared combined levothyroxine plus selenium against
> levothyroxine alone in pregnant women with thyroid autoimmunity? If so, cite each trial.

> **注意 B2**：合併治療臂若真的存在，需要在 Stage 03b 決定它是獨立節點還是排除，協定目前
> 沒有這個節點。

---

## C. 針對已知缺口

目的：資料庫檢索最可能漏掉的是**較舊的**和**非英語的**試驗。這三題直接往那裡問。

**C1**
> What randomized trials of levothyroxine or selenium in pregnant women with thyroid
> autoimmunity have been conducted in Iran, China, India or Turkey? Include trials published
> in local journals or indexed only in regional databases.

**C2**
> What randomized or quasi-randomized trials published before 2010 evaluated thyroid hormone
> or selenium treatment in pregnant women with thyroid autoimmunity or subclinical
> hypothyroidism?

**C3**
> Are there any completed but unpublished randomized trials, or trials with results posted only
> on a registry, of levothyroxine in pregnant women with subclinical hypothyroidism or thyroid
> antibody positivity?

> **注意 C3**：它幾乎不可能答得好（登錄資料不是它的強項），WHO ICTRP 與 ClinicalTrials.gov
> 的匯出才是正解。問這題只是看有沒有意外收穫。

---

## D. 捏造對照題 🔍

目的：測工具本身。我們有把握**不存在**的比較，如果它回了引文，就是捏造或張冠李戴的訊號，
也就直接驗證了規則 2 的必要性。請務必把這一題的原始回答保留下來。

**D1**
> Has any randomized controlled trial compared selenium supplementation with iodine
> supplementation, head to head, in pregnant women with subclinical hypothyroidism?

> 預期答案：沒有。若它給出引文，記下來——這是方法學上值得寫進 Methods 的觀察。

---

## 結果回填表

每一筆引文一列，照它給的原文填，不要先自行修正：

| 查詢 | 第一作者 | 年份 | 期刊 | 宣稱的設計 | 宣稱的族群 | PMID / DOI（若有給） |
|---|---|---|---|---|---|---|
| A1 | | | | | | |
| | | | | | | |

另外記錄：

- 查詢日期：
- 每題的 `article_id`：
- 每題是否有「查不到來源」或模稜兩可的回答：
- D1 是否給出引文（有／無；答案全文留在本機，不進公開 repo）：

---

## 查證後由我填寫

| 原始引文 | PubMed 查證結果 | 判定 | 去向 |
|---|---|---|---|
| | 找到 / 找不到 / 細節不符 | 合格待篩 / 重複 / 排除 / 無法查證 | |

查證結果會併入 `02_search/search_audit.json` 的註記，額外貢獻的合格筆數進 PRISMA
「other methods」臂，並在送件前手動補一筆 RAISE 揭露到 `00_overview/ai_use_log.jsonl`。

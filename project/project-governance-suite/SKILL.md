---
name: project-governance-suite
description: "專案治理三核心 Router 聚合套件，借鏡 Lauren Tan（@poteto / pstack）理念整合設計原則（/design-principles）、專案目標（/project-goals）與實證調研（/empirical-research）。用於將過去拍板的兩難取捨沉澱為可執行決策規則（當 X 與 Y 衝突時選 X 因為 Z）、定義子系統量化達標指標與現階段明確排除範圍（Non-goals），以及在正式開發前以最小成本原型或腳本驗證關鍵假設並回寫前兩份文件。當使用者提到土豆姐三核心 Skill、poteto、pstack、建立設計原則、訂定專案目標與量化驗收尺子、評估新想法值不值得做、實證調研或避免 AI 每次重複問人時觸發。"
---

# Project Governance Suite（專案治理三核心套件）

本套件將 Lauren Tan（`@poteto` / `pstack`）提出的三個核心 Skill 整合為單一 Router 聚合套件，把「**兩難取捨規則 → 量化達標尺子 → 最小成本實證驗證並回寫**」串成專案自治閉環，降低 AI 在開發途中反覆追問與過度設計的成本。

## 核心理念與三大守則

1. **先減法再加法（Subtract Before You Add）**：新增原則、指標或抽象前，先清掉過時規則與死路，避免文件與上下文不斷膨脹。
2. **硬約束優於軟規則**：文字提醒容易被忽略；只要同一條設計原則被違反超過兩次，就應升格為型別約束、Schema、Linter 或自動化測試（讓非法狀態無法被表示）。
3. **用實證證據取代口頭猜測**：未經驗證的程式碼產量不是目標。判斷方案優劣與任務是否達標，一律以可重跑的腳本、數據或真實原型對照為準。

## 三支柱導覽（Router Table）

請依目前要回答的核心問題，載入對應的子指南（均位於 `references/`）：

| 支柱 | 回答的核心問題 | 適用情境 | 詳細指南與範本 |
|---|---|---|---|
| **1. 設計原則（`/design-principles`）** | 遇到兩難取捨時選哪一個？ | 將過去拍板經驗沉澱成「當 X 與 Y 衝突時選 X，因為 Z」的可執行規則，減少 AI 每次停下來問人 | [`references/design-principles.md`](./references/design-principles.md) |
| **2. 專案目標（`/project-goals`）** | 做到什麼程度才算夠好？哪些事現在不做？ | 定義北極星總目標、各子系統量化達標數字（底線／目標／量測指令）與明確排除範圍（Non-goals） | [`references/project-goals.md`](./references/project-goals.md) |
| **3. 實證調研（`/empirical-research`）** | 這個新需求或想法值不值得做？ | 正式開發前先對照前兩份文件，拆出最致命假設，搭最小成本原型或跑腳本驗證並回寫結論 | [`references/empirical-research.md`](./references/empirical-research.md) |

## 快速決策樹

1. **開發途中遇到架構、效能、可讀性或相容性的兩難選擇，不知道該選哪邊？**
   讀 [`references/design-principles.md`](./references/design-principles.md)，套用「衝突選擇句式」查既有原則；若尚未拍板，拍板後立即沉澱成新條目。
2. **不確定功能做到什麼程度算完成、或 AI 一直擅自加料／過度設計？**
   讀 [`references/project-goals.md`](./references/project-goals.md)，以子系統量化指標檢查是否達標，並對照 Non-goals 截斷超範圍工作。
3. **出現新點子、新套件評估或高成本重構提案，猶豫要不要正式開寫？**
   讀 [`references/empirical-research.md`](./references/empirical-research.md)，用五步實證閉環跑出 Go / Pivot / Kill 證據再決定。
4. **剛啟動新專案，想一次建立完整治理骨架？**
   依序用三份指南內的範本建立 `docs/governance/DESIGN_PRINCIPLES.md`、`docs/governance/PROJECT_GOALS.md` 與 `docs/governance/EMPIRICAL_LOG.md`，每份先寫 3～5 條最關鍵項目即可，隨實證持續迭代。

## 與既有專案文件的分工邊界

導入本套件時，務必與既有工作區文件維持清楚職責，避免規則重疊或互打：

| 檔案 | 負責內容 | 更新頻率 |
|---|---|---|
| `AGENTS.md` | 作業規範、環境限制、編碼與安全紅線（給 Agent 的操作手冊） | 低（只在外部環境或流程改變時調整） |
| `SPEC.md` / `SPEC_v*.md` | 單一版本的功能規格、輸入輸出與使用流程 | 隨版本定案建立 |
| `PROGRESS.md` | 當前進度、待辦、已查證發現與跨對話交接 | 每次任務收尾更新 |
| `docs/governance/DESIGN_PRINCIPLES.md` | **跨版本的兩難取捨規則**（發生衝突時選什麼、為什麼） | 每次拍板重大取捨或升格硬約束時更新 |
| `docs/governance/PROJECT_GOALS.md` | **跨版本的量化達標尺子與 Non-goals**（做到什麼程度才夠好） | 隨里程碑或實證結果修正指標時更新 |
| `docs/governance/EMPIRICAL_LOG.md` | **單次最小成本驗證紀錄**（假設、實驗數據、Go/Pivot/Kill 與回寫位置） | 每次評估高風險或新想法時新增 |

> **路徑彈性**：小型專案若沒有 `docs/governance/` 子目錄，也可將三份文件精簡合併或置於 `docs/` 下，只要保持職責分離並讓 `AGENTS.md` 指路即可。

## 三支柱回寫閉環 SOP

當新需求或技術提案進入專案時，照以下五步執行閉環：

1. **先讀兩把尺**：讀取專案的 `DESIGN_PRINCIPLES.md` 與 `PROJECT_GOALS.md`。若提案直接違反原則或落在 Non-goals，先停下確認是否真的值得破例。
2. **定位關鍵假設**：從 [`references/empirical-research.md`](./references/empirical-research.md) 拆出 1～3 個最容易讓方案失敗的假設與明確停損／通過門檻。
3. **最小成本實證**：用拋棄式腳本、真實樣本或並排原型驗證關鍵假設，保留可重現的輸出證據。
4. **做出判定**：依實測數據標記 `Go`（正式開發）、`Pivot`（調整做法後重測）或 `Kill`（放棄並記下原因）。
5. **回寫與減法收尾**：
   - 拍板的新取捨 → 寫入 `DESIGN_PRINCIPLES.md`（重複犯錯者同步改寫為測試或 Lint）。
   - 修正後的指標上限或新增的排除項 → 寫入 `PROJECT_GOALS.md`。
   - 清除無用的拋棄式實驗暫存檔，維持倉庫乾淨。

## 輸出與驗證原則

- 任何新建立或修改的原則，必須明確寫出衝突雙方（`X` vs `Y`）、明確選擇與原因（`Z`），禁止空泛口號。
- 任何子系統目標，必須包含可重跑的量測指令或客觀數字門檻；未實際執行量測的指標，回報時須明確標註「未實測」。
- 實證紀錄須清楚區分「實測數據」、「一手原始碼／文件查證」與「推測判斷」。

---
name: deep-research
description: Conduct deep, multi-agent research on complex topics by spawning parallel subagents that independently search, verify primary sources, and synthesize cited reports. Use for broad surveys, multi-angle investigations, or exhaustive comparisons. Do not use for simple factual lookups.
license: Apache-2.0
metadata:
  author: Google Gemini
  origin: google-gemini/demolab
  version: "1.0.0"
---

# Deep Research（多代理平行深度研究）

扮演首席研究員，協調多個平行的子代理（subagents）獨立調查複雜主題，驗證一手來源後彙整為附帶引用的精準報告。

## 五步工作流

1. **先釐清範圍與地圖（Orient first）**：僅在需求確實模糊時向使用者釐清。若主題陌生，先做 1 次快速搜尋掌握全貌。
   - 狹隘或單一事實查詢：直接回答，或最多派 2 個子代理。
   - 廣泛複雜主題：拆解成 **3–5 個互不重疊的子問題**（若為較慢或高思考模型，上限 **2–3 個**）。
2. **平行派發調查（Gather in parallel）**：同時啟動多個 `research` 子代理（若需完整讀取即時網頁或登入後頁面，改用 `browser` 子代理）。若當前環境無子代理工具，則直接依序執行各搜尋軌。
   - 賦予每個子代理明確且不重疊的切入角度、時間範圍與來源範圍。
   - 每條調查軌設定上限：**8–12 次網頁搜尋或工具步驟**。
3. **堅持一手證據（Keep evidence primary）**：要求子代理**向一手來源查證**，不可只看搜尋摘要片段（snippet）。關鍵數據須附上原文引述或原始輸出；若觸及搜尋預算仍有缺口，請子代理直接回報「已查證部分＋尚缺項目」，切勿無限迴圈重搜。
4. **補齊缺口並防範拖延卡死（Resolve gaps and avoid straggler stalls）**：結果陸續回來時即刻閱讀。
   - 若多數子代理已完成而單一軌停滯卡死，取消停滯軌並繼續前進。
   - 僅在仍有關鍵缺口時執行 **1 次**針對性補查。
   - 僅在高風險或高度依賴數據的報告中，另派 1 個全新的獨立驗證子代理覆核。
5. **彙整與交付（Synthesize）**：
   - 有 Artifact 目錄時寫入完整報告檔（對話回覆只放短指標與關鍵決策）；無 Artifact 目錄或 headless 執行時直接回覆。
   - 語言與使用者一致、表達精煉清楚，必備：**2 句話頂部核心摘要（top-line summary）**、**內文可點擊引用連結**，以及當來源矛盾或資料缺失時的 **「未解分歧／待查缺口（Unresolved）」** 區塊。

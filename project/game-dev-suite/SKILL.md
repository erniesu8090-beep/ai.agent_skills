---
name: game-dev-suite
description: 通用遊戲開發八合一路由套件（引擎無關），涵蓋遊戲音訊設計、遊戲 AI 與尋路、打擊感／Game Feel、遊戲 UI/UX、輸入緩衝與無障礙、效能最佳化預算、存檔版本遷移與著色器效果。在設計、實作或調校任何遊戲系統時載入。
---

# Game Dev Suite（通用遊戲開發八合一套件）

本套件將 8 個跨引擎遊戲開發技能整併為單一 Router 入口，平常僅載入本路由表，實際需要哪一塊再按需讀取 `references/` 內的指南。

> 搭配建議：若專案使用 Godot 4.7 引擎，請併開 `project/godot-suite` 取得引擎專屬 API 與腳本工具。

## 8 主題路由表

| 主題 | 何時載入 | 主要指南 | 進階參考 |
| :--- | :--- | :--- | :--- |
| **音訊設計（Audio Design）** | 動態配樂、分層混音、空間音效、音效疲勞控制 | [`references/audio-design.md`](./references/audio-design.md) | [`adaptive-music.md`](./references/adaptive-music.md) |
| **遊戲 AI（Game AI）** | 行為樹、狀態機、效用 AI、群體行為與尋路 | [`references/game-ai.md`](./references/game-ai.md) | [`behavior-trees.md`](./references/behavior-trees.md)、[`pathfinding.md`](./references/pathfinding.md) |
| **打擊感（Game Feel）** | 頓幀（Hitstop）、震屏、緩衝回饋、操作手感調校 | [`references/game-feel.md`](./references/game-feel.md) | [`feedback-recipes.md`](./references/feedback-recipes.md) |
| **遊戲 UI/UX** | HUD 排版、選單流程、資訊層級、可讀性與無障礙 | [`references/game-ui-ux.md`](./references/game-ui-ux.md) | [`layout-and-flow.md`](./references/layout-and-flow.md) |
| **輸入系統（Input）** | 輸入映射、緩衝（Input Buffering）、多裝置與輔助功能 | [`references/input-systems.md`](./references/input-systems.md) | [`buffering-and-accessibility.md`](./references/buffering-and-accessibility.md) |
| **效能最佳化** | 影格率預算、Profiler 分析、Draw Call／GC 控制 | [`references/performance-optimization.md`](./references/performance-optimization.md) | [`profiling-and-budgets.md`](./references/profiling-and-budgets.md) |
| **存檔系統（Save）** | 序列化格式、防損毀寫入、版本相容與遷移 | [`references/save-systems.md`](./references/save-systems.md) | [`versioning-and-migration.md`](./references/versioning-and-migration.md) |
| **著色器設計（Shaders）** | 溶解、描邊、水面、後處理與視覺特效原理 | [`references/shader-programming.md`](./references/shader-programming.md) | [`effects.md`](./references/effects.md) |

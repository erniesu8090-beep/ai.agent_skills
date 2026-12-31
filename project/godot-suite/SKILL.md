---
name: godot-suite
description: Godot 4.7 全功能開發十六合一路由套件（2D/3D、GDScript、C#、場景與節點、訊號與群組、物理、動畫、音訊、UI Control、TileMap、Shader、多人連線、匯出、資源與無頭測試），並內建專案結構檢查腳本 check_godot_project.py。在開發、架構、除錯、測試或匯出任何 Godot 專案時載入。
---

# Godot 4.7 Suite（十六合一開發路由套件）

本套件將 16 個 Godot 4.7 開發技能整併為單一 Router 入口，避免啟用過多分散技能佔用 Context。**請先從下表依當前任務挑出對應的指南，按需讀取 `references/` 內的檔案。**

> 搭配建議：若同時需要跨引擎的遊戲設計原則（打擊感、AI 行為樹、效能預算、存檔遷移等），可併開 `project/game-dev-suite`。

## 16 主題路由表

| 主題 | 何時載入 | 主要指南 | 進階參考 |
| :--- | :--- | :--- | :--- |
| **GDScript 核心語法** | 撰寫 `.gd`、靜態型別、註解、`@export`／`@onready` | [`references/gdscript.md`](./references/gdscript.md) | [`annotations-and-typing.md`](./references/annotations-and-typing.md) |
| **C# (.NET) 整合** | 使用 C# 腳本、跨語言 Godot 互操作與專案設定 | [`references/csharp.md`](./references/csharp.md) | [`csharp-setup-and-interop.md`](./references/csharp-setup-and-interop.md) |
| **節點與場景樹** | 設計 `.tscn` 樹狀結構、動態實例化、`project.godot` 健檢 | [`references/nodes-scenes.md`](./references/nodes-scenes.md) | [`tree-and-instancing.md`](./references/tree-and-instancing.md) |
| **訊號與群組** | 解耦通訊、`Signal` 連接、`Group` 批次呼叫 | [`references/signals-groups.md`](./references/signals-groups.md) | [`signal-patterns.md`](./references/signal-patterns.md) |
| **資源（Resource）** | 自訂 `Resource` 資料模型、快取、重複實例安全 | [`references/resources.md`](./references/resources.md) | [`resource-patterns.md`](./references/resource-patterns.md) |
| **2D 移動與控制** | `CharacterBody2D`、跳躍、土狼時間、斜坡與相機 | [`references/2d-movement.md`](./references/2d-movement.md) | [`controller-recipes.md`](./references/controller-recipes.md) |
| **TileMap / TileSet** | `TileMapLayer`、自動地形（Terrains）、碰撞圖層 | [`references/tilemap.md`](./references/tilemap.md) | [`tileset-and-terrains.md`](./references/tileset-and-terrains.md) |
| **3D 場景與環境** | `Node3D`、燈光、`WorldEnvironment`、材質與相機 | [`references/3d-essentials.md`](./references/3d-essentials.md) | [`scene-and-environment.md`](./references/scene-and-environment.md) |
| **物理與查詢** | 剛體／區域偵測、Raycast、碰撞層與遮罩 | [`references/physics.md`](./references/physics.md) | [`bodies-and-queries.md`](./references/bodies-and-queries.md) |
| **動畫與補間** | `AnimationPlayer`、`AnimationTree`、`Tween` 狀態機 | [`references/animation.md`](./references/animation.md) | [`animation-tree-and-tween.md`](./references/animation-tree-and-tween.md) |
| **UI Control 介面** | 容器排版、`Theme` 主題化、Anchors 與焦點導覽 | [`references/ui-control.md`](./references/ui-control.md) | [`layout-and-theming.md`](./references/layout-and-theming.md) |
| **音訊與 Bus** | `AudioStreamPlayer`、混音 Bus、效果器與音量控制 | [`references/audio.md`](./references/audio.md) | [`buses-and-effects.md`](./references/buses-and-effects.md) |
| **Godot Shader** | 撰寫 `.gdshader`、CanvasItem／Spatial 著色器 | [`references/shaders.md`](./references/shaders.md) | [`shading-language.md`](./references/shading-language.md) |
| **多人連線** | `MultiplayerAPI`、RPC、`MultiplayerSynchronizer` | [`references/multiplayer.md`](./references/multiplayer.md) | [`replication-and-rpc.md`](./references/replication-and-rpc.md) |
| **匯出與 CLI** | `export_presets.cfg`、Web/PC/行動平台命令列匯出 | [`references/export.md`](./references/export.md) | [`presets-and-cli.md`](./references/presets-and-cli.md) |
| **無頭自動化測試** | `godot --headless` 執行 GDScript 單元／整合測試 | [`references/gdscript-headless-testing.md`](./references/gdscript-headless-testing.md) | — |

## 內建工具腳本

- `scripts/check_godot_project.py`：唯讀檢查 Godot 專案結構與常見設定問題。
  ```bash
  python scripts/check_godot_project.py <Godot專案路徑>
  ```

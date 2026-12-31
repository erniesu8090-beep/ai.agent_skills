---
name: deploy-nas
description: "公司內網 NAS 容器部署（Synology Container Manager / QNAP / Docker）、PORT_REGISTRY.md 領號與雙向防火牆「反向中繼快遞模式」範本技能。當使用者提到「NAS 部署」、「deploy_nas」、「Container Manager」、「docker-compose.yml」、「Dockerfile 中文字型」、「WebSync 網頁發布設定」、「PORT_REGISTRY」或「反向中繼／Proxy Relay Worker」時務必載入並執行。"
---

# Deploy NAS（內網 NAS 容器部署與反向中繼範本）

本技能提供公司業務專案部署至內網 NAS Docker 的標準範本檔案（Python 3.13 + UTC+8 台灣時區 + Noto Sans CJK 思源黑體）與 WebSync 發布／反向中繼架構指南。

## 執行流程

### 1. 領取 Port 並複製標準 NAS 部署資產檔
開新專案前，請先查詢 NAS 根目錄的 `PORT_REGISTRY.md` 領取下一個可用 Port（正式區 `8080~8099`，同事測試／共用區 `18080` 起編；容器內統一監聽 `8080`），完成登記後再將本技能 `assets/` 目錄下的範本複製到目標專案（依實際專案需求調整名稱、Port 與掛載目錄）：
- `assets/Dockerfile` → `<專案>/deploy/nas/Dockerfile`
- `assets/docker-compose.yml` → `<專案>/deploy/nas/docker-compose.yml`
- `assets/env.nas.example` → `<專案>/deploy/nas/env.nas.example`
- `assets/.dockerignore` → `<專案>/.dockerignore`

> 若專案程式碼採用 `src/` 而非 `core/`，請同步調整 `docker-compose.yml` 的 `volumes` 掛載路徑。

### 2. 套用 WebSync 發布保護與 NAS 操作流程
詳細設定步驟（`WebSync_GUI.targets.json` 的 `ExcludeDirs`、`ExcludeFiles`、`ProtectFiles`、`RemindPatterns` 與 Synology Container Manager 建置／重啟順序）請參閱：
- [`references/README.md`](./references/README.md)

### 3. 處理雙向防火牆隔離（選用）
若 NAS 無法直連核心系統、僅管制機具白名單且管制機禁止入站連線，請採用「管制機背景 Worker 主動 Outbound 輪詢領取任務」的反向中繼架構，詳細設計與啟動腳本規範參閱：
- [`references/REVERSE_RELAY_GUIDE.md`](./references/REVERSE_RELAY_GUIDE.md)

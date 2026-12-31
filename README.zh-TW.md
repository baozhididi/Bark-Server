<p align="center">
  <img src="assets/icon.png" width="128" alt="Bark Server">
</p>

<h1 align="center">Bark Server</h1>

<p align="center">飛牛 fnOS 原生應用 Bark Server · 推送伺服器 + 自託管管理面板，裝完即用，不依賴 Docker</p>

<p align="center">
  <img src="https://img.shields.io/badge/fnOS-App-0ea5e9?style=flat-square" alt="fnOS">
  <img src="https://img.shields.io/badge/platform-x86__64%20%7C%20ARM64-22c55e?style=flat-square" alt="platform">
  <img src="https://img.shields.io/badge/version-1.0.2-34d399?style=flat-square" alt="version">
  <img src="https://img.shields.io/badge/runtime-native%20process-8b5cf6?style=flat-square" alt="runtime">
</p>

<p align="center">
  <a href="README.md">简体中文</a> · <a href="README.en.md">English</a> · <b>繁體中文</b> · <a href="README.ja.md">日本語</a>
</p>

## 這是什麼

[Bark](https://github.com/Finb/Bark) 是一款 iOS 推送通知工具：手機安裝 Bark App，填入伺服器位址與金鑰，之後任何腳本都能用一行 HTTP 請求把通知推到你的 iPhone。

本專案把這個伺服器做成 fnOS 的應用形態：

- **原生行程**：bark-server 直接跑在 NAS 上，沒有 Docker 層，開機隨應用自動啟動
- **內建面板**：裝置、金鑰、推送、日誌都在網頁裡點，不用 SSH 改設定
- **精靈安裝**：安裝時填埠號、設定管理面板密碼、可選公網網域，裝完就能掃碼連手機

## 功能特色

**裝置管理**
- 依裝置（token）彙整顯示，同一個裝置的多個 key 自動歸在一起
- 裝置改名（本機別名，不動 bark.db 裡的 token）
- 資源回收筒：手機端刪除金鑰後進入已刪除清單，可一鍵清空（真的刪除記錄）
- 點「N 個 key」彈出視窗看完整金鑰，依註冊時間倒序，點一下即複製
- 顯示每個金鑰的註冊時間（`YYYY.MM.DD HH:MM`）

**測試推送**
- 勾選裝置即可發送測試通知，支援標題、內文、群組、圖示、聲音、跳轉 URL
- 按鈕文字跟著選擇變化：單台「發送」、多台「發送到 N 台裝置」、全選「發送全部裝置」
- 即時預覽通知樣式（iOS 風格）

**掃碼新增伺服器**
- 面板頂部的 QR Code 按鈕，彈出目前伺服器位址的 QR Code，Bark App 掃一下就能連上
- 支援多個網域：精靈裡用英文逗號隔開填多個，QR Code 頁面出現 `1` `2` `3` 編號按鈕，選中的綠色高亮，下面的位址跟著切換
- 只有一個位址時不顯示編號按鈕

**請求日誌**
- 直接讀 bark-server 日誌檔，顯示最近的推送／註冊請求（時間、方法、狀態、耗時、路由、參數）

**其他**
- 首次進入推薦搭配 Image Server（推送圖庫），關閉後收進頂欄圖示，可隨時點開
- 日間 / 夜間 / 自動 三態主題
- 行動裝置自適應
- 安裝精靈：埠號 + 管理面板密碼 + 可選 Cloudflare Tunnel 網域（留空走區網位址）+ IPv6 監聽開關（預設關閉）
- 管理面板登入保護：面板頁面與介面都需要先輸入密碼；密碼保存在應用資料目錄

## 架構

```
Bark App (iPhone)
      │  HTTPS  (Cloudflare Tunnel / 區網)
      ▼
fnOS 應用 Bark Server
┌───────────────────────────────────────────────┐
│  cmd/main  啟動/停止 bark-server + 面板        │
│                                               │
│  app/bin/bark-server  ← 監聽 28080 (可改)      │
│        │  bark.db (bbolt)   bark.log          │
│        ▼                                      │
│  app/panel/server.py  ← 監聽 28081 (可改)      │
│        ├─ 讀 bark.db（唯讀解析）               │
│        ├─ 讀 bark.log                          │
│        └─ 呼叫本機 /push 發測試通知             │
└───────────────────────────────────────────────┘
```

## 目錄結構

```
.
├── x86/                    # x86_64 原始碼（manifest + cmd + wizard + app + 圖示）
├── arm/                    # ARM64 原始碼（與 x86 同步，僅 platform 與二進位檔不同）
├── preflight.sh            # 建置前自我檢查腳本
├── assets/                 # README 用圖
├── CHANGELOG.md
├── README.md
└── README.en.md
```

單一架構目錄（`x86/` 或 `arm/`）：

```
x86/
├── manifest                # fnOS 應用清單（版本、埠號、維護者）
├── ICON.PNG / ICON_256.PNG # 桌面圖示（64 / 256，圓角透明 PNG）
├── cmd/                    # 生命週期腳本：start/stop/status、install/upgrade/config 回呼
├── wizard/                 # 安裝 / 設定 / 升級 精靈
├── config/                 # 權限與資源設定
└── app/
    ├── bin/bark-server     # 上游 Finb/bark-server 二進位檔
    ├── panel/              # 管理面板（Python 標準函式庫 HTTP 服務 + 單頁 UI）
    └── ui/                 # 桌面 UI 資源
```

## 安裝

**應用中心**：上架後直接搜尋「Bark Server」安裝。

**手動安裝**：先從 [Releases](https://github.com/baozhididi/Bark-Server/releases) 下載對應架構的 `.fpk`。

1. 在 fnOS 應用中心 → 手動安裝，選擇下載好的 `.fpk`
2. 精靈填埠號（預設 `28080` 推送 / `28081` 面板）、設定管理面板密碼、填寫可選的公網網域；需要時開啟 IPv6 監聽（預設關閉）
3. 裝完開啟面板，點頂部 QR Code，用 Bark App 掃碼

## 設定

| 項目 | 預設 | 說明 |
| --- | --- | --- |
| Bark 推送埠號 | 28080 | 手機 App 與推送請求存取的埠號 |
| 管理面板埠號 | 28081 | 瀏覽器開啟面板的埠號 |
| 管理面板密碼 | 安裝時設定 | 登入面板與呼叫管理介面都需要密碼 |
| 公網網域 | 空 | 用於產生掃碼位址；多個用英文逗號隔開；留空用區網位址 |
| IPv6 監聽 | 關閉 | 關閉時推送服務只監聽 IPv4；開啟後同時監聽 IPv6 |

改埠號 / IPv6 監聽：在 fnOS 應用設定裡重新走一遍精靈（`wizard/config`）。
改密碼：登入面板後，點選右上角的「修改存取密碼」（鑰匙圖示）即可修改，修改後需重新登入。
改網域：同上，或在面板 QR Code 視窗裡直接改。

## 開發與建置

```bash
# 1. 複製一個架構目錄到暫存目錄，在副本裡改，不要直接改基準
cp -a x86 /tmp/bark-build

# 2. 自我檢查（必須通過）
./preflight.sh /tmp/bark-build

# 3. 簽章打包
cd /tmp/bark-build && fnpack build

# 4. 移除舊版 → 安裝新版 → 開啟面板驗證
```

`preflight.sh` 檢查：`__pycache__` / `.pyc`、執行資料（`bark.db`、`settings.json`、`public_domain.conf`、日誌等）、殘留註解，以及 IP / 信箱 / token 類敏感字串。

## 執行期資料

都在應用的 `TRIM_PKGVAR` 目錄（`/vol1/@appdata/com.bark.server/`）：

| 檔案 | 用途 |
| --- | --- |
| `bark.db` | bark-server 的 bbolt 資料庫（裝置 + 金鑰） |
| `bark.log` | bark-server 執行日誌 |
| `panel.log` | 面板日誌 |
| `settings.json` | 面板儲存的公網位址（`public_url` / `public_urls`） |
| `ports.conf` | 儲存的埠號 |
| `aliases.json` | 裝置別名 |
| `promo_seen` | 推薦視窗是否看過 |
| `panel_password.conf` | 管理面板密碼（權限 600） |
| `ipv6.conf` | 保存的 IPv6 監聽開關 |

## 更新日誌

見 [CHANGELOG.md](CHANGELOG.md)。

## 致謝

- [Finb/bark-server](https://github.com/Finb/bark-server)：伺服器
- [Finb/Bark](https://github.com/Finb/Bark)：iOS 用戶端
- [node-qrcode](https://github.com/soldair/node-qrcode)：QR Code 產生（面板內建）
- fnOS 應用中心提供的 FPK 規範與打包工具

## 相關

- Image Server：推送圖庫（面板內推薦搭配使用）

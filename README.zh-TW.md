<p align="center">
  <img src="assets/icon.png" width="128" alt="Bark Server">
</p>

<h1 align="center">Bark Server</h1>

<p align="center">飛牛 fnOS 原生應用 Bark Server · 推送伺服器 + 自託管管理面板，裝完即用，不依賴 Docker</p>

<p align="center">
  <img src="https://img.shields.io/badge/fnOS-App-0ea5e9?style=flat-square" alt="fnOS">
  <img src="https://img.shields.io/badge/platform-x86__64%20%7C%20ARM64-22c55e?style=flat-square" alt="platform">
  <img src="https://img.shields.io/badge/version-1.0.3-34d399?style=flat-square" alt="version">
  <img src="https://img.shields.io/badge/runtime-native%20process-8b5cf6?style=flat-square" alt="runtime">
</p>

<p align="center">
  <a href="README.md">简体中文</a> · <a href="README.en.md">English</a> · <b>繁體中文</b> · <a href="README.ja.md">日本語</a>
</p>

## 這是什麼

[Bark](https://github.com/Finb/Bark) 是一款 iOS 推送通知工具：手機安裝 Bark App，填入伺服器位址與金鑰，之後任何腳本都能用一行 HTTP 請求把通知推到你的 iPhone。本專案把 Bark 伺服器做成 fnOS 的原生應用形態：

- **原生行程**：內建上游 Finb/bark-server `v2.4.1`（x86 純靜態、`GOAMD64=v1`；ARM64 使用對應架構建置），直接跑在 NAS 上，沒有 Docker 層，開機隨應用自啟
- **自託管面板**：裝置、金鑰、測試推送、請求日誌全在網頁裡操作，不用 SSH 改設定
- **掃碼即用**：面板頂部 QR Code 按鈕，Bark App 掃一下就能新增伺服器；支援多個公網網域切換
- **安全登入**：管理面板頁面與介面都需要存取密碼，支援在設定頁修改密碼
- **MCP 接入**：內建面板 MCP 服務（Streamable HTTP + 存取權杖），可讓 Claude、OpenCode、Cherry Studio 等 Agent 查詢裝置、發送推送與查看日誌；同時支援 Bark 原生 `/mcp` 介面

## 介面預覽

> 介面預覽使用虛構的示範資料（網域、裝置名稱、金鑰與日誌均為範例）。
| 桌面端 | 平板端 | 手機端 |
| --- | --- | --- |
| ![桌面端 1](assets/screenshot-desktop-1.jpg) | ![平板端 1](assets/screenshot-tablet-1.jpg) | ![手機端 1](assets/screenshot-mobile-1.jpg) |
| ![桌面端 2](assets/screenshot-desktop-2.jpg) | ![平板端 2](assets/screenshot-tablet-2.jpg) | ![手機端 2](assets/screenshot-mobile-2.jpg) |
| ![桌面端 3](assets/screenshot-desktop-3.jpg) | ![平板端 3](assets/screenshot-tablet-3.jpg) | ![手機端 3](assets/screenshot-mobile-3.jpg) |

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

- 直接讀取 bark-server 日誌檔，顯示最近的推送 / 註冊請求（時間、方法、狀態、耗時、路由、參數）

**設定與安全**

- 管理面板頁面與介面均需登入，未登入存取會跳轉登入頁或回傳 401
- 設定頁支援修改存取密碼與登出；修改後需重新登入
- 登入頁帶應用圖示與品牌資訊
- 日間 / 夜間單按鈕切換主題（預設跟隨系統），行動裝置自適應
- 首次進入推薦搭配 Image Server（推送圖庫），關閉後收進頂欄圖示，可隨時點開

**MCP / Agent 接入**

- 面板 MCP 服務：在設定頁開關並管理存取權杖（隨機產生，可重新產生）；未帶有效權杖回傳 401
- 端點：`http(s)://<面板位址>/app/com-bark-server/mcp`，請求標頭 `Authorization: Bearer <存取權杖>`
- 可用工具：`list_devices`（列出裝置與完整 key）、`send_push`（單一或多台裝置，支援標題、正文、Markdown、圖片、群組、聲音、等級、角標、音量等）、`get_push_logs`、`rename_device`、`get_server_status`
- 傳輸方式：Streamable HTTP 無狀態 JSON 回應，相容 MCP `2024-11-05` / `2025-03-26` / `2025-06-18`
- Bark 原生 MCP：推送埠內建 `/mcp` 與 `/mcp/<device_key>`（僅 `notify` 工具，無需權杖，適合公網網域）；在裝置金鑰視窗點「複製 MCP 位址」即可取得帶 key 的專屬位址
- 範例（OpenCode，位址與權杖在面板「設定 → MCP 服務」複製）：

```json
{
  "mcp": {
    "bark": {
      "type": "remote",
      "url": "http://<NAS-IP>:28081/app/com-bark-server/mcp",
      "headers": { "Authorization": "Bearer <存取權杖>" }
    }
  }
}
```

**安裝精靈**

- 推送埠號（預設 `28080`）、管理面板埠號（預設 `28081`）
- 設定管理面板密碼（僅首次安裝設定，升級時密碼保持不變）
- 可選公網網域（多個用英文逗號隔開；留空走區網位址）
- IPv6 監聽開關（預設關閉）

**應用圖示**

- 應用中心與桌面圖示（`ICON.PNG`、`ICON_256.PNG`、`icon_64.png`、`icon_256.png`）統一為 1024×1024 高清 PNG，桌面端與手機端顯示清晰，修復手機端圖示模糊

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
│        ├─ 呼叫本機 /push 發測試通知            │
│        └─ MCP 服務 /mcp（Bearer 權杖）         │
└───────────────────────────────────────────────┘
```

## 目錄結構

```
.
├── x86/                    # x86_64 原始碼（manifest + cmd + wizard + config + app + 圖示）
├── arm/                    # ARM64 原始碼（與 x86 同步，僅 platform 與二進位不同）
├── assets/                 # README 圖片（icon.png 為 1024×1024 高清應用圖示）
├── fetch-deps.sh           # 下載上游 Finb/bark-server 二進位（x86 / arm）
├── preflight.sh            # 建置前自我檢查腳本
├── CHANGELOG.md
├── README.md               # 简体中文
├── README.en.md            # English
├── README.zh-TW.md         # 繁體中文
└── README.ja.md            # 日本語
```

單一架構目錄（`x86/` 或 `arm/`）：

```
x86/（或 arm/）
├── manifest                # fnOS 應用清單（platform = x86 / arm）
├── ICON.PNG / ICON_256.PNG # 應用圖示（1024×1024 高清）
├── cmd/                    # 生命週期腳本（start / stop / restart / status）
├── wizard/                 # 安裝 / 設定 / 升級精靈
├── config/                 # 權限與資源設定
└── app/
    ├── bin/                # 上游 bark-server 二進位（不隨倉庫提供，見 fetch-deps.sh）
    ├── panel/              # 管理面板（Python 標準函式庫 HTTP 服務 + 單頁 UI）
    └── ui/                 # 桌面入口資源（images/ 圖示同為 1024×1024 高清）
```

## 安裝

**應用中心**：上架後直接搜尋「Bark Server」安裝。

**手動安裝**：從 [Releases](https://github.com/baozhididi/Bark-Server/releases) 下載對應架構的安裝包（`com.bark.server_1.0.3_x86.fpk` 或 `com.bark.server_1.0.3_arm.fpk`），在 fnOS 應用中心 → 手動安裝。

1. 在精靈填寫推送埠號（預設 `28080`）、管理面板埠號（預設 `28081`），設定管理面板密碼，填寫可選的公網網域；需要時開啟 IPv6 監聽（預設關閉）
2. 裝完開啟面板，輸入存取密碼登入
3. 點頂部 QR Code 按鈕，用 Bark App 掃碼新增伺服器

> 管理面板密碼只在首次安裝時設定；升級時密碼保持不變，如需修改請登入面板後在設定頁修改。

## 設定

| 項目 | 預設 | 說明 |
| --- | --- | --- |
| Bark 推送埠號 | 28080 | 手機 App 與推送請求存取的埠號 |
| 管理面板埠號 | 28081 | 瀏覽器存取面板的埠號 |
| 管理面板密碼 | 安裝時設定 | 登入面板與呼叫管理介面都需要密碼；可在設定頁修改 |
| 公網網域 | 空 | 用於產生掃碼位址；多個用英文逗號隔開；留空用區網位址 |
| IPv6 監聽 | 關閉 | 關閉時推送服務只監聽 IPv4；開啟後同時監聽 IPv6 |
| MCP 服務 | 開啟 | 面板 MCP 自帶隨機存取權杖，可在設定頁關閉或重新產生；Bark 原生 `/mcp` 無需權杖 |

修改埠號 / IPv6 監聽：在 fnOS 應用設定裡重新走一遍精靈（`wizard/config`）。
修改密碼：登入面板 → 右上角設定 → 「修改存取密碼」，修改後需重新登入。
修改網域：同上，或在面板 QR Code 視窗裡直接修改。

## 資料位置

| 內容 | 路徑 |
| --- | --- |
| 資料目錄（資料庫、日誌、設定等） | `/vol1/@appdata/com.bark.server/` |
| 程式目錄 | `/vol1/@appcenter/com.bark.server/` |
| 資料庫（裝置與金鑰） | `/vol1/@appdata/com.bark.server/bark.db` |
| 桌面存取入口 | `/app/com-bark-server` |
| 推送埠號 / 面板埠號 | `28080` / `28081`（安裝 / 設定精靈可改） |

資料目錄中的主要檔案：

| 檔案 | 用途 |
| --- | --- |
| `bark.db` | bark-server 的 bbolt 資料庫（裝置 + 金鑰） |
| `bark.log` | bark-server 執行日誌 |
| `panel.log` / `panel.pid` | 面板日誌與行程編號 |
| `settings.json` | 面板儲存的公網位址（`public_url` / `public_urls`） |
| `ports.conf` | 儲存的埠號 |
| `aliases.json` | 裝置別名 |
| `panel_password.conf` | 管理面板密碼（權限 600） |
| `mcp.json` | 面板 MCP 開關與存取權杖（權限 600） |
| `ipv6.conf` | 儲存的 IPv6 監聽開關 |
| `promo_seen` | 推薦視窗是否看過 |

原始碼與倉庫裡不會包含這些資料。

## 開發與建置

倉庫不包含上游 bark-server 二進位，新環境先執行 `fetch-deps.sh` 下載官方發行包（預設 `v2.4.1`）：

```bash
# 1. 下載上游 Finb/bark-server 的 x86 / arm 二進位到 x86/app/bin 與 arm/app/bin
bash fetch-deps.sh          # 可指定版本：bash fetch-deps.sh 2.4.2

# 2. 複製對應架構目錄到暫存工作目錄
cp -a x86 /tmp/bark-build-x86
cp -a arm /tmp/bark-build-arm

# 3. 執行建置前自我檢查
./preflight.sh /tmp/bark-build-x86
./preflight.sh /tmp/bark-build-arm

# 4. 打包（由 fnpack 簽章）
cd /tmp/bark-build-x86 && fnpack build
cd /tmp/bark-build-arm && fnpack build

# 產物命名：com.bark.server_1.0.3_x86.fpk / com.bark.server_1.0.3_arm.fpk
```

同時提供 `x86_64` 與 `ARM64` 兩種架構（`manifest` 中 `platform = x86 / arm`）。`fetch-deps.sh` 預設下載上游 Finb/bark-server `v2.4.1` 官方發行二進位（x86：`bark-server_linux_amd64`，ARM64：`bark-server_linux_armv8`）；發佈包內的 x86 二進位為純靜態、`GOAMD64=v1` 建置，避免在不支援 AVX 的裝置上觸發 Illegal instruction。`preflight.sh` 檢查 `__pycache__` / `.pyc`、執行資料、殘留註解，以及個人資訊詞表（詞表放在倉庫外的 `.private-patterns`，可用 `BARK_PATTERNS_FILE` 指定，不進倉庫），並偵測 IP / 信箱 / token 類敏感字串。

## 更新日誌

見 [CHANGELOG.md](CHANGELOG.md)。

## 致謝與聲明

- [Finb/bark-server](https://github.com/Finb/bark-server)：推送伺服器
- [Finb/Bark](https://github.com/Finb/Bark)：iOS 用戶端
- [node-qrcode](https://github.com/soldair/node-qrcode)：QR Code 產生（面板內建）
- Bark 伺服器、用戶端及相關商標歸各自作者所有；本專案為第三方 fnOS 原生打包與自託管管理面板，與上游作者無隸屬關係
- 專案倉庫：[github.com/baozhididi/Bark-Server](https://github.com/baozhididi/Bark-Server)

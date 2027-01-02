<p align="center">
  <img src="assets/icon.png" width="128" alt="Bark Server">
</p>

<h1 align="center">Bark Server</h1>

<p align="center">飞牛 fnOS 原生应用 Bark Server · 推送服务端 + 自托管管理面板，装完即用，不依赖 Docker</p>

<p align="center">
  <img src="https://img.shields.io/badge/fnOS-App-0ea5e9?style=flat-square" alt="fnOS">
  <img src="https://img.shields.io/badge/platform-x86__64%20%7C%20ARM64-22c55e?style=flat-square" alt="platform">
  <img src="https://img.shields.io/badge/version-1.0.3-34d399?style=flat-square" alt="version">
  <img src="https://img.shields.io/badge/runtime-native%20process-8b5cf6?style=flat-square" alt="runtime">
</p>

<p align="center">
  <b>简体中文</b> · <a href="README.en.md">English</a> · <a href="README.zh-TW.md">繁體中文</a> · <a href="README.ja.md">日本語</a>
</p>

## 这是什么

[Bark](https://github.com/Finb/Bark) 是一个 iOS 推送通知工具：手机装上 Bark App，把服务器地址和密钥填进去，之后任何脚本都能用一条 HTTP 请求把通知推到你的 iPhone。本项目把 Bark 服务端做成了 fnOS 的原生应用形态：

- **原生进程**：内置上游 Finb/bark-server `v2.4.1`（x86 纯静态、`GOAMD64=v1`；ARM64 使用对应架构构建），直接跑在 NAS 上，没有 Docker 层，开机随应用自启
- **自托管面板**：设备、密钥、测试推送、请求日志全在网页里操作，不用 SSH 改配置
- **扫码即用**：面板顶部二维码按钮，Bark App 扫一下就能添加服务器；支持多个公网域名切换
- **安全登录**：管理面板页面和接口都需要访问密码，支持在设置页修改密码
- **MCP 接入**：内置面板 MCP 服务（Streamable HTTP + 访问令牌），可让 Claude、OpenCode、Cherry Studio 等 Agent 查询设备、发送推送与查看日志；也支持 Bark 原生 `/mcp` 接口

## 界面预览

> 界面预览使用虚构的演示数据（域名、设备名、密钥与日志均为示例）。
| 桌面端 | 平板端 | 手机端 |
| --- | --- | --- |
| ![桌面端 1](assets/screenshot-desktop-1.jpg) | ![平板端 1](assets/screenshot-tablet-1.jpg) | ![手机端 1](assets/screenshot-mobile-1.jpg) |
| ![桌面端 2](assets/screenshot-desktop-2.jpg) | ![平板端 2](assets/screenshot-tablet-2.jpg) | ![手机端 2](assets/screenshot-mobile-2.jpg) |
| ![桌面端 3](assets/screenshot-desktop-3.jpg) | ![平板端 3](assets/screenshot-tablet-3.jpg) | ![手机端 3](assets/screenshot-mobile-3.jpg) |

## 功能特性

**设备管理**

- 按设备（token）聚合展示，自动把同一个设备的多个 key 归到一起
- 设备改名（本地别名，不动 bark.db 里的 token）
- 回收站：手机端删除密钥后进入已删除列表，可一键清空（真删记录）
- 点「N 个 key」弹窗查看完整密钥，按注册时间倒序，点一下复制
- 显示每个密钥的注册时间（`YYYY.MM.DD HH:MM`）

**测试推送**

- 勾选设备即可发送测试通知，支持标题、正文、分组、图标、声音、跳转 URL
- 按钮文案跟着选择变化：单台「发送」、多台「发送到 N 台设备」、全选「发送全部设备」
- 实时预览通知样式（iOS 风格）

**扫码添加服务器**

- 面板顶部二维码按钮，弹出当前服务器地址的二维码，Bark App 扫一下就能连上
- 支持多个域名：向导里用英文逗号隔开填多个，二维码页出现 `1` `2` `3` 编号按钮，选中的绿色高亮，下面的地址跟着切换
- 只有一个地址时不显示编号按钮

**请求日志**

- 直接读取 bark-server 日志文件，展示最近的推送 / 注册请求（时间、方法、状态、耗时、路由、参数）

**设置与安全**

- 管理面板页面与接口均需登录，未登录访问跳转登录页或返回 401
- 设置页支持修改访问密码与退出登录；修改后需重新登录
- 登录页带应用图标与品牌信息
- 日间 / 夜间单按钮切换主题（默认跟随系统），移动端自适应
- 首次进入推荐搭配 Image Server（推送图库），关闭后收进顶栏图标，可随时点开

**MCP / Agent 接入**

- 面板 MCP 服务：在设置页开关并管理访问令牌（随机生成，可重新生成）；未带有效令牌返回 401
- 端点：`http(s)://<面板地址>/app/com-bark-server/mcp`，请求头 `Authorization: Bearer <访问令牌>`
- 可用工具：`list_devices`（列出设备与完整 key）、`send_push`（单个或多个设备，支持标题、正文、Markdown、图片、分组、声音、级别、角标、音量等）、`get_push_logs`、`rename_device`、`get_server_status`
- 传输方式：Streamable HTTP，无状态 JSON 响应，兼容 MCP `2024-11-05` / `2025-03-26` / `2025-06-18`
- Bark 原生 MCP：推送端口自带 `/mcp` 与 `/mcp/<device_key>`（仅 `notify` 工具，无需令牌，适合公网域名场景）；在设备密钥弹窗点「复制 MCP 地址」即可得到带 key 的专属地址
- 示例（OpenCode，地址与令牌在面板「设置 → MCP 服务」中复制）：

```json
{
  "mcp": {
    "bark": {
      "type": "remote",
      "url": "http://<NAS-IP>:28081/app/com-bark-server/mcp",
      "headers": { "Authorization": "Bearer <访问令牌>" }
    }
  }
}
```

**安装向导**

- 推送端口（默认 `28080`）、管理面板端口（默认 `28081`）
- 设置管理面板密码（仅首次安装设置，升级时密码保持不变）
- 可选公网域名（多个用英文逗号隔开；留空走局域网地址）
- IPv6 监听开关（默认关闭）

**应用图标**

- 应用中心与桌面图标（`ICON.PNG`、`ICON_256.PNG`、`icon_64.png`、`icon_256.png`）统一为 1024×1024 高清 PNG，桌面端与手机端显示清晰，修复手机端图标模糊

## 架构

```
Bark App (iPhone)
      │  HTTPS  (Cloudflare Tunnel / 局域网)
      ▼
fnOS 应用 Bark Server
┌───────────────────────────────────────────────┐
│  cmd/main  启动/停止 bark-server + 面板        │
│                                               │
│  app/bin/bark-server  ← 监听 28080 (可改)      │
│        │  bark.db (bbolt)   bark.log          │
│        ▼                                      │
│  app/panel/server.py  ← 监听 28081 (可改)      │
│        ├─ 读 bark.db（只读解析）               │
│        ├─ 读 bark.log                          │
│        ├─ 调本地 /push 发测试通知               │
│        └─ MCP 服务 /mcp（Bearer 令牌）          │
└───────────────────────────────────────────────┘
```

## 目录结构

```
.
├── x86/                    # x86_64 源码（manifest + cmd + wizard + config + app + 图标）
├── arm/                    # ARM64 源码（与 x86 同步，仅 platform 与二进制不同）
├── assets/                 # README 图片（icon.png 为 1024×1024 高清应用图标）
├── fetch-deps.sh           # 下载上游 Finb/bark-server 二进制（x86 / arm）
├── preflight.sh            # 构建前自检脚本
├── CHANGELOG.md
├── README.md               # 简体中文
├── README.en.md            # English
├── README.zh-TW.md         # 繁體中文
└── README.ja.md            # 日本語
```

单个架构目录（`x86/` 或 `arm/`）：

```
x86/（或 arm/）
├── manifest                # fnOS 应用清单（platform = x86 / arm）
├── ICON.PNG / ICON_256.PNG # 应用图标（1024×1024 高清）
├── cmd/                    # 生命周期脚本（start / stop / restart / status）
├── wizard/                 # 安装 / 配置 / 升级向导
├── config/                 # 权限与资源配置
└── app/
    ├── bin/                # 上游 bark-server 二进制（不随仓库提供，见 fetch-deps.sh）
    ├── panel/              # 管理面板（Python 标准库 HTTP 服务 + 单页 UI）
    └── ui/                 # 桌面入口资源（images/ 图标同为 1024×1024 高清）
```

## 安装

**应用中心**：上架后直接搜索「Bark Server」安装。

**手动安装**：从 [Releases](https://github.com/baozhididi/Bark-Server/releases) 下载对应架构的安装包（`com.bark.server_1.0.3_x86.fpk` 或 `com.bark.server_1.0.3_arm.fpk`），在 fnOS 应用中心 → 手动安装。

1. 在向导中填写推送端口（默认 `28080`）、管理面板端口（默认 `28081`），设置管理面板密码，填写可选的公网域名；按需开启 IPv6 监听（默认关闭）
2. 装完打开面板，输入访问密码登录
3. 点顶部二维码按钮，用 Bark App 扫码添加服务器

> 管理面板密码只在首次安装时设置；升级时密码保持不变，如需修改请登录面板后在设置页修改。

## 配置

| 项 | 默认 | 说明 |
| --- | --- | --- |
| Bark 推送端口 | 28080 | 手机 App 和推送请求访问的端口 |
| 管理面板端口 | 28081 | 浏览器访问面板的端口 |
| 管理面板密码 | 安装时设置 | 登录面板和调用管理接口都需要密码；可在设置页修改 |
| 公网域名 | 空 | 用于生成扫码地址；多个用英文逗号隔开；留空用局域网地址 |
| IPv6 监听 | 关闭 | 关闭时推送服务只监听 IPv4；开启后同时监听 IPv6 |
| MCP 服务 | 开启 | 面板 MCP 自带随机访问令牌，可在设置页关闭或重新生成；Bark 原生 `/mcp` 无需令牌 |

改端口 / IPv6 监听：在 fnOS 应用设置里重新走一遍向导（`wizard/config`）。
改密码：登录面板 → 右上角设置 → 「修改访问密码」，修改后需重新登录。
改域名：同上，或在面板二维码弹窗里直接修改。

## 数据位置

| 内容 | 路径 |
| --- | --- |
| 数据目录（数据库、日志、配置等） | `/vol1/@appdata/com.bark.server/` |
| 程序目录 | `/vol1/@appcenter/com.bark.server/` |
| 数据库（设备与密钥） | `/vol1/@appdata/com.bark.server/bark.db` |
| 桌面访问入口 | `/app/com-bark-server` |
| 推送端口 / 面板端口 | `28080` / `28081`（安装 / 配置向导可改） |

数据目录中的主要文件：

| 文件 | 用途 |
| --- | --- |
| `bark.db` | bark-server 的 bbolt 数据库（设备 + 密钥） |
| `bark.log` | bark-server 运行日志 |
| `panel.log` / `panel.pid` | 面板日志与进程号 |
| `settings.json` | 面板保存的公网地址（`public_url` / `public_urls`） |
| `ports.conf` | 保存的端口 |
| `aliases.json` | 设备别名 |
| `panel_password.conf` | 管理面板密码（权限 600） |
| `mcp.json` | 面板 MCP 开关与访问令牌（权限 600） |
| `ipv6.conf` | 保存的 IPv6 监听开关 |
| `promo_seen` | 推荐弹窗是否看过 |

源码和仓库里不会包含这些数据。

## 开发与构建

仓库不包含上游 bark-server 二进制，新环境先运行 `fetch-deps.sh` 下载官方发行包（默认 `v2.4.1`）：

```bash
# 1. 下载上游 Finb/bark-server 的 x86 / arm 二进制到 x86/app/bin 与 arm/app/bin
bash fetch-deps.sh          # 可指定版本：bash fetch-deps.sh 2.4.2

# 2. 复制对应架构目录到临时工作目录
cp -a x86 /tmp/bark-build-x86
cp -a arm /tmp/bark-build-arm

# 3. 运行构建前自检
./preflight.sh /tmp/bark-build-x86
./preflight.sh /tmp/bark-build-arm

# 4. 打包（由 fnpack 签名）
cd /tmp/bark-build-x86 && fnpack build
cd /tmp/bark-build-arm && fnpack build

# 产物命名：com.bark.server_1.0.3_x86.fpk / com.bark.server_1.0.3_arm.fpk
```

同时提供 `x86_64` 与 `ARM64` 两种架构（`manifest` 中 `platform = x86 / arm`）。`fetch-deps.sh` 默认下载上游 Finb/bark-server `v2.4.1` 官方发行二进制（x86：`bark-server_linux_amd64`，ARM64：`bark-server_linux_armv8`）；发布包内的 x86 二进制为纯静态、`GOAMD64=v1` 构建，避免在不支持 AVX 的设备上触发 Illegal instruction。`preflight.sh` 检查 `__pycache__` / `.pyc`、运行数据、残留注释，以及个人信息词表（词表放在仓库外的 `.private-patterns`，可用 `BARK_PATTERNS_FILE` 指定，不进仓库），并检测 IP / 邮箱 / token 类敏感串。

## 更新日志

见 [CHANGELOG.md](CHANGELOG.md)。

## 致谢与声明

- [Finb/bark-server](https://github.com/Finb/bark-server)：推送服务端
- [Finb/Bark](https://github.com/Finb/Bark)：iOS 客户端
- [node-qrcode](https://github.com/soldair/node-qrcode)：二维码生成（面板内置）
- Bark 服务端、客户端及相关商标归各自作者所有；本项目为第三方 fnOS 原生打包与自托管管理面板，与上游作者无隶属关系
- 项目仓库：[github.com/baozhididi/Bark-Server](https://github.com/baozhididi/Bark-Server)

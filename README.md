<p align="center">
  <img src="assets/icon.png" width="128" alt="Bark Server">
</p>

<h1 align="center">Bark Server</h1>

<p align="center">飞牛 fnOS 原生应用 Bark Server · 推送服务端 + 自托管管理面板，装完即用，不依赖 Docker</p>

<p align="center">
  <img src="https://img.shields.io/badge/fnOS-App-0ea5e9?style=flat-square" alt="fnOS">
  <img src="https://img.shields.io/badge/platform-x86__64%20%7C%20ARM64-22c55e?style=flat-square" alt="platform">
  <img src="https://img.shields.io/badge/version-1.0.2-34d399?style=flat-square" alt="version">
  <img src="https://img.shields.io/badge/runtime-native%20process-8b5cf6?style=flat-square" alt="runtime">
</p>

<p align="center">
  <b>简体中文</b> · <a href="README.en.md">English</a> · <a href="README.zh-TW.md">繁體中文</a> · <a href="README.ja.md">日本語</a>
</p>

## 这是什么

[Bark](https://github.com/Finb/Bark) 是一个 iOS 推送通知工具：手机装上 Bark App，把服务器地址和密钥填进去，之后任何脚本都能用一条 HTTP 请求把通知推到你的 iPhone。

本项目把这个服务端做成了 fnOS 的应用形态：

- **原生进程**：bark-server 直接跑在 NAS 上，没有 Docker 层，开机随应用自启
- **自带面板**：设备、密钥、推送、日志全在网页里点，不用 SSH 改配置
- **向导安装**：装的时候填端口、设置管理面板密码、可选公网域名，装完就能扫码连手机

## 功能特性

**设备管理**
- 按设备（token）聚合展示，自动把同一个设备的多个 key 归到一起
- 设备改名（本地别名，不动 bark.db 里的 token）
- 回收站：手机端删除密钥后进入已删除列表，可一键清空（真删记录）
- 点「N 个 key」弹窗看完整密钥，按注册时间倒序，点一下复制
- 显示每个密钥的注册时间（`YYYY.MM.DD HH:MM`）

**测试推送**
- 勾选设备即可发测试通知，支持标题、正文、分组、图标、声音、跳转 URL
- 按钮文案跟着选择变化：单台「发送」、多台「发送到 N 台设备」、全选「发送全部设备」
- 实时预览通知样式（iOS 风格）

**扫码添加服务器**
- 面板顶部二维码按钮，弹出当前服务器地址的二维码，Bark App 扫一下就能连上
- 支持多个域名：向导里用英文逗号隔开填多个，二维码页出现 `1` `2` `3` 编号按钮，选中的绿色高亮，下面的地址跟着切换
- 只有一个地址时不显示编号按钮

**请求日志**
- 直接读 bark-server 日志文件，展示最近的推送/注册请求（时间、方法、状态、耗时、路由、参数）

**其它**
- 首次进入推荐搭配 Image Server（推送图库），关闭后收进顶栏图标，可随时点开
- 日间 / 夜间 / 自动 三态主题
- 移动端自适应
- 安装向导：端口 + 管理面板密码 + 可选 Cloudflare Tunnel 域名（留空走局域网地址）+ IPv6 监听开关（默认关闭）
- 管理面板登录保护：面板页面和接口都需要先输入密码；密码保存在应用数据目录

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
│        └─ 调本地 /push 发测试通知               │
└───────────────────────────────────────────────┘
```

## 目录结构

```
.
├── x86/                    # x86_64 源码（manifest + cmd + wizard + app + 图标）
├── arm/                    # ARM64 源码（与 x86 同步，仅 platform 与二进制不同）
├── preflight.sh            # 构建前自检脚本
├── assets/                 # README 用图
├── CHANGELOG.md
├── README.md              # 简体中文
├── README.en.md           # English
├── README.zh-TW.md        # 繁體中文
└── README.ja.md           # 日本語
```

单个架构目录（`x86/` 或 `arm/`）：

```
x86/
├── manifest                # fnOS 应用清单（版本、端口、维护者）
├── ICON.PNG / ICON_256.PNG # 桌面图标（64 / 256，圆角透明 PNG）
├── cmd/                    # 生命周期脚本：start/stop/status、install/upgrade/config 回调
├── wizard/                 # 安装 / 配置 / 升级 向导
├── config/                 # 权限与资源配置
└── app/
    ├── bin/bark-server     # 上游 Finb/bark-server 二进制
    ├── panel/              # 管理面板（Python 标准库 HTTP 服务 + 单页 UI）
    └── ui/                 # 桌面 UI 资源
```

## 安装

**应用中心**：上架后直接搜索「Bark Server」安装。

**手动安装**：先从 [Releases](https://github.com/baozhididi/Bark-Server/releases) 下载对应架构的 `.fpk`。

1. 在 fnOS 应用中心 → 手动安装，选择下载好的 `.fpk`
2. 向导填端口（默认 `28080` 推送 / `28081` 面板）、设置管理面板密码、填写可选的公网域名；按需开启 IPv6 监听（默认关闭）
3. 装完打开面板，点顶部二维码，用 Bark App 扫码

## 配置

| 项 | 默认 | 说明 |
| --- | --- | --- |
| Bark 推送端口 | 28080 | 手机 App 和推送请求访问的端口 |
| 管理面板端口 | 28081 | 浏览器访问面板的端口 |
| 管理面板密码 | 安装时设置 | 登录面板和调用管理接口都需要密码；可在面板右上角修改 |
| 公网域名 | 空 | 用于生成扫码地址；多个用英文逗号隔开；留空用局域网地址 |
| IPv6 监听 | 关闭 | 关闭时推送服务只监听 IPv4；开启后同时监听 IPv6 |

改端口 / IPv6 监听：在 fnOS 应用设置里重新走一遍向导（`wizard/config`）。
改密码：登录面板后，点击右上角的「修改访问密码」（钥匙图标）即可修改，修改后需重新登录。
改域名：同上，或在面板二维码弹窗里直接改。

## 开发与构建

```bash
# 1. 复制一个架构目录到临时目录，在副本里改，不要直接改基线
cp -a x86 /tmp/bark-build

# 2. 自检（必须通过）
./preflight.sh /tmp/bark-build

# 3. 签名打包
cd /tmp/bark-build && fnpack build

# 4. 卸载旧版 → 安装新版 → 打开面板验证
```

`preflight.sh` 检查：`__pycache__` / `.pyc`、运行数据（`bark.db`、`settings.json`、`public_domain.conf`、日志等）、残留注释，以及 IP / 邮箱 / token 类敏感串。

## 运行时数据

都在应用的 `TRIM_PKGVAR` 目录（`/vol1/@appdata/com.bark.server/`）：

| 文件 | 用途 |
| --- | --- |
| `bark.db` | bark-server 的 bbolt 数据库（设备 + 密钥） |
| `bark.log` | bark-server 运行日志 |
| `panel.log` | 面板日志 |
| `settings.json` | 面板保存的公网地址（`public_url` / `public_urls`） |
| `ports.conf` | 保存的端口 |
| `aliases.json` | 设备别名 |
| `promo_seen` | 推荐弹窗是否看过 |
| `panel_password.conf` | 管理面板密码（权限 600） |
| `ipv6.conf` | 保存的 IPv6 监听开关 |

## 更新日志

见 [CHANGELOG.md](CHANGELOG.md)。

## 致谢

- [Finb/bark-server](https://github.com/Finb/bark-server)：服务端
- [Finb/Bark](https://github.com/Finb/Bark)：iOS 客户端
- [node-qrcode](https://github.com/soldair/node-qrcode)：二维码生成（面板内置）
- fnOS 应用中心提供的 FPK 规范与打包工具

## 相关

- Image Server：推送图库（面板内推荐搭配使用）

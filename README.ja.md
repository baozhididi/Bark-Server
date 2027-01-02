<p align="center">
  <img src="assets/icon.png" width="128" alt="Bark Server">
</p>

<h1 align="center">Bark Server</h1>

<p align="center">fnOS ネイティブアプリ Bark Server · プッシュサーバー + セルフホスト管理パネル。インストール後すぐ使える、Docker 不要</p>

<p align="center">
  <img src="https://img.shields.io/badge/fnOS-App-0ea5e9?style=flat-square" alt="fnOS">
  <img src="https://img.shields.io/badge/platform-x86__64%20%7C%20ARM64-22c55e?style=flat-square" alt="platform">
  <img src="https://img.shields.io/badge/version-1.0.3-34d399?style=flat-square" alt="version">
  <img src="https://img.shields.io/badge/runtime-native%20process-8b5cf6?style=flat-square" alt="runtime">
</p>

<p align="center">
  <a href="README.md">简体中文</a> · <a href="README.en.md">English</a> · <a href="README.zh-TW.md">繁體中文</a> · <b>日本語</b>
</p>

## これは何か

[Bark](https://github.com/Finb/Bark) は iOS 向けのプッシュ通知ツールです。iPhone に Bark アプリを入れ、サーバーアドレスとキーを登録すれば、あとはどんなスクリプトからでも HTTP リクエスト 1 本で通知を iPhone に届けられます。本プロジェクトはそのサーバーを fnOS ネイティブアプリとしてパッケージしています：

- **ネイティブプロセス**：上流の Finb/bark-server `v2.4.1` を同梱（x86 は純静的ビルド・`GOAMD64=v1`、ARM64 は対応アーキテクチャ版）。NAS 上で直接動作し Docker 不要、アプリと一緒に起動
- **セルフホスト管理パネル**：デバイス・キー・テストプッシュ・ログをすべてブラウザから操作。SSH で設定を書き換える必要なし
- **QR コードですぐ接続**：パネル上部の QR ボタンでサーバーアドレスを表示し、Bark アプリで読み取るだけ。複数の公開ドメインを切り替え可能
- **安全なログイン**：パネル画面と API のどちらもアクセスパスワードが必要で、設定ページから変更可能
- **MCP 連携**：パネル内蔵の MCP サービス（Streamable HTTP + アクセストークン）で、Claude、OpenCode、Cherry Studio などの Agent からデバイス一覧・プッシュ送信・ログ確認が可能。Bark ネイティブの `/mcp` にも対応

## スクリーンショット

> スクリーンショットは架空のデモデータを使用しています（ドメイン・デバイス名・キー・ログはすべて例です）。
| デスクトップ | タブレット | モバイル |
| --- | --- | --- |
| ![デスクトップ 1](assets/screenshot-desktop-1.jpg) | ![タブレット 1](assets/screenshot-tablet-1.jpg) | ![モバイル 1](assets/screenshot-mobile-1.jpg) |
| ![デスクトップ 2](assets/screenshot-desktop-2.jpg) | ![タブレット 2](assets/screenshot-tablet-2.jpg) | ![モバイル 2](assets/screenshot-mobile-2.jpg) |
| ![デスクトップ 3](assets/screenshot-desktop-3.jpg) | ![タブレット 3](assets/screenshot-tablet-3.jpg) | ![モバイル 3](assets/screenshot-mobile-3.jpg) |

## 機能

**デバイス管理**

- デバイス（token）単位でまとめて表示。同じデバイスの複数キーを自動的に 1 つにまとめます
- デバイスの名前変更（ローカル別名。bark.db の token は変更しません）
- ごみ箱：アプリ側でキーを削除すると削除済みリストに入り、ワンクリックで完全削除
- 「N 個のキー」をタップするとダイアログで全キーを表示。登録時間の新しい順、タップでコピー
- 各キーの登録日時を表示（`YYYY.MM.DD HH:MM`）

**テストプッシュ**

- デバイスを選んでテスト通知を送信。タイトル・本文・グループ・アイコン・サウンド・URL に対応
- ボタン表記は選択に応じて変化：1 台は「送信」、複数台は「N 台のデバイスに送信」、全選択は「すべてのデバイスに送信」
- iOS 風の通知プレビューをリアルタイム表示

**QR コードでサーバーを追加**

- パネル上部の QR ボタンで現在のサーバーアドレスの QR コードを表示。Bark アプリで読み取るだけ
- 複数ドメインに対応：ウィザードでカンマ区切りで複数入力すると、QR ページに `1` `2` `3` の番号ボタンが表示され、選択中のボタンが緑でハイライト、下のアドレスも切り替わります
- アドレスが 1 つだけのときは番号ボタンを表示しません

**リクエストログ**

- bark-server のログファイルを直接読み込み、最近のプッシュ／登録リクエストを表示（時刻・メソッド・ステータス・レイテンシ・ルート・パラメータ）

**設定とセキュリティ**

- パネル画面と API のどちらもログインが必要。未ログインのアクセスはログインページへリダイレクト、または 401 を返します
- 設定ページでアクセスパスワードの変更とログアウトが可能。変更後は再ログインが必要です
- ログインページにアプリアイコンとブランド情報を表示
- ライト / ダークを 1 つのボタンで切替（既定はシステムに追従）、モバイル対応レイアウト
- 初回訪問時に Image Server（プッシュ画像ライブラリ）を紹介。閉じるとヘッダーのアイコンに収まり、いつでも再表示可能

**MCP / Agent 連携**

- パネル MCP サービス：設定ページでオン・オフとアクセストークンを管理（ランダム生成・再生成可）。トークンなしのリクエストは 401
- エンドポイント：`http(s)://<パネルアドレス>/app/com-bark-server/mcp`、ヘッダー `Authorization: Bearer <トークン>`
- ツール：`list_devices`（デバイスと完全な key）、`send_push`（単一・複数デバイス対応。タイトル、本文、Markdown、画像、グループ、サウンド、レベル、バッジ、音量など）、`get_push_logs`、`rename_device`、`get_server_status`
- トランスポート：Streamable HTTP（ステートレス JSON 応答）、MCP `2024-11-05` / `2025-03-26` / `2025-06-18` 対応
- Bark ネイティブ MCP：プッシュポートの `/mcp` と `/mcp/<device_key>`（`notify` ツールのみ、トークン不要、公開ドメイン向け）。デバイスキー画面の「MCP アドレスをコピー」で key 付き専用 URL を取得可能
- 例（OpenCode。URL とトークンはパネルの「設定 → MCP サービス」からコピー）：

```json
{
  "mcp": {
    "bark": {
      "type": "remote",
      "url": "http://<NAS-IP>:28081/app/com-bark-server/mcp",
      "headers": { "Authorization": "Bearer <トークン>" }
    }
  }
}
```

**インストールウィザード**

- プッシュポート（既定 `28080`）、管理パネルポート（既定 `28081`）
- 管理パネルのパスワードを設定（初回インストール時のみ。アップグレードでは既存のパスワードを維持）
- 任意の公開ドメイン（複数はカンマ区切り、空欄なら LAN アドレスを使用）
- IPv6 リッスン切替（既定はオフ）

**アプリアイコン**

- アプリセンターとデスクトップのアイコン（`ICON.PNG`、`ICON_256.PNG`、`icon_64.png`、`icon_256.png`）をすべて 1024×1024 の高解像度 PNG に統一。デスクトップでもモバイルでも鮮明に表示され、スマホでのアイコンぼやけを解消

## アーキテクチャ

```
Bark App (iPhone)
      │  HTTPS  (Cloudflare Tunnel / LAN)
      ▼
fnOS アプリ Bark Server
┌───────────────────────────────────────────────┐
│  cmd/main  bark-server + パネルの起動/停止     │
│                                               │
│  app/bin/bark-server  ← 28080 で待受 (変更可)  │
│        │  bark.db (bbolt)   bark.log          │
│        ▼                                      │
│  app/panel/server.py  ← 28081 で待受 (変更可)  │
│        ├─ bark.db を読み取り（読み取り専用）   │
│        ├─ bark.log を読み取り                  │
│        ├─ ローカル /push でテスト通知を送信    │
│        └─ MCP サービス /mcp（Bearer トークン） │
└───────────────────────────────────────────────┘
```

## ディレクトリ構成

```
.
├── x86/                    # x86_64 ソース（manifest + cmd + wizard + config + app + アイコン）
├── arm/                    # ARM64 ソース（x86 と同期、platform とバイナリのみ差分）
├── assets/                 # README 用画像（icon.png は 1024×1024 の高解像度アプリアイコン）
├── fetch-deps.sh           # 上流 Finb/bark-server バイナリを取得（x86 / arm）
├── preflight.sh            # ビルド前セルフチェックスクリプト
├── CHANGELOG.md
├── README.md               # 简体中文
├── README.en.md            # English
├── README.zh-TW.md         # 繁體中文
└── README.ja.md            # 日本語
```

アーキテクチャごとのディレクトリ（`x86/` または `arm/`）：

```
x86/（または arm/）
├── manifest                # fnOS アプリマニフェスト（platform = x86 / arm）
├── ICON.PNG / ICON_256.PNG # アプリアイコン（1024×1024 高解像度）
├── cmd/                    # ライフサイクルスクリプト（start / stop / restart / status）
├── wizard/                 # インストール / 設定 / アップグレードウィザード
├── config/                 # 権限とリソース設定
└── app/
    ├── bin/                # 上流 bark-server バイナリ（リポジトリには含まず、fetch-deps.sh 参照）
    ├── panel/              # 管理パネル（Python 標準ライブラリ HTTP サーバー + 単一ページ UI）
    └── ui/                 # デスクトップ入口リソース（images/ のアイコンも 1024×1024 高解像度）
```

## インストール

**アプリセンター**：公開後は「Bark Server」を検索してインストール。

**手動インストール**：[Releases](https://github.com/baozhididi/Bark-Server/releases) からアーキテクチャに合うパッケージ（`com.bark.server_1.0.3_x86.fpk` または `com.bark.server_1.0.3_arm.fpk`）をダウンロードし、fnOS アプリセンター → 手動インストール。

1. ウィザードでプッシュポート（既定 `28080`）、管理パネルポート（既定 `28081`）、管理パネルのパスワード、任意の公開ドメインを入力。必要に応じて IPv6 リッスンを有効化（既定はオフ）
2. インストール後にパネルを開き、アクセスパスワードでログイン
3. 上部の QR ボタンを押し、Bark アプリで読み取ってサーバーを追加

> 管理パネルのパスワードは初回インストール時のみ設定します。アップグレードでは変更されません。変更したい場合はログイン後に設定ページから変更してください。

## 設定

| 項目 | 既定値 | 説明 |
| --- | --- | --- |
| Bark プッシュポート | 28080 | スマホアプリとプッシュリクエストが使うポート |
| 管理パネルポート | 28081 | ブラウザからパネルを開くポート |
| 管理パネルのパスワード | インストール時に設定 | パネルへのログインと管理 API の呼び出しに必要。設定ページで変更可能 |
| 公開ドメイン | 空 | QR コードのアドレス生成に使用。複数はカンマ区切り、空欄なら LAN アドレス |
| IPv6 リッスン | オフ | オフは IPv4 のみ、オンは IPv6 も待受 |
| MCP サービス | オン | パネル MCP はランダムなアクセストークン付き。設定ページで無効化・再生成可能。Bark ネイティブ `/mcp` はトークン不要 |

ポート / IPv6 リッスンの変更：fnOS のアプリ設定からウィザードを再実行（`wizard/config`）。
パスワードの変更：パネル右上の設定 → 「アクセスパスワードを変更」。変更後は再ログインが必要です。
ドメインの変更：同上、またはパネルの QR ダイアログから直接変更。

## データの保存先

| 項目 | パス |
| --- | --- |
| データディレクトリ（データベース、ログ、設定など） | `/vol1/@appdata/com.bark.server/` |
| プログラムディレクトリ | `/vol1/@appcenter/com.bark.server/` |
| データベース（デバイスとキー） | `/vol1/@appdata/com.bark.server/bark.db` |
| デスクトップ入口 | `/app/com-bark-server` |
| プッシュポート / パネルポート | `28080` / `28081`（ウィザードで変更可能） |

データディレクトリの主なファイル：

| ファイル | 用途 |
| --- | --- |
| `bark.db` | bark-server の bbolt データベース（デバイス + キー） |
| `bark.log` | bark-server の実行ログ |
| `panel.log` / `panel.pid` | パネルログとプロセス ID |
| `settings.json` | パネルが保存した公開アドレス（`public_url` / `public_urls`） |
| `ports.conf` | 保存されたポート |
| `aliases.json` | デバイスの別名 |
| `panel_password.conf` | 管理パネルのパスワード（権限 600） |
| `mcp.json` | パネル MCP のオン・オフとアクセストークン（権限 600） |
| `ipv6.conf` | 保存された IPv6 リッスン切替 |
| `promo_seen` | おすすめダイアログの表示済みフラグ |

これらのデータはソースやリポジトリには含まれません。

## 開発とビルド

リポジトリには上流 bark-server のバイナリが含まれていません。新しい環境ではまず `fetch-deps.sh` で公式リリースを取得します（既定 `v2.4.1`）：

```bash
# 1. 上流 Finb/bark-server の x86 / arm バイナリを x86/app/bin と arm/app/bin へ取得
bash fetch-deps.sh          # バージョン指定: bash fetch-deps.sh 2.4.2

# 2. アーキテクチャごとのディレクトリを一時作業ディレクトリにコピー
cp -a x86 /tmp/bark-build-x86
cp -a arm /tmp/bark-build-arm

# 3. ビルド前セルフチェック
./preflight.sh /tmp/bark-build-x86
./preflight.sh /tmp/bark-build-arm

# 4. パッケージ（fnpack で署名）
cd /tmp/bark-build-x86 && fnpack build
cd /tmp/bark-build-arm && fnpack build

# 出力: com.bark.server_1.0.3_x86.fpk / com.bark.server_1.0.3_arm.fpk
```

`x86_64` と `ARM64` の両方を提供しています（`manifest` の `platform = x86 / arm`）。`fetch-deps.sh` は上流 Finb/bark-server `v2.4.1` の公式バイナリ（x86: `bark-server_linux_amd64`、ARM64: `bark-server_linux_armv8`）をダウンロードします。リリースパッケージ内の x86 バイナリは純静的・`GOAMD64=v1` ビルドで、AVX 非対応 CPU での Illegal instruction を回避しています。`preflight.sh` は `__pycache__` / `.pyc`、実行データ、残ったコメント、プライベート用語リスト（リポジトリ外の `.private-patterns`、`BARK_PATTERNS_FILE` で指定可能）、IP / メール / token 風の文字列をチェックします。

## 更新履歴

[CHANGELOG.md](CHANGELOG.md) を参照してください。

## クレジットと免責

- [Finb/bark-server](https://github.com/Finb/bark-server)：プッシュサーバー
- [Finb/Bark](https://github.com/Finb/Bark)：iOS クライアント
- [node-qrcode](https://github.com/soldair/node-qrcode)：QR コード生成（パネルに同梱）
- Bark のサーバー・クライアントおよび関連商標は各作者に帰属します。本プロジェクトはサードパーティによる fnOS ネイティブパッケージとセルフホスト管理パネルであり、上流作者とは関係ありません
- リポジトリ：[github.com/baozhididi/Bark-Server](https://github.com/baozhididi/Bark-Server)

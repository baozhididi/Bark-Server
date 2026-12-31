<p align="center">
  <img src="assets/icon.png" width="128" alt="Bark Server">
</p>

<h1 align="center">Bark Server</h1>

<p align="center">fnOS ネイティブアプリ Bark Server · プッシュサーバー + セルフホスト管理パネル。インストール後すぐ使える、Docker 不要</p>

<p align="center">
  <img src="https://img.shields.io/badge/fnOS-App-0ea5e9?style=flat-square" alt="fnOS">
  <img src="https://img.shields.io/badge/platform-x86__64%20%7C%20ARM64-22c55e?style=flat-square" alt="platform">
  <img src="https://img.shields.io/badge/version-1.0.1-34d399?style=flat-square" alt="version">
  <img src="https://img.shields.io/badge/runtime-native%20process-8b5cf6?style=flat-square" alt="runtime">
</p>

<p align="center">
  <a href="README.md">简体中文</a> · <a href="README.en.md">English</a> · <a href="README.zh-TW.md">繁體中文</a> · <b>日本語</b>
</p>

## これは何か

[Bark](https://github.com/Finb/Bark) は iOS 向けのプッシュ通知ツールです。iPhone に Bark アプリを入れ、サーバーアドレスとキーを登録すれば、あとはどんなスクリプトからでも HTTP リクエスト 1 本で通知を iPhone に届けられます。

本プロジェクトは、そのサーバーを fnOS アプリの形にまとめたものです：

- **ネイティブプロセス**：bark-server が NAS 上で直接動作。Docker 層なし、アプリ起動時に自動で始まります
- **管理パネル内蔵**：デバイス・キー・プッシュ・ログをすべてブラウザから操作。SSH で設定を書き換える必要なし
- **ウィザード付きインストール**：セットアップ時にポート、管理パネルのパスワード、任意の公開ドメインを入力。インストール後は QR コードでスマホと接続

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
- 通知の見た目をリアルタイムにプレビュー（iOS 風）

**QR コードでサーバーを追加**
- パネル上部の QR ボタンで現在のサーバーアドレスの QR コードを表示。Bark アプリで読み取るだけ
- 複数ドメインに対応：ウィザードでカンマ区切りで複数入力すると、QR ページに `1` `2` `3` の番号ボタンが表示され、選択中のボタンが緑でハイライト、下のアドレスも切り替わります
- アドレスが 1 つだけのときは番号ボタンは表示されません

**リクエストログ**
- bark-server のログファイルを直接読み込み、最近のプッシュ／登録リクエストを表示（時刻・メソッド・ステータス・レイテンシ・ルート・パラメータ）

**その他**
- 初回訪問時に Image Server（プッシュ画像ライブラリ）を紹介。閉じるとヘッダーのアイコンに収まり、いつでも再表示可能
- ライト / ダーク / 自動 の 3 テーマ
- モバイル対応レイアウト
- インストールウィザード：ポート + 管理パネルのパスワード + 任意の Cloudflare Tunnel ドメイン（空欄なら LAN アドレスを使用）+ IPv6 リッスン切替（既定はオフ）
- 管理パネルのログイン保護：パネル画面と API のどちらもパスワードが必要。パスワードはアプリのデータディレクトリに保存されます

## アーキテクチャ

```
Bark App (iPhone)
      │  HTTPS  (Cloudflare Tunnel / LAN)
      ▼
fnOS アプリ Bark Server
┌───────────────────────────────────────────────┐
│  cmd/main  bark-server とパネルの起動/停止     │
│                                               │
│  app/bin/bark-server  ← 28080 で待受（変更可） │
│        │  bark.db (bbolt)   bark.log          │
│        ▼                                      │
│  app/panel/server.py  ← 28081 で待受（変更可） │
│        ├─ bark.db を読み取り（読み取り専用）   │
│        ├─ bark.log を読み取り                  │
│        └─ ローカル /push でテスト通知を送信    │
└───────────────────────────────────────────────┘
```

## ディレクトリ構成

```
.
├── x86/                    # x86_64 ソース（manifest + cmd + wizard + app + アイコン）
├── arm/                    # ARM64 ソース（x86 と同期。platform とバイナリのみ差分）
├── preflight.sh            # ビルド前のセルフチェックスクリプト
├── assets/                 # README 用画像
├── CHANGELOG.md
├── README.md
└── README.en.md
```

アーキテクチャごとのディレクトリ（`x86/` または `arm/`）：

```
x86/
├── manifest                # fnOS アプリマニフェスト（バージョン・ポート・メンテナ）
├── ICON.PNG / ICON_256.PNG # デスクトップアイコン（64 / 256、角丸・透過 PNG）
├── cmd/                    # ライフサイクルスクリプト：start/stop/status、install/upgrade/config コールバック
├── wizard/                 # インストール / 設定 / アップグレード ウィザード
├── config/                 # 権限とリソース設定
└── app/
    ├── bin/bark-server     # 上流 Finb/bark-server のバイナリ
    ├── panel/              # 管理パネル（Python 標準ライブラリ HTTP サーバー + 単一ページ UI）
    └── ui/                 # デスクトップ UI リソース
```

## インストール

**アプリセンター**：公開後は「Bark Server」を検索してインストール。

**手動インストール**：[Releases](https://github.com/baozhididi/Bark-Server/releases) からアーキテクチャに合う `.fpk` をダウンロードします。

1. fnOS アプリセンター → 手動インストール で、ダウンロードした `.fpk` を選択
2. ウィザードでポート（既定 `28080` プッシュ / `28081` パネル）、管理パネルのパスワード、任意の公開ドメインを入力し、必要なら IPv6 リッスンをオンにします（既定はオフ）
3. パネルを開き、上部の QR ボタンから Bark アプリでスキャン

## 設定

| 項目 | 既定値 | 説明 |
| --- | --- | --- |
| Bark プッシュポート | 28080 | スマホアプリとプッシュリクエストが使うポート |
| 管理パネルポート | 28081 | ブラウザからパネルを開くポート |
| 管理パネルのパスワード | インストール時に設定 | パネルへのログインと管理 API の呼び出しに必要 |
| 公開ドメイン | 空 | QR コードのアドレス生成に使用。複数はカンマ区切り。空なら LAN アドレス |
| IPv6 リッスン | オフ | オフ：プッシュサービスは IPv4 のみ。オン：IPv6 でもリッスン |

ポート / IPv6 リッスンの変更：fnOS のアプリ設定からウィザードを再実行（`wizard/config`）。
パスワードの変更：管理パネルのパスワードはインストール時にのみ設定できます。変更するにはアプリをアンインストールして再インストールしてください。
ドメイン変更：同じ場所、またはパネルの QR ダイアログから直接。

## 開発とビルド

```bash
# 1. アーキテクチャのディレクトリを一時フォルダにコピーし、コピー側で編集する（ベースは直接編集しない）
cp -a x86 /tmp/bark-build

# 2. セルフチェック（通過が必須）
./preflight.sh /tmp/bark-build

# 3. 署名してパッケージ
cd /tmp/bark-build && fnpack build

# 4. 旧版をアンインストール → 新版をインストール → パネルで確認
```

`preflight.sh` のチェック項目：`__pycache__` / `.pyc`、実行データ（`bark.db`、`settings.json`、`public_domain.conf`、ログなど）、残ったコメント、IP / メール / token などの機密文字列。

## 実行時データ

すべてアプリの `TRIM_PKGVAR` ディレクトリ（`/vol1/@appdata/com.bark.server/`）にあります：

| ファイル | 用途 |
| --- | --- |
| `bark.db` | bark-server の bbolt データベース（デバイス + キー） |
| `bark.log` | bark-server の実行ログ |
| `panel.log` | パネルのログ |
| `settings.json` | パネルが保存した公開アドレス（`public_url` / `public_urls`） |
| `ports.conf` | 保存されたポート |
| `aliases.json` | デバイスの別名 |
| `promo_seen` | おすすめダイアログを表示済みかどうか |
| `panel_password.conf` | 管理パネルのパスワード（権限 600） |
| `ipv6.conf` | 保存された IPv6 リッスン切替 |

## 更新履歴

[CHANGELOG.md](CHANGELOG.md) を参照。

## 謝辞

- [Finb/bark-server](https://github.com/Finb/bark-server)：サーバー本体
- [Finb/Bark](https://github.com/Finb/Bark)：iOS クライアント
- [node-qrcode](https://github.com/soldair/node-qrcode)：QR コード生成（パネルに同梱）
- FPK 仕様とパッケージツールを提供する fnOS アプリセンター

## 関連

- Image Server：プッシュ用画像ライブラリ（パネル内で併用を推奨）

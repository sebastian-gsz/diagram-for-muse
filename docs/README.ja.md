# diagram-for-muse

[![License](https://img.shields.io/github/license/sebastian-gsz/diagram-for-muse)](../LICENSE)

[English](README.en.md) | [Español](README.es.md) | **日本語** | [简体中文](README.zh-CN.md) | [한국어](README.ko.md)

実際のブランドロゴ、ラベル付きグループボックス、直交する矢印を使ったクラウド・アーキテクチャ / スタック / システム / インフラストラクチャ図 — [caru-ini/stack-diagram](https://github.com/caru-ini/stack-diagram)（MIT）を Muse 向けに改変したものです。

> **リポジトリ構成。** スキルは [`diagram-for-muse/`](../diagram-for-muse/SKILL.md) サブディレクトリにあります（`SKILL.md`、`scripts/`、`assets/`、`references/` はそこにあります）。リポジトリのルートには、この README、`CHANGELOG.md`、`CONTRIBUTING.md`、`LICENSE`、言語別の完全版 README を収めた `docs/` ディレクトリ、そしてスキル自体で作成した図を収めた `examples/` ディレクトリがあります。スキルをインストールするには、以下で説明する通り、そのサブディレクトリだけをコピーしてください。

## stack-diagram からの変更点

| 分野 | オリジナル | この改変 |
|---|---|---|
| 主要な提供形式 | 自己完結型 HTML、ローカルレンダリングによる PNG | **HTML そのものを Muse の artifact/widget として** — PNG を見る必要なく、ユーザーは図を直接見ることができます |
| PNG | Playwright + Chromium が必須の `render_png.py` | **Muse 自身のブラウザ**による組み立て済み HTML のスクリーンショット（主要な方法）。`render_png.py` は**オプションのフォールバック**にすぎません |
| SVG | —（存在しませんでした） | **`diagram-for-muse/scripts/to_svg.py`** が組み立て済み HTML をスタンドアロンの SVG に変換します（ライトテーマ、標準ライブラリのみ） |
| インストール要件 | Python 3.9+ **および Playwright + Chromium**（約 700 MB） | `build.py` / `fetch_icons.py` / `share.py` には **Python 3.9+ のみ、標準ライブラリ**で十分です |
| draw.io | Playwright が必要な `to_drawio.py` | 同じスクリプト。**オプションで、Muse の経路では未検証**。使う場合にのみ Playwright が必要です |
| アイコン | svgl → devicon → gilbarbara (jsDelivr) | 同じチェーンに加え、ミラーがあります。Lucide 用の **unpkg**（`unpkg.com/lucide-static/...`）と gilbarbara/logos 用の **raw.githubusercontent.com**。一部のホストから jsDelivr がブロックされるためです |
| 削除されたもの | — | スクリプトは削除されていません。`render_png.py`、`to_drawio.py`、`share.py` は残され、オプションとしてマークされています |

## 改変不要でそのまま使えるもの

- `diagram-for-muse/scripts/build.py` — フォントとアイコンを data URI として HTML に埋め込みます
- `diagram-for-muse/scripts/fetch_icons.py` — 公式ロゴをダウンロードします（svgl → devicon → gilbarbara、および AWS/GCP/Azure/K8s/CNCF/Databricks/Tencent/Alibaba の公式パッケージ）
- `diagram-for-muse/scripts/to_svg.py` — 組み立て済み HTML をスタンドアロンの SVG に変換します（ライトテーマ、標準ライブラリのみ、ブラウザも Playwright も不要）
- `diagram-for-muse/assets/template.html`、`diagram-for-muse/assets/fonts/`、`diagram-for-muse/assets/generic/` — テンプレート、Geist / JetBrains Mono（SIL OFL 1.1）、汎用ピクトグラム
- `diagram-for-muse/references/geometry.md`、`diagram-for-muse/references/tsx.md` — レイアウト規則、React/TSX 変換

## インストール（あらゆる Muse エージェント向け）

```bash
git clone https://github.com/sebastian-gsz/diagram-for-muse.git
cp -r diagram-for-muse/diagram-for-muse ~/workspace/custom-skills/diagram-for-muse
ls ~/workspace/custom-skills/diagram-for-muse/
# 含まれていること：SKILL.md、assets/、references/、scripts/
python3 --version   # 3.9 以上。pip install も Playwright も Chromium も不要
```

次に `SKILL.md` を読んで、そのワークフローに従ってください。スキルの名前は `diagram-for-muse` です。

## テスト（ビルドのテストにブラウザは不要です）

```bash
python3 -m py_compile diagram-for-muse/scripts/*.py
mkdir -p /tmp/diagram-test/icons
python3 diagram-for-muse/scripts/fetch_icons.py /tmp/diagram-test/icons python github
# .svg ファイルと manifest.json が生成されること
python3 diagram-for-muse/scripts/build.py <your-diagram-draft.html> /tmp/diagram-test/icons /tmp/diagram-test/out.html --fonts diagram-for-muse/assets/fonts
# 未解決の %%ICON_...%% / %%FONT_...%% トークンがあるとビルドは明示的に失敗します
```

ブラウザでの確認（ライトテーマとダークテーマでの artifact/widget、または Muse 自身のブラウザによる PNG スクリーンショット）は `SKILL.md` のステップ 5 で、ビルド後に Muse エージェントが行います。インストールの一部ではありません。目視確認の前に、ジオメトリ検証を実行します。

```bash
python3 diagram-for-muse/scripts/check_diagram.py <your-diagram-draft.html> /tmp/diagram-test/out.html
# 矢印がノードのタイルやテキスト、グループラベルを横切らず、矢印の端がノードの
# 境界に接し、未解決の %%...%% トークンがなく、ノードがキャンバスやグループの
# 境界からはみ出していないことを確認します。問題があれば該当する矢印を示して失敗します。
```

## 出力形式

- **HTML**（既定、Muse での主要な形式）：組み立て済みファイルそのもの。自己完結型で、オフラインで動作します。
- **PNG**：Muse 自身のブラウザによる組み立て済み HTML のスクリーンショット（ライトテーマとダークテーマ）。
- **SVG**：組み立て済み HTML から派生したスタンドアロンのベクターファイル。SVG アイコンは data URI の `<image>` ではなく、ネストされた SVG としてインラインで埋め込まれます（`viewBox` とマークアップ付き）。そのため、data URI の SVG 画像を読み込まない Windows のビューアー（フォト、エクスプローラーのプレビュー、Office、Inkscape）でも表示されます。ラスターアイコン（PNG、WebP、JPEG）のみ data URI の `<image>` のまま残りますが、すべてのビューアーで表示されます。ライトテーマのみ。フォントは埋め込まれません（ビューアーに Geist と JetBrains Mono がインストールされていればそれらが使われ、なければシステムの汎用サンセリフ / 等幅フォントが使われます）。

```bash
python3 diagram-for-muse/scripts/to_svg.py out.html diagrama.svg
# 組み立て済み HTML から diagrama.svg を生成します。未解決の
# %%...%% トークンが残っている場合や、ノードやレイヤーバーがない場合は失敗します
```

## 例

スキル自体で作成した図です（各フォルダーには再現可能な `gen.py`、`mi-diagrama.html`、`out.html`、`diagrama.svg` があります）。

### Muse が本番環境へデプロイする

![Muse が本番環境へデプロイする](../examples/muse-despliega-a-produccion/diagrama.svg)

ユーザー → Muse → GitHub（プルリクエスト）→ 人間によるレビュー → テスト → デプロイ → 本番環境。テストから Muse への破線のリトライ矢印があります。Muse は「眠らないインターン」、本番環境は「金曜日には触るな」です。

### Muse、オンコールのシステム管理者

![Muse、オンコールのシステム管理者](../examples/muse-sysadmin/diagrama.svg)

Muse は Tailscale（VPN）経由で接続し、ウェブサーバー、データベース、バックアップを管理します。一方で Grafana が監視し、深刻な場合にのみアラートを出します。すべてのサーバーは汎用的で、ホスト名や実データはありません。

## メンテナンス

このリポジトリは所有者（Lux Sovereign）がメンテナンスしています。今後も所有者が更新と改善を行います。貢献は元のプロジェクトと同じ規則に従います。公式ロゴのみを使用し、ロゴを再配色せず、自己完結型の単一 HTML ファイルを信頼できる唯一の情報源とします。[`CONTRIBUTING.md`](../CONTRIBUTING.md) と [`CHANGELOG.md`](../CHANGELOG.md) の履歴をご覧ください。

## 帰属

caru-ini による [stack-diagram](https://github.com/caru-ini/stack-diagram)（MIT ライセンス、[`LICENSE`](../LICENSE) を参照）に基づいています。同梱フォントは SIL OFL 1.1 です。ブランドロゴは各所有者の商標のままです。アイコンの出典は、各図のフッターにアイコンディレクトリの `manifest.json` から記載されています。

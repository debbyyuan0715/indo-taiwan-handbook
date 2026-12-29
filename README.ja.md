# インドネシア台湾人生活ハンドブック — 静的サイト v1

言語: [English](README.md) · [繁體中文](README.zh-Hant.md) · [Bahasa Indonesia](README.id.md) · [日本語](README.ja.md) · [Português (Brasil)](README.pt-BR.md)

Python 3 標準ライブラリだけの静的ジェネレーターです。依存パッケージもネットワーク呼び出しもなく、この README 自体は何もデプロイしません。

```
indo-taiwan-handbook/
├── site.json                 共通設定と 5 言語の画面・分類文案
├── build.py                  ジェネレーター（build / --prod / new / next / check）
├── assets/                   style.css、calc.js（IDR→TWD。レートは読者が入力）
├── content/
│   ├── PLAN.md               30 ページ計画。状態列は todo/done
│   └── <lang>/<category>/<slug>.md
│                             1 ページ・1 言語につき 1 ファイル
│                             lang = zh-Hant | en | id | ja | pt-BR
├── deploy-templates/         GitHub Pages ワークフロー（未使用テンプレート）
└── public/                   ビルド出力（gitignore 済み、再生成可能）
```

既定言語は繁体字中国語（`zh-Hant`）です。そのページは元の URL を保ちます。例: `/visa/visa-vs-kitas-vs-kitap/`。ほかの言語は接頭辞 `/en/`、`/id/`、`/ja/`、`/pt-BR/` を使います。生成された各ページに言語切替があります。

## 毎晩 1 ページ追加する（定例手順）

1. `python3 build.py next` -> `content/PLAN.md` の次の `todo` 行を表示します。
2. `python3 build.py new --category <cat> --slug <slug> --title "<title>"` -> 5 言語分の下書きを作ります。
3. WebSearch/WebFetch で調べます。公式（入国管理、外交部、税務、官報）を優先し、次に信頼できる二次資料を使います。
   - すべての数字は記載した出典に出ていなければなりません。2 つの出典が食い違う場合は両方を示して説明します（`visa-vs-kitas-vs-kitap.md` の ITAP 費用注記を参照）。
   - 確認できないことは「未確認」に相当する表現を書き、空白を埋めません。
   - 先に繁体字中国語ページを書きます。結論を先に、続けて詳細。そのあと同じ事実を en、id、ja、pt-BR に訳します。
4. 各言語の front matter を埋めます。`description`（120 字以内）、`updated`（当日）、`affiliate:`（`site.json` のキーをカンマ区切り、または空）、`sources:` は `- タイトル | url | 閲覧日`。出典 URL と閲覧日は言語間で一致させます。
5. `PLAN.md` を編集し、その行を `done` にします。
6. `python3 build.py check`（出典不足、項目不正、残った `TODO`、翻訳欠落で失敗）、続けて `python3 build.py` を実行し、`public/index.html` を目視します。`/en/`、`/id/`、`/ja/`、`/pt-BR/` も開きます。
7. 公開手順（Rock がホスティングを承認したあとだけ）: `main` に commit して push。Pages ワークフローが `--prod` でビルドします。

対応 Markdown サブセット: `##`/`###`、段落、`- ` リスト、`|` 表、`> ` 注意、`**太字**`、`[文字](https://url)`、計算機用の `{{calc:idr-twd}}`。

## 再生成の方法

```
python3 build.py check
python3 build.py
python3 build.py --prod
```

`check` は各言語フォルダを検証します。`build` は 5 言語分を `public/` に書き出します。`--prod` は空のアフィリエイト枠を隠します。

## アフィリエイトのプレースホルダー

`site.json -> affiliates` に `klook`、`agoda`、`shopee`、`esim` があり、`url` は空です。表示名は `site.json -> i18n.<lang>.affiliates` で翻訳します。
- 開発ビルド: 空の項目は赤い破線の **[AFFILIATE PLACEHOLDER]** 枠として表示され、位置が分かります。
- `--prod` ビルド: 空の項目は隠れ、記入済みは `rel="sponsored"` と開示文付きで表示されます。フッターにも一般的な開示があります。
- まだ何も申し込んでいません。Rock 自身が申し込み（Shopee Affiliate、Klook、Agoda Partners）、追跡リンクを貼る必要があります。Shopee は一部カテゴリ（電子チケット、携帯電話など）で報酬が出ない点に注意。Shopee 出品者ヘルプを参照。

## ホスティング — 詳細は報告。短い版は次のとおり

推奨: GitHub Pages（公開リポジトリは無料）。手順:
1. Rock が公開リポジトリ作成を了承する（名前例: `indo-taiwan-handbook`）。
2. リポジトリを作り、このフォルダを push する（`public/` は gitignore。CI がビルドする）。
3. `deploy-templates/github-pages.yml` を `.github/workflows/pages.yml` にコピーする。
4. Repo Settings -> Pages -> Source = GitHub Actions。
5. `https://<user>.github.io/<repo>/` で配信する場合、`site.json` に `"base_path": "/<repo>"` と `"site_url": "https://<user>.github.io"` を設定する。（ユーザーサイト repo `<user>.github.io` または独自ドメイン: base_path は `""` のまま。）
6. Push すると Pages の URL で公開されます。

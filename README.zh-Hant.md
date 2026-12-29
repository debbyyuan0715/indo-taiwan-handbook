# 印尼台灣人生活手冊 — 靜態網站 v1

語言：[English](README.md) · [繁體中文](README.zh-Hant.md) · [Bahasa Indonesia](README.id.md) · [日本語](README.ja.md) · [Português (Brasil)](README.pt-BR.md)

只用 Python 3 標準庫的靜態產生器。沒有額外套件、沒有網路呼叫，這份說明本身不會部署網站。

```
indo-taiwan-handbook/
├── site.json                 共用設定，以及 5 種語言的介面與分類文案
├── build.py                  產生器（build / --prod / new / next / check）
├── assets/                   style.css、calc.js（印尼盾換台幣；匯率由讀者自行輸入）
├── content/
│   ├── PLAN.md               30 頁計畫；狀態欄 todo/done
│   └── <lang>/<category>/<slug>.md
│                             每一頁、每一種語言各一份
│                             lang = zh-Hant | en | id | ja | pt-BR
├── deploy-templates/         GitHub Pages 工作流程（未啟用的範本）
└── public/                   建置輸出（已 gitignore，可重建）
```

預設語言是繁體中文（`zh-Hant`）。這些頁面保留原本網址，例如 `/visa/visa-vs-kitas-vs-kitap/`。其他語言加上前綴：`/en/`、`/id/`、`/ja/`、`/pt-BR/`。每一頁產生結果都有語言切換。

## 每晚新增一頁（例行步驟）

1. `python3 build.py next` -> 印出 `content/PLAN.md` 下一筆 `todo`。
2. `python3 build.py new --category <cat> --slug <slug> --title "<title>"` -> 一次建立 5 種語言的草稿。
3. 用 WebSearch/WebFetch 查資料。優先官方來源（移民署、外交部、稅務機關、政府公報），其次可靠的二手來源。
   - 每個數字都必須出現在列出的來源。若兩個來源不一致，兩個都寫並說明（見 `visa-vs-kitas-vs-kitap.md` 的 ITAP 費用註記）。
   - 查不到就寫「待查證」，不要補。
   - 先寫繁體中文頁：先講結論，再講細節。再把同一組事實譯成 en、id、ja、pt-BR。
4. 每一種語言都填 front matter：`description`（120 字內）、`updated`（當天）、`affiliate:`（`site.json` 的鍵，逗號分隔，或留空）、`sources:` 寫成 `- 標題 | 網址 | 讀取日期`。各語言的來源網址與讀取日期必須一致。
5. 改 `PLAN.md`：把該列改成 `done`。
6. `python3 build.py check`（缺來源、欄位錯誤、殘留 `TODO`、或缺譯文都會失敗），再 `python3 build.py`，打開 `public/index.html` 目視。也打開 `/en/`、`/id/`、`/ja/`、`/pt-BR/`。
7. 發布步驟（僅在 Rock 同意託管之後）：commit 並 push 到 `main`；Pages 工作流程會用 `--prod` 建置。

支援的 Markdown 子集：`##`/`###`、段落、`- ` 清單、`|` 表格、`> ` 提示、`**粗體**`、`[文字](https://url)`，以及計算機用的 `{{calc:idr-twd}}`。

## 如何重新產生

```
python3 build.py check
python3 build.py
python3 build.py --prod
```

`check` 會檢查每一個語言資料夾。`build` 會為 5 種語言寫入 `public/`。`--prod` 會隱藏空白的聯盟占位框。

## 聯盟連結占位

`site.json -> affiliates` 有 `klook`、`agoda`、`shopee`、`esim`，網址目前是空的。顯示名稱寫在 `site.json -> i18n.<lang>.affiliates`。
- 開發建置：空白項目會顯示紅色虛線 **[AFFILIATE PLACEHOLDER]** 框，方便看出位置。
- `--prod` 建置：空白項目會隱藏；已填的會加上 `rel="sponsored"` 與揭露文字。頁尾本來就有一般揭露。
- 目前沒有申請任何聯盟。須由 Rock 自行申請（Shopee Affiliate、Klook、Agoda Partners）再貼上追蹤連結。注意 Shopee 部分類別沒有分潤（電子票、手機等），見蝦皮賣家說明。

## 託管 — 詳見報告；短版如下

建議：GitHub Pages（公開 repo 免費）。步驟：
1. Rock 同意建立公開 repo（名稱例如 `indo-taiwan-handbook`）。
2. 建立 repo，推送此資料夾（`public/` 已 gitignore；由 CI 建置）。
3. 把 `deploy-templates/github-pages.yml` 複製到 `.github/workflows/pages.yml`。
4. Repo Settings -> Pages -> Source = GitHub Actions。
5. 若網址是 `https://<user>.github.io/<repo>/`，在 `site.json` 設 `"base_path": "/<repo>"`、`"site_url": "https://<user>.github.io"`。（使用者網站 repo `<user>.github.io` 或自訂網域：base_path 維持 `""`。）
6. Push 之後，網站會出現在 Pages 網址。

# Buku Panduan Hidup Taiwan–Indonesia — situs statis v1

Bahasa: [English](README.md) · [繁體中文](README.zh-Hant.md) · [Bahasa Indonesia](README.id.md) · [日本語](README.ja.md) · [Português (Brasil)](README.pt-BR.md)

Generator statis yang hanya memakai pustaka standar Python 3. Tidak ada dependensi, tidak ada panggilan jaringan, dan README ini tidak men-deploy apa pun.

```
indo-taiwan-handbook/
├── site.json                 pengaturan bersama plus teks i18n untuk 5 bahasa
├── build.py                  generator (build / --prod / new / next / check)
├── assets/                   style.css, calc.js (kalkulator IDR->TWD; kurs diisi pembaca)
├── content/
│   ├── PLAN.md               rencana 30 halaman; kolom status todo/done
│   └── <lang>/<category>/<slug>.md
│                             satu berkas per halaman per bahasa
│                             lang = zh-Hant | en | id | ja | pt-BR
├── deploy-templates/         alur kerja GitHub Pages (templat belum aktif)
└── public/                   keluaran build (di-gitignore, bisa dibangun ulang)
```

Bahasa bawaan adalah bahasa Mandarin tradisional (`zh-Hant`). Halaman itu memakai URL asli, misalnya `/visa/visa-vs-kitas-vs-kitap/`. Bahasa lain memakai awalan: `/en/`, `/id/`, `/ja/`, `/pt-BR/`. Setiap halaman hasil generate punya pemilih bahasa.

## Menambah satu halaman baru setiap malam (resep rutin)

1. `python3 build.py next` -> mencetak baris `todo` berikutnya di `content/PLAN.md`.
2. `python3 build.py new --category <cat> --slug <slug> --title "<title>"` -> membuat draf di 5 bahasa.
3. Riset dengan WebSearch/WebFetch. Utamakan sumber resmi (imigrasi, MOFA, kantor pajak, lembaran negara), lalu sumber sekunder yang tepercaya.
   - Setiap angka harus muncul di sumber yang dicantumkan. Jika dua sumber berbeda, tampilkan keduanya dan jelaskan (lihat catatan biaya ITAP di `visa-vs-kitas-vs-kitap.md`).
   - Jika sesuatu tidak dapat diverifikasi, tulis padanan lokal “belum terverifikasi” — jangan mengisi celah.
   - Tulis halaman bahasa Mandarin tradisional lebih dulu: kesimpulan dulu, lalu rincian. Kemudian terjemahkan fakta yang sama ke en, id, ja, dan pt-BR.
4. Isi front matter di setiap bahasa: `description` (<=120 karakter), `updated` (hari ini), `affiliate:` (daftar kunci dari `site.json`, dipisah koma, atau kosong), dan `sources:` sebagai `- judul | url | tanggal-baca`. URL sumber dan tanggal baca harus sama di semua bahasa.
5. Sunting `PLAN.md`: ubah baris menjadi `done`.
6. `python3 build.py check` (gagal jika sumber hilang, kolom salah, sisa `TODO`, atau terjemahan kurang), lalu `python3 build.py` dan buka `public/index.html` untuk dicek. Buka juga `/en/`, `/id/`, `/ja/`, dan `/pt-BR/`.
7. Langkah terbit (hanya setelah Rock menyetujui hosting): commit + push ke `main`; alur Pages membangun dengan `--prod`.

Subset Markdown yang didukung: `##`/`###`, paragraf, daftar `- `, tabel `|`, kotak `> `, `**tebal**`, `[teks](https://url)`, dan `{{calc:idr-twd}}` untuk kalkulator.

## Cara membangun ulang

```
python3 build.py check
python3 build.py
python3 build.py --prod
```

`check` memvalidasi setiap folder bahasa. `build` menulis `public/` untuk 5 bahasa. `--prod` menyembunyikan kotak afiliasi yang masih kosong.

## Placeholder afiliasi

`site.json -> affiliates` berisi `klook`, `agoda`, `shopee`, `esim` dengan `url` kosong. Label diterjemahkan di `site.json -> i18n.<lang>.affiliates`.
- Build dev: yang kosong tampil sebagai kotak merah putus-putus **[AFFILIATE PLACEHOLDER]** agar posisinya terlihat.
- Build `--prod`: yang kosong disembunyikan; yang terisi tampil dengan `rel="sponsored"` dan baris pengungkapan. Footer sudah memuat pengungkapan umum.
- Belum ada pendaftaran. Rock harus mendaftar sendiri (Shopee Affiliate, Klook, Agoda Partners) lalu menempel tautan pelacakan. Catatan: Shopee tidak membayar beberapa kategori (e-tiket, ponsel, dll.) — lihat pusat bantuan penjual Shopee.

## Hosting — lihat laporan; versi singkat

Disarankan: GitHub Pages (gratis untuk repo publik). Langkah:
1. Rock menyetujui pembuatan repo publik (nama misalnya `indo-taiwan-handbook`).
2. Buat repo, push folder ini (folder `public/` di-gitignore; CI yang membangunnya).
3. Salin `deploy-templates/github-pages.yml` ke `.github/workflows/pages.yml`.
4. Repo Settings -> Pages -> Source = GitHub Actions.
5. Jika dilayani di `https://<user>.github.io/<repo>/`, set `"base_path": "/<repo>"` dan `"site_url": "https://<user>.github.io"` di `site.json`. (Repo situs pengguna `<user>.github.io` atau domain kustom: base_path tetap `""`.)
6. Push; situs tayang di URL Pages.

# Dataset — Platform Analitik Ulasan E-Wallet

Folder ini berisi **seluruh data yang dipakai notebook**
`Tugas_Lakehouse_RekayasaData.ipynb`. Semua data bersifat **sintetis** dan dibuat
khusus untuk tugas akademik (generator sintetis, seed `42`). Tidak ada data
pribadi nyata, tidak ada hasil scraping, dan tidak ada tautan ke akun asli.

---

## 1. Struktur folder

```
dataset/
├── raw/                      # 4 sumber historis (initial load)
│   ├── instagram_posts.json      JSON bersarang  : post + komentar
│   ├── x_twitter_stream.jsonl    JSON Lines      : satu tweet per baris
│   ├── playstore_reviews.csv     CSV             : ulasan aplikasi
│   └── forum_diskusi_raw.txt     teks bebas      : utas forum semi-terstruktur
├── inbox/                    # batch harian untuk ingestion inkremental
│   ├── dt=2026-11-15/            (4 berkas, format sama dengan raw)
│   ├── dt=2026-11-16/
│   ├── dt=2026-11-17/
│   └── dt=2026-11-18/            dibuat otomatis oleh notebook bagian 6.2
└── reference/                # kamus yang dipakai lapisan silver
    ├── lexicon_positive.txt      58 kata positif
    ├── lexicon_negative.txt      58 kata negatif
    ├── slang_dictionary.csv      87 pasangan kata tidak baku → baku
    └── stopwords_id.txt          670 stopword bahasa Indonesia
```

Folder `inbox/dt=2026-11-18` **tidak perlu** Anda siapkan. Notebook membuatnya saat
runtime (bagian 6.2) supaya simulasi *late-arriving data*, duplikat re-crawl, dan
payload rusak bisa dibuktikan tanpa mengubah data historis.

---

## 2. Volume data

| Berkas | Isi | Jumlah | Catatan |
|---|---|---:|---|
| `raw/instagram_posts.json` | post + komentar bersarang | **301 post / 820 komentar** | 1.121 baris di bronze (post dan komentar dipecah menjadi baris) |
| `raw/x_twitter_stream.jsonl` | baris JSON | **453 baris** | 450 valid, 3 cacat: JSON terpotong, baris kosong, `text: null` |
| `raw/playstore_reviews.csv` | ulasan aplikasi | **602 baris** | 2 tanpa rating, 2 tanpa teks, rentang 01/09/2026–31/10/2026 |
| `raw/forum_diskusi_raw.txt` | utas forum | **40 thread / 176 pesan** | format `=== THREAD`, `[OP]`, `[USER]`, `--- REPLY n ---` |
| `inbox/dt=2026-11-15` | 4 berkas | 38 + 31 + 27 + 17 = **113 baris** | |
| `inbox/dt=2026-11-16` | 4 berkas | 40 + 31 + 27 + 14 = **112 baris** | berisi 3 cacat pada stream X |
| `inbox/dt=2026-11-17` | 4 berkas | 38 + 31 + 27 + 16 = **112 baris** | |
| `inbox/dt=2026-11-18` | 4 berkas (runtime) | 12 + 9 + 11 + 4 = **36 baris** | duplikat, caption kosong, JSON terpotong, 1 ulasan *late-arriving* Juni 2026 |
| `reference/*` | kamus | 58 + 58 + 87 + 670 | dipakai untuk normalisasi dan sentimen |

Akumulasi di lapisan **bronze** (angka nyata dari eksekusi notebook):

| Sumber | Initial | 15 Nov | 16 Nov | 17 Nov | 18 Nov | Total |
|---|---:|---:|---:|---:|---:|---:|
| instagram | 1.121 | 38 | 40 | 38 | 12 | **1.249** |
| x | 450 | 31 | 31 | 31 | 9 | **552** |
| playstore | 602 | 27 | 27 | 27 | 11 | **694** |
| forum | 176 | 17 | 14 | 16 | 4 | **227** |
| **total** | **2.349** | **113** | **112** | **112** | **36** | **2.722** |

Dari 2.722 baris bronze, setelah parsing, deduplikasi, dan karantina dihasilkan
**2.170 dokumen unik** di lapisan silver (2.149 sebelum batch 18 Nov masuk).

---

## 3. Skema tiap sumber

### 3.1 `instagram_posts.json` — JSON bersarang

Satu elemen array = satu post. Komentar berada **di dalam** post (`comments_data`),
sehingga parser harus "meledakkan" struktur bersarang menjadi baris.

| Field | Tipe | Contoh | Keterangan |
|---|---|---|---|
| `id` | string | `ig_00001` | ID post; dipakai sebagai bagian `doc_id` |
| `shortcode` | string | `IG1000` | kode pendek ala Instagram |
| `crawled_at` | ISO-8601 +07:00 | `2026-11-11T16:56:00+07:00` | waktu pengambilan |
| `user.pk`, `user.username` | int, string | `321231`, `hendra001` | **tidak** disimpan di silver/gold (diganti hash) |
| `content.caption` | string/null | `"Cashback GoPay lumayan..."` | bisa null (kasus karantina) |
| `content.hashtags` | array[string] | `["cashback","gopay"]` | dipakai untuk `agg_hashtag_top` |
| `media.type`, `media.like_count` | string, int | `reel`, `2582` | engagement |
| `engagement.likes/shares/saves` | int | | engagement |
| `brand_hint` | string | `GoPay` | petunjuk brand (divalidasi ulang oleh detektor) |
| `comments_data[]` | array[object] | | `comment_id`, `user.username`, `text`, `created_at`, `like_count` |

Satu post menghasilkan **1 baris post** + **n baris komentar** di bronze
(`record_type = post` / `comment`, `parent_id` = ID post).

### 3.2 `x_twitter_stream.jsonl` — JSON Lines

Satu baris = satu tweet. Baris rusak **tidak** menghentikan pipeline: baris tersebut
dicatat ke `lakehouse/_meta/quarantine/bronze/x-<batch>.jsonl` lalu dilewati.

| Field | Tipe | Contoh |
|---|---|---|
| `id_str` | string | `tw_00001` |
| `created_at` | ISO-8601 +07:00 | `2026-10-02T09:14:00+07:00` |
| `text` | string | `"Top up OVO gagal terus..."` |
| `author.id_str`, `author.username` | string | |
| `entities.hashtags[].tag` | array | `[{"tag":"refund"}]` |
| `public_metrics.{retweet,reply,like,quote}_count` | int | |

### 3.3 `playstore_reviews.csv` — CSV

| Kolom | Tipe | Contoh | Keterangan |
|---|---|---|---|
| `review_id` | string | `rv_00001` | |
| `app_name` | string | `GoPay` | 5 brand e-wallet |
| `user_name` | string | `pengguna01` | tidak dipakai di gold |
| `rating` | int 1–5 / kosong | `4` | 2 baris kosong (kasus DQ) |
| `review_text` | string / kosong | `"Biaya admin..."` | 2 baris kosong |
| `review_date` | `dd/mm/yyyy` | `18/11/2026` | format berbeda dari sumber lain → butuh `parse_date` |
| `thumbs_up` | int | `12` | engagement |
| `app_version` | string | `6.0.1` | |
| `reply_text` | string / kosong | | |

Sebaran brand: LinkAja 139, ShopeePay 135, GoPay 119, OVO 110, DANA 99.
Rentang tanggal: 01/09/2026 – 31/10/2026 (data historis).

### 3.4 `forum_diskusi_raw.txt` — teks semi-terstruktur

```
=== THREAD: Keluhan OVO error ===
[OP] warga01 | 2026-11-18 08:00 | OVO
Aplikasi OVO force close terus sejak update pagi ini.
--- REPLY 1 ---
[USER] warga02 | 2026-11-18 09:30
Sama, saya juga. Refund jadi tertahan.
```

Parser membaca penanda (`=== THREAD`, `[OP]`, `[USER]`, `--- REPLY n ---`) dan
menghasilkan satu baris per pesan (`record_type = forum_message`). Brand diambil dari
baris `[OP]` dan diwariskan ke seluruh balasan dalam utas.

### 3.5 `reference/` — kamus

| Berkas | Format | Isi | Dipakai untuk |
|---|---|---|---|
| `lexicon_positive.txt` | 1 kata/frasa per baris | 58 kata | skor sentimen |
| `lexicon_negative.txt` | 1 kata/frasa per baris | 58 kata | skor sentimen |
| `slang_dictionary.csv` | `slang,baku` | 87 pasangan | normalisasi (`nggak` → `tidak`) |
| `stopwords_id.txt` | 1 kata per baris | 670 kata | pembersihan `text_topic` |

---

## 4. Anomali yang sengaja ditanam

Dataset ini tidak "bersih". Setiap anomali punya pasangan aturan kualitas data (DQ)
atau mekanisme penanganan di notebook:

| Anomali | Lokasi | Ditangani oleh |
|---|---|---|
| Komentar menempel di dalam post | Instagram | parser rekursif → baris terpisah |
| JSON terpotong | X (`tw_broken`) | parser JSONL → karantina bronze |
| Baris kosong di tengah stream | X batch 16 Nov | parser JSONL → karantina bronze |
| `text: null` | X (`tw_nulltext`) | parser → karantina bronze |
| `caption: null` | batch 18 Nov | DQ05 → karantina silver |
| Rating kosong | Play Store (2 baris) | DQ06 (`1–5 atau kosong`) — tetap lolos |
| Ulasan tanpa teks | Play Store (2 baris) | DQ05 — dikecualikan untuk `rating-only` |
| Tanggal `dd/mm/yyyy` | Play Store | `parse_date` multi-format |
| Timestamp tz-aware & naive | IG/X vs CSV | `parse_date` menormalkan ke WIB naive |
| Duplikat `doc_id` | 27 baris | DQ01 + dedup `doc_id` |
| Duplikat teks antar-channel | 511 baris | DQ08 + dedup teks per channel |
| *Late-arriving* (Juni 2026) | batch 18 Nov | ditandai `is_late`, tidak dibuang |
| *Re-crawl* duplikat | batch 18 Nov | dedup → tidak menambah silver |
| Schema drift (field baru) | X / IG | `check_schema_drift` → `_meta/schema_evolution.jsonl` |
| Banyak berkas kecil (flush) | simulasi streaming | compaction di bagian 6.7 |

---

## 5. Cara membuat ulang data

Data sudah lengkap di folder ini. Jangan mengubah isi `raw/`, `inbox/`, maupun `reference/`:
angka acuan dan pengecek otomatis dihitung dari data persis seperti ini. Bila lakehouse
terasa kacau, set `RESET_LAKEHOUSE = True` lalu `Run all`.

---

## 6. Catatan etika & lisensi

- Seluruh teks dibuat dari templat dan kamus; tidak ada kutipan dari akun nyata.
- Nama pengguna bersifat fiktif (`hendra001`, `warga01`, `pengguna01`).
- Notebook tetap **memperlakukan** data ini seperti data nyata: username di-hash,
  teks mentah tidak masuk ke gold, dan retensi diatur di bagian 9.
- Bebas dipakai untuk keperluan pembelajaran pada mata kuliah Rekayasa Data.

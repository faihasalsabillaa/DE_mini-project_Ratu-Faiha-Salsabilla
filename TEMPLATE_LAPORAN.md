# Laporan Mini Project Rekayasa Data

## Platform Analitik Ulasan E-Wallet dengan Arsitektur Lakehouse

| | |
|---|---|
| Nama | [Nama lengkap] |
| NIM | [NIM] |
| Kelas | [Kelas] |
| Tautan notebook / demo | [tautan] |

> Batas: **maksimal 12 halaman isi** (tanpa sampul dan lampiran). Huruf 11 pt, spasi 1,15.
> Setiap klaim angka wajib merujuk keluaran notebook Anda (sebutkan bagian/sel).
> Hapus semua teks petunjuk bertanda `>` sebelum dikumpulkan.

---

## 1. Ringkasan eksekutif (½ halaman)

> Apa yang dibangun, tiga angka terpenting dari run Anda (mis. dokumen silver, skor DQ,
> penghematan pruning), dan satu temuan bisnis dari data (brand/aspek dengan sentimen negatif
> tertinggi).

## 2. Arsitektur (2–3 halaman)

### 2.1 Requirement
> Ringkas A1. Tidak perlu menyalin semua; tonjolkan 3 requirement non-fungsional terpenting
> dan buktinya.

### 2.2 Diagram dan pemetaan teknologi
> Sisipkan diagram arsitektur (Bagian 0.2 atau buatan sendiri) dan tabel A2.

### 2.3 Keputusan desain (ADR)
> Pilih 3 ADR paling penting dan jelaskan lebih dalam: konteks, alternatif, konsekuensi.

## 3. Implementasi per lapisan (4–5 halaman)

> Untuk setiap lapisan: apa yang dikerjakan, keputusan implementasi yang Anda ambil, dan
> **bukti** (tabel/angka/grafik dari notebook). Jangan menempel kode panjang; maksimal
> 10 baris kode per lapisan bila perlu.

### 3.1 Ingestion (TODO-1, TODO-2)
### 3.2 Bronze (TODO-3)
### 3.3 Silver: ETL dan kualitas data (TODO-4, 5, 6)
> Wajib: tabel DQ sebelum vs sesudah, jumlah karantina, duplikat `doc_id` vs duplikat teks.

### 3.4 Gold: star schema dan agregat (TODO-7)
> Wajib: diagram star schema, bukti grain unik dan FK lengkap, evaluasi model.

### 3.5 Layanan lakehouse (TODO-8, TODO-9)
> Wajib: time travel, rollback, compaction (berkas sebelum/sesudah), pruning (byte).

### 3.6 Orkestrasi (TODO-10)
> Wajib: tabel run DAG (task, status, attempts, detik), bukti retry dan idempotensi.

## 4. Analisis (2–3 halaman)

> Rangkum jawaban P1–P8. Boleh lebih ringkas daripada di notebook, tetapi tetap berbasis angka.
> Tambahkan perbandingan angka Anda dengan angka acuan, beserta penjelasan bila berbeda.

## 5. Batasan, refleksi, dan rencana produksi (1 halaman)

> Batasan solusi, satu keputusan desain yang akan Anda ubah bila mengulang proyek ini beserta
> alasannya, dan langkah menuju produksi nyata (mis. data streaming, orkestrator seperti
> Airflow, katalog data).

## 6. Pernyataan keaslian

> Tulis: "Saya mengerjakan tugas ini sendiri. Seluruh kode dan tulisan adalah hasil pekerjaan
> saya, kecuali bagian yang saya cantumkan di Lampiran B." Sebutkan pula bantuan yang Anda
> terima (teman, tutor, forum) dan bantuan apa yang diberikan.

## Lampiran

- A. `hasil_cek.md` (keluaran pengecek otomatis terakhir)
- B. Pernyataan penggunaan AI generatif: alat yang dipakai dan bagian yang dibantu
- C. (opsional) Bonus yang dikerjakan

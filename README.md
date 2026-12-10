# tugas-lakehouse-individu — Paket Mahasiswa

Paket tugas **individual** Mini Project Rekayasa Data:
**Platform Analitik Ulasan E-Wallet dengan Arsitektur Lakehouse**.

> Tugas ini dikerjakan **sendiri**, bukan kelompok. Setiap mahasiswa mengumpulkan
> `<NIM>_TugasLakehouse.zip` dan dinilai secara individual.

## Mulai dari sini

1. Baca **`SOAL_TUGAS.md`** — latar belakang, daftar tugas, luaran, jadwal, aturan.
2. Baca **`RUBRIK_PENILAIAN.md`** supaya tahu apa yang dinilai dan bobotnya.
3. Unggah folder ini **utuh** (termasuk `dataset/`) ke Google Drive, paling banyak 4 tingkat
   di bawah `My Drive`. Contoh: `My Drive/Kuliah/RekayasaData/tugas-lakehouse-individu/`.
4. Buka **`Tugas_Lakehouse_RekayasaData.ipynb`** di Google Colab → `Runtime → Run all`.
   Notebook akan berhenti di TODO-1; itu normal.
5. Kerjakan TODO **berurutan** (kode) dan isian ✍️ (tulisan) di notebook.
6. Cek progres dengan sel terakhir notebook, atau di terminal:

   ```bash
   python cek_tugas.py
   python cek_tugas.py NIM.ipynb --out hasil/NIM.md   # untuk banyak berkas
   ```

7. Susun laporan dengan **`TEMPLATE_LAPORAN.md`**, lalu kumpulkan sesuai Bagian 7 SOAL.

## Isi folder

```
tugas-lakehouse-individu/
├── README.md                          # berkas ini
├── SOAL_TUGAS.md / .docx              # soal & ketentuan
├── RUBRIK_PENILAIAN.md / .docx        # kriteria penilaian
├── TEMPLATE_LAPORAN.md / .docx        # kerangka laporan
├── Tugas_Lakehouse_RekayasaData.ipynb # notebook kerangka (kerjakan di sini)
├── cek_tugas.py                       # pengecek otomatis 10 TODO + end-to-end
└── dataset/
    ├── README.md                      # kamus data & daftar anomali
    ├── raw/                           # 4 sumber historis
    ├── inbox/dt=2026-11-15..17/       # 3 batch harian
    └── reference/                     # leksikon, slang, stopword
```

Folder `lakehouse/` dan `hasil_cek.md` muncul sendiri setelah notebook dan pengecek dijalankan.
Jangan sertakan keduanya di zip pengumpulan (laporan `hasil_cek.md` tetap dilampirkan).

## Cara pengecek bekerja

`cek_tugas.py` **menjalankan ulang** notebook Anda di folder sementara, jadi:

- lakehouse di Drive tidak disentuh;
- output yang Anda tempel di notebook tidak dipakai — yang dinilai adalah kode yang berjalan;
- Google Drive tidak di-mount dan `PROJECT_DIR` diabaikan, sehingga hasil sama di komputer dosen;
- setiap TODO diuji terpisah, jadi TODO yang belum berurutan tetap mendapat nilai;
- status **LULUS** hanya bila 10 TODO lulus **dan** pipeline end-to-end lulus.

## Masalah umum

| Gejala | Solusi |
|---|---|
| `NotImplementedError: TODO-n ...` | wajar: kerjakan TODO tersebut lalu `Run all` lagi |
| `AssertionError: Folder dataset/raw tidak ditemukan` | folder belum utuh di Drive atau lebih dari 4 tingkat di bawah `My Drive`; isi `PROJECT_DIR` di Bagian 1 |
| `NameError` | `Runtime → Restart and run all` |
| Hasil pengecek tidak berubah | simpan notebook (Ctrl+S) sebelum menjalankan pengecek |
| Pengecek berhenti di sel 18 | TODO-1 belum dikerjakan — mulai dari situ |
| Angka berbeda dari acuan | periksa TODO-4 (urutan pembersihan) dan TODO-6 (prioritas dedup); jelaskan di laporan bila tetap berbeda |

Data sepenuhnya sintetis (seed 42) dan aman untuk keperluan akademik.

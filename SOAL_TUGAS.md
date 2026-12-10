# Tugas Mini Project Rekayasa Data

## Platform Analitik Ulasan E-Wallet dengan Arsitektur Lakehouse

| | |
|---|---|
| Mata kuliah | Rekayasa Data |
| Bentuk | **Individu (1 mahasiswa)** |
| Durasi | ±2,5 minggu, Selasa, 1 Desember 2026 – Jumat, 18 Desember 2026 |
| Bobot | 20% nilai akhir |
| Lingkungan | Google Colab + Google Drive (gratis, tanpa server) |
| Berkas utama | `Tugas_Lakehouse_RekayasaData.ipynb` |
| Pengecekan | `cek_tugas.py` untuk 60 poin kode + penilaian dosen sesuai rubrik |

---

## 1. Latar belakang

Sebuah perusahaan riset pasar ingin memantau opini publik terhadap lima dompet digital di
Indonesia: GoPay, OVO, DANA, ShopeePay, dan LinkAja. Opini datang dari empat sumber yang
formatnya berbeda:

| Sumber | Format | Tantangan |
|---|---|---|
| Instagram | JSON bersarang (post + komentar) | struktur bersarang harus diratakan |
| X/Twitter | JSON Lines | baris rusak, `text: null`, baris kosong |
| Play Store | CSV | tanggal `dd/mm/yyyy`, rating/teks kosong |
| Forum | teks semi-terstruktur | penanda utas & balasan harus diparse |

Data historis datang sekali, lalu setiap hari ada batch baru di `dataset/inbox/dt=YYYY-MM-DD/`.
Batch ini berisi duplikat, data terlambat (*late-arriving*), perubahan skema, dan payload rusak.

Tim produk tidak hanya butuh angka sentimen. Mereka butuh **platform data yang bisa dipercaya**:
data bisa dijalankan ulang tanpa ganda, bisa ditelusuri dari angka KPI sampai berkas sumber,
punya versi yang bisa dikembalikan, dan diorkestrasi dengan retry serta log.

Tugas Anda adalah **merancang arsitektur dan membangun simulasi platform tersebut** dengan
pola *lakehouse medallion* (bronze → silver → gold). Pekerjaan ini bersifat **individual**:
seluruh desain, kode, analisis, dan laporan dikerjakan sendiri.

## 2. Capaian pembelajaran

Setelah menyelesaikan tugas ini, mahasiswa mampu:

1. **CPMK-1** merancang arsitektur platform data (requirement, pemetaan teknologi, ADR) dan
   mempertahankan keputusan desainnya;
2. **CPMK-2** membangun pipeline ingestion yang idempoten, inkremental, dan tahan data rusak;
3. **CPMK-3** menerapkan ETL, aturan kualitas data, karantina, dan deduplikasi deterministik;
4. **CPMK-4** memodelkan data analitik dengan star schema dan memvalidasi grain serta FK;
5. **CPMK-5** mengoperasikan layanan lakehouse: versi, time travel, rollback, compaction,
   partition pruning, dan vacuum;
6. **CPMK-6** mengorkestrasi pipeline sebagai DAG dengan dependensi, retry, SLA, dan run log;
7. **CPMK-7** menganalisis hasil dengan bukti terukur dan mengomunikasikannya secara tertulis
   maupun lisan.

## 3. Apa yang sudah disediakan

Folder `tugas-lakehouse-individu/` berisi:

| Berkas | Isi |
|---|---|
| `Tugas_Lakehouse_RekayasaData.ipynb` | notebook kerangka: utilitas, metadata versi, visualisasi, serving, governance sudah jadi |
| `dataset/` | 4 sumber historis, 3 batch harian, 4 kamus (lihat `dataset/README.md`) |
| `cek_tugas.py` | pengecek otomatis 10 TODO kode + pipeline end-to-end |
| `RUBRIK_PENILAIAN.md` | kriteria dan bobot penilaian |
| `TEMPLATE_LAPORAN.md` | kerangka laporan akhir |
| `README.md` | petunjuk singkat mulai dari nol |

Batch `dataset/inbox/dt=2026-11-18` **tidak** disediakan. Notebook membuatnya sendiri di
Bagian 6.2 untuk menguji pipeline inkremental.

## 4. Video pengantar (opsional)

Dosen dapat membagikan video penjelasan berdurasi ±5 menit:

> **Tautan video:** https://drive.google.com/file/d/1DRGb8P6C5leO55z8jiHZIWBNJZKPom2Q/view?usp=sharing

Video tersebut memperlihatkan arsitektur dan hasil **solusi referensi**. Gunakan untuk memahami
alur dan istilah, bukan untuk menyalin. Nilai tetap ditentukan oleh pemahaman Anda saat demo.

## 5. Tugas

### Bagian A — Desain arsitektur (15 poin), di notebook Bagian 0

| Kode | Tugas | Poin |
|---|---|---:|
| A1 | Minimal 6 requirement fungsional dan 5 requirement non-fungsional, masing-masing dengan cara pemenuhan | 5 |
| A2 | Tabel pemetaan komponen → implementasi notebook → padanan cloud (satu ekosistem, konsisten) | 4 |
| A3 | Minimal 5 ADR tambahan, masing-masing dengan alternatif yang ditolak dan alasan berbasis bukti | 6 |

### Bagian B — Implementasi pipeline (60 poin), 10 TODO kode

Setiap TODO adalah satu atau dua fungsi. Spesifikasi lengkapnya ada di *docstring* fungsi
di notebook. **Jangan mengubah nama fungsi, parameter, atau bentuk nilai kembaliannya.**

| TODO | Lapisan | Fungsi | Inti yang dinilai | Poin |
|---|---|---|---|---:|
| 1 | Ingestion | `ingest_file` | landing berpartisi, manifest, idempotensi berbasis checksum | 5 |
| 2 | Ingestion | `run_micro_batches` | checkpoint, watermark, urutan batch, lanjut dari posisi terakhir | 5 |
| 3 | Bronze | `parse_jsonl` | poison record dikarantina dengan nomor baris, parser tidak berhenti | 5 |
| 4 | Silver | `clean_text`, `sentiment_score` | urutan pembersihan, normalisasi slang, jendela negasi | 7 |
| 5 | Silver | `evaluate_dq` | 7 aturan DQ (DQ02–DQ08), pass rate, penanda kritis | 6 |
| 6 | Silver | `quarantine_and_dedup` | karantina record kritis, prioritas upsert, dedup deterministik | 7 |
| 7 | Gold | `build_fact` | surrogate key, grain 1 dokumen, left-join topik | 6 |
| 8 | Lakehouse | `set_current_version` | rollback sebagai operasi metadata | 4 |
| 9 | Lakehouse | `compact_partitions`, `pilih_partisi` | compaction tanpa kehilangan baris, pruning dari path | 7 |
| 10 | Orkestrasi | `jalankan_dag` | dependensi, retry, skip, SLA, run log JSON | 8 |

Nilai awal Bagian B diambil dari `cek_tugas.py`. Skor tersebut **bukan nilai akhir**: dosen
tetap memeriksa logika, kualitas kode, dan kejujuran implementasi. Jika pipeline end-to-end
belum lulus, nilai Bagian B dibatasi maksimal **30/60** sampai diperbaiki.

### Bagian C — Analisis dan laporan (15 poin)

| Kode | Tugas | Poin |
|---|---|---:|
| C1 | Jawab pertanyaan analisis P1–P8 di notebook Bagian 10.2, dengan angka dari run Anda sendiri | 10 |
| C2 | Batasan, refleksi, pernyataan keaslian (Bagian 10.3), lalu laporan sesuai template | 5 |

### Bagian D — Kualitas kode dan demo (10 poin)

| Kode | Tugas | Poin |
|---|---|---:|
| D1 | Kode rapi, terbaca, memakai helper yang tersedia, komentar pada logika penting | 5 |
| D2 | Demo individual 5–7 menit: jalankan pipeline, tunjukkan satu bukti per lapisan, jawab pertanyaan dosen | 5 |

Demo dapat dilakukan langsung atau berupa rekaman layar. Karena tugas ini individual, Anda
harus bisa menjelaskan **seluruh** bagian notebook, bukan hanya sebagian.

### Bonus (maksimal +10, nilai total tidak melebihi 100)

| Kode | Tantangan | Maks |
|---|---|---:|
| X1 | Aturan DQ baru (DQ09) yang relevan, lengkap dengan karantina dan bukti hasilnya | +3 |
| X2 | Model sentimen terlatih (mis. TF-IDF + Logistic Regression berlabel rating), dibandingkan dengan leksikon pada data uji yang sama | +4 |
| X3 | `dim_brand` sebagai SCD Type 2 (riwayat perubahan atribut brand) | +3 |
| X4 | Parameter tanggal pada DAG untuk *backfill* satu hari tertentu tanpa memproses ulang seluruh data | +3 |

## 6. Cara mengerjakan

1. Unggah folder `tugas-lakehouse-individu/` ke Google Drive, di lokasi mana pun sampai 4
   tingkat di bawah `My Drive`. Contoh: `My Drive/Kuliah/RekayasaData/tugas-lakehouse-individu/`.
2. Buka `Tugas_Lakehouse_RekayasaData.ipynb` di Google Colab, lalu pilih `Runtime → Run all`.
   Notebook akan berhenti di TODO-1. Ini normal.
3. Kerjakan TODO **berurutan**. Setiap kali satu TODO selesai, jalankan ulang `Run all`.
   Biarkan `RESET_LAKEHOUSE = True` selama pengerjaan.
4. Cek progres kapan saja: simpan notebook, lalu jalankan sel terakhir (Bagian 11) atau
   `!python cek_tugas.py` di folder proyek. Pengecek menguji setiap TODO secara terpisah,
   jadi TODO yang belum berurutan pun tetap dinilai.
5. Setelah semua TODO lulus, isi bagian ✍️ (desain dan analisis), lalu susun laporan.

**Angka acuan** bila seluruh TODO benar:

| Metrik | Acuan |
|---|---:|
| Baris bronze | 2.722 |
| Dokumen silver | 2.170 |
| Baris fakta gold | 2.170 |
| Skor DQ akhir | 100% |
| Akurasi sentimen 3 kelas | ±71,4% |
| Partition pruning (channel playstore) | ±74% byte dihemat |

Selisih kecil diperbolehkan asal Anda bisa menjelaskan penyebabnya di laporan.

## 7. Luaran yang dikumpulkan

Kumpulkan satu berkas **`<NIM>_TugasLakehouse.zip`** ke **Simaster** paling lambat
**Jumat, 18 Desember 2026, pukul 23.59 WIB**. Isinya:

| Berkas | Ketentuan |
|---|---|
| `Tugas_Lakehouse_RekayasaData.ipynb` | sudah dijalankan penuh (`Run all`) di Colab, **semua output tersimpan** |
| `hasil_cek.md` | keluaran terbaru `cek_tugas.py` dari notebook yang dikumpulkan |
| `Laporan_<NIM>.pdf` | maksimal 12 halaman isi, mengikuti `TEMPLATE_LAPORAN.md` |
| `tautan_demo.txt` | tautan video demo 5–7 menit (Drive/YouTube *unlisted*), bila demo tidak dilakukan langsung |

**Jangan** menyertakan folder `lakehouse/` (bisa dibangun ulang) dan `dataset/` (sudah dimiliki
dosen). Kedua hal itu membuat zip membengkak dan tidak diperlukan.

## 8. Jadwal dan milestone

| Minggu | Target | Bukti progres |
|---|---|---|
| 1 | A1–A3 (draf), TODO-1 sampai TODO-3 | `hasil_cek.md` minggu 1 |
| 2 | TODO-4 sampai TODO-7 | `hasil_cek.md` minggu 2 |
| 3 | TODO-8 sampai TODO-10, Bagian C, laporan, demo | pengumpulan akhir |

Milestone mingguan bersifat **disarankan** (tidak dinilai) agar pekerjaan tidak menumpuk di
minggu terakhir.

## 9. Aturan

1. **Keaslian.** Kode dan tulisan harus hasil pekerjaan Anda sendiri. Kemiripan kode yang tidak
   wajar antar mahasiswa akan diperiksa lewat demo dan wawancara; Anda harus bisa menjelaskan
   bagian mana pun dari notebook.
2. **AI generatif.** Diizinkan sebagai alat bantu dengan mencantumkan alat dan bagian yang
   dibantu di Lampiran B laporan. Penjelasan saat demo tetap menjadi dasar penilaian.
3. **Kontrak fungsi.** Mengubah nama, parameter, atau bentuk kembalian fungsi TODO membuat
   pengecek dan sel lain gagal. Akibatnya menjadi tanggung jawab Anda.
4. **Pengecek bukan nilai akhir.** Skor `cek_tugas.py` hanyalah perkiraan bagian kode. Dosen
   tetap memeriksa logika, kualitas, dan kejujuran implementasi. Kode yang sengaja hanya
   “mengakali” kasus uji akan mendapat nol untuk TODO tersebut.
5. **Gerbang end-to-end.** Status `LULUS` hanya diberikan bila 10 TODO lulus **dan** pipeline
   end-to-end lulus. Bila belum, nilai Bagian B dibatasi maksimal 30/60.
6. **Keterlambatan.** Pengurangan 5% dari nilai akhir per hari, maksimal 3 hari.

## 10. Tips

- Baca `dataset/README.md` Bagian 4: daftar anomali yang ditanam beserta mekanisme penanganannya.
- Pelajari fungsi yang sudah jadi (`parse_instagram`, `parse_forum`, `commit_snapshot`,
  `read_table`) sebelum menulis fungsi TODO. Gaya dan helper-nya bisa dipakai ulang.
- Bila angka silver Anda berbeda dari acuan, periksa urutan prioritas dedup (TODO-6) dan
  urutan langkah `clean_text` (TODO-4).
- Bila `Run all` gagal dengan `NameError`, gunakan `Runtime → Restart and run all`.
- Kerjakan satu TODO per sesi, lalu simpan dan cek. Jangan menulis semua kode sekaligus.

## 11. Checklist sebelum mengumpulkan

- [ ] `Runtime → Restart and run all` selesai tanpa error.
- [ ] `cek_tugas.py` menunjukkan **10/10 TODO lulus** dan status **LULUS**.
- [ ] Semua isian ✍️ (0.1, 0.3, 0.4, 10.2, 10.3) sudah diisi, tidak ada `✍️ …` tersisa.
- [ ] Laporan mengikuti template, maksimal 12 halaman, memuat angka dari run sendiri.
- [ ] Nama berkas memakai NIM: `<NIM>_TugasLakehouse.zip` dan `Laporan_<NIM>.pdf`.
- [ ] Zip tidak memuat `lakehouse/` dan `dataset/`.
- [ ] Tautan demo (bila ada) bisa dibuka tanpa meminta izin akses.

# Rubrik Penilaian — Tugas Mini Project Lakehouse (Individu)

Total **100 poin** + bonus maksimal **10 poin** (nilai akhir dibatasi 100). Seluruh komponen
dinilai **per mahasiswa**.

| Bagian | Komponen | Poin | CPMK |
|---|---|---:|---|
| A | Desain arsitektur | 15 | 1 |
| B | Implementasi pipeline (10 TODO) | 60 | 2–6 |
| C | Analisis dan laporan | 15 | 7 |
| D | Kualitas kode dan demo | 10 | 1–7 |
| X | Bonus | +10 | – |

---

## A. Desain arsitektur (15)

| Kriteria | Sangat baik (100%) | Baik (75%) | Cukup (50%) | Kurang (0–25%) |
|---|---|---|---|---|
| **A1 Requirement (5)** | ≥6 F dan ≥5 N; semuanya spesifik dan terukur; setiap N menunjuk bukti di notebook | jumlah terpenuhi, 1–2 requirement kabur atau tanpa bukti | jumlah kurang atau banyak requirement generik ("sistem harus cepat") | kosong atau menyalin contoh |
| **A2 Pemetaan teknologi (4)** | semua baris terisi, satu ekosistem konsisten, alasan pemilihan masuk akal | 1 baris tidak konsisten atau keliru | beberapa baris kosong atau mencampur ekosistem tanpa alasan | kosong |
| **A3 ADR (6)** | ≥5 ADR baru; setiap ADR punya alternatif yang benar-benar layak dan alasan yang merujuk bukti (angka pruning, uji idempotensi, dll.) | ≥5 ADR, sebagian alasan tidak berbasis bukti | <5 ADR atau alternatif yang ditolak tidak masuk akal | kosong atau hanya mengulang ADR-01 |

## B. Implementasi pipeline (60)

Nilai awal tiap TODO = skor `cek_tugas.py` (proporsional terhadap uji yang lulus). Dosen lalu
menyesuaikan berdasarkan pemeriksaan kode:

- **dikurangi sampai 100%** bila kode hanya mengakali kasus uji (mis. *hard-code* keluaran);
- **dikurangi 25–50%** bila hasil benar tetapi melanggar prinsip yang diminta docstring
  (mis. rollback menyalin berkas data, compaction menghapus berkas lama, dedup tidak
  deterministik);
- **ditambah sampai 50%** dari poin TODO yang gagal bila logikanya hampir benar dan kegagalannya
  disebabkan kesalahan kecil yang dijelaskan di laporan.

**Gerbang end-to-end:** bila status pengecek bukan `LULUS`, nilai Bagian B dibatasi maksimal
**30/60** sampai pipeline diperbaiki. Ini mencegah nilai tinggi dari unit test yang lulus
sementara alur utama gagal.

| TODO | Poin | Yang wajib terlihat di kode |
|---|---:|---|
| 1 `ingest_file` | 5 | checksum SHA-256 dicek di manifest **sebelum** menyalin; path landing berpartisi; entri manifest lengkap |
| 2 `run_micro_batches` | 5 | batch diurutkan; checkpoint disimpan per batch; watermark lama dikirim ke `ingest_file` |
| 3 `parse_jsonl` | 5 | `try/except` per baris; empat jenis poison record dibedakan; nomor baris dicatat |
| 4 `clean_text`, `sentiment_score` | 7 | urutan pembersihan sesuai spesifikasi; slang multi-kata; jendela negasi 3 token |
| 5 `evaluate_dq` | 6 | DQ02–DQ08 tervektorisasi (tanpa loop per baris); penanda kritis benar |
| 6 `quarantine_and_dedup` | 7 | prioritas batch → ingested_at → panjang teks; `mergesort`; kolom bantu dibuang |
| 7 `build_fact` | 6 | lookup surrogate key lewat dimensi; left-join topik; urutan kolom sesuai kontrak |
| 8 `set_current_version` | 4 | hanya menulis `current.json` (atomik); validasi versi |
| 9 `compact_partitions`, `pilih_partisi` | 7 | berkas lama ke `_stale`; tidak membuat versi bila tidak ada perubahan; pruning murni dari path |
| 10 `jalankan_dag` | 8 | dependensi dicek sebelum eksekusi; retry terbatas; SLA hanya untuk task sukses; run log JSON |

## C. Analisis dan laporan (15)

| Kriteria | Sangat baik (100%) | Baik (75%) | Cukup (50%) | Kurang (0–25%) |
|---|---|---|---|---|
| **C1 Pertanyaan P1–P8 (10)** *(1,25 per pertanyaan)* | menjawab inti pertanyaan, memakai angka dari run sendiri dengan rujukan sel, menunjukkan pemahaman sebab-akibat | benar tetapi tanpa angka atau rujukan | sebagian benar, dangkal | salah, kosong, atau generik |
| **C2 Refleksi & laporan (5)** | batasan jujur dan spesifik; refleksi desain yang tajam; laporan rapi sesuai template, ≤12 halaman | lengkap, refleksi umum | tidak lengkap atau melebihi batas halaman | tidak ada |

## D. Kualitas kode dan demo (10)

| Kriteria | Sangat baik (100%) | Baik (75%) | Cukup (50%) | Kurang (0–25%) |
|---|---|---|---|---|
| **D1 Kualitas kode (5)** | ringkas, memakai helper yang tersedia, nama variabel jelas, komentar pada logika penting, tanpa kode mati | rapi dengan sedikit duplikasi | sulit dibaca, banyak duplikasi | berantakan atau notebook tidak bisa dijalankan ulang |
| **D2 Demo (5)** | pipeline jalan saat demo; mahasiswa menjawab pertanyaan dengan tepat; bukti per lapisan ditunjukkan | jalan, ada bagian yang ragu | sebagian gagal atau penjelasan lemah | tidak demo / tidak bisa menjelaskan kode sendiri |

> Demo bersifat **individual**: mahasiswa harus mampu menjelaskan **seluruh** bagian notebook.
> Bagian yang tidak dapat dijelaskan dianggap bukan hasil pekerjaannya, dan poin TODO terkait
> dapat dianulir.

## X. Bonus (maks +10)

| Kode | Kriteria penuh | Maks |
|---|---|---:|
| X1 | DQ09 relevan dengan anomali nyata di data, ada karantina, dampak terhadap skor DQ ditunjukkan | +3 |
| X2 | Model terlatih dengan pembagian latih/uji yang benar, dibandingkan dengan leksikon memakai metrik yang sama | +4 |
| X3 | SCD2 dengan `valid_from`, `valid_to`, `is_current`; fakta menunjuk versi dimensi yang benar | +3 |
| X4 | Backfill satu tanggal idempoten; dibuktikan dengan uji sebelum/sesudah | +3 |

## Lembar nilai (diisi dosen)

| Komponen | Maks | Nilai | Catatan |
|---|---:|---:|---|
| A1 | 5 | | |
| A2 | 4 | | |
| A3 | 6 | | |
| TODO-1 | 5 | | |
| TODO-2 | 5 | | |
| TODO-3 | 5 | | |
| TODO-4 | 7 | | |
| TODO-5 | 6 | | |
| TODO-6 | 7 | | |
| TODO-7 | 6 | | |
| TODO-8 | 4 | | |
| TODO-9 | 7 | | |
| TODO-10 | 8 | | |
| C1 | 10 | | |
| C2 | 5 | | |
| D1 | 5 | | |
| D2 | 5 | | |
| Bonus | +10 | | |
| **Total** | **100** | | |

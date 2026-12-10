# -*- coding: utf-8 -*-
"""Pengecek otomatis Tugas Mini Project Rekayasa Data (Lakehouse).

Pemakaian:
    python cek_tugas.py                              # cek notebook Tugas_Lakehouse*.ipynb di folder ini
    python cek_tugas.py NamaNotebook.ipynb           # cek satu berkas
    python cek_tugas.py NIM.ipynb --out hasil/NIM.md # simpan laporan ke path lain

Yang dilakukan:
  1. Menyalin notebook + dataset ke folder sementara (lakehouse mahasiswa tidak disentuh).
  2. Memaksa mode lokal: tidak mount Google Drive dan mengabaikan PROJECT_DIR milik mahasiswa.
  3. Menjalankan semua sel kode berurutan. Bila berhenti di tengah, definisi fungsi di sel
     berikutnya tetap dimuat agar setiap TODO bisa diuji sendiri-sendiri.
  4. Menguji setiap fungsi TODO dengan kasus uji kecil yang terisolasi.
  5. Memeriksa hasil end-to-end (angka lakehouse, idempotensi, artefak serving).
  6. Menulis ringkasan ke hasil_cek.md (atau path dari --out).

Kode keluar: 0 = semua TODO lulus DAN pipeline end-to-end lulus, 1 = sebaliknya.
"""
import argparse
import ast
import contextlib
import hashlib
import io
import json
import os
import re
import shutil
import sys
import tempfile
import time
import traceback
from datetime import datetime
from pathlib import Path

os.environ.setdefault("MPLBACKEND", "Agg")
import warnings  # noqa: E402

warnings.filterwarnings("ignore")

HERE = Path(__file__).resolve().parent
POIN = {1: 5, 2: 5, 3: 5, 4: 7, 5: 6, 6: 7, 7: 6, 8: 4, 9: 7, 10: 8}
NAMA = {1: "ingest_file", 2: "run_micro_batches", 3: "parse_jsonl",
        4: "clean_text + sentiment_score", 5: "evaluate_dq", 6: "quarantine_and_dedup",
        7: "build_fact", 8: "set_current_version", 9: "compact_partitions + pilih_partisi",
        10: "jalankan_dag"}
ACUAN = {"bronze": 2722, "silver": 2170, "dq": 100.0, "akurasi3": 71.40}


# ============================================================ eksekusi notebook
def pilih_notebook(arg=None):
    if arg:
        p = Path(arg)
        return p if p.is_absolute() else (Path.cwd() / p)
    kandidat = sorted(HERE.glob("Tugas_Lakehouse*.ipynb"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not kandidat:
        kandidat = sorted(HERE.glob("*.ipynb"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not kandidat:
        sys.exit("Tidak ada berkas .ipynb di " + str(HERE))
    return kandidat[0]


def nama_fungsi_notebook(cells):
    nama = set()
    for s in cells:
        try:
            nama |= {n.name for n in ast.walk(ast.parse(s)) if isinstance(n, ast.FunctionDef)}
        except SyntaxError:
            pass
    return nama


def memanggil(node, nama_fungsi):
    for n in ast.walk(node):
        if isinstance(n, ast.Call):
            f = n.func
            if isinstance(f, ast.Name) and f.id in nama_fungsi:
                return True
    return False


def muat_definisi_saja(src, ns, nama_fungsi):
    """Setelah notebook berhenti: muat def/import/konstanta saja, tanpa memanggil fungsi notebook."""
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return
    for node in tree.body:
        aman = isinstance(node, (ast.FunctionDef, ast.ClassDef, ast.Import, ast.ImportFrom))
        if isinstance(node, (ast.Assign, ast.AnnAssign)) and not memanggil(node, nama_fungsi):
            aman = True
        if not aman:
            continue
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                exec(compile(ast.Module([node], []), "<def>", "exec"), ns)
        except Exception:
            pass


def jalankan_notebook(nb_path, kerja):
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    sel = []
    for i, c in enumerate(nb["cells"]):
        if c["cell_type"] != "code":
            continue
        s = "".join(c["source"]) if isinstance(c["source"], list) else c["source"]
        if "cek_tugas.py" in s:          # jangan menjalankan pengecek secara rekursif
            continue
        # buang baris magic IPython (!pip, %matplotlib) hanya bila sel tidak valid sebagai Python
        try:
            ast.parse(s)
        except SyntaxError:
            s = "\n".join(l for l in s.splitlines() if not l.startswith(("!", "%")))
        sel.append((i, s))

    # Paksa mode lokal. Tanpa ini, submission yang mengisi PROJECT_DIR (opsi yang sah
    # menurut README) akan membaca folder Drive mahasiswa dan gagal di komputer dosen.
    sys.modules["google.colab"] = None
    sel = [(i, re.sub(r"(?m)^(\s*)PROJECT_DIR\s*=.*$", r'\1PROJECT_DIR = ""', s))
           for i, s in sel]

    nama_fungsi = nama_fungsi_notebook([s for _, s in sel])
    ns = {"__name__": "__main__"}
    cwd = os.getcwd()
    os.chdir(kerja)
    log = io.StringIO()
    gagal = None
    mulai = time.time()
    try:
        for k, (i, s) in enumerate(sel):
            if gagal is None:
                try:
                    with contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
                        exec(compile(s, "<sel %d>" % i, "exec"), ns)
                except BaseException as exc:  # noqa: BLE001
                    tb = traceback.format_exception(type(exc), exc, exc.__traceback__)
                    gagal = {"sel": i, "error": "%s: %s" % (type(exc).__name__, exc),
                             "trace": "".join(tb[-3:])}
                ns["IN_COLAB"] = False   # pengecek selalu memakai folder kerja sementara
            else:
                muat_definisi_saja(s, ns, nama_fungsi)
    finally:
        os.chdir(cwd)
    return ns, gagal, time.time() - mulai, log.getvalue()


# ============================================================ kerangka uji
class Uji:
    def __init__(self):
        self.hasil = {}   # nomor TODO -> list (nama, lulus, pesan)

    def cek(self, todo, nama, fn):
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                pesan = fn()
            self.hasil.setdefault(todo, []).append((nama, True, pesan or ""))
        except NotImplementedError as exc:
            self.hasil.setdefault(todo, []).append((nama, False, "belum dikerjakan (%s)" % exc))
        except AssertionError as exc:
            self.hasil.setdefault(todo, []).append((nama, False, str(exc) or "assert gagal"))
        except Exception as exc:  # noqa: BLE001
            self.hasil.setdefault(todo, []).append((nama, False, "%s: %s" % (type(exc).__name__, exc)))


@contextlib.contextmanager
def tukar(ns, **nilai):
    """Ganti sementara variabel global notebook (fungsi notebook membaca global dari ns)."""
    lama = {k: ns.get(k, KeyError) for k in nilai}
    ns.update(nilai)
    try:
        yield
    finally:
        for k, v in lama.items():
            if v is KeyError:
                ns.pop(k, None)
            else:
                ns[k] = v


def butuh(ns, *nama):
    hilang = [n for n in nama if n not in ns]
    if hilang:
        raise AssertionError("fungsi/variabel belum terdefinisi: " + ", ".join(hilang))


# ============================================================ uji per TODO
def uji_todo(ns, tmp):
    import numpy as np
    import pandas as pd

    U = Uji()

    # ---------------- TODO-1 ingest_file
    def t1():
        butuh(ns, "ingest_file", "SOURCES", "read_manifest")
        lake = tmp / "t1" / "lakehouse"
        (lake / "_meta").mkdir(parents=True)
        src = tmp / "t1" / "x_twitter_stream.jsonl"
        src.write_text('{"id_str":"tw_1","text":"halo"}\n', encoding="utf-8")
        with tukar(ns, LAKE_DIR=lake, LANDING_DIR=lake / "_landing",
                   MANIFEST_PATH=lake / "_meta" / "ingestion_manifest.jsonl"):
            r1 = ns["ingest_file"]("x", src, batch_id="uji", ingest_date="2026-11-20", watermark="2026-11-19")
            m1 = ns["read_manifest"]()
            r2 = ns["ingest_file"]("x", src, batch_id="uji", ingest_date="2026-11-20")
            m2 = ns["read_manifest"]()
        assert isinstance(r1, dict) and r1.get("status") == "ingested", "run pertama harus status 'ingested'"
        tujuan = lake / "_landing" / "source=x" / "ingest_date=2026-11-20" / "batch_id=uji" / src.name
        assert tujuan.exists(), "berkas tidak ada di path landing yang diminta"
        assert len(m1) == 1, "manifest harus berisi 1 entri setelah run pertama (ada %d)" % len(m1)
        wajib = {"source", "batch_id", "ingest_date", "file_name", "landing_path", "bytes", "checksum",
                 "format", "source_system", "schema_version", "watermark", "ingested_at", "status"}
        kurang = wajib - set(m1.columns)
        assert not kurang, "kunci manifest kurang: %s" % sorted(kurang)
        e = m1.iloc[0]
        assert e["landing_path"] == "_landing/source=x/ingest_date=2026-11-20/batch_id=uji/" + src.name, \
            "landing_path harus relatif terhadap LAKE_DIR dengan pemisah '/'"
        assert e["checksum"] == ns["sha256_file"](src), "checksum bukan SHA-256 berkas"
        assert e["watermark"] == "2026-11-19", "watermark tidak tercatat"
        assert r2.get("status") == "skipped", "run kedua dengan checksum sama harus 'skipped'"
        assert len(m2) == 1, "run ulang tidak boleh menambah entri manifest"
        # isi berubah → harus di-ingest lagi
        src.write_text('{"id_str":"tw_1","text":"halo lagi"}\n', encoding="utf-8")
        with tukar(ns, LAKE_DIR=lake, LANDING_DIR=lake / "_landing",
                   MANIFEST_PATH=lake / "_meta" / "ingestion_manifest.jsonl"):
            r3 = ns["ingest_file"]("x", src, batch_id="uji", ingest_date="2026-11-20")
            m3 = ns["read_manifest"]()
        assert r3.get("status") == "ingested" and len(m3) == 2, "isi berubah (checksum beda) harus di-ingest ulang"
        return "idempoten, path & manifest benar"
    U.cek(1, "landing + manifest + idempotensi checksum", t1)

    # ---------------- TODO-2 run_micro_batches
    def t2():
        butuh(ns, "run_micro_batches", "load_checkpoint", "SOURCES")
        inbox = tmp / "t2" / "inbox"
        for d in ("dt=2026-12-02", "dt=2026-12-01", "dt=2026-12-03"):
            (inbox / d).mkdir(parents=True)
            (inbox / d / ns["SOURCES"]["x"]["file"]).write_text("{}\n", encoding="utf-8")
        (inbox / "dt=2026-12-01" / ns["SOURCES"]["forum"]["file"]).write_text("x\n", encoding="utf-8")
        panggilan = []

        def rekam(source, path, batch_id, ingest_date=None, watermark=None):
            panggilan.append((source, Path(path).parent.name, batch_id, ingest_date, watermark))
            return {"status": "ingested"}

        cp_path = tmp / "t2" / "checkpoint.json"
        with tukar(ns, INBOX_DIR=inbox, CHECKPOINT_PATH=cp_path, ingest_file=rekam):
            df1 = ns["run_micro_batches"](pause=0, limit=2)
            cp1 = ns["load_checkpoint"]()
            df2 = ns["run_micro_batches"](pause=0)
            cp2 = ns["load_checkpoint"]()
            n_setelah = len(panggilan)
            df3 = ns["run_micro_batches"](pause=0)
        assert len(df1) == 2, "limit=2 harus memproses tepat 2 batch (didapat %d)" % len(df1)
        urutan = [p[2] for p in panggilan[:3]]
        assert urutan == ["dt=2026-12-01", "dt=2026-12-01", "dt=2026-12-02"], \
            "batch harus diproses urut naik, semua sumber yang ada (didapat %s)" % urutan
        assert all(p[1] == p[2] for p in panggilan), "batch_id harus nama folder batch"
        assert all(p[3] == p[2].split("=")[1] for p in panggilan), "ingest_date harus tanggal dari nama folder"
        assert panggilan[0][4] is None and panggilan[2][4] == "2026-12-01", \
            "watermark yang dikirim harus watermark checkpoint SEBELUM batch diproses"
        assert cp1.get("processed_batches") == ["dt=2026-12-01", "dt=2026-12-02"], "checkpoint processed_batches salah"
        assert cp1.get("watermark") == "2026-12-02", "watermark checkpoint harus tanggal batch terakhir"
        assert len(df2) == 1 and cp2.get("watermark") == "2026-12-03", "run kedua harus melanjutkan dari checkpoint"
        assert len(df3) == 0 and len(panggilan) == n_setelah, "run ketiga tidak boleh memproses apa pun"
        kolom = {"batch", "sumber", "watermark_sebelum", "watermark_sesudah"}
        assert kolom <= set(df1.columns), "kolom riwayat kurang: %s" % sorted(kolom - set(df1.columns))
        return "urutan, limit, checkpoint & watermark benar"
    U.cek(2, "checkpoint, watermark, limit, lanjut dari posisi terakhir", t2)

    # ---------------- TODO-3 parse_jsonl
    def t3():
        butuh(ns, "parse_jsonl")
        p = tmp / "t3.jsonl"
        p.write_text("\n".join([
            '{"id_str":"tw_1","created_at":"2026-11-01T10:00:00+07:00","text":"OVO mantap"}',
            '',
            '{"id_str":"tw_2","text":"terpotong',
            '{"id_str":"tw_3","text":null}',
            '{"text":"tanpa id"}',
            '{"id_str":"tw_4","text":"","author":{"username":"a"}}',
        ]) + "\n", encoding="utf-8")
        rows, errors = ns["parse_jsonl"](p)
        assert [r["record_id"] for r in rows] == ["tw:tw_1", "tw:tw_4"], \
            "row valid harus tw:tw_1 dan tw:tw_4 (text kosong tetap valid, hanya null yang ditolak)"
        assert sorted(e["line"] for e in errors) == [2, 3, 4, 5], "nomor baris error harus 2,3,4,5 (mulai dari 1)"
        r = rows[0]
        assert r["record_type"] == "tweet" and r["parent_id"] is None and r["brand_hint"] is None, "field row salah"
        assert r["event_time"] == "2026-11-01T10:00:00+07:00", "event_time harus dari created_at"
        assert json.loads(r["payload"])["text"] == "OVO mantap", "payload harus JSON string objek asli"
        assert all({"line", "error", "raw"} <= set(e) for e in errors), "error wajib berisi line, error, raw"
        return "2 valid, 4 dikarantina"
    U.cek(3, "poison record (kosong, terpotong, null, tanpa id)", t3)

    # ---------------- TODO-4 clean_text + sentiment_score
    def t4a():
        butuh(ns, "clean_text", "SLANG")
        f = ns["clean_text"]
        kasus = [
            ("Gak bisa TOPUP!! @cs_ovo https://t.co/x #OVOerror", "tidak bisa topup ovoerror"),
            ("<b>Promo</b> GoPay gpp lah, www.contoh.com", "promo gopay tidak apa apa lah"),
            ("Udh   2x   gagal…  yg ini bener²   parah", "sudah 2x gagal yang ini bener2 parah"),
        ]
        for teks, harap in kasus:
            hasil = f(teks)
            assert isinstance(hasil, tuple) and len(hasil) == 2, "kembalian harus (teks, tokens)"
            assert hasil[0] == harap, "clean_text(%r) = %r, seharusnya %r" % (teks, hasil[0], harap)
            assert hasil[1] == harap.split(), "tokens harus sama dengan teks bersih yang di-split"
        assert f(None) == ("", []) and f("   ") == ("", []), "input kosong/None harus ('', [])"
        return "%d kasus cocok" % len(kasus)

    def t4b():
        butuh(ns, "sentiment_score", "POS_WORDS", "NEG_WORDS")
        f = ns["sentiment_score"]
        kasus = [
            (["aplikasi", "bagus", "dan", "cepat"], 2),
            (["aplikasi", "kurang", "bagus"], -1),
            (["belum", "pernah", "sekali", "lambat"], 1),       # negator tepat 3 token sebelumnya
            (["kurang", "satu", "dua", "tiga", "lambat"], -1),  # negator 4 token sebelumnya: tidak berlaku
            (["tidak", "bagus"], -2),                           # "tidak" juga ada di leksikon negatif
            (["error", "gagal", "kecewa"], -3),
            (["biasa", "saja"], 0),
            ([], 0),
        ]
        for tok, harap in kasus:
            assert f(tok) == harap, "sentiment_score(%s) = %s, seharusnya %s" % (tok, f(tok), harap)
        return "%d kasus cocok" % len(kasus)
    U.cek(4, "clean_text: urutan pembersihan + slang", t4a)
    U.cek(4, "sentiment_score: leksikon + jendela negasi 3 token", t4b)

    # ---------------- TODO-5 evaluate_dq
    def t5():
        butuh(ns, "evaluate_dq")
        df = pd.DataFrame({
            "doc_id": ["a", "b", "b", None, "e", "f"],
            "channel": ["x", "instagram", "tiktok", "playstore", "forum", "x"],
            "created_at": pd.to_datetime(["2026-11-01", "2019-05-01", "2026-11-02", None, "2026-11-03", "2026-11-04"]),
            "text_clean": ["bagus", "", "ok", "", "mantap", "bagus"],
            "rating": [None, 5, 7, 0, None, 3],
            "brand_code": ["ovo", "unknown", "dana", "gopay", "unknown", "ovo"],
            "text_hash": ["h1", "h2", "h3", "h4", "h5", "h1"],
        })
        dq = ns["evaluate_dq"](df)
        assert list(dq["kode"]) == ["DQ0%d" % i for i in range(1, 9)], "harus 8 aturan DQ01..DQ08 berurutan"
        for kol in ("kode", "aturan", "lolos", "gagal", "pass_rate", "kritis"):
            assert kol in dq.columns, "kolom %s tidak ada" % kol
        harap_gagal = [2, 1, 1, 2, 1, 2, 2, 1]
        didapat = [int(x) for x in dq["gagal"]]
        beda = ["DQ0%d: gagal=%d (seharusnya %d)" % (i + 1, d, h)
                for i, (d, h) in enumerate(zip(didapat, harap_gagal)) if d != h]
        assert not beda, "; ".join(beda)
        assert list(dq["kritis"].astype(bool)) == [True, True, True, True, False, False, False, False], \
            "DQ01–DQ04 kritis, DQ05–DQ08 tidak"
        assert abs(float(dq.loc[1, "pass_rate"]) - 83.33) < 0.01, "pass_rate harus persen 2 desimal"
        return "8 aturan, jumlah gagal tepat"
    U.cek(5, "8 aturan DQ pada data uji", t5)

    # ---------------- TODO-6 quarantine_and_dedup
    def t6():
        butuh(ns, "quarantine_and_dedup")
        df = pd.DataFrame({
            "doc_id":     ["d1", "d1", "d2", "d3", "d4", "d5", "d6", "d7", "d1"],
            "channel":    ["x", "x", "x", "x", "playstore", "instagram", "instagram", "forum", "x"],
            "created_at": pd.to_datetime(["2026-11-01"] * 3 + [None] + ["2026-11-02"] * 5),
            "text_clean": ["lama", "versi baru", "versi baru", "ada", "", "sama persis", "sama persis", "", "x"],
            "text_hash":  ["h_a", "h_b", "h_b", "h_c", "h_e", "h_s", "h_s", "h_f", "h_x"],
            "batch_id":   ["initial", "dt=2026-11-16", "initial", "initial", "initial", "initial",
                           "initial", "initial", "dt=2026-11-15"],
            "ingested_at": ["2026-11-20T10:00:00+07:00", "2026-11-20T10:00:05+07:00", "2026-11-20T10:00:00+07:00",
                            "2026-11-20T10:00:00+07:00", "2026-11-20T10:00:00+07:00", "2026-11-20T10:00:00+07:00",
                            "2026-11-20T10:00:00+07:00", "2026-11-20T10:00:00+07:00", "2026-11-20T10:00:09+07:00"],
            "file": ["f"] * 9,
        })
        kolom_asli = list(df.columns)
        bersih, karantina, dup_id, dup_text = ns["quarantine_and_dedup"](df.copy())
        assert sorted(karantina["doc_id"]) == ["d3", "d7"], \
            "karantina harus d3 (tanpa tanggal) dan d7 (teks kosong non-playstore); didapat %s" % sorted(karantina["doc_id"])
        assert dup_id == 2, "dup_id harus 2 (d1 muncul 3x), didapat %s" % dup_id
        d1 = bersih[bersih["doc_id"] == "d1"]
        assert len(d1) == 1 and d1.iloc[0]["text_clean"] == "versi baru", \
            "d1 harus dari batch terbaru (dt=2026-11-16), bukan ingested_at terbaru dari batch lebih lama"
        assert dup_text == 2, "dup_text harus 2 (d2 vs d1 'versi baru', d6 vs d5), didapat %s" % dup_text
        assert sorted(bersih["doc_id"]) == ["d1", "d4", "d5"], \
            "hasil bersih harus d1, d4 (playstore rating-only), d5; didapat %s" % sorted(bersih["doc_id"])
        assert list(bersih.columns) == kolom_asli, "kolom bantu harus dihapus (kolom = kolom asli)"
        assert list(bersih.index) == list(range(len(bersih))), "index harus di-reset"
        b2 = ns["quarantine_and_dedup"](df.sample(frac=1, random_state=7).copy())[0]
        assert sorted(map(tuple, b2[["doc_id", "text_clean"]].values)) == \
            sorted(map(tuple, bersih[["doc_id", "text_clean"]].values)), "hasil berubah bila urutan input diacak"
        return "karantina, prioritas batch, dedup teks, deterministik"
    U.cek(6, "karantina + prioritas upsert + dedup teks + deterministik", t6)

    # ---------------- TODO-7 build_fact
    def t7():
        butuh(ns, "build_fact")
        silver = pd.DataFrame({
            "doc_id": ["s2", "s1", "s3"], "dt": ["2026-11-02", "2026-11-01", "2026-11-02"],
            "brand_code": ["ovo", "dana", "unknown"], "channel": ["x", "forum", "x"],
            "sentiment": ["positif", "negatif", "netral"], "sentiment_score": [2, -1, 0],
            "rating": [np.nan, 4.0, np.nan], "engagement": [10, 0, 3], "aspect": ["promo", "cs", "lainnya"],
            "char_len": [20, 15, 5], "word_count": [4, 3, 1], "is_late": [False, True, False],
            "batch_id": ["initial", "dt=2026-11-15", "initial"], "text_raw": ["a", "b", "c"],
        })
        dim_date = pd.DataFrame({"date_key": [20261101, 20261102], "date": ["2026-11-01", "2026-11-02"]})
        dim_brand = pd.DataFrame({"brand_key": [1, 2, 9], "brand_code": ["dana", "ovo", "unknown"]})
        dim_channel = pd.DataFrame({"channel_key": [1, 2], "channel_code": ["forum", "x"]})
        topik = pd.DataFrame({"doc_id": ["s1", "s2"], "topic_id": [3, 0]})
        fact = ns["build_fact"](silver, (dim_date, dim_brand, dim_channel), topik)
        harap = ["doc_key", "doc_id", "date_key", "brand_key", "channel_key", "topic_id", "sentiment",
                 "sentiment_score", "rating", "engagement", "aspect", "char_len", "word_count", "is_late", "batch_id"]
        assert list(fact.columns) == harap, "kolom/urutan kolom fakta salah: %s" % list(fact.columns)
        assert len(fact) == 3 and fact["doc_id"].is_unique, "grain harus 1 baris per dokumen"
        assert list(fact["doc_key"]) == [1, 2, 3], "doc_key harus 1..n"
        f = fact.set_index("doc_id")
        assert f.loc["s1", "date_key"] == 20261101 and f.loc["s2", "brand_key"] == 2 \
            and f.loc["s3", "brand_key"] == 9 and f.loc["s1", "channel_key"] == 1, "lookup surrogate key salah"
        assert f.loc["s1", "topic_id"] == 3 and pd.isna(f.loc["s3", "topic_id"]), "topic_id harus left-join"
        assert "text_raw" not in fact.columns, "teks mentah tidak boleh masuk fakta"
        return "kolom, surrogate key, left-join topik benar"
    U.cek(7, "surrogate key, grain, urutan kolom", t7)

    # ---------------- TODO-8 set_current_version
    def t8():
        butuh(ns, "set_current_version")
        state = tmp / "t8" / "tables"
        (state / "tbl").mkdir(parents=True)
        for v, rows in ((1, 10), (2, 15)):
            (state / "tbl" / ("v%03d.json" % v)).write_text(json.dumps({"version": v, "rows": rows, "files": []}))
        (state / "tbl" / "current.json").write_text(json.dumps({"version": 2}))
        data_dir = tmp / "t8"
        sebelum = sorted(p.name for p in data_dir.rglob("*"))
        with tukar(ns, STATE_DIR=state):
            snap = ns["set_current_version"]("tbl", 1)
            cur = json.loads((state / "tbl" / "current.json").read_text())
            try:
                ns["set_current_version"]("tbl", 7)
                raise AssertionError("versi yang tidak ada harus melempar ValueError")
            except ValueError:
                pass
        assert cur.get("version") == 1, "current.json harus menunjuk versi 1"
        assert isinstance(snap, dict) and snap.get("rows") == 10, "harus mengembalikan snapshot versi tujuan"
        assert sorted(p.name for p in data_dir.rglob("*")) == sebelum, "rollback tidak boleh membuat/menghapus berkas"
        return "pointer pindah, versi tak ada → ValueError"
    U.cek(8, "rollback pointer + validasi versi", t8)

    # ---------------- TODO-9 compact_partitions + pilih_partisi
    def t9a():
        butuh(ns, "compact_partitions", "commit_snapshot", "live_files")
        lake = tmp / "t9" / "lakehouse"
        root = lake / "bronze" / "uji_compact"
        p1, p2 = root / "source=x" / "ingest_date=2026-11-18", root / "source=ig" / "ingest_date=2026-11-18"
        p1.mkdir(parents=True)
        p2.mkdir(parents=True)
        for k in range(3):
            pd.DataFrame({"a": range(k * 4, k * 4 + 4)}).to_parquet(p1 / ("part-%d.parquet" % k), index=False)
        pd.DataFrame({"a": [99]}).to_parquet(p2 / "part-0.parquet", index=False)
        tables = dict(ns["TABLES"])
        tables["uji_compact"] = root
        layer = dict(ns["LAYER_OF"])
        layer["uji_compact"] = "bronze"
        state = lake / "_meta" / "tables"
        with tukar(ns, LAKE_DIR=lake, STATE_DIR=state, CATALOG_PATH=lake / "_meta" / "catalog.json",
                   TABLES=tables, LAYER_OF=layer):
            ns["commit_snapshot"]("uji_compact", "append", "awal")
            snap, n = ns["compact_partitions"]("uji_compact")
            live = ns["live_files"]("uji_compact")
            snap2, n2 = ns["compact_partitions"]("uji_compact")
        assert n == 1, "harus 1 partisi dipadatkan (didapat %s)" % n
        assert sorted(live) == sorted(["bronze/uji_compact/source=ig/ingest_date=2026-11-18/part-0.parquet",
                                       "bronze/uji_compact/source=x/ingest_date=2026-11-18/compact-000.parquet"]), \
            "berkas aktif setelah compaction salah: %s" % live
        assert len(pd.read_parquet(p1 / "compact-000.parquet")) == 12, "jumlah baris partisi harus tetap 12"
        assert len(list((root / "_stale").glob("*.parquet"))) == 3, "3 berkas lama harus dipindah ke _stale"
        assert snap["version"] == 2 and snap["op"] == "compact", "harus membuat snapshot baru op='compact'"
        assert n2 == 0 and snap2["version"] == 2, "compaction kedua tidak boleh membuat versi baru"
        return "1 partisi, baris tetap, _stale, snapshot benar"

    def t9b():
        butuh(ns, "pilih_partisi")
        state = tmp / "t9b" / "tables"
        (state / "tbl").mkdir(parents=True)
        files = ["silver/s/v003/channel=x/dt=2026-10-31/part-000.parquet",
                 "silver/s/v003/channel=x/dt=2026-11-01/part-000.parquet",
                 "silver/s/v003/channel=playstore/dt=2026-11-15/part-000.parquet",
                 "silver/s/v003/channel=xx/dt=2026-11-30/part-000.parquet",
                 "silver/s/v003/channel=forum/part-000.parquet"]
        (state / "tbl" / "v003.json").write_text(json.dumps({"version": 3, "files": files}))
        (state / "tbl" / "v001.json").write_text(json.dumps({"version": 1, "files": files[:1]}))
        (state / "tbl" / "current.json").write_text(json.dumps({"version": 3}))
        with tukar(ns, STATE_DIR=state):
            f = ns["pilih_partisi"]
            assert f("tbl")[1] == files, "tanpa filter harus semua berkas versi aktif"
            assert f("tbl", channel="x")[1] == files[:2], "channel harus sama persis (bukan 'xx')"
            assert f("tbl", dt_from="2026-11-01", dt_to="2026-11-30")[1] == files[1:4], \
                "rentang dt inklusif; berkas tanpa dt dibuang"
            assert f("tbl", channel="x", dt_from="2026-11-01")[1] == files[1:2], "filter gabungan salah"
            snap, sel = f("tbl", version=1)
            assert snap["version"] == 1 and sel == files[:1], "parameter version harus membaca snapshot itu"
        return "filter channel, rentang dt, versi"
    U.cek(9, "compaction partisi kecil", t9a)
    U.cek(9, "partition pruning dari path", t9b)

    # ---------------- TODO-10 jalankan_dag
    def t10():
        butuh(ns, "jalankan_dag")
        jejak = {"b": 0, "c": 0}

        def a():
            return {"ok": 1}

        def b():
            jejak["b"] += 1
            if jejak["b"] == 1:
                raise TimeoutError("sementara")
            return {"ok": 2}

        def c():
            jejak["c"] += 1
            raise ValueError("permanen")

        def lambat():
            time.sleep(0.05)
            return {}

        dag = [
            {"id": "A", "fn": a, "depends": [], "retries": 0, "sla": 10},
            {"id": "B", "fn": b, "depends": ["A"], "retries": 1, "sla": 10},
            {"id": "C", "fn": c, "depends": ["A"], "retries": 2, "sla": 10},
            {"id": "D", "fn": a, "depends": ["B", "C"], "retries": 0, "sla": 10},
            {"id": "E", "fn": lambat, "depends": ["B"], "retries": 0, "sla": 0.01},
        ]
        run_dir = tmp / "t10"
        run_dir.mkdir()
        with tukar(ns, RUN_DIR=run_dir):
            hasil, ring = ns["jalankan_dag"](dag, label="uji", verbose=False)
        h = hasil.set_index("task")
        for kol in ("status", "attempts", "detik", "sla_detik", "sla_ok", "detail"):
            assert kol in h.columns, "kolom %s tidak ada" % kol
        assert list(h["status"]) == ["success", "success", "failed", "skipped", "success"], \
            "status A..E salah: %s" % list(h["status"])
        assert list(h["attempts"]) == [1, 2, 3, 0, 1], "attempts A..E salah: %s" % list(h["attempts"])
        assert jejak["c"] == 3, "task dengan retries=2 harus dicoba total 3 kali"
        assert h.loc["E", "sla_ok"] == False and pd.isna(h.loc["C", "sla_ok"]), "sla_ok salah"  # noqa: E712
        assert "ValueError" in h.loc["C", "detail"], "detail task gagal harus berisi nama exception"
        assert ring["tasks_success"] == 3 and ring["tasks_failed"] == 1 and ring["sla_violations"] == 1, \
            "ringkasan run salah"
        assert ring["run_id"].startswith("run_") and ring["run_id"].endswith("_uji"), "format run_id salah"
        berkas = list(run_dir.glob("run_*.json"))
        assert len(berkas) == 1, "run log JSON harus ditulis ke RUN_DIR"
        isi = json.loads(berkas[0].read_text(encoding="utf-8"))
        assert {"run_id", "label", "started_at", "finished_at", "tasks_total", "tasks_success",
                "tasks_failed", "total_detik", "sla_violations", "tasks"} <= set(isi), "kunci run log kurang"
        return "dependensi, retry, skip, SLA, run log benar"
    U.cek(10, "dependensi, retry, skip, SLA, run log", t10)
    return U


# ============================================================ uji end-to-end
def uji_e2e(ns, gagal, kerja):
    import pandas as pd

    hasil = []

    def tambah(nama, lulus, info):
        hasil.append((nama, lulus, info))

    tambah("Notebook berjalan sampai akhir", gagal is None,
           "OK" if gagal is None else "berhenti di sel %d → %s" % (gagal["sel"], gagal["error"]))
    if gagal is not None:
        return hasil, {}

    # Submission yang menghapus scaffolding tidak boleh membuat pengecek crash.
    hilang = [n for n in ("read_table", "RUN_DIR", "LAKE_DIR", "META_DIR") if n not in ns]
    if hilang:
        tambah("Scaffolding notebook lengkap", False,
               "variabel/fungsi tidak ditemukan: " + ", ".join(hilang))
        return hasil, {}

    rt = ns["read_table"]
    bronze, _ = rt("bronze_events")
    silver, _ = rt("silver_docs")
    fact, _ = rt("gold_fact_feedback")
    metrik, _ = rt("gold_metrics")
    dq, _ = rt("gold_dq_report")
    angka = {"bronze": len(bronze), "silver": len(silver), "fact": len(fact),
             "dq": round(float(dq["pass_rate"].mean()), 2) if len(dq) else None,
             "akurasi3": float(metrik.loc[metrik["metrik"] == "akurasi_3_kelas", "nilai"].iloc[0]) if len(metrik) else None}

    tambah("Silver unik per doc_id", bool(silver["doc_id"].is_unique), "%d dokumen" % len(silver))
    tambah("Fakta = silver & FK lengkap",
           len(fact) == len(silver) and bool(fact[["date_key", "brand_key", "channel_key"]].notna().all().all()),
           "%d baris fakta" % len(fact))
    tambah("Skor DQ akhir ≥ 95%", angka["dq"] is not None and angka["dq"] >= 95, "%s%%" % angka["dq"])
    runs = sorted((ns["RUN_DIR"]).glob("run_*.json"))
    terakhir = json.loads(runs[-1].read_text(encoding="utf-8")) if runs else {}
    tambah("DAG: ≥ 2 run, run terakhir semua task sukses",
           len(runs) >= 2 and terakhir.get("tasks_success") == terakhir.get("tasks_total"),
           "%d run log; terakhir %s/%s sukses" % (len(runs), terakhir.get("tasks_success"), terakhir.get("tasks_total")))
    serving = ns["LAKE_DIR"] / "gold" / "serving" / "kpi_snapshot.json"
    tambah("Snapshot KPI serving ada", serving.exists(), "kpi_snapshot.json")
    lineage = ns["META_DIR"] / "lineage.json"
    tambah("Lineage tersimpan", lineage.exists(), "_meta/lineage.json")
    return hasil, angka


# ============================================================ cek tulisan (✍️)
def cek_tulisan(nb_path):
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    sisa = {}
    for c in nb["cells"]:
        if c["cell_type"] != "markdown":
            continue
        s = "".join(c["source"])
        judul = next((l.strip("# ").strip() for l in s.splitlines() if l.startswith("#")), "?")
        n = s.count("✍️ …") + s.count("> ✍️ Jawaban:\n") + (1 if s.rstrip().endswith("> ✍️ Jawaban:") else 0)
        if n:
            sisa[judul] = n
    return sisa


# ============================================================ laporan
def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Pengecek otomatis Tugas Lakehouse (versi individu).")
    parser.add_argument("notebook", nargs="?",
                        help="berkas .ipynb yang diperiksa (default: notebook terbaru di folder ini)")
    parser.add_argument("--out", default=None,
                        help="path laporan hasil (default: hasil_cek.md di folder pengecek)")
    args = parser.parse_args(argv)

    nb_path = pilih_notebook(args.notebook)
    out_path = Path(args.out) if args.out else (HERE / "hasil_cek.md")
    if not out_path.is_absolute():
        out_path = Path.cwd() / out_path
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sidik = hashlib.sha256(nb_path.read_bytes()).hexdigest()
    sidik_cek = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()

    print("Notebook :", nb_path.name)
    print("SHA-256  :", sidik[:16], "...")
    tmp = Path(tempfile.mkdtemp(prefix="cek_lakehouse_"))
    kerja = tmp / "proyek"
    kerja.mkdir()
    shutil.copytree(HERE / "dataset", kerja / "dataset",
                    ignore=shutil.ignore_patterns("dt=2026-11-18"))
    shutil.copy2(nb_path, kerja / nb_path.name)
    uji_dir = tmp / "uji"
    uji_dir.mkdir()

    print("Menjalankan notebook di folder sementara ... (±1–3 menit)")
    ns, gagal, durasi, _log = jalankan_notebook(kerja / nb_path.name, kerja)
    print("Selesai dalam %.1f detik%s" % (durasi, "" if gagal is None else " — BERHENTI di sel %d" % gagal["sel"]))

    U = uji_todo(ns, uji_dir)
    e2e, angka = uji_e2e(ns, gagal, kerja)
    tulisan = cek_tulisan(nb_path)

    skor_total, baris_todo = 0.0, []
    for n in sorted(POIN):
        tes = U.hasil.get(n, [])
        lulus = sum(1 for t in tes if t[1])
        skor = POIN[n] * lulus / len(tes) if tes else 0
        skor_total += skor
        baris_todo.append((n, lulus, len(tes), skor, tes))

    lulus_kode = all(l == t and t > 0 for _, l, t, _, _ in baris_todo)
    lulus_e2e = bool(e2e) and all(ok for _, ok, _ in e2e)
    status = "LULUS" if (lulus_kode and lulus_e2e) else "BELUM LULUS"

    out = []
    out.append("# Hasil Pengecekan Otomatis — Tugas Lakehouse (Individu)\n")
    out.append("- Notebook: `%s`" % nb_path.name)
    out.append("- SHA-256 notebook: `%s`" % sidik)
    out.append("- SHA-256 pengecek: `%s`" % sidik_cek)
    out.append("- Waktu cek: %s" % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    out.append("- Durasi eksekusi: %.1f detik\n" % durasi)
    out.append("## Ringkasan\n")
    out.append("**Skor otomatis bagian kode: %.1f / 60**\n" % skor_total)
    out.append("| Pemeriksaan | Hasil |")
    out.append("|---|---|")
    out.append("| 10 TODO kode | %s |" % ("LULUS" if lulus_kode else "BELUM LULUS"))
    out.append("| TODO lulus penuh | %d/10 |" % sum(1 for _, l, t, _, _ in baris_todo if t and l == t))
    out.append("| Pipeline end-to-end | %s |" % ("LULUS" if lulus_e2e else "BELUM LULUS"))
    out.append("| **Status kelulusan otomatis** | **%s** |\n" % status)
    out.append("> Skor 60 hanya mencakup TODO kode. Bagian desain, analisis, kualitas kode, dan demo "
               "dinilai dosen sesuai rubrik. Status **BELUM LULUS** berarti pipeline belum berjalan "
               "utuh; menurut rubrik, nilai Bagian B dibatasi maksimal 30/60 sampai diperbaiki.\n")
    out.append("| TODO | Fungsi | Uji lulus | Skor |")
    out.append("|---|---|---:|---:|")
    for n, lulus, total, skor, _ in baris_todo:
        out.append("| %s TODO-%d | `%s` | %d/%d | %.1f / %d |" % ("✅" if lulus == total and total else "❌",
                                                            n, NAMA[n], lulus, total, skor, POIN[n]))
    out.append("\n## Detail uji per TODO\n")
    for n, _, _, _, tes in baris_todo:
        out.append("**TODO-%d — %s**\n" % (n, NAMA[n]))
        for nama, ok, pesan in tes:
            out.append("- %s %s — %s" % ("✅" if ok else "❌", nama, pesan))
        out.append("")
    out.append("## Uji end-to-end\n")
    for nama, ok, info in e2e:
        out.append("- %s %s — %s" % ("✅" if ok else "❌", nama, info))
    if gagal is not None:
        out.append("\n```\n%s\n```" % gagal["trace"].strip())
    if angka:
        out.append("\n## Angka Anda vs acuan\n")
        out.append("| Metrik | Anda | Acuan | Keterangan |")
        out.append("|---|---:|---:|---|")
        for k, label in (("bronze", "baris bronze"), ("silver", "dokumen silver"),
                         ("dq", "skor DQ (%)"), ("akurasi3", "akurasi 3 kelas (%)")):
            v = angka.get(k)
            sama = v is not None and abs(float(v) - ACUAN[k]) < (0.5 if k in ("dq", "akurasi3") else 1)
            out.append("| %s | %s | %s | %s |" % (label, v, ACUAN[k], "sama" if sama else "berbeda — jelaskan di laporan"))
    out.append("\n## Bagian tertulis (✍️) yang masih kosong\n")
    if tulisan:
        for judul, n in tulisan.items():
            out.append("- %s: %d isian" % (judul, n))
    else:
        out.append("- tidak ada placeholder tersisa")
    teks = "\n".join(out) + "\n"
    out_path.write_text(teks, encoding="utf-8")

    # ringkas di konsol
    print()
    for n, lulus, total, skor, _ in baris_todo:
        print("  %s TODO-%-2d %-36s %d/%d uji  %4.1f/%d" % ("✓" if lulus == total and total else "✗",
                                                         n, NAMA[n], lulus, total, skor, POIN[n]))
    print("\n  End-to-end:")
    for nama, ok, info in e2e:
        print("   %s %s — %s" % ("✓" if ok else "✗", nama, info))
    print("\nSkor otomatis bagian kode: %.1f / 60" % skor_total)
    print("TODO lulus penuh: %d/10" % sum(1 for _, l, t, _, _ in baris_todo if t and l == t))
    print("Status kelulusan otomatis: %s" % status)
    print("Laporan lengkap: %s" % out_path)
    shutil.rmtree(tmp, ignore_errors=True)
    sys.exit(0 if status == "LULUS" else 1)


if __name__ == "__main__":
    main()

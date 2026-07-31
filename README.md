# 🫁 ParuSehat — Sistem Cerdas Diagnosis Penyakit Paru-Paru

**API FastAPI + frontend Vue untuk screening risiko penyakit paru-paru.**

Menggabungkan prediksi ML hybrid (Decision Tree / Naive Bayes), skor risiko klinis, simulasi paru anatomi interaktif, dan edukasi berhenti merokok dengan sistem tier perokok.

> Proyek ini awalnya dibangun dengan Streamlit. Versi Streamlit lama masih tersimpan di
> [`archive_streamlit/`](archive_streamlit/) untuk referensi, tapi tidak lagi dipakai/dikembangkan.
> Aplikasi yang aktif sekarang murni **FastAPI (backend) + Vue 3 (frontend)** — tanpa dependensi Streamlit sama sekali.

---

## 🚀 Quick Start

**Prasyarat:** Python 3.10+, pip

```bash
# 1. Masuk ke folder project
cd Kurni-main

# 2. Install dependencies
pip install -r requirements.txt

# 3. Jalankan API (dari root project, bukan dari dalam backend/)
uvicorn backend.main:app --reload

# 4. Buka http://localhost:8000 di browser
```

> ⏱️ **Catatan:** Model dilatih di background thread saat startup (± 15–40 detik untuk 30.000+ data +
> augmentasi + GridSearch). Frontend otomatis nge-poll `/health` dan nunjukin layar loading sampai model siap.

FastAPI langsung ngelayanin frontend-nya juga (lihat `GET /`), jadi nggak perlu server terpisah —
satu proses `uvicorn` sudah cukup untuk backend + UI.

---

## 📁 Struktur Proyek

```
Kurni-main/
├── backend/
│   ├── main.py          # FastAPI app — semua endpoint API + serve frontend
│   └── constants.py     # Label kolom, help text, info model, punchline (dulu di modules/ui.py)
├── modules/              # Logic murni Python — tidak ada dependensi UI framework
│   ├── load_data.py       # Load dataset.csv
│   ├── preprocess.py      # Label encoding
│   ├── features.py        # Konversi profil → fitur numerik, augmentasi, benchmark dataset
│   ├── model.py           # Training Decision Tree & Naive Bayes (GridSearchCV + CV)
│   ├── predict.py         # Prediksi hybrid (ML + koreksi klinis)
│   ├── consultation.py    # Skor risiko klinis, BMI, kategori usia, saran
│   ├── smoking_tiers.py   # Klasifikasi tier perokok (ringan/sedang/berat) + pesan
│   ├── quit_services.py   # Konten layanan berhenti merokok (KBM, komunitas, dst)
│   ├── lung_visual.py     # Kalkulasi kerusakan paru (dipakai backend utk konsistensi angka)
│   └── lung_widget_build/ # Widget SVG interaktif paru (HTML+CSS+JS statis, di-embed via iframe)
├── frontend/
│   └── index.html        # SPA Vue 3 (CDN, tanpa build step) — semua halaman ada di sini
├── data/
│   └── dataset.csv
├── archive_streamlit/     # Versi Streamlit lama — arsip, tidak dipakai lagi
└── requirements.txt
```

---

## 🔌 Endpoint API

| Endpoint | Metode | Kegunaan |
|---|---|---|
| `/health` | GET | Cek status model (sudah siap dilatih atau belum) |
| `/beranda` | GET | Ringkasan dataset + model terbaik untuk halaman Beranda |
| `/preprocessing` | GET | Preview data mentah, hasil encoding, dan mapping label |
| `/metrics` | GET | Semua metrik model (split, tuning, CV, confusion matrix, ROC, feature importance) |
| `/features` | GET | Daftar nama fitur numerik model |
| `/dataset/sample` | GET | Contoh baris dataset |
| `/dataset/options` | GET | Opsi dropdown form konsultasi + label/help text |
| `/lung/tier` | GET | Kalkulasi kerusakan paru + tier perokok + konten quit (live, tanpa panggil model ML) |
| `/predict` | POST | Prediksi hybrid lengkap (ML + skor klinis + tier + saran) |
| `/lung-widget` | GET | Fragmen HTML widget simulasi paru (di-embed via `<iframe>` di frontend) |
| `/` | GET | Serve `frontend/index.html` |

---

## 🧠 Alur Machine Learning

```
Dataset (30.000+ baris)
    → Konversi ke fitur numerik (range: umur, pack-years, batang/hari, lama merokok, dst)
    → Augmentasi sampel dalam range
    → Split Train (64%) / Val (16%) / Test (20%), stratified
    → GridSearchCV + 5-Fold CV (Decision Tree & Naive Bayes)
    → Model + tolok ukur dataset (benchmark)
    → Prediksi hybrid: hasil ML digabung dengan skor risiko klinis (aturan keras untuk profil
      perokok berat, supaya tidak terlewat meskipun probabilitas ML rendah)
```

Model dilatih sekali saat startup backend dan disimpan di memori (`app.state.store`) — tidak ada
persistensi ke disk, jadi setiap restart server akan melatih ulang.

---

## 🫁 Simulasi Paru Interaktif

Widget paru (`modules/lung_widget_build/index.html`) adalah HTML+SVG+JS mandiri yang sudah
mengatur slider dan animasinya sendiri di sisi klien (murni JavaScript, tidak butuh Python).
Backend hanya menyajikannya lewat `/lung-widget` dan menghitung ulang angka kerusakan yang sama
(`modules/lung_visual.py`) untuk data tier/skor klinis di endpoint lain, supaya angkanya konsisten
antara visual dan hasil diagnosis.

Frontend meng-embed widget ini via `<iframe srcdoc="...">` (bukan `v-html`) karena `<script>` di
dalam HTML yang di-inject lewat `innerHTML`/`v-html` tidak akan dieksekusi browser — iframe wajib
supaya animasi & slider-nya jalan. Komunikasi nilai slider ke Vue pakai `postMessage`.

---

## 🚭 Layanan Berhenti Merokok & Tier Perokok

`modules/smoking_tiers.py` mengklasifikasikan pengguna ke tier **C (ringan) / B (sedang) / S (berat)**
berdasarkan lama merokok & batang/hari, lengkap dengan quote dan tips. `modules/quit_services.py`
menyediakan konten KBM (Klinik Berhenti Merokok), komunitas/klan, quitline, dan roadmap program quit
4 fase — dikembalikan sebagai fragmen HTML siap-render (`v-html`, tanpa `<script>` jadi aman untuk itu).

---

## 📊 Dataset

Dataset (`data/dataset.csv`) berisi 30.000+ baris dengan kolom kategori: `Usia`, `Jenis_Kelamin`,
`Merokok`, `Bekerja`, `Rumah_Tangga`, `Aktivitas_Begadang`, `Aktivitas_Olahraga`, `Asuransi`,
`Penyakit_Bawaan`, dan target `Hasil` (Ya/Tidak risiko penyakit paru).

---

## ⚙️ Catatan Teknis

- Backend harus dijalankan **dari root project** (`uvicorn backend.main:app`), bukan dari dalam
  folder `backend/`, karena import modul (`from modules...`, path `data/dataset.csv`) memakai path
  relatif terhadap root.
- CORS diizinkan dari semua origin (`allow_origins=["*"]`) untuk memudahkan development.
- Tidak ada database — riwayat konsultasi (`Riwayat`) disimpan di state Vue sisi klien saja
  (hilang saat refresh), sama seperti perilaku `st.session_state` di versi Streamlit lama.

---

## 📝 Lisensi

MIT

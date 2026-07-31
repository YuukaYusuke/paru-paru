"""ParuSehat API — FastAPI backend (menggantikan app Streamlit lama, lihat archive_streamlit/).

Jalankan dari root project:
    uvicorn backend.main:app --reload
"""

import os
import random
import threading

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from backend.constants import (
    COLUMN_LABELS,
    FEATURE_HELP,
    MODEL_INFO,
    OTHER_FEATURES,
    PUNCHLINE_AMAN,
    PUNCHLINE_RISIKO,
    label_column,
)
from modules.consultation import (
    hitung_bmi,
    inferensi_status_merokok,
    kategori_bmi,
    saran_klinis_ringkas,
    umur_ke_kategori,
)
from modules.features import (
    RANGES,
    augment_range_samples,
    build_benchmarks,
    build_training_data,
    compare_to_benchmark,
    profile_to_numeric,
)
from modules.load_data import load_dataset
from modules.lung_visual import hitung_kerusakan_paru, status_label
from modules.model import train_models
from modules.predict import predict_hybrid
from modules.preprocess import FEATURE_COLUMNS, TARGET_COLUMN, preprocess_data
from modules.quit_services import get_quit_tips_and_layanan
from modules.smoking_tiers import (
    get_tier_pesan,
    hitung_tier_progress,
    klasifikasi_tier_merokok,
    render_tier_alert_html,
)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")
LUNG_WIDGET_PATH = os.path.join(BASE_DIR, "modules", "lung_widget_build", "index.html")
DATASET_PATH = os.path.join(BASE_DIR, "data", "dataset.csv")


# ---------------------------------------------------------------------------
# Request/response models
# ---------------------------------------------------------------------------

class Profile(BaseModel):
    nama: str = ""
    umur: int = 25
    jenis_kelamin: str = "Pria"
    tinggi_cm: int = 170
    berat_kg: int = 65
    batang_per_hari: int = 0
    lama_merokok: int = 0
    keluhan: str = ""


class UserInput(BaseModel):
    Merokok: str | None = None
    Bekerja: str
    Rumah_Tangga: str
    Aktivitas_Begadang: str
    Aktivitas_Olahraga: str
    Asuransi: str
    Penyakit_Bawaan: str


class PredictRequest(BaseModel):
    profile: Profile
    user_input: UserInput
    model_key: str = "dt"


# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------

app = FastAPI(title="ParuSehat API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def prepare_models():
    df = load_dataset(DATASET_PATH)
    df_processed, encoders = preprocess_data(df)

    X_num, y_num = build_training_data(df)
    X_train_aug, y_train_aug = augment_range_samples(X_num, y_num, multiplier=3)
    benchmarks = build_benchmarks(X_num, y_num)

    dt_model, nb_model, metrics, feature_names, models = train_models(X_train_aug, y_train_aug)
    metrics["training_mode"] = "range_numeric_augmented"
    metrics["benchmarks"] = benchmarks
    metrics["raw_samples"] = len(X_num)
    metrics["augmented_samples"] = len(X_train_aug)

    return {
        "df": df,
        "df_processed": df_processed,
        "encoders": encoders,
        "models": models,
        "metrics": metrics,
        "feature_names": feature_names,
        "benchmarks": benchmarks,
    }


@app.on_event("startup")
def startup_event():
    # Latih model di background thread biar startup nggak keblok.
    def _prepare():
        app.state.store = prepare_models()

    thread = threading.Thread(target=_prepare, daemon=True)
    thread.start()


def _get_store():
    store = getattr(app.state, "store", None)
    if not store:
        raise HTTPException(status_code=503, detail="Models not ready — coba lagi sebentar lagi")
    return store


# ---------------------------------------------------------------------------
# Status & data endpoints
# ---------------------------------------------------------------------------

@app.get("/health")
def health():
    ready = getattr(app.state, "store", None) is not None
    return {"status": "ok", "ready": ready}


@app.get("/metrics")
def get_metrics():
    return _get_store()["metrics"]


@app.get("/features")
def get_features():
    store = _get_store()
    return {"feature_names": store["feature_names"]}


@app.get("/dataset/sample")
def dataset_sample(n: int = 10):
    df = _get_store()["df"]
    return df.head(n).to_dict(orient="records")


@app.get("/beranda")
def beranda():
    """Ringkasan buat halaman Beranda: statistik dataset + model terbaik."""
    store = _get_store()
    df = store["df"]
    metrics = store["metrics"]
    best = metrics[metrics["best_model_key"]]

    label_counts = df["Hasil"].value_counts().to_dict()

    return {
        "dataset_count": len(df),
        "feature_count": len(FEATURE_COLUMNS),
        "best_model": metrics["best_model"],
        "best_model_key": metrics["best_model_key"],
        "best_f1": best["f1"],
        "best_roc_auc": best["roc_auc"],
        "dt": {"f1": metrics["dt"]["f1"], "roc_auc": metrics["dt"]["roc_auc"]},
        "nb": {"f1": metrics["nb"]["f1"], "roc_auc": metrics["nb"]["roc_auc"]},
        "label_distribution": label_counts,
        "pipeline_steps": [
            {"icon": "📥", "title": "Muat data", "desc": f"{len(df):,}+ baris data paru"},
            {"icon": "🔧", "title": "Preprocessing", "desc": "Label encoding per kolom"},
            {"icon": "✂️", "title": "Split data", "desc": "Train 64% · val 16% · test 20%"},
            {"icon": "🔍", "title": "Tuning", "desc": "GridSearch + validasi 5-fold"},
            {"icon": "📈", "title": "Evaluasi", "desc": "Akurasi, F1, ROC-AUC"},
            {"icon": "🩺", "title": "Konsultasi", "desc": "Prediksi + probabilitas live"},
        ],
    }


@app.get("/preprocessing")
def preprocessing():
    """Data buat halaman Dataset & Preprocessing: preview mentah, hasil encoding, mapping."""
    store = _get_store()
    df = store["df"]
    df_processed = store["df_processed"]
    encoders = store["encoders"]

    mapping_rows = []
    for col in FEATURE_COLUMNS + [TARGET_COLUMN]:
        if col in encoders:
            classes = list(encoders[col].classes_)
            for idx, label in enumerate(classes):
                mapping_rows.append({
                    "kolom": label_column(col),
                    "nilai_asli": label,
                    "nilai_encoded": idx,
                })

    return {
        "row_count": len(df),
        "col_count": len(df.columns),
        "feature_count": len(FEATURE_COLUMNS),
        "raw_preview": df.head(15).to_dict(orient="records"),
        "processed_preview": df_processed.head(15).to_dict(orient="records"),
        "encoding_map": mapping_rows,
    }


@app.get("/dataset/options")
def dataset_options():
    """Opsi dropdown + metadata form buat halaman Konsultasi."""
    store = _get_store()
    df = store["df"]

    other_features = {
        col: sorted(df[col].unique().tolist()) for col in OTHER_FEATURES
    }

    return {
        "merokok_options": sorted(df["Merokok"].unique().tolist()),
        "other_features": other_features,
        "feature_help": FEATURE_HELP,
        "column_labels": COLUMN_LABELS,
        "model_info": MODEL_INFO,
        "ranges": {k: list(v) for k, v in RANGES.items()},
    }


# ---------------------------------------------------------------------------
# Live paru / tier endpoint — dipanggil tiap slider paru berubah (ringan, tanpa ML)
# ---------------------------------------------------------------------------

@app.get("/lung/tier")
def lung_tier(lama: int = 0, batang: int = 0, umur: int | None = None):
    damage = hitung_kerusakan_paru(lama, batang)
    label, color = status_label(damage)

    tier_key = klasifikasi_tier_merokok(lama, batang)
    progress, progress_tier, progress_label = hitung_tier_progress(lama, batang)

    tier_pesan = None
    tier_alert_html = None
    quit_content = None

    if tier_key:
        tier_pesan = get_tier_pesan(tier_key, lama, batang, umur)
        tier_alert_html = render_tier_alert_html(tier_pesan)
        quit_content = get_quit_tips_and_layanan(tier_key)

    return {
        "lung_damage": damage,
        "status_label": label,
        "status_color": color,
        "tier_key": tier_key,
        "tier_pesan": tier_pesan,
        "tier_alert_html": tier_alert_html,
        "progress": progress,
        "progress_label": progress_label,
        "quit": quit_content,
    }


# ---------------------------------------------------------------------------
# Prediksi hybrid (ML + koreksi klinis) — dipanggil saat tombol "Jalankan diagnosis"
# ---------------------------------------------------------------------------

def _punchline_hasil(hasil: str, tier_key: str | None, tier_quote: str | None) -> str:
    if hasil == "Ya":
        joke = random.choice(PUNCHLINE_RISIKO)
        if tier_key and tier_quote and random.choice([True, False]):
            joke += f'<br><small>tier {tier_key}: <em>"{tier_quote}"</em></small>'
        return joke
    return random.choice(PUNCHLINE_AMAN)


@app.post("/predict")
def predict(req: PredictRequest):
    store = _get_store()
    df = store["df"]
    metrics = store["metrics"]
    benchmarks = store["benchmarks"]
    models = store["models"]

    model_key = req.model_key if req.model_key in models else "dt"
    model = models[model_key]

    profile = req.profile.model_dump()
    lama = int(profile["lama_merokok"])
    batang = int(profile["batang_per_hari"])

    profile["bmi"] = hitung_bmi(profile["berat_kg"], profile["tinggi_cm"])
    profile["bmi_kategori"] = kategori_bmi(profile["bmi"])
    profile["lung_damage"] = hitung_kerusakan_paru(lama, batang)

    kategori_usia = umur_ke_kategori(int(profile["umur"]))
    merokok_auto = inferensi_status_merokok(lama, batang)

    user_input = req.user_input.model_dump()
    user_input["Usia"] = kategori_usia
    user_input["Jenis_Kelamin"] = profile["jenis_kelamin"]
    if not user_input.get("Merokok"):
        user_input["Merokok"] = merokok_auto

    tier_key = klasifikasi_tier_merokok(lama, batang)
    tier_pesan = None
    if tier_key:
        tier_pesan = get_tier_pesan(tier_key, lama, batang, int(profile.get("umur", 0)))
        profile["smoking_tier"] = tier_key
        profile["smoking_quote"] = tier_pesan["quote"]

    numeric_values = profile_to_numeric(profile, user_input)
    tolok_ukur = compare_to_benchmark(numeric_values, benchmarks)

    result = predict_hybrid(model, numeric_values, profile, user_input)

    model_display = next(
        (name for name, info in MODEL_INFO.items() if info["key"] == model_key), model_key
    )
    result["model"] = model_display
    result["model_key"] = model_key
    result["input"] = user_input
    result["profile"] = profile
    result["tolok_ukur"] = tolok_ukur
    result["benchmark_meta"] = benchmarks["_meta"]
    result["best_model"] = metrics.get("best_model")

    if tier_key:
        result["smoking_tier"] = tier_key
        result["smoking_quote"] = tier_pesan["quote"]
        result["tier_alert_html"] = render_tier_alert_html(tier_pesan)
        result["quit"] = get_quit_tips_and_layanan(tier_key)
    elif lama < 1 and batang < 1:
        result["quit"] = {"tips": [], "layanan_html": None}

    result["punchline"] = _punchline_hasil(
        result["hasil"], tier_key, profile.get("smoking_quote")
    )
    result["saran_klinis"] = saran_klinis_ringkas(
        result["hasil"],
        int(profile.get("umur", 0)),
        user_input.get("Merokok", ""),
        user_input.get("Penyakit_Bawaan", ""),
        profile,
    )

    return result


# ---------------------------------------------------------------------------
# Frontend (Vue) + lung widget asset
# ---------------------------------------------------------------------------

@app.get("/lung-widget", response_class=HTMLResponse)
def lung_widget(batang: int = 0, lama: int = 0):
    with open(LUNG_WIDGET_PATH, encoding="utf-8") as f:
        html = f.read()
    return html.replace("__BATANG__", str(int(batang))).replace("__LAMA__", str(int(lama)))


@app.get("/")
def index():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))


app.mount("/assets", StaticFiles(directory=FRONTEND_DIR), name="frontend-assets")

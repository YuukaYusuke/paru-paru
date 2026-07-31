"""Konstanta tampilan/label — dipakai backend untuk melengkapi response API.
Diporting dari modules/ui.py versi Streamlit lama (lihat archive_streamlit/modules/ui.py).
"""

COLUMN_LABELS = {
    "Usia": "Kelompok Usia",
    "Jenis_Kelamin": "Jenis Kelamin",
    "Merokok": "Status Merokok",
    "Bekerja": "Status Bekerja",
    "Rumah_Tangga": "Rumah Tangga",
    "Aktivitas_Begadang": "Aktivitas Begadang",
    "Aktivitas_Olahraga": "Frekuensi Olahraga",
    "Asuransi": "Kepemilikan Asuransi",
    "Penyakit_Bawaan": "Penyakit Bawaan",
    "Hasil": "Risiko Penyakit Paru-Paru",
}

FEATURE_HELP = {
    "Usia": "Kelompok usia dipakai model sebagai referensi — bukan pengganti angka umur di form.",
    "Jenis_Kelamin": "Variabel demografis dari dataset.",
    "Merokok": "Status aktif/pasif; slider batang & tahun tetap dipakai untuk skor klinis.",
    "Bekerja": "Pekerjaan bisa terkait paparan debu/polusi di dataset.",
    "Rumah_Tangga": "Pola hidup rumah tangga dalam data latih.",
    "Aktivitas_Begadang": "Begadang sering ikut pola hidup yang mempengaruhi recovery paru.",
    "Aktivitas_Olahraga": "Olahraga rutin biasanya mendukung kapasitas paru.",
    "Asuransi": "Akses layanan kesehatan — variabel di dataset, bukan diagnosis.",
    "Penyakit_Bawaan": "Riwayat penyakit lain yang bisa naikkan risiko komplikasi paru.",
}

MODEL_INFO = {
    "Decision Tree": {
        "icon": "🌳",
        "desc": (
            "Decision Tree — pohon keputusan yang gampang dibaca. "
            "Hyperparameter disetel otomatis lewat GridSearch."
        ),
        "key": "dt",
    },
    "Naive Bayes": {
        "icon": "📊",
        "desc": (
            "Naive Bayes — cepat, cocok untuk fitur ter-encoding. "
            "`var_smoothing` ikut dituning."
        ),
        "key": "nb",
    },
}

OTHER_FEATURES = [
    "Bekerja",
    "Rumah_Tangga",
    "Aktivitas_Begadang",
    "Aktivitas_Olahraga",
    "Asuransi",
    "Penyakit_Bawaan",
]

PUNCHLINE_RISIKO = [
    "🔥 Menyala paru paruku!",
    "🚬 Dud ra mati, mending dud ra tekan mati",
    "💀 Udud og ilegal muas",
]

PUNCHLINE_AMAN = [
    "😊 Ra udud ra smile~",
    "✨ Paru tenang — napas lega",
    "🫁 Ngakak paru paruku",
]


def label_column(col: str) -> str:
    return COLUMN_LABELS.get(col, col.replace("_", " "))

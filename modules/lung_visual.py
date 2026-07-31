"""Visualisasi paru-paru interaktif — menghitam & rusak sesuai input merokok."""


def hitung_kerusakan_paru(lama_tahun: int, batang_hari: int) -> int:
    """Skor kerusakan 0–100 — sensitif (selaras formula widget JS)."""
    return int(round(hitung_kerusakan_float(lama_tahun, batang_hari)))


def hitung_kerusakan_float(lama_tahun: int, batang_hari: int) -> float:
    if batang_hari < 1 and lama_tahun < 1:
        return 0.0
    return min(100.0, batang_hari * 3.25 + lama_tahun * 1.65 + (batang_hari * lama_tahun) * 0.048)


def status_label(damage: int) -> tuple[str, str]:
    if damage == 0:
        return "Sehat", "#059669"
    if damage < 30:
        return "Ringan terpapar", "#ca8a04"
    if damage < 60:
        return "Rusak sedang", "#ea580c"
    if damage < 85:
        return "Rusak berat", "#dc2626"
    return "Kritis", "#7f1d1d"

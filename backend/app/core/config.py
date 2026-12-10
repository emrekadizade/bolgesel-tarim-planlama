"""Uygulama sabitleri ve yapılandırma."""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[3]
BACKEND_DIR = Path(__file__).resolve().parents[2]
DB_PATH = BACKEND_DIR / "havzaplan.db"

WATER_CRITICAL = 0.85   # %85 ve üzeri: yalnızca kuraklığa dayanıklı (kuru tarım)
WATER_STRESS = 0.70     # %70–85: su stresi uyarısı
QUOTA_WARNING = 0.70    # %71–99: yığılma uyarısı + fiyat şoku riski

# Alternatif ürüne geçişte ek havza yönlendirme desteği (TL/dekar)
SWITCH_SUPPORT_BONUS_TL = 1200.0
PRIMARY_HUB_BONUS_TL = 850.0
FEED_SUPPORT_BONUS_TL = 1100.0

CATEGORY_LABELS = {
    "meyve": "Meyve",
    "sebze": "Sebze",
    "tarla": "Tarla",
    "endustri": "Endüstri / Nakit",
    "yem": "Kaba Yem",
}

INFRA_LABELS = {
    "sera": "Sera / Örtüaltı",
    "bahce": "Bahçe / Çok yıllık",
    "tarla": "Açık tarla",
    "yem": "Yem tarlası",
}

FAMILY_LABELS = {
    "musaceae": "Muzgiller",
    "lauraceae": "Defnegiller (Subtropik)",
    "solanaceae": "Patlıcangiller (Sera)",
    "rosaceae": "Gülgiller",
    "betulaceae": "Fındık / Çok yıllık",
    "theaceae": "Çaygiller",
    "actinidiaceae": "Kivigiller",
    "oleaceae": "Zeytingiller",
    "vitaceae": "Asmagiller",
    "anacardiaceae": "Sakız Ağacıgiller",
    "poaceae": "Buğdaygiller (Tahıl)",
    "fabaceae": "Baklagiller (Azot bağlayıcı)",
    "amaranthaceae": "Ispanakgiller (Çapa)",
    "asteraceae": "Papatyagiller (Yağlık)",
    "malvaceae": "Ebegümecigiller (Endüstri)",
    "rutaceae": "Turunçgiller (Narenciye)",
    "moraceae": "Dutgiller (İncir)",
    "amaryllidaceae": "Nergisgiller (Soğan)",
    "brassicaceae": "Turpgiller (Kanola)",
    "cucurbitaceae": "Kabakgiller",
    "juglandaceae": "Cevizgiller",
    "lythraceae": "Kınagiller (Nar)",
    "papaveraceae": "Gelincikgiller (Haşhaş)",
}

NITROGEN_FIXING_FAMILIES = {"fabaceae"}
PERENNIAL_INFRA = {"bahce"}

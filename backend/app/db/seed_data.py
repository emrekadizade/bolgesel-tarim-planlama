"""Pilot havza, ürün, ekonomi, münavebe ve kullanıcı başlangıç verileri."""

from app.core.security import hash_password
from app.db.basins_30 import BASIN_RULES_30, BASINS_30

INITIAL_SAVED_WATER_M3 = 18_600_000.0

# (id, username, full_name, email, password_hash, role, region_id, cks_number, cks_document_name, verification_status)
SEED_USERS = [
    (1, "ciftci",     "Ahmet Yılmaz", "ciftci@havzaplan.tr",     hash_password("ciftci123", "salt_ciftci_2027"), "farmer",  "orta_akdeniz",   "CKS-2026-330418", "ahmet_yilmaz_cks_2026.pdf", "verified"),
    (2, "planlamaci", "Zeynep Kaya",  "planlamaci@havzaplan.tr", hash_password("plan123",   "salt_plan_2027"),   "planner", None,             None,              None,                        "verified"),
    (3, "admin",      "Mehmet Demir", "admin@havzaplan.tr",      hash_password("admin123",  "salt_admin_2027"),  "admin",   None,             None,              None,                        "verified"),
    (4, "muratkaya",  "Murat Kaya",   "murat.kaya@ornek.tr",     hash_password("murat123",  "salt_murat_2027"),  "farmer",  "buyuk_menderes", "CKS-2025-091284", "murat_kaya_cks_belgesi.pdf","pending"),
]

SEED_REGIONS = BASINS_30

# (id, name, icon, category, infra, family, water_m3, drought, min_temp, max_temp,
#  yield_kg_da, base_price_tl, cost_da, subsidy_da, plant_months, harvest_months)
SEED_PRODUCTS = [
    ("muz",      "Muz",             "🍌", "meyve",    "sera",  "musaceae",      1400, 0,  15, 37,  5200,  34.0,  108000,  1800, "Mart–Mayıs",       "Kasım–Mart"),
    ("avokado",  "Avokado",         "🥑", "meyve",    "sera",  "lauraceae",      900, 0,  10, 34,  1150, 115.0,   72000,  1600, "Nisan–Mayıs",      "Ekim–Şubat"),
    ("domates",  "Domates (Sera)",  "🍅", "sebze",    "sera",  "solanaceae",     600, 0,  12, 33,  9500,  19.0,  112000,  1400, "Eylül / Şubat",    "Aralık–Haziran"),
    ("biber",    "Biber (Sera)",    "🫑", "sebze",    "sera",  "solanaceae",     550, 0,  12, 33,  6200,  29.0,  104000,  1650, "Eylül / Şubat",    "Kasım–Haziran"),
    ("cilek",    "Çilek",           "🍓", "meyve",    "sera",  "rosaceae",       480, 0,   8, 33,  4200,  44.0,  105000,  2100, "Ekim–Kasım",       "Şubat–Haziran"),
    ("findik",   "Fındık",          "🌰", "meyve",    "bahce", "betulaceae",     350, 0,  -8, 30,   145, 145.0,   11500,  1250, "Kasım–Mart (dikim)", "Ağustos–Eylül"),
    ("cay",      "Çay",             "🍵", "endustri", "bahce", "theaceae",       420, 0,  -5, 30,  1200,  22.0,   15500,  1350, "Sonbahar–İlkbahar", "Mayıs–Ekim"),
    ("kivi",     "Kivi",            "🥝", "meyve",    "bahce", "actinidiaceae",  700, 0,  -5, 31,  2800,  42.0,   58000,  1900, "Şubat–Mart",       "Ekim–Kasım"),
    ("zeytin",   "Zeytin",          "🫒", "meyve",    "bahce", "oleaceae",       280, 1,  -7, 40,   420,  58.0,   12500,  1100, "Kasım–Mart (dikim)", "Ekim–Ocak"),
    ("uzum",     "Üzüm (Bağ)",      "🍇", "meyve",    "bahce", "vitaceae",       350, 1, -15, 38,  1400,  28.0,   21000,  1200, "Şubat–Nisan",      "Ağustos–Ekim"),
    ("fistik",   "Antep Fıstığı",   "🥜", "meyve",    "bahce", "anacardiaceae",  250, 1, -10, 42,   135, 310.0,   19500,  1500, "Kasım–Şubat",      "Ağustos–Eylül"),
    ("bugday",   "Buğday",          "🌾", "tarla",    "tarla", "poaceae",        150, 1, -20, 37,   380,  11.5,    2450,   950, "Ekim–Kasım",       "Haziran–Temmuz"),
    ("arpa",     "Arpa",            "🌾", "tarla",    "tarla", "poaceae",        120, 1, -20, 34,   360,  10.0,    2100,   900, "Ekim–Kasım",       "Haziran"),
    ("nohut",    "Nohut",           "🫘", "tarla",    "tarla", "fabaceae",        90, 1,  -5, 36,   160,  36.0,    2800,  1250, "Mart–Nisan",       "Temmuz"),
    ("mercimek", "Mercimek",        "🫘", "tarla",    "tarla", "fabaceae",        80, 1,  -8, 37,   145,  38.0,    2600,  1300, "Ekim–Kasım",       "Haziran"),
    ("misir",    "Mısır (Dane)",    "🌽", "tarla",    "tarla", "poaceae",        650, 0,  10, 37,  1150,  10.2,    6800,   750, "Nisan–Mayıs",      "Eylül–Ekim"),
    ("celtik",   "Çeltik (Pirinç)", "🍚", "tarla",    "tarla", "poaceae",       1800, 0,  12, 35,   820,  29.0,   14500,   800, "Mayıs",            "Eylül–Ekim"),
    ("pancar",   "Şeker Pancarı",   "🟣", "endustri", "tarla", "amaranthaceae",  850, 0,  -5, 31,  6800,   2.8,   11800,   700, "Nisan",            "Ekim–Kasım"),
    ("aycicegi", "Ayçiçeği",        "🌻", "endustri", "tarla", "asteraceae",     380, 0,   5, 35,   280,  26.0,    4100,  1150, "Nisan–Mayıs",      "Ağustos–Eylül"),
    ("pamuk",    "Pamuk",           "☁️", "endustri", "tarla", "malvaceae",      900, 0,  15, 41,   520,  29.5,    9600,  1500, "Nisan–Mayıs",      "Eylül–Ekim"),
    ("yonca",    "Yonca",           "☘️", "yem",      "yem",   "fabaceae",       950, 0, -15, 35,  1400,   7.8,    4800,  1450, "Mart–Nisan",       "Mayıs–Ekim (4 biçim)"),
    ("korunga",  "Korunga",         "🌿", "yem",      "yem",   "fabaceae",       180, 1, -25, 33,   620,   7.5,    1900,  1350, "Mart–Nisan",       "Haziran–Temmuz"),
    ("fig",      "Fiğ",             "🌱", "yem",      "yem",   "fabaceae",       140, 1, -15, 32,   540,   8.2,    1800,  1300, "Ekim / Mart",      "Mayıs–Haziran"),
    ("silaj",    "Silajlık Mısır",  "🌽", "yem",      "yem",   "poaceae",        600, 0,  10, 35,  5200,   2.4,    6200,  1200, "Mayıs",            "Eylül"),
    # Kritik bölgesel ürünler (Narenciye, İncir, Kayısı, Patates, Soğan vb.)
    ("limon",      "Limon (Narenciye)",     "🍋", "meyve",    "bahce", "rutaceae",       650, 0,  -2, 38,  3200,  22.0,   38000,  1550, "Mart–Nisan (dikim)", "Eylül–Şubat"),
    ("portakal",   "Portakal (Narenciye)",  "🍊", "meyve",    "bahce", "rutaceae",       700, 0,  -3, 38,  3800,  18.0,   36000,  1450, "Mart–Nisan (dikim)", "Kasım–Nisan"),
    ("mandalina",  "Mandalina (Narenciye)", "🍊", "meyve",    "bahce", "rutaceae",       620, 0,  -4, 38,  3400,  21.0,   35000,  1450, "Mart–Nisan (dikim)", "Ekim–Ocak"),
    ("incir",      "İncir",                 "🟣", "meyve",    "bahce", "moraceae",       260, 1,  -8, 41,   320, 165.0,   22000,  1600, "Kasım–Mart (dikim)", "Ağustos–Eylül"),
    ("yerfistigi", "Yer Fıstığı",           "🥜", "endustri", "tarla", "fabaceae",       460, 0,  12, 39,   420,  62.0,   14500,  1350, "Nisan–Mayıs",        "Eylül–Ekim"),
    ("kayisi",     "Kayısı",                "🍑", "meyve",    "bahce", "rosaceae",       320, 1, -20, 36,  1100,  46.0,   24000,  1550, "Kasım–Mart (dikim)", "Haziran–Temmuz"),
    ("patates",    "Patates",               "🥔", "tarla",    "tarla", "solanaceae",     520, 0,  -2, 34,  3600,  13.0,   27000,  1050, "Mart–Nisan",         "Ağustos–Ekim"),
    ("sogan",      "Kuru Soğan",            "🧅", "sebze",    "tarla", "amaryllidaceae", 420, 0,  -4, 35,  3800,  12.0,   24000,   950, "Şubat–Mart",         "Ağustos–Eylül"),
    ("seftali",    "Şeftali",               "🍑", "meyve",    "bahce", "rosaceae",       580, 0, -15, 36,  2400,  28.0,   34000,  1350, "Kasım–Mart (dikim)", "Haziran–Eylül"),
    ("elma",       "Elma",                  "🍎", "meyve",    "bahce", "rosaceae",       520, 0, -25, 34,  3400,  19.0,   31000,  1250, "Kasım–Mart (dikim)", "Eylül–Ekim"),
    ("kanola",     "Kanola (Kolza)",        "🌼", "endustri", "tarla", "brassicaceae",   180, 1, -15, 33,   340,  27.0,    3900,  1200, "Eylül–Ekim",         "Haziran"),
    ("karpuz",     "Karpuz",                "🍉", "meyve",    "tarla", "cucurbitaceae",  480, 0,  14, 40,  5500,   9.5,   26000,   950, "Mart–Mayıs",         "Haziran–Ağustos"),
    # TÜİK & Bakanlık 21 Stratejik Ürün + Bölgesel Lider Ürünler
    ("soya",       "Soya Fasulyesi",        "🫘", "endustri", "tarla", "fabaceae",       520, 0,  12, 38,   410,  28.0,    5600,  1650, "Nisan–Haziran",      "Eylül–Ekim"),
    ("fasulye",    "Kuru Fasulye",          "🫘", "tarla",    "tarla", "fabaceae",       380, 0,   8, 35,   260,  62.0,    7200,  1350, "Mayıs",              "Eylül"),
    ("aspir",      "Aspir",                 "🌼", "endustri", "tarla", "asteraceae",     130, 1, -15, 37,   190,  26.0,    2400,  1400, "Mart–Nisan",         "Temmuz–Ağustos"),
    ("yulaf",      "Yulaf",                 "🌾", "tarla",    "tarla", "poaceae",        130, 1, -20, 35,   310,  11.0,    1950,   900, "Ekim / Mart",        "Haziran–Temmuz"),
    ("salatalik",  "Salatalık (Sera)",      "🥒", "sebze",    "sera",  "cucurbitaceae",  560, 0,  12, 34, 10500,  16.5,   98000,  1350, "Eylül / Şubat",      "Kasım–Haziran"),
    ("kiraz",      "Kiraz",                 "🍒", "meyve",    "bahce", "rosaceae",       460, 0, -20, 35,  1150,  68.0,   32000,  1500, "Kasım–Mart (dikim)", "Mayıs–Temmuz"),
    ("armut",      "Armut",                 "🍐", "meyve",    "bahce", "rosaceae",       500, 0, -20, 35,  2600,  26.0,   30000,  1300, "Kasım–Mart (dikim)", "Ağustos–Ekim"),
    ("gul",        "Yağlık Gül",            "🌹", "endustri", "bahce", "rosaceae",       340, 1, -18, 35,   480,  95.0,   21000,  1750, "Kasım–Mart (dikim)", "Mayıs–Haziran"),
    ("ceviz",      "Ceviz",                 "🌰", "meyve",    "bahce", "juglandaceae",   520, 0, -20, 38,   340, 175.0,   24000,  1500, "Kasım–Mart (dikim)", "Eylül–Ekim"),
    ("tutun",      "Tütün",                 "🍂", "endustri", "tarla", "solanaceae",     240, 1,   8, 38,   125, 195.0,   12500,  1100, "Nisan–Mayıs",        "Temmuz–Eylül"),
    ("hashas",     "Haşhaş (Kontrollü)",    "🌺", "endustri", "tarla", "papaveraceae",   160, 1, -15, 35,    95, 165.0,    6800,  1450, "Ekim / Mart",        "Temmuz"),
    ("nar",        "Nar",                   "🍎", "meyve",    "bahce", "lythraceae",     440, 1, -10, 40,  2400,  24.0,   25000,  1350, "Şubat–Mart (dikim)", "Eylül–Kasım"),
]

SEED_RULES = BASIN_RULES_30

# Planlamacı onay kuyruğu + örnek onaylı belge hazır başlasın diye 3 örnek plan
SEED_PENDING_PLANS = [
    (
        1, "Ahmet Yılmaz", "orta_akdeniz", "cilek", "domates", 26.0, 2027,
        12_480.0, 3_120.0, 2_141_100.0, 0.0, "approved",
        "Mersin / Anamur · Dengeli arz (%38) · İdeal münavebe · Otomatik onaylandı.",
    ),
    (
        1, "Hasan Çelik", "orta_akdeniz", "domates", "domates", 350.0, 2027,
        210_000.0, 0.0, 7_280_000.0, 26.0, "pending",
        "Yığılma uyarısı (%79 → %83) + aynı familya münavebe notu — il planlamacı onayı bekliyor.",
    ),
    (
        1, "Fatma Arslan", "gap_harran", "pamuk", "bugday", 600.0, 2027,
        540_000.0, 0.0, 1_510_000.0, 24.0, "pending",
        "Harran pamuk kotası %79 yığılma bandında — il planlamacı onayı bekliyor.",
    ),
]

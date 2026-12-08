"""Pilot havza, ürün, ekonomi, münavebe ve kullanıcı başlangıç verileri."""

from app.core.security import hash_password

INITIAL_SAVED_WATER_M3 = 18_600_000.0

# (id, username, full_name, email, password_hash, role, region_id, cks_number, cks_document_name, verification_status)
SEED_USERS = [
    (1, "ciftci",     "Ahmet Yılmaz", "ciftci@havzaplan.tr",     hash_password("ciftci123", "salt_ciftci_2027"), "farmer",  "akdeniz",   "CKS-2026-330418", "ahmet_yilmaz_cks_2026.pdf", "verified"),
    (2, "planlamaci", "Zeynep Kaya",  "planlamaci@havzaplan.tr", hash_password("plan123",   "salt_plan_2027"),   "planner", None,        None,              None,                        "verified"),
    (3, "admin",      "Mehmet Demir", "admin@havzaplan.tr",      hash_password("admin123",  "salt_admin_2027"),  "admin",   None,        None,              None,                        "verified"),
    (4, "muratkaya",  "Murat Kaya",   "murat.kaya@ornek.tr",     hash_password("murat123",  "salt_murat_2027"),  "farmer",  "ege",       "CKS-2025-091284", "murat_kaya_cks_belgesi.pdf","pending"),
]

# (id, name, short_name, climate_type, budget_m3, used_m3, avg_altitude, avg_summer_temp, lon, lat, focus, livestock, cash_restricted)
SEED_REGIONS = [
    (
        "akdeniz", "Akdeniz – Anamur Havzası", "Anamur",
        "Akdeniz (sıcak-nemli kıyı)", 60_000_000.0, 37_800_000.0, 45, 32.5,
        32.85, 36.25, "Narenciye, tropik meyve ve örtüaltı", 0, 0,
    ),
    (
        "ege", "Ege – Menderes Havzası", "Ege",
        "Akdeniz (ılıman)", 90_000_000.0, 61_000_000.0, 180, 31.8,
        28.05, 38.15, "İncir, zeytin, bağ ve pamuk", 0, 0,
    ),
    (
        "marmara", "Marmara – Trakya Havzası", "Trakya",
        "Geçiş (ılıman-karasal)", 95_000_000.0, 49_000_000.0, 150, 28.5,
        27.20, 41.30, "Ayçiçeği, buğday, çeltik ve meyvecilik", 0, 0,
    ),
    (
        "karadeniz", "Karadeniz Sahil Kuşağı", "Karadeniz",
        "Ilıman-yağışlı okyanusal", 140_000_000.0, 52_000_000.0, 120, 26.0,
        38.60, 40.85, "Fındık, çay ve sahil meyveciliği", 0, 0,
    ),
    (
        "icanadolu", "İç Anadolu – Konya Kapalı Havzası", "İç Anadolu",
        "Yarı kurak karasal", 120_000_000.0, 100_500_000.0, 1020, 29.8,
        33.20, 38.40, "Hububat, baklagil, patates-soğan ve kuru tarım", 0, 0,
    ),
    (
        "dogu", "Doğu Anadolu Yaylaları", "Doğu Anadolu",
        "Sert karasal", 80_000_000.0, 36_000_000.0, 1850, 24.5,
        41.70, 39.45, "Hayvancılık, kaba yem ve kayısı", 2_850_000, 1,
    ),
    (
        "gap", "Güneydoğu – GAP / Harran", "GAP",
        "Sıcak yarı kurak", 150_000_000.0, 114_000_000.0, 450, 36.2,
        39.10, 37.25, "Pamuk, Antep fıstığı, mercimek ve karpuz", 0, 0,
    ),
]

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
]

# (region_id, product_id, is_primary_hub, max_quota_decare, current_planned_decare)
SEED_RULES = [
    # Akdeniz – Anamur (Narenciye, tropik meyve, örtüaltı, yer fıstığı)
    ("akdeniz", "limon",      1, 14000, 10600),  # %76 Yığılma (Mersin/Anamur-Erdemli narenciye)
    ("akdeniz", "portakal",   1, 16000,  9800),  # %61 Dengeli
    ("akdeniz", "mandalina",  1, 12000,  6600),  # %55 Dengeli
    ("akdeniz", "muz",        1, 12000,  8200),  # %68 Dengeli (Anamur anavatan)
    ("akdeniz", "domates",    1,  9000,  7100),  # %79 Yığılma uyarısı
    ("akdeniz", "avokado",    1,  3000,  2850),  # %95 Kritik yığılma
    ("akdeniz", "yerfistigi", 1,  7000,  4200),  # %60 Dengeli (Anamur/Çukurova)
    ("akdeniz", "cilek",      1,  4000,  1500),  # %38 Dengeli alternatif (Anamur/Silifke çileği)
    ("akdeniz", "biber",      0,  5000,  2900),  # %58 Dengeli alternatif
    ("akdeniz", "karpuz",     1,  8000,  5200),  # %65 Dengeli
    ("akdeniz", "seftali",    0,  3500,  1900),  # %54 Dengeli
    # Ege – Menderes (İncir, zeytin, üzüm, pamuk, narenciye, patates)
    ("ege", "incir",          1, 16000,  9400),  # %59 Dengeli (Aydın/Menderes incir anavatanı)
    ("ege", "zeytin",         1, 20000, 11800),
    ("ege", "uzum",           1, 15000,  9000),
    ("ege", "pamuk",          0,  8000,  7300),  # %91 Yığılma
    ("ege", "mandalina",      0,  6000,  3400),  # Seferihisar/Bodrum/Aydın
    ("ege", "portakal",       0,  5000,  2800),
    ("ege", "seftali",        0,  4500,  2400),
    ("ege", "patates",        0,  5500,  3100),  # Ödemiş patatesi
    ("ege", "muz",            0,  2500,  2350),  # %94 Yığılma (ikincil)
    ("ege", "avokado",        0,  2000,   700),
    ("ege", "domates",        0,  6000,  3100),
    # Marmara – Trakya (Ayçiçeği, buğday, çeltik, kanola, zeytin, şeftali)
    ("marmara", "aycicegi",   1, 22000, 14000),
    ("marmara", "bugday",     1, 25000, 16000),
    ("marmara", "celtik",     1,  6000,  4400),  # %73 Yığılma
    ("marmara", "kanola",     1,  9000,  4800),  # %53 Dengeli (Trakya)
    ("marmara", "zeytin",     1, 11000,  6900),  # Gemlik/Güney Marmara
    ("marmara", "seftali",    1,  7000,  4200),  # Bursa/Çanakkale şeftalisi
    ("marmara", "misir",      0,  7000,  3200),
    ("marmara", "sogan",      0,  4500,  2900),  # Karacabey soğanı
    ("marmara", "elma",       0,  4000,  2100),  # Çanakkale elması
    # Karadeniz (Fındık, çay, kivi, Satsuma mandalina, elma, soğan)
    ("karadeniz", "findik",   1, 30000, 22500),  # %75 Yığılma
    ("karadeniz", "cay",      1, 18000, 12000),
    ("karadeniz", "kivi",     0,  3000,   900),
    ("karadeniz", "mandalina",0,  3500,  1600),  # Rize/Artvin Satsuma
    ("karadeniz", "elma",     0,  5000,  2700),  # Amasya elması
    ("karadeniz", "sogan",    0,  4500,  2800),  # Amasya soğanı
    ("karadeniz", "misir",    0,  6000,  3800),
    ("karadeniz", "celtik",   0,  4000,  4000),  # %100 Dolu
    # İç Anadolu – Konya Kapalı Havzası (Hububat, baklagil, patates, soğan, elma)
    ("icanadolu", "bugday",   1, 40000, 26000),
    ("icanadolu", "arpa",     1, 20000, 12500),
    ("icanadolu", "patates",  1, 12000,  9500),  # %79 Yığılma (Niğde/Nevşehir/Konya)
    ("icanadolu", "sogan",    1,  9000,  7100),  # %79 Yığılma (Polatlı/Aksaray)
    ("icanadolu", "elma",     1, 10000,  6200),  # Karaman/Niğde elması
    ("icanadolu", "nohut",    0,  8000,  3100),
    ("icanadolu", "mercimek", 0,  6000,  2200),
    ("icanadolu", "pancar",   0,  6000,  6000),  # %100 Dolu
    ("icanadolu", "misir",    0,  5000,  3900),  # %78 Yığılma
    ("icanadolu", "aycicegi", 0,  7000,  4100),
    # Doğu Anadolu Yaylaları (Hayvancılık, kaba yem, Malatya kayısısı)
    ("dogu", "yonca",         1, 25000, 13000),
    ("dogu", "korunga",       1, 15000,  6200),
    ("dogu", "fig",           1, 12000,  4100),
    ("dogu", "kayisi",        1, 14000,  8600),  # %61 Dengeli (Malatya/Iğdır kayısısı)
    ("dogu", "silaj",         0,  8000,  5600),
    ("dogu", "arpa",          0, 10000,  6800),
    ("dogu", "bugday",        0, 12000,  7100),
    ("dogu", "patates",       0,  4500,  2300),  # Erzurum/Pasinler
    ("dogu", "pancar",        0,  3000,  1800),  # Nakit ürün kısıtı
    # Güneydoğu – GAP / Harran (Pamuk, Antep fıstığı, mercimek, karpuz, zeytin, üzüm)
    ("gap", "pamuk",          1, 25000, 19500),  # %78 Yığılma
    ("gap", "fistik",         1, 15000,  8800),
    ("gap", "mercimek",       1, 12000,  7000),
    ("gap", "karpuz",         1,  8000,  4900),  # Diyarbakır karpuzu
    ("gap", "zeytin",         0,  9000,  5100),  # Kilis/Nizip zeytini
    ("gap", "uzum",           0,  8000,  4400),  # Gaziantep/Adıyaman bağı
    ("gap", "yerfistigi",     0,  4000,  2100),
    ("gap", "bugday",         0, 18000,  9800),
    ("gap", "misir",          0,  9000,  6900),  # %77 Yığılma
    ("gap", "muz",            0,  1500,  1200),  # %80 Yığılma (ikincil)
]

# Planlamacı onay kuyruğu + örnek onaylı belge hazır başlasın diye 3 örnek plan
SEED_PENDING_PLANS = [
    (
        1, "Ahmet Yılmaz", "akdeniz", "cilek", "domates", 26.0, 2027,
        12_480.0, 3_120.0, 2_141_100.0, 0.0, "approved",
        "Dengeli arz (%38) · İdeal münavebe · Otomatik onaylandı.",
    ),
    (
        1, "Hasan Çelik", "akdeniz", "domates", "domates", 350.0, 2027,
        210_000.0, 0.0, 7_280_000.0, 26.0, "pending",
        "Yığılma uyarısı (%79 → %83) + aynı familya münavebe notu — il planlamacı onayı bekliyor.",
    ),
    (
        1, "Fatma Arslan", "gap", "pamuk", "bugday", 600.0, 2027,
        540_000.0, 0.0, 1_510_000.0, 24.0, "pending",
        "Pamuk kotası %78 yığılma bandında — il planlamacı onayı bekliyor.",
    ),
]

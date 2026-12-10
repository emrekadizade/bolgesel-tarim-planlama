"""Türkiye'nin 30 Resmi Tarım Havzası, 81 İl ve 973 İlçe veri üreticisi."""
from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any

RAW_PROVINCES_PATH = Path(__file__).resolve().parent / "turkiye_provinces_raw.json"
RAW_COORDS_PATH = Path(__file__).resolve().parent / "turkiye_district_coords.json"

# 30 Tarım Havzası (Tarım ve Orman Bakanlığı Havza Bazlı Destekleme Modeli uyumlu)
# (id, name, short_name, climate_type, budget_m3, used_m3, avg_altitude, avg_summer_temp, lon, lat, focus, livestock, cash_restricted)
BASINS_30 = [
    ("trakya",          "Trakya Havzası",                       "Trakya",          "Geçiş (ılıman-karasal)",   62e6, 33e6,  140, 28.5, 27.35, 41.55, "Ayçiçeği, buğday ve kanola",                0, 0),
    ("meric_ergene",    "Meriç – Ergene Havzası",               "Meriç-Ergene",    "Geçiş (ılıman-sulak)",     58e6, 36e6,   90, 29.0, 26.55, 41.20, "Çeltik, ayçiçeği ve buğday",                0, 0),
    ("kuzey_marmara",   "Kuzey Marmara Havzası",                "K. Marmara",      "Ilıman-nemli geçiş",       55e6, 26e6,  110, 27.8, 29.95, 40.78, "Mısır, fındık, sebze ve ayçiçeği",          0, 0),
    ("guney_marmara",   "Güney Marmara Havzası",                "G. Marmara",      "Akdeniz-Marmara geçiş",    78e6, 46e6,  160, 29.2, 28.55, 40.15, "Şeftali, armut, zeytin, domates ve soğan",  0, 0),
    ("kuzey_ege",       "Kuzey Ege Havzası",                    "Kuzey Ege",       "Akdeniz (ılıman kıyı)",    54e6, 34e6,  150, 30.5, 27.05, 39.25, "Zeytin, domates, elma, şeftali ve pamuk",   0, 0),
    ("kucuk_menderes",  "Gediz – Küçük Menderes Havzası",       "Gediz-K.Menderes","Akdeniz (ılıman)",         72e6, 51e6,  140, 31.5, 27.85, 38.42, "Üzüm, zeytin, kiraz, tütün ve patates",     0, 0),
    ("buyuk_menderes",  "Büyük Menderes Havzası",               "B. Menderes",     "Akdeniz (sıcak vadi)",     82e6, 58e6,  180, 32.0, 28.35, 37.82, "İncir, zeytin, pamuk, tütün ve narenciye",  0, 0),
    ("ic_ege",          "İç Ege – Afyon / Kütahya Havzası",     "İç Ege",          "Karasal geçiş",            56e6, 39e6, 1020, 28.2, 30.15, 38.75, "Haşhaş, patates, buğday, arpa ve kiraz",    0, 0),
    ("bati_akdeniz",    "Batı Akdeniz – Antalya Havzası",       "Batı Akdeniz",    "Akdeniz (sıcak kıyı)",     76e6, 48e6,   65, 32.8, 30.72, 36.88, "Sera domates-salatalık-biber, portakal ve nar", 0, 0),
    ("goller_bolgesi",  "Göller Bölgesi Havzası",               "Göller Bölgesi",  "Akdeniz-karasal geçiş",    48e6, 33e6,  990, 28.8, 30.45, 37.72, "Elma, yağlık gül, kiraz ve hububat",        0, 0),
    ("orta_akdeniz",    "Orta Akdeniz – Anamur / Mersin Havzası","Anamur-Mersin",  "Akdeniz (sıcak-nemli kıyı)",64e6,40.5e6,  45, 32.5, 33.45, 36.45, "Limon, muz, narenciye, çilek, avokado ve kayısı", 0, 0),
    ("dogu_akdeniz",    "Doğu Akdeniz – Çukurova Havzası",      "Çukurova",        "Akdeniz (sıcak ova)",      96e6, 65e6,   40, 33.2, 35.45, 37.00, "Narenciye, mısır, pamuk, buğday, soya ve karpuz", 0, 0),
    ("bati_karadeniz",  "Batı Karadeniz Havzası",               "B. Karadeniz",    "Ilıman-yağışlı okyanusal", 88e6, 31e6,  240, 25.5, 32.45, 41.35, "Fındık, mısır, çeltik ve buğday",           0, 0),
    ("orta_karadeniz",  "Orta Karadeniz – Bafra / Ordu Havzası","O. Karadeniz",    "Ilıman-yağışlı kıyı",      92e6, 35e6,  110, 26.2, 36.55, 41.18, "Fındık, çeltik, mısır ve sebze",            0, 0),
    ("yesilirmak",      "Yeşilırmak – Amasya / Tokat Havzası",  "Yeşilırmak",      "Karadeniz-iç geçiş",       68e6, 38e6,  520, 27.5, 36.15, 40.45, "Elma, kuru soğan, şeker pancarı ve buğday", 0, 0),
    ("dogu_karadeniz",  "Doğu Karadeniz Sahil Havzası",         "D. Karadeniz",    "Nemli okyanusal",         110e6, 34e6,   95, 25.2, 40.25, 40.95, "Çay, fındık, kivi ve Satsuma mandalina",    0, 0),
    ("coruh",           "Çoruh – Gümüşhane / Bayburt Havzası",  "Çoruh",           "Dağlık karasal geçiş",     46e6, 18e6, 1380, 24.5, 40.55, 40.45, "Yem bitkileri, arpa, elma ve hayvancılık",  620000, 0),
    ("sakarya",         "Sakarya – Eskişehir / Ankara Havzası", "Sakarya-Ankara",  "Yarı kurak karasal",       84e6, 64e6,  860, 29.2, 31.85, 39.75, "Buğday, arpa, soğan, nohut ve aspir",       0, 0),
    ("tuz_golu",        "Tuz Gölü – Aksaray Havzası",           "Tuz Gölü",        "Kurak-yarı kurak",         58e6, 48.5e6, 980, 30.2, 33.75, 38.65, "Buğday, arpa, aspir, ayçiçeği ve kuru tarım", 0, 0),
    ("konya_kapali",    "Konya Kapalı Havzası",                 "Konya Kapalı",    "Yarı kurak karasal",      115e6, 96.5e6,1020, 29.8, 32.85, 37.85, "Buğday, arpa, pancar, mısır ve kuru fasulye", 0, 0),
    ("orta_kizilirmak", "Orta Kızılırmak – Kayseri / Niğde",    "O. Kızılırmak",   "Yarı kurak karasal",       74e6, 56e6, 1180, 28.8, 34.85, 38.65, "Patates, kuru fasulye, elma, nohut ve mercimek", 0, 0),
    ("yukari_kizilirmak","Yukarı Kızılırmak – Sivas Havzası",   "Y. Kızılırmak",   "Sert karasal",             62e6, 31e6, 1320, 25.8, 37.05, 39.72, "Buğday, arpa, patates ve kaba yem",         980000, 0),
    ("yukari_firat",    "Yukarı Fırat – Erzincan / Elazığ",     "Yukarı Fırat",    "Karasal vadi",             68e6, 33e6, 1150, 28.5, 39.45, 39.15, "Üzüm, kayısı, buğday ve kaba yem",          840000, 0),
    ("malatya_adiyaman","Malatya – Adıyaman Havzası",           "Malatya-Adıyaman","Karasal-Akdeniz geçiş",    66e6, 41e6,  890, 30.5, 38.30, 38.10, "Kayısı, Antep fıstığı, üzüm ve badem",      0, 0),
    ("aras",            "Aras – Erzurum / Iğdır / Ağrı Havzası","Aras Havzası",    "Sert karasal",             76e6, 32e6, 1780, 24.5, 42.35, 39.85, "Hayvancılık, kaba yem, kayısı ve patates", 1650000, 1),
    ("kura",            "Kura – Kars / Ardahan Havzası",        "Kura-Kars",       "Sert yüksek yayla",        58e6, 20e6, 1850, 22.8, 43.05, 40.85, "Hayvancılık ve kaba yem (yonca-korunga)",  1350000, 1),
    ("van_golu",        "Van Gölü – Muş / Bitlis Havzası",      "Van Gölü",        "Sert karasal yayla",       64e6, 27e6, 1720, 25.0, 42.85, 38.55, "Hayvancılık, kaba yem, arpa ve buğday",    1480000, 1),
    ("orta_firat",      "Orta Fırat – Gaziantep / Kilis",       "Orta Fırat",      "Yarı kurak Akdeniz geçiş", 72e6, 54e6,  680, 34.2, 37.38, 37.02, "Antep fıstığı, zeytin, üzüm ve mercimek",   0, 0),
    ("gap_harran",      "GAP – Şanlıurfa / Harran Havzası",     "GAP-Harran",      "Sıcak yarı kurak",        135e6,104e6,  450, 36.2, 39.00, 37.15, "Pamuk, mercimek, buğday ve mısır",          0, 0),
    ("dicle",           "Dicle – Diyarbakır / Mardin Havzası",  "Dicle Havzası",   "Sıcak yarı kurak",        108e6, 76e6,  610, 35.8, 40.55, 37.75, "Karpuz, mercimek, buğday, pamuk ve fıstık", 0, 0),
]

# 81 İl (plaka kodu 1..81) → Varsayılan Tarım Havzası
PROVINCE_TO_BASIN = {
    1: "dogu_akdeniz",     # Adana
    2: "malatya_adiyaman", # Adıyaman
    3: "ic_ege",           # Afyonkarahisar
    4: "aras",             # Ağrı
    5: "yesilirmak",       # Amasya
    6: "sakarya",          # Ankara
    7: "bati_akdeniz",     # Antalya
    8: "dogu_karadeniz",   # Artvin
    9: "buyuk_menderes",   # Aydın
    10: "kuzey_ege",       # Balıkesir
    11: "guney_marmara",   # Bilecik
    12: "yukari_firat",    # Bingöl
    13: "van_golu",        # Bitlis
    14: "bati_karadeniz",  # Bolu
    15: "goller_bolgesi",  # Burdur
    16: "guney_marmara",   # Bursa
    17: "kuzey_ege",       # Çanakkale
    18: "sakarya",         # Çankırı
    19: "yesilirmak",      # Çorum
    20: "buyuk_menderes",  # Denizli
    21: "dicle",           # Diyarbakır
    22: "meric_ergene",    # Edirne
    23: "yukari_firat",    # Elazığ
    24: "yukari_firat",    # Erzincan
    25: "aras",            # Erzurum
    26: "sakarya",         # Eskişehir
    27: "orta_firat",      # Gaziantep
    28: "dogu_karadeniz",  # Giresun
    29: "coruh",           # Gümüşhane
    30: "van_golu",        # Hakkari
    31: "dogu_akdeniz",    # Hatay
    32: "goller_bolgesi",  # Isparta
    33: "orta_akdeniz",    # Mersin
    34: "kuzey_marmara",   # İstanbul
    35: "kucuk_menderes",  # İzmir
    36: "kura",            # Kars
    37: "bati_karadeniz",  # Kastamonu
    38: "orta_kizilirmak", # Kayseri
    39: "trakya",          # Kırklareli
    40: "orta_kizilirmak", # Kırşehir
    41: "kuzey_marmara",   # Kocaeli
    42: "konya_kapali",    # Konya
    43: "ic_ege",          # Kütahya
    44: "malatya_adiyaman",# Malatya
    45: "kucuk_menderes",  # Manisa
    46: "dogu_akdeniz",    # Kahramanmaraş
    47: "dicle",           # Mardin
    48: "buyuk_menderes",  # Muğla
    49: "van_golu",        # Muş
    50: "orta_kizilirmak", # Nevşehir
    51: "orta_kizilirmak", # Niğde
    52: "orta_karadeniz",  # Ordu
    53: "dogu_karadeniz",  # Rize
    54: "kuzey_marmara",   # Sakarya
    55: "orta_karadeniz",  # Samsun
    56: "dicle",           # Siirt
    57: "bati_karadeniz",  # Sinop
    58: "yukari_kizilirmak",# Sivas
    59: "trakya",          # Tekirdağ
    60: "yesilirmak",      # Tokat
    61: "dogu_karadeniz",  # Trabzon
    62: "yukari_firat",    # Tunceli
    63: "gap_harran",      # Şanlıurfa
    64: "ic_ege",          # Uşak
    65: "van_golu",        # Van
    66: "orta_kizilirmak", # Yozgat
    67: "bati_karadeniz",  # Zonguldak
    68: "tuz_golu",        # Aksaray
    69: "coruh",           # Bayburt
    70: "konya_kapali",    # Karaman
    71: "orta_kizilirmak", # Kırıkkale
    72: "dicle",           # Batman
    73: "dicle",           # Şırnak
    74: "bati_karadeniz",  # Bartın
    75: "kura",            # Ardahan
    76: "aras",            # Iğdır
    77: "kuzey_marmara",   # Yalova
    78: "bati_karadeniz",  # Karabük
    79: "orta_firat",      # Kilis
    80: "dogu_akdeniz",    # Osmaniye
    81: "bati_karadeniz",  # Düzce
}

# Özel ilçe → havza düzeltmeleri (mikroklima / kıyı geçişleri)
DISTRICT_BASIN_OVERRIDES = {
    ("Balıkesir", "Bandırma"): "guney_marmara",
    ("Balıkesir", "Gönen"): "guney_marmara",
    ("Balıkesir", "Manyas"): "guney_marmara",
    ("Balıkesir", "Susurluk"): "guney_marmara",
    ("Ankara", "Şereflikoçhisar"): "tuz_golu",
    ("Konya", "Cihanbeyli"): "tuz_golu",
    ("Konya", "Kulu"): "tuz_golu",
    ("Antalya", "Gazipaşa"): "orta_akdeniz",
    ("Antalya", "Alanya"): "orta_akdeniz",
    ("Tekirdağ", "Ergene"): "meric_ergene",
    ("Tekirdağ", "Hayrabolu"): "meric_ergene",
    ("Tekirdağ", "Malkara"): "meric_ergene",
}

# 30 Havza için stratejik ürün kotaları: (basin_id, product_id, is_primary_hub, max_quota, planned)
BASIN_RULES_30 = [
    # 1. Trakya
    ("trakya", "aycicegi", 1, 22000, 14200),
    ("trakya", "bugday",   1, 26000, 16800),
    ("trakya", "kanola",   1, 10000,  5400),
    ("trakya", "arpa",     0,  9000,  5100),
    ("trakya", "misir",    0,  6000,  3100),
    ("trakya", "silaj",    0,  7000,  3800),        # Trakya hayvancılık / süt havzası
    # 2. Meriç-Ergene
    ("meric_ergene", "celtik",   1, 12000, 9100),   # %76 Yığılma
    ("meric_ergene", "aycicegi", 1, 16000, 9800),
    ("meric_ergene", "bugday",   1, 18000, 11200),
    ("meric_ergene", "kanola",   0,  6000, 3100),
    ("meric_ergene", "misir",    0,  5000, 2600),
    # 3. Kuzey Marmara
    ("kuzey_marmara", "kivi",    1,  4500, 2600),   # Yalova kivi anavatanı #1
    ("kuzey_marmara", "misir",   0, 10000, 6200),
    ("kuzey_marmara", "findik",  0, 12000, 7400),
    ("kuzey_marmara", "aycicegi",0,  8000, 4600),
    ("kuzey_marmara", "domates", 0,  5000, 2900),
    # 4. Güney Marmara (Bursa, Bilecik, Balıkesir kuzeyi)
    ("guney_marmara", "seftali", 1, 13000,  8400),  # Bursa şeftali (%16,0)
    ("guney_marmara", "armut",   1, 10000,  6200),  # Bursa armut #1
    ("guney_marmara", "kivi",    1,  6500,  3800),  # Bursa kivi #2 (11 bin ton)
    ("guney_marmara", "zeytin",  1, 18000, 11200),  # Gemlik zeytin
    ("guney_marmara", "silaj",   1, 11000,  6400),  # Balıkesir/Bursa süt & silaj #2
    ("guney_marmara", "domates", 0, 11000,  7100),  # Açık tarla/salçalık (sera ikincil)
    ("guney_marmara", "sogan",   0,  7500,  5600),  # Karacabey %75 Yığılma
    ("guney_marmara", "ceviz",   0,  5000,  2800),
    ("guney_marmara", "bugday",  0, 14000,  8400),
    ("guney_marmara", "celtik",  0,  5500,  3600),  # Gönen/Manyas
    # 5. Kuzey Ege (Balıkesir, Çanakkale)
    ("kuzey_ege", "zeytin",  1, 22000, 13400),      # Edremit/Ayvalık
    ("kuzey_ege", "seftali", 1, 12000,  7400),      # Çanakkale şeftali #1 (%18,4)
    ("kuzey_ege", "domates", 0, 10500,  6400),      # Çanakkale açık tarla (sera ikincil)
    ("kuzey_ege", "elma",    0,  7000,  4100),      # Bayramiç/Çanakkale
    ("kuzey_ege", "kanola",  0,  6000,  3200),
    ("kuzey_ege", "yulaf",   0,  6500,  3400),
    ("kuzey_ege", "pamuk",   0,  6000,  4600),      # %77 Yığılma
    # 6. Gediz – Küçük Menderes (İzmir, Manisa)
    ("kucuk_menderes", "uzum",      1, 26000, 16500),  # Manisa çekirdeksiz üzüm #1 (%32,8)
    ("kucuk_menderes", "zeytin",    1, 20000, 12100),  # İzmir/Manisa
    ("kucuk_menderes", "kiraz",     1,  9000,  5600),  # İzmir Kemalpaşa / Manisa #1
    ("kucuk_menderes", "tutun",     1, 10000,  5800),  # Manisa tütün #1
    ("kucuk_menderes", "patates",   1,  9500,  7400),  # Ödemiş patatesi %78 Yığılma
    ("kucuk_menderes", "silaj",     1, 14000,  8200),  # İzmir/Tire-Ödemiş süt & silaj #1
    ("kucuk_menderes", "mandalina", 0,  8000,  4600),  # Seferihisar/Gümüldür Satsuma
    ("kucuk_menderes", "seftali",   0,  6000,  3400),  # İzmir şeftali (ikincil)
    ("kucuk_menderes", "pamuk",     0,  8000,  6200),  # %78 Yığılma
    ("kucuk_menderes", "domates",   0,  7000,  4100),
    # 7. Büyük Menderes (Aydın, Denizli, Muğla)
    ("buyuk_menderes", "incir",     1, 18000, 10600),  # Aydın incir #1
    ("buyuk_menderes", "zeytin",    1, 24000, 14600),  # Aydın zeytin #1
    ("buyuk_menderes", "uzum",      1, 16000,  9400),  # Denizli Çal/Buldan üzüm #3 (%8,5)
    ("buyuk_menderes", "cilek",     1,  7500,  4400),  # Aydın/Sultanhisar çilek #2 (68 bin ton)
    ("buyuk_menderes", "pamuk",     1, 14000, 11800),  # Söke ovası %84 Yığılma
    ("buyuk_menderes", "tutun",     1,  8500,  4800),  # Denizli/Aydın
    ("buyuk_menderes", "nar",       1,  7500,  4300),  # Muğla/Denizli
    ("buyuk_menderes", "seftali",   0,  7000,  4100),  # Denizli şeftali (%7,7)
    ("buyuk_menderes", "ceviz",     0,  5500,  3100),  # Denizli
    ("buyuk_menderes", "mandalina", 0,  6500,  3600),  # Bodrum/Muğla
    ("buyuk_menderes", "portakal",  0,  6000,  3400),  # Köyceğiz/Ortaca
    ("buyuk_menderes", "avokado",   0,  2000,   900),
    # 8. İç Ege (Afyonkarahisar, Kütahya, Uşak)
    ("ic_ege", "hashas",  1,  9000,  5200),            # Afyon haşhaş #1
    ("ic_ege", "patates", 1, 11000,  7100),            # Afyon/Sandıklı patates
    ("ic_ege", "bugday",  1, 22000, 13800),
    ("ic_ege", "arpa",    1, 16000,  9800),
    ("ic_ege", "kiraz",   1,  6500,  3800),            # Afyon Sultandağı
    ("ic_ege", "pancar",  1,  7000,  5800),            # Afyon/Uşak şeker pancarı %83 Yığılma
    ("ic_ege", "tutun",   0,  6000,  3300),            # Uşak
    ("ic_ege", "nohut",   0,  6500,  3200),
    # 9. Batı Akdeniz – Antalya
    ("bati_akdeniz", "domates",   1, 18000, 14400),    # Antalya sera domates #1 (%80 Yığılma)
    ("bati_akdeniz", "salatalik", 1, 12000,  7800),    # Antalya sera salatalık #1
    ("bati_akdeniz", "biber",     1, 11000,  6400),    # Antalya sera biber #1
    ("bati_akdeniz", "portakal",  1, 16000,  9800),    # Finike portakalı #1
    ("bati_akdeniz", "nar",       1,  9000,  5400),    # Antalya nar #1
    ("bati_akdeniz", "karpuz",    1, 11000,  6500),    # Antalya karpuz #2
    ("bati_akdeniz", "armut",     1,  7500,  4400),    # Antalya/Korkuteli armut (%12,5)
    ("bati_akdeniz", "avokado",   1,  4500,  3600),    # %80 Yığılma
    ("bati_akdeniz", "muz",       0,  5500,  4600),    # Antalya muz (%27 pay · %84 Yığılma, ikincil)
    ("bati_akdeniz", "limon",     0,  6500,  3600),    # Finike/Antalya limon (ikincil)
    ("bati_akdeniz", "mandalina", 0,  8000,  4400),
    ("bati_akdeniz", "cilek",     0,  4500,  2100),
    # 10. Göller Bölgesi (Isparta, Burdur)
    ("goller_bolgesi", "elma",   1, 18000, 11600),     # Isparta elma #1
    ("goller_bolgesi", "gul",    1,  6500,  3900),     # Isparta yağlık gül #1
    ("goller_bolgesi", "kiraz",  1,  7000,  4100),     # Uluborlu/Isparta
    ("goller_bolgesi", "bugday", 1, 14000,  8200),
    ("goller_bolgesi", "arpa",   1, 11000,  6400),
    ("goller_bolgesi", "armut",  0,  6500,  3700),     # Isparta/Burdur armut (ikincil)
    ("goller_bolgesi", "yonca",  0,  7000,  3900),
    ("goller_bolgesi", "pancar", 0,  5000,  3900),     # %78 Yığılma
    # 11. Orta Akdeniz – Anamur / Mersin
    ("orta_akdeniz", "limon",      1, 18000, 13700),   # Mersin limon #1 (%76 Yığılma)
    ("orta_akdeniz", "muz",        1, 12000,  8200),   # Anamur/Mersin muz #1 (%72,2)
    ("orta_akdeniz", "cilek",      1,  7000,  2600),   # Silifke/Anamur çilek #1 (188 bin ton)
    ("orta_akdeniz", "portakal",   1, 14000,  8400),
    ("orta_akdeniz", "mandalina",  1, 13000,  7200),
    ("orta_akdeniz", "uzum",       1, 14000,  8400),   # Mersin/Tarsus üzüm #2 (%9,2)
    ("orta_akdeniz", "seftali",    1, 11000,  6800),   # Mersin şeftali #2 (%16,6)
    ("orta_akdeniz", "domates",    1,  9000,  7100),   # Mersin sera domates #2 (%79 Yığılma)
    ("orta_akdeniz", "avokado",    1,  3000,  2850),   # Alanya/Gazipaşa/Anamur (%95 Kritik)
    ("orta_akdeniz", "kayisi",     0,  8000,  4800),   # Mut turfanda kayısısı (Malatya anavatan)
    ("orta_akdeniz", "salatalik",  0,  6000,  3400),   # Mersin sera salatalık #2
    ("orta_akdeniz", "nar",        0,  6000,  3300),
    ("orta_akdeniz", "biber",      0,  5500,  3100),
    ("orta_akdeniz", "yerfistigi", 0,  5000,  2900),
    # 12. Doğu Akdeniz – Çukurova (Adana, Osmaniye, Hatay, Kahramanmaraş)
    ("dogu_akdeniz", "misir",      1, 28000, 19200),   # Adana dane mısır
    ("dogu_akdeniz", "portakal",   1, 24000, 14800),   # Adana/Hatay narenciye #1
    ("dogu_akdeniz", "mandalina",  1, 22000, 13600),
    ("dogu_akdeniz", "pamuk",      1, 22000, 15200),   # Adana/Hatay pamuk
    ("dogu_akdeniz", "bugday",     1, 26000, 16400),   # Çukurova buğday
    ("dogu_akdeniz", "soya",       1, 14000,  8400),   # Adana soya #1 (%60+ Türkiye payı!)
    ("dogu_akdeniz", "karpuz",     1, 14000,  9100),   # Adana karpuzu #1
    ("dogu_akdeniz", "limon",      1, 14000, 10800),   # %77 Yığılma
    ("dogu_akdeniz", "yerfistigi", 1,  9000,  5400),   # Osmaniye/Adana #1
    ("dogu_akdeniz", "ceviz",      1,  6500,  3600),   # Kahramanmaraş/Çağlayancerit #1
    ("dogu_akdeniz", "zeytin",     0, 12000,  6800),   # Hatay
    ("dogu_akdeniz", "nar",        0,  6000,  3400),   # Adana/Hatay
    ("dogu_akdeniz", "muz",        0,  1200,   980),   # Hatay muz (%0,82 · %82 Yığılma, ikincil)
    # 13. Batı Karadeniz
    ("bati_karadeniz", "celtik", 1,  6500,  4100),     # Tosya/Boyabat
    ("bati_karadeniz", "findik", 0, 22000, 14800),     # Düzce/Akçakoca (ikincil kuşak)
    ("bati_karadeniz", "misir",  0,  8000,  4600),
    ("bati_karadeniz", "bugday", 0, 10000,  5800),
    ("bati_karadeniz", "patates",0,  4500,  2400),     # Bolu patatesi
    # 14. Orta Karadeniz (Samsun, Ordu)
    ("orta_karadeniz", "findik", 1, 30000, 22800),     # Ordu/Samsun fındık #1 (%76 Yığılma)
    ("orta_karadeniz", "celtik", 1,  9500,  6800),     # Bafra/Terme %72 Yığılma
    ("orta_karadeniz", "kivi",   1,  5500,  3100),     # Ordu kivi #3 (8 bin ton)
    ("orta_karadeniz", "misir",  0,  9000,  5200),
    ("orta_karadeniz", "tutun",  0,  5000,  2800),     # Bafra tütünü
    ("orta_karadeniz", "sogan",  0,  4000,  2200),
    # 15. Yeşilırmak (Amasya, Tokat, Çorum)
    ("yesilirmak", "sogan",  1,  9000, 7100),          # Amasya soğanı #2 (%79 Yığılma)
    ("yesilirmak", "ceviz",  1,  5500, 3100),          # Tokat/Niksar cevizi
    ("yesilirmak", "bugday", 1, 18000, 11200),
    ("yesilirmak", "elma",   0, 11000, 6800),          # Amasya elması (Isparta/Karaman/Niğde #1-3)
    ("yesilirmak", "pancar", 0,  6500, 4800),          # %74 Yığılma
    ("yesilirmak", "domates",0,  6000, 3500),          # Tokat domatesi
    # 16. Doğu Karadeniz
    ("dogu_karadeniz", "cay",       1, 24000, 16200),  # Rize/Trabzon/Artvin #1
    ("dogu_karadeniz", "findik",    1, 26000, 19800),  # Giresun/Trabzon %76 Yığılma
    ("dogu_karadeniz", "kivi",      0,  4500,  1900),  # Rize/Trabzon kivi (Yalova/Bursa/Ordu #1-3)
    ("dogu_karadeniz", "mandalina", 0,  3500,  1700),  # Satsuma
    ("dogu_karadeniz", "misir",     0,  5000,  2800),
    # 17. Çoruh
    ("coruh", "arpa",    1,  9000, 5100),
    ("coruh", "yonca",   1,  8000, 4200),
    ("coruh", "korunga", 1,  6500, 3100),
    ("coruh", "elma",    0,  4000, 2100),
    ("coruh", "fig",     0,  5000, 2400),
    # 18. Sakarya – Eskişehir / Ankara
    ("sakarya", "bugday", 1, 32000, 21000),
    ("sakarya", "arpa",   1, 20000, 12800),
    ("sakarya", "nohut",  1, 14000,  7800),            # Ankara nohut #1
    ("sakarya", "sogan",  1, 11000,  8900),            # Polatlı soğan #1 (%81 Yığılma)
    ("sakarya", "aspir",  1,  9000,  4800),            # Ankara aspir #1 (kuru tarım!)
    ("sakarya", "pancar", 1,  8000,  6800),            # Eskişehir/Polatlı pancar (%85 Yığılma)
    ("sakarya", "yulaf",  0,  8000,  4400),
    # 19. Tuz Gölü (Aksaray, Cihanbeyli, Kulu)
    ("tuz_golu", "bugday",   1, 26000, 16800),
    ("tuz_golu", "arpa",     1, 18000, 11400),
    ("tuz_golu", "aspir",    1,  8500,  4100),         # Kuraklığa ultra dayanıklı
    ("tuz_golu", "nohut",    1,  8500,  3800),
    ("tuz_golu", "mercimek", 0,  6000,  2400),
    ("tuz_golu", "aycicegi", 0,  6000,  4400),         # %73 Yığılma
    ("tuz_golu", "pancar",   0,  5000,  5000),         # %100 Dolu
    # 20. Konya Kapalı (Konya, Karaman)
    ("konya_kapali", "bugday",   1, 44000, 28600),     # Konya buğday #1
    ("konya_kapali", "arpa",     1, 26000, 16200),     # Konya arpa #1
    ("konya_kapali", "fasulye",  1, 12000,  7200),     # Konya kuru fasulye #1
    ("konya_kapali", "elma",     1, 11000,  6800),     # Karaman/Ereğli elması #2
    ("konya_kapali", "aspir",    1,  9000,  4200),
    ("konya_kapali", "aycicegi", 1, 14000,  9400),     # Konya ayçiçeği
    ("konya_kapali", "pancar",   1,  6000,  6000),     # Konya pancar #1 (%35 pay, %100 Dolu!)
    ("konya_kapali", "cilek",    0,  5500,  3200),     # Konya/Hüyük çilek #3 (51 bin ton, su kısıtlı ikincil)
    ("konya_kapali", "kiraz",    0,  6500,  3900),     # Akşehir kirazı
    ("konya_kapali", "nohut",    0, 10000,  4200),
    ("konya_kapali", "misir",    0,  6500,  5200),     # %80 Yığılma (yeraltı suyu kısıtı!)
    ("konya_kapali", "silaj",    0,  7000,  5600),     # %80 Yığılma (su kısıtı!)
    # 21. Orta Kızılırmak (Kayseri, Niğde, Nevşehir, Yozgat, Kırşehir)
    ("orta_kizilirmak", "patates",  1, 16000, 12900),  # Kayseri/Niğde/Nevşehir #1 (%81 Yığılma)
    ("orta_kizilirmak", "fasulye",  1, 10000,  5800),  # Niğde/Nevşehir kuru fasulye
    ("orta_kizilirmak", "nohut",    1, 14000,  7600),  # Yozgat/Kırşehir nohut
    ("orta_kizilirmak", "mercimek", 1, 12000,  6600),  # Yozgat yeşil mercimek #1
    ("orta_kizilirmak", "elma",     1, 11000,  6600),  # Niğde elması #3
    ("orta_kizilirmak", "ceviz",    1,  5500,  3100),  # Kırşehir/Kaman cevizi
    ("orta_kizilirmak", "bugday",   1, 26000, 16400),
    ("orta_kizilirmak", "aspir",    0,  7000,  3300),
    ("orta_kizilirmak", "uzum",     0,  7500,  4200),  # Kapadokya
    # 22. Yukarı Kızılırmak – Sivas
    ("yukari_kizilirmak", "bugday",  1, 22000, 13400),
    ("yukari_kizilirmak", "arpa",    1, 16000,  9400),
    ("yukari_kizilirmak", "yulaf",   1,  8500,  4600),
    ("yukari_kizilirmak", "yonca",   1, 11000,  5800),
    ("yukari_kizilirmak", "korunga", 1,  9000,  4200),
    ("yukari_kizilirmak", "patates", 0,  6500,  3600),
    # 23. Yukarı Fırat (Erzincan, Elazığ, Bingöl, Tunceli)
    ("yukari_firat", "yonca",   1, 12000, 6200),
    ("yukari_firat", "korunga", 1,  9000, 4100),
    ("yukari_firat", "uzum",    0, 10000, 5800),       # Elazığ/Erzincan (ikincil)
    ("yukari_firat", "fasulye", 0,  6500, 3600),       # Erzincan kuru fasulye (ikincil)
    ("yukari_firat", "kayisi",  0,  7000, 3900),
    ("yukari_firat", "bugday",  0, 14000, 8200),
    # 24. Malatya – Adıyaman
    ("malatya_adiyaman", "kayisi", 1, 24000, 15600),   # Malatya kayısısı #1 (%50+ Türkiye)
    ("malatya_adiyaman", "tutun",  1,  9500,  5800),   # Adıyaman tütünü #3
    ("malatya_adiyaman", "fistik", 0,  9000,  5100),   # Adıyaman fıstığı (ikincil)
    ("malatya_adiyaman", "uzum",   0,  8000,  4600),
    ("malatya_adiyaman", "arpa",   0, 10000,  5900),
    ("malatya_adiyaman", "bugday", 0, 12000,  7100),
    # 25. Aras (Erzurum/Iğdır/Ağrı)
    ("aras", "yonca",   1, 22000, 11800),
    ("aras", "korunga", 1, 16000,  6800),
    ("aras", "fig",     1, 12000,  4600),
    ("aras", "kayisi",  0,  8000,  4600),              # Iğdır kayısısı (ikincil)
    ("aras", "patates", 0,  6000,  3100),              # Pasinler
    ("aras", "arpa",    0, 11000,  6800),
    ("aras", "pancar",  0,  3000,  1800),              # Hayvancılık havzası nakit kısıtı
    # 26. Kura (Kars/Ardahan)
    ("kura", "yonca",   1, 18000,  9400),
    ("kura", "korunga", 1, 15000,  6200),
    ("kura", "fig",     1, 11000,  4100),
    ("kura", "arpa",    0, 12000,  6900),
    ("kura", "bugday",  0, 10000,  5400),
    # 27. Van Gölü
    ("van_golu", "yonca",   1, 20000, 10200),
    ("van_golu", "korunga", 1, 14000,  5900),
    ("van_golu", "fig",     1, 10000,  4100),
    ("van_golu", "bugday",  0, 14000,  8100),
    ("van_golu", "arpa",    0, 11000,  6400),
    ("van_golu", "pancar",  0,  3000,  1700),          # Nakit kısıtı
    # 28. Orta Fırat (Gaziantep/Kilis)
    ("orta_firat", "fistik",   1, 22000, 13400),       # Gaziantep fıstığı #1-2
    ("orta_firat", "mercimek", 1, 10000,  5800),
    ("orta_firat", "zeytin",   0, 16000,  9400),       # Kilis/Nizip zeytini (Ege/Gemlik anavatan)
    ("orta_firat", "uzum",     0, 12000,  6800),
    ("orta_firat", "bugday",   0, 14000,  8200),
    # 29. GAP – Şanlıurfa / Harran
    ("gap_harran", "pamuk",      1, 28000, 22100),     # Harran pamuk #1 (%79 Yığılma)
    ("gap_harran", "mercimek",   1, 18000, 10600),
    ("gap_harran", "fistik",     1, 16000,  9400),     # Şanlıurfa fıstığı #1
    ("gap_harran", "misir",      1, 11000,  8600),     # GAP dane mısır #2-3 (%78 Yığılma)
    ("gap_harran", "bugday",     1, 24000, 14200),
    # 30. Dicle (Diyarbakır/Mardin/Batman/Siirt/Şırnak)
    ("dicle", "mercimek", 1, 18000, 10400),
    ("dicle", "bugday",   1, 26000, 15800),
    ("dicle", "pamuk",    1, 16000, 12400),            # Bismil %78 Yığılma
    ("dicle", "uzum",     0, 10000,  5800),            # Mardin/Diyarbakır üzüm (%4,7)
    ("dicle", "karpuz",   0, 12000,  7200),            # Diyarbakır karpuzu (coğrafi işaretli, ikincil tonaj)
    ("dicle", "fistik",   0, 12000,  7100),            # Siirt fıstığı (ikincil)
    ("dicle", "misir",    0,  9000,  6900),            # %77 Yığılma
]

# Ünlü tarım ilçeleri için özel öne çıkan ürün profilleri
FLAGSHIP_DISTRICT_CROPS = {
    ("Mersin", "Anamur"): ["muz", "cilek", "avokado", "yerfistigi", "limon"],
    ("Mersin", "Bozyazı"): ["muz", "cilek", "avokado", "limon"],
    ("Mersin", "Erdemli"): ["limon", "domates", "avokado", "mandalina"],
    ("Mersin", "Silifke"): ["cilek", "limon", "domates", "yerfistigi"],
    ("Antalya", "Gazipaşa"): ["muz", "avokado", "domates", "cilek"],
    ("Antalya", "Alanya"): ["avokado", "muz", "portakal", "limon"],
    ("Antalya", "Finike"): ["portakal", "limon", "domates"],
    ("Mersin", "Tarsus"): ["portakal", "limon", "mandalina", "uzum", "nar"],
    ("Mersin", "Mut"): ["kayisi", "zeytin", "incir"],
    ("Adana", "Seyhan"): ["misir", "portakal", "pamuk", "soya", "karpuz"],
    ("Adana", "Yüreğir"): ["misir", "portakal", "soya", "pamuk", "karpuz"],
    ("Adana", "Ceyhan"): ["misir", "bugday", "soya", "pamuk", "yerfistigi"],
    ("Osmaniye", "Kadirli"): ["yerfistigi", "misir", "bugday", "soya"],
    ("Antalya", "Kumluca"): ["domates", "salatalik", "biber", "portakal"],
    ("Antalya", "Serik"): ["domates", "salatalik", "biber", "nar"],
    ("Isparta", "Eğirdir"): ["elma", "kiraz", "gul"],
    ("Isparta", "Merkez"): ["gul", "elma", "kiraz"],
    ("Afyonkarahisar", "Sandıklı"): ["patates", "hashas", "bugday", "pancar"],
    ("Afyonkarahisar", "Sultandağı"): ["kiraz", "elma", "hashas"],
    ("İzmir", "Kemalpaşa"): ["kiraz", "zeytin", "uzum"],
    ("Bursa", "Gürsu"): ["armut", "seftali", "domates"],
    ("Aydın", "Nazilli"): ["incir", "zeytin", "pamuk", "portakal"],
    ("Aydın", "Germencik"): ["incir", "zeytin", "pamuk"],
    ("Aydın", "İncirliova"): ["incir", "zeytin", "pamuk"],
    ("Aydın", "Söke"): ["pamuk", "zeytin", "incir"],
    ("İzmir", "Ödemiş"): ["patates", "zeytin", "domates"],
    ("İzmir", "Seferihisar"): ["mandalina", "zeytin", "uzum"],
    ("Manisa", "Alaşehir"): ["uzum", "zeytin", "pamuk"],
    ("Manisa", "Salihli"): ["uzum", "zeytin", "pamuk"],
    ("Bursa", "Gemlik"): ["zeytin", "seftali"],
    ("Bursa", "Karacabey"): ["sogan", "domates", "bugday"],
    ("Edirne", "İpsala"): ["celtik", "aycicegi", "bugday"],
    ("Samsun", "Bafra"): ["celtik", "misir", "findik"],
    ("Samsun", "Çarşamba"): ["findik", "celtik", "misir"],
    ("Ordu", "Fatsa"): ["findik", "kivi", "misir"],
    ("Rize", "Çayeli"): ["cay", "kivi", "mandalina"],
    ("Ankara", "Polatlı"): ["sogan", "bugday", "arpa", "pancar"],
    ("Konya", "Akşehir"): ["kiraz", "bugday", "arpa", "pancar"],
    ("Konya", "Çumra"): ["bugday", "pancar", "fasulye", "misir"],
    ("Kayseri", "Develi"): ["patates", "bugday", "fasulye", "pancar"],
    ("Yozgat", "Merkez"): ["mercimek", "nohut", "bugday", "pancar"],
    ("Adıyaman", "Merkez"): ["tutun", "fistik", "uzum", "bugday"],
    ("Niğde", "Merkez"): ["patates", "elma", "nohut"],
    ("Nevşehir", "Derinkuyu"): ["patates", "bugday", "uzum"],
    ("Malatya", "Akçadağ"): ["kayisi", "bugday", "arpa"],
    ("Malatya", "Darende"): ["kayisi", "bugday", "arpa"],
    ("Şanlıurfa", "Harran"): ["pamuk", "bugday", "misir", "mercimek"],
    ("Gaziantep", "Nizip"): ["fistik", "zeytin", "uzum"],
    ("Diyarbakır", "Bismil"): ["pamuk", "karpuz", "bugday", "mercimek"],
    ("Siirt", "Merkez"): ["fistik", "mercimek", "bugday"],
    ("Erzurum", "Pasinler"): ["patates", "yonca", "arpa"],
    ("Iğdır", "Merkez"): ["kayisi", "yonca", "arpa"],
}


def _slugify(text: str) -> str:
    tr = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosucgiosu")
    s = text.translate(tr).lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def _norm_key(il: str, ilce: str) -> tuple[str, str]:
    tr = str.maketrans("İIıÇĞÖŞÜçğöşü", "iiicgosucgosu")
    a = re.sub(r"[^a-z0-9]+", "", il.translate(tr).lower())
    b = re.sub(r"[^a-z0-9]+", "", ilce.translate(tr).lower())
    return (a, b)


def _load_real_coords() -> dict[tuple[str, str], tuple[float, float]]:
    if not RAW_COORDS_PATH.exists():
        return {}
    rows = json.loads(RAW_COORDS_PATH.read_text(encoding="utf-8-sig"))
    out: dict[tuple[str, str], tuple[float, float]] = {}
    for r in rows:
        try:
            lat = float(r["lat"])
            lon = float(r["lon"])
            if 35.5 <= lat <= 42.3 and 25.5 <= lon <= 45.0:
                out[_norm_key(r["il"], r["ilce"])] = (round(lat, 5), round(lon, 5))
        except Exception:
            continue
    return out


def load_all_districts() -> list[tuple[Any, ...]]:
    """81 il ve 973 ilçeyi gerçek OSM koordinatları + 30 havza eşleşmesiyle üretir."""
    raw = json.loads(RAW_PROVINCES_PATH.read_text(encoding="utf-8"))
    provinces = raw["data"]
    real_coords = _load_real_coords()

    # Her havzanın birincil ürünlerini hızlı erişim için haritala
    basin_primary: dict[str, list[str]] = {}
    for b_id, p_id, is_hub, *_ in BASIN_RULES_30:
        basin_primary.setdefault(b_id, [])
        if is_hub:
            basin_primary[b_id].insert(0, p_id)
        else:
            basin_primary[b_id].append(p_id)

    districts: list[tuple[Any, ...]] = []
    seen_ids: set[str] = set()

    for prov in provinces:
        pid = int(prov["id"])
        pname = prov["name"]
        p_alt = int(prov.get("altitude") or 400)
        p_coastal = 1 if prov.get("isCoastal") else 0
        p_lat = float(prov["coordinates"]["latitude"])
        p_lon = float(prov["coordinates"]["longitude"])
        default_basin = PROVINCE_TO_BASIN.get(pid, "konya_kapali")

        d_list = prov.get("districts", [])
        for dist in d_list:
            dname = dist["name"]
            basin_id = DISTRICT_BASIN_OVERRIDES.get((pname, dname), default_basin)
            slug = f"{_slugify(pname)}-{_slugify(dname)}"
            if slug in seen_ids:
                slug = f"{slug}-{dist['id']}"
            seen_ids.add(slug)

            # Gerçek ilçe GPS koordinatı (bulunamazsa il merkezi — asla denize taşmaz)
            coord = real_coords.get(_norm_key(pname, dname))
            if coord:
                d_lat, d_lon = coord
            else:
                d_lat, d_lon = round(p_lat, 5), round(p_lon, 5)

            crops = FLAGSHIP_DISTRICT_CROPS.get((pname, dname)) or basin_primary.get(basin_id, ["bugday", "arpa"])[:4]
            districts.append((
                slug,
                basin_id,
                pid,
                pname,
                dname,
                int(dist.get("area") or 450),
                int(dist.get("population") or 25000),
                p_alt,
                p_coastal,
                d_lat,
                d_lon,
                json.dumps(crops, ensure_ascii=False),
            ))

    return districts

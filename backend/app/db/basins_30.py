"""Türkiye'nin 30 Resmi Tarım Havzası, 81 İl ve 973 İlçe veri üreticisi."""
from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any

from app.db.official_gazette_2009 import resolve_official_basin

RAW_PROVINCES_PATH = Path(__file__).resolve().parent / "turkiye_provinces_raw.json"
RAW_COORDS_PATH = Path(__file__).resolve().parent / "turkiye_district_coords.json"

# 30 Resmi Tarım Havzası (Tarım ve Orman Bakanlığı Türkiye Tarım Havzaları Üretim ve Destekleme Modeli)
# (id, name, short_name, climate_type, budget_m3, used_m3, avg_altitude, avg_summer_temp, lon, lat, focus, livestock, cash_restricted)
BASINS_30 = [
    ("guney_marmara",    "Güney Marmara Havzası",      "Güney Marmara",   "Akdeniz-Marmara geçiş",     78e6, 46e6,  160, 29.2, 28.55, 40.15, "Şeftali, armut, kivi, zeytin ve silaj",       0, 0),
    ("bati_karadeniz",   "Batı Karadeniz Havzası",     "Batı Karadeniz",  "Ilıman-yağışlı okyanusal",  88e6, 31e6,  240, 25.5, 32.35, 41.45, "Çeltik, fındık, mısır ve buğday",             0, 0),
    ("trakya",           "Kuzey Batı Anadolu Havzası", "K. Batı Anadolu", "Karadeniz-iç geçiş",        68e6, 29e6,  720, 26.5, 32.95, 40.85, "Buğday, arpa, patates, çeltik ve silaj",      0, 0),
    ("dogu_karadeniz",   "Doğu Karadeniz Havzası",     "Doğu Karadeniz",  "Nemli okyanusal",          110e6, 34e6,   95, 25.2, 40.25, 40.95, "Çay, fındık, kivi ve Satsuma mandalina",      0, 0),
    ("aras",             "Karasu Aras Havzası",        "Karasu Aras",     "Sert karasal",              76e6, 32e6, 1780, 24.5, 41.65, 39.95, "Hayvancılık, kaba yem, Iğdır kayısısı ve patates", 1650000, 1),
    ("kuzey_marmara",    "Kuzey Marmara Havzası",      "Kuzey Marmara",   "Ilıman-nemli geçiş",        55e6, 26e6,  110, 27.8, 29.65, 40.85, "Kivi, fındık, mısır, ayçiçeği ve sebze",      0, 0),
    ("kura",             "Büyük Ağrı Havzası",         "Büyük Ağrı",      "Sert yüksek yayla",         58e6, 20e6, 1850, 22.8, 43.55, 40.15, "Hayvancılık, kaba yem (yonca-korunga) ve arpa", 1350000, 1),
    ("sakarya",          "Söğüt Havzası",              "Söğüt Havzası",   "Yarı kurak karasal geçiş",  84e6, 64e6,  860, 29.2, 30.55, 39.85, "Buğday, arpa, soğan, nohut, aspir ve pancar", 0, 0),
    ("coruh",            "Çoruh Havzası",              "Çoruh Havzası",   "Dağlık karasal geçiş",      46e6, 18e6, 1380, 24.5, 40.55, 40.45, "Yem bitkileri, arpa, elma ve hayvancılık",620000, 0),
    ("yukari_firat",     "Yukarı Fırat Havzası",       "Yukarı Fırat",    "Karasal vadi",              68e6, 33e6, 1150, 28.5, 39.45, 39.25, "Kaba yem, üzüm, kuru fasulye ve kayısı",  840000, 0),
    ("buyuk_menderes",   "Kıyı Ege Havzası",           "Kıyı Ege",        "Akdeniz (sıcak vadi)",      82e6, 58e6,  180, 32.0, 27.85, 37.85, "İncir, zeytin, çilek, pamuk, üzüm ve tütün",  0, 0),
    ("van_golu",         "Van Gölü Havzası",           "Van Gölü",        "Sert karasal yayla",        64e6, 27e6, 1720, 25.0, 42.85, 38.65, "Hayvancılık, kaba yem, arpa ve buğday",  1480000, 1),
    ("yukari_kizilirmak","Erciyes Havzası",            "Erciyes Havzası", "Sert karasal",              62e6, 31e6, 1320, 25.8, 35.85, 38.95, "Buğday, arpa, yulaf, patates ve kaba yem",980000, 0),
    ("kuzey_ege",        "Kaz Dağları Havzası",        "Kaz Dağları",     "Akdeniz (ılıman kıyı)",     54e6, 34e6,  150, 30.5, 26.85, 39.75, "Zeytin, şeftali, domates, elma ve kanola",    0, 0),
    ("ic_ege",           "İç Ege Havzası",             "İç Ege",          "Karasal geçiş",             56e6, 39e6, 1020, 28.2, 30.15, 38.75, "Haşhaş, patates, kiraz, pancar ve hububat",   0, 0),
    ("kucuk_menderes",   "Gediz Havzası",              "Gediz Havzası",   "Akdeniz (ılıman)",          72e6, 51e6,  140, 31.5, 27.85, 38.55, "Üzüm, zeytin, kiraz, tütün, patates ve silaj",0, 0),
    ("meric_ergene",     "Meriç Havzası",              "Meriç Havzası",   "Geçiş (ılıman-sulak)",      62e6, 37e6,   90, 29.0, 26.95, 41.35, "Çeltik, ayçiçeği, buğday ve kanola",          0, 0),
    ("yesilirmak",       "Yeşilırmak Havzası",         "Yeşilırmak",      "Karadeniz-iç geçiş",        68e6, 38e6,  520, 27.5, 36.15, 40.45, "Kuru soğan, ceviz, elma, buğday ve pancar",   0, 0),
    ("orta_karadeniz",   "Orta Karadeniz Havzası",     "Orta Karadeniz",  "Ilıman-yağışlı kıyı",       92e6, 35e6,  110, 26.2, 36.55, 41.18, "Fındık, çeltik, kivi ve mısır",               0, 0),
    ("dicle",            "Karacadağ Havzası",          "Karacadağ",       "Sıcak yarı kurak",         108e6, 76e6,  610, 35.8, 40.15, 37.75, "Mercimek, buğday, pamuk, karpuz ve fıstık",   0, 0),
    ("tuz_golu",         "Zap Havzası",                "Zap Havzası",     "Sarp dağlık karasal",       44e6, 16e6, 1650, 26.5, 43.45, 37.55, "Hayvancılık, kaba yem, ceviz ve hububat", 780000, 1),
    ("gap_harran",       "GAP Havzası",                "GAP Havzası",     "Sıcak yarı kurak",         135e6,104e6,  450, 36.2, 39.00, 37.15, "Pamuk, mercimek, Antep fıstığı ve mısır",     0, 0),
    ("orta_firat",       "Batı GAP Havzası",           "Batı GAP",        "Yarı kurak Akdeniz geçiş",  72e6, 54e6,  680, 34.2, 37.45, 37.10, "Antep fıstığı, mercimek, zeytin ve üzüm",     0, 0),
    ("dogu_akdeniz",     "Doğu Akdeniz Havzası",       "Doğu Akdeniz",    "Akdeniz (sıcak ova)",       96e6, 65e6,   40, 33.2, 35.55, 37.05, "Narenciye, mısır, pamuk, soya, karpuz ve ceviz", 0, 0),
    ("orta_akdeniz",     "Kıyı Akdeniz Havzası",       "Kıyı Akdeniz",    "Akdeniz (sıcak-nemli kıyı)",98e6, 62.5e6, 45, 32.8, 32.15, 36.65, "Sera domates-biber-salatalık, muz, narenciye, çilek ve avokado", 0, 0),
    ("bati_akdeniz",     "Ege Yayla Havzası",          "Ege Yayla",       "Ege-yayla geçiş",           68e6, 42e6,  680, 30.2, 29.25, 37.65, "Üzüm, armut, nar, şeftali, tütün ve elma",     0, 0),
    ("orta_kizilirmak",  "Orta Kızılırmak Havzası",    "Orta Kızılırmak", "Yarı kurak karasal",        74e6, 56e6, 1180, 28.8, 34.45, 39.25, "Patates, kuru fasulye, nohut, mercimek ve elma", 0, 0),
    ("konya_kapali",     "Orta Anadolu Havzası",       "Orta Anadolu",    "Yarı kurak karasal",       115e6, 98.5e6,1020, 29.8, 32.95, 38.35, "Buğday, arpa, pancar, fasulye, ayçiçeği ve aspir", 0, 0),
    ("malatya_adiyaman", "Fırat Havzası",              "Fırat Havzası",   "Karasal-Akdeniz geçiş",     66e6, 41e6,  890, 30.5, 38.30, 38.10, "Kayısı, tütün, Antep fıstığı ve üzüm",        0, 0),
    ("goller_bolgesi",   "Göller Havzası",             "Göller Havzası",  "Akdeniz-karasal geçiş",     48e6, 33e6,  990, 28.8, 30.55, 37.75, "Elma, yağlık gül, kiraz, armut ve hububat",   0, 0),
]

# 81 İl (plaka kodu 1..81) → Resmi 30 Tarım Havzası
PROVINCE_TO_BASIN = {
    1: "dogu_akdeniz",     # Adana → Doğu Akdeniz
    2: "malatya_adiyaman", # Adıyaman → Fırat
    3: "ic_ege",           # Afyonkarahisar → İç Ege
    4: "kura",             # Ağrı → Büyük Ağrı
    5: "yesilirmak",       # Amasya → Yeşilırmak
    6: "konya_kapali",     # Ankara → Orta Anadolu
    7: "orta_akdeniz",     # Antalya → Kıyı Akdeniz (Mersin + Antalya)
    8: "dogu_karadeniz",   # Artvin → Doğu Karadeniz
    9: "buyuk_menderes",   # Aydın → Kıyı Ege
    10: "guney_marmara",   # Balıkesir → Güney Marmara
    11: "sakarya",         # Bilecik → Söğüt
    12: "yukari_firat",    # Bingöl → Yukarı Fırat
    13: "van_golu",        # Bitlis → Van Gölü
    14: "trakya",          # Bolu → Kuzey Batı Anadolu
    15: "goller_bolgesi",  # Burdur → Göller
    16: "guney_marmara",   # Bursa → Güney Marmara
    17: "kuzey_ege",       # Çanakkale → Kaz Dağları
    18: "trakya",          # Çankırı → Kuzey Batı Anadolu
    19: "yesilirmak",      # Çorum → Yeşilırmak
    20: "bati_akdeniz",    # Denizli → Ege Yayla
    21: "dicle",           # Diyarbakır → Karacadağ
    22: "meric_ergene",    # Edirne → Meriç
    23: "yukari_firat",    # Elazığ → Yukarı Fırat
    24: "yukari_firat",    # Erzincan → Yukarı Fırat
    25: "aras",            # Erzurum → Karasu Aras
    26: "sakarya",         # Eskişehir → Söğüt
    27: "orta_firat",      # Gaziantep → Batı GAP
    28: "dogu_karadeniz",  # Giresun → Doğu Karadeniz
    29: "coruh",           # Gümüşhane → Çoruh
    30: "tuz_golu",        # Hakkari → Zap
    31: "dogu_akdeniz",    # Hatay → Doğu Akdeniz
    32: "goller_bolgesi",  # Isparta → Göller
    33: "orta_akdeniz",    # Mersin → Kıyı Akdeniz
    34: "kuzey_marmara",   # İstanbul → Kuzey Marmara
    35: "kucuk_menderes",  # İzmir → Gediz
    36: "kura",            # Kars → Büyük Ağrı
    37: "trakya",          # Kastamonu → Kuzey Batı Anadolu
    38: "yukari_kizilirmak",# Kayseri → Erciyes
    39: "meric_ergene",    # Kırklareli → Meriç
    40: "orta_kizilirmak", # Kırşehir → Orta Kızılırmak
    41: "kuzey_marmara",   # Kocaeli → Kuzey Marmara
    42: "konya_kapali",    # Konya → Orta Anadolu
    43: "ic_ege",          # Kütahya → İç Ege
    44: "malatya_adiyaman",# Malatya → Fırat
    45: "kucuk_menderes",  # Manisa → Gediz
    46: "dogu_akdeniz",    # Kahramanmaraş → Doğu Akdeniz
    47: "dicle",           # Mardin → Karacadağ
    48: "buyuk_menderes",  # Muğla → Kıyı Ege
    49: "van_golu",        # Muş → Van Gölü
    50: "orta_kizilirmak", # Nevşehir → Orta Kızılırmak
    51: "orta_kizilirmak", # Niğde → Orta Kızılırmak
    52: "orta_karadeniz",  # Ordu → Orta Karadeniz
    53: "dogu_karadeniz",  # Rize → Doğu Karadeniz
    54: "kuzey_marmara",   # Sakarya → Kuzey Marmara
    55: "orta_karadeniz",  # Samsun → Orta Karadeniz
    56: "dicle",           # Siirt → Karacadağ
    57: "bati_karadeniz",  # Sinop → Batı Karadeniz
    58: "yukari_kizilirmak",# Sivas → Erciyes
    59: "meric_ergene",    # Tekirdağ → Meriç
    60: "yesilirmak",      # Tokat → Yeşilırmak
    61: "dogu_karadeniz",  # Trabzon → Doğu Karadeniz
    62: "yukari_firat",    # Tunceli → Yukarı Fırat
    63: "gap_harran",      # Şanlıurfa → GAP
    64: "ic_ege",          # Uşak → İç Ege
    65: "van_golu",        # Van → Van Gölü
    66: "orta_kizilirmak", # Yozgat → Orta Kızılırmak
    67: "bati_karadeniz",  # Zonguldak → Batı Karadeniz
    68: "konya_kapali",    # Aksaray → Orta Anadolu
    69: "coruh",           # Bayburt → Çoruh
    70: "konya_kapali",    # Karaman → Orta Anadolu
    71: "orta_kizilirmak", # Kırıkkale → Orta Kızılırmak
    72: "dicle",           # Batman → Karacadağ
    73: "tuz_golu",        # Şırnak → Zap
    74: "bati_karadeniz",  # Bartın → Batı Karadeniz
    75: "kura",            # Ardahan → Büyük Ağrı
    76: "aras",            # Iğdır → Karasu Aras (Aras vadisi + Iğdır kayısısı)
    77: "kuzey_marmara",   # Yalova → Kuzey Marmara
    78: "trakya",          # Karabük → Kuzey Batı Anadolu
    79: "orta_firat",      # Kilis → Batı GAP
    80: "dogu_akdeniz",    # Osmaniye → Doğu Akdeniz
    81: "bati_karadeniz",  # Düzce → Batı Karadeniz
}

# Özel ilçe → havza düzeltmeleri (çoklu havza barındıran iller: Antalya, Balıkesir vb.)
DISTRICT_BASIN_OVERRIDES = {
    # Balıkesir (3 havza): Kaz Dağları, İç Ege, Güney Marmara
    ("Balıkesir", "Edremit"): "kuzey_ege",
    ("Balıkesir", "Ayvalık"): "kuzey_ege",
    ("Balıkesir", "Burhaniye"): "kuzey_ege",
    ("Balıkesir", "Gömeç"): "kuzey_ege",
    ("Balıkesir", "Havran"): "kuzey_ege",
    ("Balıkesir", "Dursunbey"): "ic_ege",
    ("Balıkesir", "Sındırgı"): "ic_ege",
    ("Balıkesir", "Bigadiç"): "ic_ege",
    ("Balıkesir", "İvrindi"): "ic_ege",
    ("Balıkesir", "Kepsut"): "ic_ege",
    ("Balıkesir", "Savaştepe"): "ic_ege",
    ("Balıkesir", "Bandırma"): "guney_marmara",
    ("Balıkesir", "Gönen"): "guney_marmara",
    ("Balıkesir", "Manyas"): "guney_marmara",
    ("Balıkesir", "Susurluk"): "guney_marmara",
    # Antalya (4 havza): Kıyı Akdeniz, Ege Yayla, Göller, Kıyı Ege
    ("Antalya", "Alanya"): "orta_akdeniz",
    ("Antalya", "Gazipaşa"): "orta_akdeniz",
    ("Antalya", "Manavgat"): "orta_akdeniz",
    ("Antalya", "Serik"): "orta_akdeniz",
    ("Antalya", "Aksu"): "orta_akdeniz",
    ("Antalya", "Kumluca"): "orta_akdeniz",
    ("Antalya", "Finike"): "orta_akdeniz",
    ("Antalya", "Demre"): "orta_akdeniz",
    ("Antalya", "Kemer"): "orta_akdeniz",
    ("Antalya", "Elmalı"): "bati_akdeniz",
    ("Antalya", "Korkuteli"): "bati_akdeniz",
    ("Antalya", "Akseki"): "goller_bolgesi",
    ("Antalya", "Gündoğmuş"): "goller_bolgesi",
    ("Antalya", "İbradı"): "goller_bolgesi",
    ("Antalya", "Kaş"): "buyuk_menderes",
    # Trakya / Meriç geçişleri
    ("Tekirdağ", "Ergene"): "meric_ergene",
    ("Tekirdağ", "Hayrabolu"): "meric_ergene",
    ("Tekirdağ", "Malkara"): "meric_ergene",
    # İzmir (2 havza): Kıyı Ege + Gediz (varsayılan)
    ("İzmir", "Çeşme"): "buyuk_menderes",
    ("İzmir", "Karaburun"): "buyuk_menderes",
    ("İzmir", "Urla"): "buyuk_menderes",
    ("İzmir", "Seferihisar"): "buyuk_menderes",
    ("İzmir", "Selçuk"): "buyuk_menderes",
    ("İzmir", "Menderes"): "buyuk_menderes",
    ("İzmir", "Foça"): "buyuk_menderes",
    ("İzmir", "Dikili"): "buyuk_menderes",
    # Konya (3 havza): Göller + İç Ege + Orta Anadolu (varsayılan)
    ("Konya", "Beyşehir"): "goller_bolgesi",
    ("Konya", "Seydişehir"): "goller_bolgesi",
    ("Konya", "Derebucak"): "goller_bolgesi",
    ("Konya", "Hüyük"): "goller_bolgesi",
    ("Konya", "Yalıhüyük"): "goller_bolgesi",
    ("Konya", "Ahırlı"): "goller_bolgesi",
    ("Konya", "Bozkır"): "goller_bolgesi",
    ("Konya", "Hadim"): "goller_bolgesi",
    ("Konya", "Taşkent"): "goller_bolgesi",
    ("Konya", "Akşehir"): "ic_ege",
    ("Konya", "Doğanhisar"): "ic_ege",
    ("Konya", "Ilgın"): "ic_ege",
    ("Konya", "Tuzlukçu"): "ic_ege",
    ("Konya", "Yunak"): "ic_ege",
    ("Konya", "Çeltik"): "ic_ege",
    # Ankara (3 havza): Söğüt + Kuzey Batı Anadolu + Orta Anadolu (varsayılan)
    ("Ankara", "Nallıhan"): "sakarya",
    ("Ankara", "Beypazarı"): "sakarya",
    ("Ankara", "Güdül"): "sakarya",
    ("Ankara", "Ayaş"): "sakarya",
    ("Ankara", "Kızılcahamam"): "trakya",
    ("Ankara", "Çamlıdere"): "trakya",
    ("Ankara", "Çubuk"): "trakya",
    ("Ankara", "Kalecik"): "trakya",
    # Mersin (2 havza): Göller + Kıyı Akdeniz (varsayılan)
    ("Mersin", "Gülnar"): "goller_bolgesi",
    ("Mersin", "Çamlıyayla"): "goller_bolgesi",
    # Bursa (2 havza): Söğüt + Güney Marmara (varsayılan)
    ("Bursa", "İnegöl"): "sakarya",
    ("Bursa", "Harmancık"): "sakarya",
    ("Bursa", "Büyükorhan"): "sakarya",
    ("Bursa", "Keles"): "sakarya",
    ("Bursa", "Orhaneli"): "sakarya",
    # Eskişehir (3 havza): İç Ege + Orta Anadolu + Söğüt (varsayılan)
    ("Eskişehir", "Seyitgazi"): "ic_ege",
    ("Eskişehir", "Han"): "ic_ege",
    ("Eskişehir", "Çifteler"): "ic_ege",
    ("Eskişehir", "Mahmudiye"): "ic_ege",
    ("Eskişehir", "Sivrihisar"): "konya_kapali",
    ("Eskişehir", "Günyüzü"): "konya_kapali",
}

# 30 Havza için stratejik ürün kotaları: (basin_id, product_id, is_primary_hub, max_quota, planned)
BASIN_RULES_30 = [
    # 3. Kuzey Batı Anadolu (Bolu, Kastamonu, Karabük, Çankırı)
    ("trakya", "bugday",   1, 20000, 12800),
    ("trakya", "arpa",     1, 14000,  8400),
    ("trakya", "patates",  0,  7500,  4200),        # Bolu patatesi
    ("trakya", "celtik",   0,  6500,  4100),        # Tosya/Kastamonu
    ("trakya", "misir",    0,  6000,  3100),
    ("trakya", "silaj",    0,  7000,  3800),
    # 17. Meriç Havzası (Edirne, Kırklareli, Tekirdağ — Trakya)
    ("meric_ergene", "aycicegi", 1, 28000, 18200),  # Trakya ayçiçeği #1
    ("meric_ergene", "celtik",   1, 14000, 10600),  # İpsala/Meriç %76 Yığılma
    ("meric_ergene", "bugday",   1, 26000, 16800),
    ("meric_ergene", "kanola",   1, 10000,  5400),  # Trakya kanola #1
    ("meric_ergene", "arpa",     0,  9000,  5100),
    ("meric_ergene", "misir",    0,  6000,  3200),
    ("meric_ergene", "silaj",    0,  6500,  3600),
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
    # 26. Ege Yayla Havzası (Denizli, Batı Toros yaylaları)
    ("bati_akdeniz", "uzum",      1, 18000, 10800),    # Denizli Çal/Buldan üzüm #3 (%8,5)
    ("bati_akdeniz", "armut",     1,  9500,  5600),    # Korkuteli/Yayla armut (%12,5)
    ("bati_akdeniz", "nar",       1,  9000,  5400),    # Denizli/Antalya yayla nar
    ("bati_akdeniz", "seftali",   0,  7500,  4400),    # Denizli şeftali (%7,7)
    ("bati_akdeniz", "tutun",     0,  7500,  4200),    # Denizli tütün
    ("bati_akdeniz", "elma",      0,  7000,  4100),    # Elmalı/Korkuteli yayla elması
    ("bati_akdeniz", "ceviz",     0,  5500,  3100),    # Denizli/Çameli cevizi
    ("bati_akdeniz", "bugday",    0, 14000,  8200),
    ("bati_akdeniz", "arpa",      0, 10000,  5800),
    # 30. Göller Havzası (Isparta, Burdur, Mut, Beyşehir...)
    ("goller_bolgesi", "elma",   1, 18000, 11600),     # Isparta elma #1
    ("goller_bolgesi", "gul",    1,  6500,  3900),     # Isparta yağlık gül #1
    ("goller_bolgesi", "kiraz",  1,  7000,  4100),     # Uluborlu/Isparta
    ("goller_bolgesi", "bugday", 1, 14000,  8200),
    ("goller_bolgesi", "arpa",   1, 11000,  6400),
    ("goller_bolgesi", "kayisi", 0,  8000,  4800),     # Mut kayısısı (2009/15173 Göller Havzası)
    ("goller_bolgesi", "armut",  0,  6500,  3700),     # Isparta/Burdur armut (ikincil)
    ("goller_bolgesi", "yonca",  0,  7000,  3900),
    ("goller_bolgesi", "pancar", 0,  5000,  3900),     # %78 Yığılma
    # 25. Kıyı Akdeniz Havzası (Adana Çukurova, Osmaniye, Mersin, Antalya, İskenderun)
    ("orta_akdeniz", "domates",    1, 24000, 19200),   # Antalya/Mersin sera domates #1 (%80 Yığılma)
    ("orta_akdeniz", "salatalik",  1, 16000, 10400),   # Antalya/Mersin sera salatalık #1
    ("orta_akdeniz", "biber",      1, 14000,  8200),   # Antalya/Mersin sera biber #1
    ("orta_akdeniz", "limon",      1, 18000, 13700),   # Mersin/Adana limon #1 (%76 Yığılma)
    ("orta_akdeniz", "muz",        1, 16000, 11200),   # Mersin/Alanya/Gazipaşa muz #1 (%99 pay)
    ("orta_akdeniz", "cilek",      1,  9000,  3600),   # Silifke/Anamur/Antalya çilek #1 (%40 Dengeli)
    ("orta_akdeniz", "portakal",   1, 24000, 14800),   # Finike/Adana/Mersin portakal #1
    ("orta_akdeniz", "mandalina",  1, 16000,  9200),   # Adana/Mersin/Antalya mandalina
    ("orta_akdeniz", "misir",      1, 26000, 17800),   # Çukurova (Adana/Osmaniye) dane mısır #1
    ("orta_akdeniz", "pamuk",      1, 20000, 14200),   # Çukurova pamuk
    ("orta_akdeniz", "bugday",     1, 26000, 16400),   # Çukurova buğday
    ("orta_akdeniz", "soya",       1, 14000,  8400),   # Adana/Osmaniye soya #1 (%60+ pay)
    ("orta_akdeniz", "yerfistigi", 1,  9500,  5800),   # Osmaniye/Adana/Silifke yer fıstığı #1
    ("orta_akdeniz", "uzum",       1, 14000,  8400),   # Mersin/Tarsus üzüm #2 (%9,2)
    ("orta_akdeniz", "seftali",    1, 11000,  6800),   # Mersin/Adana şeftali #2 (%16,6)
    ("orta_akdeniz", "karpuz",     1, 14000,  8800),   # Adana/Antalya karpuz #1
    ("orta_akdeniz", "nar",        1, 10000,  6100),   # Antalya/Adana nar #1
    ("orta_akdeniz", "avokado",    1,  6500,  6100),   # Alanya/Gazipaşa/Antalya (%94 Kritik)
    ("orta_akdeniz", "kayisi",     0,  6000,  3200),   # Erkenci/sofralık kıyı kayısısı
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
    # 2. Batı Karadeniz Havzası (Düzce, Sakarya, Zonguldak, Bartın, Sinop)
    ("bati_karadeniz", "findik", 1, 24000, 16400),     # Sakarya/Düzce/Akçakoca fındık #1 kuşak
    ("bati_karadeniz", "celtik", 1,  6500,  4100),     # Karadeniz çeltik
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
    # 18. Yeşilırmak (Amasya, Tokat, Çorum/Osmancık, Kastamonu/Tosya, Sinop/Boyabat)
    ("yesilirmak", "celtik", 1, 10500, 7200),          # Osmancık/Tosya/Boyabat çeltik #1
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
    # 8. Söğüt Havzası (Bilecik, Eskişehir)
    ("sakarya", "bugday", 1, 32000, 21000),
    ("sakarya", "arpa",   1, 20000, 12800),
    ("sakarya", "nohut",  1, 14000,  7800),
    ("sakarya", "aspir",  1,  9000,  4800),
    ("sakarya", "pancar", 1,  8000,  6800),            # Eskişehir pancar (%85 Yığılma)
    ("sakarya", "sogan",  0,  7000,  4800),            # Eskişehir soğan
    ("sakarya", "yulaf",  0,  8000,  4400),
    # 21. Zap Havzası (Hakkari, Şırnak)
    ("tuz_golu", "yonca",    1, 14000,  6800),
    ("tuz_golu", "korunga",  1, 11000,  4600),
    ("tuz_golu", "fig",      1,  8500,  3400),
    ("tuz_golu", "ceviz",    0,  4500,  2200),
    ("tuz_golu", "bugday",   0, 10000,  5400),
    ("tuz_golu", "arpa",     0,  8500,  4600),
    # 20. Konya Kapalı (Konya, Karaman)
    ("konya_kapali", "bugday",   1, 44000, 28600),     # Konya buğday #1
    ("konya_kapali", "arpa",     1, 26000, 16200),     # Konya arpa #1
    ("konya_kapali", "fasulye",  1, 12000,  7200),     # Konya kuru fasulye #1
    ("konya_kapali", "elma",     1, 11000,  6800),     # Karaman/Ereğli elması #2
    ("konya_kapali", "aspir",    1,  9000,  4200),
    ("konya_kapali", "aycicegi", 1, 14000,  9400),     # Konya ayçiçeği
    ("konya_kapali", "pancar",   1,  6000,  6000),     # Konya pancar #1 (%35 pay, %100 Dolu!)
    ("konya_kapali", "sogan",    1, 11000,  8900),     # Ankara/Polatlı soğan #1 (%81 Yığılma)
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
    # 13. Erciyes Havzası (Kayseri, Sivas)
    ("yukari_kizilirmak", "bugday",  1, 22000, 13400),
    ("yukari_kizilirmak", "arpa",    1, 16000,  9400),
    ("yukari_kizilirmak", "patates", 1, 11000,  7600), # Kayseri/Develi & Sivas patates
    ("yukari_kizilirmak", "yulaf",   1,  8500,  4600),
    ("yukari_kizilirmak", "yonca",   1, 11000,  5800),
    ("yukari_kizilirmak", "korunga", 1,  9000,  4200),
    ("yukari_kizilirmak", "elma",    0,  6500,  3800), # Kayseri/Yahyalı elması
    ("yukari_kizilirmak", "fasulye", 0,  6000,  3400), # Kayseri/Develi kuru fasulye
    ("yukari_kizilirmak", "pancar",  0,  5500,  4100), # Kayseri/Sivas pancar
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
    # 5. Karasu – Aras (Erzurum/Ağrı/Kars/Ardahan)
    ("aras", "yonca",   1, 22000, 11800),
    ("aras", "korunga", 1, 16000,  6800),
    ("aras", "fig",     1, 12000,  4600),
    ("aras", "patates", 0,  6000,  3100),              # Pasinler
    ("aras", "arpa",    0, 11000,  6800),
    ("aras", "pancar",  0,  3000,  1800),              # Hayvancılık havzası nakit kısıtı
    # 7. Büyük Ağrı (Iğdır, Doğubayazıt, Kağızman)
    ("kura", "yonca",   1, 18000,  9400),
    ("kura", "korunga", 1, 15000,  6200),
    ("kura", "fig",     1, 11000,  4100),
    ("kura", "kayisi",  0,  8000,  4600),              # Iğdır kayısısı (2009/15173 Büyük Ağrı Havzası)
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
    ("Antalya", "Elmalı"): ["elma", "armut", "bugday", "arpa"],
    ("Antalya", "Korkuteli"): ["armut", "elma", "ceviz", "bugday"],
    ("Antalya", "Demre"): ["domates", "biber", "salatalik", "portakal"],
    ("Balıkesir", "Edremit"): ["zeytin", "seftali", "mandalina"],
    ("Balıkesir", "Ayvalık"): ["zeytin", "domates"],
    ("Balıkesir", "Gönen"): ["celtik", "silaj", "bugday"],
    ("Balıkesir", "Bandırma"): ["bugday", "silaj", "aycicegi"],
    ("Çanakkale", "Bayramiç"): ["elma", "seftali", "zeytin"],
    ("Denizli", "Çal"): ["uzum", "elma", "ceviz"],
    ("Denizli", "Buldan"): ["uzum", "nar", "tutun"],
    ("Aydın", "Sultanhisar"): ["cilek", "incir", "zeytin", "portakal"],
    ("Konya", "Hüyük"): ["cilek", "bugday", "arpa"],
    ("Yalova", "Merkez"): ["kivi", "domates", "zeytin"],
    ("Hakkari", "Yüksekova"): ["yonca", "korunga", "ceviz"],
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
    ("İzmir", "Ödemiş"): ["patates", "silaj", "zeytin", "domates"],
    ("İzmir", "Seferihisar"): ["mandalina", "zeytin", "uzum"],
    ("İzmir", "Menemen"): ["pamuk", "uzum", "domates", "misir"],
    ("İzmir", "Torbalı"): ["domates", "pamuk", "zeytin", "silaj"],
    ("İzmir", "Tire"): ["silaj", "incir", "zeytin", "patates"],
    ("İzmir", "Bergama"): ["pamuk", "zeytin", "domates", "bugday"],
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
    ("Ankara", "Beypazarı"): ["domates", "sogan", "bugday", "pancar"],
    ("Ankara", "Haymana"): ["bugday", "arpa", "nohut", "aspir"],
    ("Konya", "Akşehir"): ["kiraz", "bugday", "arpa", "pancar"],
    ("Konya", "Çumra"): ["bugday", "pancar", "fasulye", "misir"],
    ("Konya", "Karapınar"): ["bugday", "arpa", "aycicegi", "aspir"],
    ("Konya", "Ereğli"): ["elma", "pancar", "bugday", "silaj"],
    ("Konya", "Cihanbeyli"): ["bugday", "arpa", "nohut", "aspir"],
    ("Eskişehir", "Alpu"): ["bugday", "pancar", "arpa"],
    ("Eskişehir", "Sarıcakaya"): ["domates", "nar", "zeytin"],
    ("Eskişehir", "Mihalıççık"): ["kiraz", "bugday", "yonca"],
    ("Eskişehir", "Sivrihisar"): ["bugday", "arpa", "aycicegi"],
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


def load_all_provinces() -> list[tuple[int, str, str]]:
    """81 ili plaka sırasıyla (id, name, primary_region_id) olarak döner."""
    raw = json.loads(RAW_PROVINCES_PATH.read_text(encoding="utf-8"))
    provinces = raw["data"]
    out: list[tuple[int, str, str]] = []
    for prov in sorted(provinces, key=lambda p: int(p["id"])):
        pid = int(prov["id"])
        out.append((pid, prov["name"], PROVINCE_TO_BASIN.get(pid, "konya_kapali")))
    return out


def load_all_districts() -> list[tuple[Any, ...]]:
    """81 il ve 973 ilçeyi gerçek OSM koordinatları + 30 havza eşleşmesi + öne çıkan ürünlerle üretir."""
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
            # 2009/15173 Resmî Gazete (30 Türkiye Tarım Havzası) birebir resmi ilçe eşleşmesi
            basin_id = (
                resolve_official_basin(pname, dname)
                or DISTRICT_BASIN_OVERRIDES.get((pname, dname))
                or default_basin
            )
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

            featured_list = FLAGSHIP_DISTRICT_CROPS.get((pname, dname))
            is_featured = 1 if featured_list else 0
            crops = featured_list or basin_primary.get(basin_id, ["bugday", "arpa"])[:4]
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
                is_featured,
                json.dumps(featured_list or [], ensure_ascii=False),
            ))

    return districts

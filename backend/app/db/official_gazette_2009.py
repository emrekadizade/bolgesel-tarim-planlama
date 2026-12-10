"""29/6/2009 tarihli ve 2009/15173 sayılı Bakanlar Kurulu Kararı (Resmî Gazete: 27297)
ekindeki 30 Türkiye Tarım Havzası resmî ilçe listesi + 2009 sonrası Büyükşehir Yasası
ilçe eşleştirmeleri.

Kaynak: backend/data/tur90419.pdf
"""
from __future__ import annotations

import re

# (region_id, province_name, [district_names_from_2009_gazette])
GAZETTE_2009_TABLE: list[tuple[str, str, list[str]]] = [
    # 1. GÜNEY MARMARA HAVZASI
    ("guney_marmara", "Balıkesir", ["Bandırma", "Erdek", "Gönen", "Manyas", "Marmara"]),
    ("guney_marmara", "Bilecik", ["Osmaneli"]),
    ("guney_marmara", "Bursa", ["Gemlik", "Gürsu", "İznik", "Karacabey", "Mudanya", "Nilüfer", "Orhangazi", "Osmangazi", "Yıldırım"]),
    ("guney_marmara", "Çanakkale", ["Bayramiç", "Biga", "Çan", "Lapseki", "Merkez"]),
    ("guney_marmara", "İstanbul", ["Adalar", "Ataşehir", "Beykoz", "Çekmeköy", "Kadıköy", "Kartal", "Maltepe", "Pendik", "Sancaktepe", "Sultanbeyli", "Tuzla", "Ümraniye", "Üsküdar"]),
    ("guney_marmara", "Kocaeli", ["Başiskele", "Çayırova", "Darıca", "Derince", "Dilovası", "Gebze", "Gölcük", "İzmit", "Karamürsel", "Kartepe", "Körfez"]),
    ("guney_marmara", "Sakarya", ["Geyve", "Pamukova", "Sapanca", "Taraklı"]),
    ("guney_marmara", "Yalova", ["Altınova", "Armutlu", "Çınarcık", "Çiftlikköy", "Merkez", "Termal"]),

    # 2. BATI KARADENİZ HAVZASI
    ("bati_karadeniz", "Bartın", ["Amasra", "Kurucaşile", "Merkez"]),
    ("bati_karadeniz", "Düzce", ["Akçakoca", "Cumayeri", "Çilimli", "Gölyaka", "Gümüşova", "Kaynaşlı", "Merkez", "Yığılca"]),
    ("bati_karadeniz", "İstanbul", ["Şile"]),
    ("bati_karadeniz", "Kastamonu", ["Abana", "Bozkurt", "Cide", "Çatalzeytin", "Doğanyurt", "İnebolu", "Şenpazar"]),
    ("bati_karadeniz", "Kocaeli", ["Kandıra"]),
    ("bati_karadeniz", "Sakarya", ["Adapazarı", "Akyazı", "Arifiye", "Erenler", "Ferizli", "Hendek", "Karapürçek", "Karasu", "Kaynarca", "Kocaali", "Serdivan", "Söğütlü"]),
    ("bati_karadeniz", "Sinop", ["Ayancık", "Dikmen", "Erfelek", "Gerze", "Merkez", "Türkeli"]),
    ("bati_karadeniz", "Zonguldak", ["Alaplı", "Çaycuma", "Ereğli", "Merkez", "Kilimli", "Kozlu"]),

    # 3. KUZEYBATI ANADOLU HAVZASI
    ("trakya", "Ankara", ["Çamlıdere", "Çubuk", "Kızılcahamam"]),
    ("trakya", "Bartın", ["Ulus"]),
    ("trakya", "Bolu", ["Dörtdivan", "Gerede", "Kıbrısçık", "Mengen", "Merkez", "Yeniçağa"]),
    ("trakya", "Çankırı", ["Atkaracalar", "Bayramören", "Çerkeş", "Eldivan", "Korgun", "Kurşunlu", "Orta", "Şabanözü"]),
    ("trakya", "Karabük", ["Eflani", "Eskipazar", "Merkez", "Ovacık", "Safranbolu", "Yenice"]),
    ("trakya", "Kastamonu", ["Ağlı", "Araç", "Azdavay", "Daday", "Devrekani", "Hanönü", "İhsangazi", "Küre", "Merkez", "Pınarbaşı", "Seydiler", "Taşköprü"]),
    ("trakya", "Zonguldak", ["Devrek", "Gökçebey"]),

    # 4. DOĞU KARADENİZ HAVZASI
    ("dogu_karadeniz", "Artvin", ["Arhavi", "Borçka", "Hopa", "Murgul", "Kemalpaşa"]),
    ("dogu_karadeniz", "Rize", ["Ardeşen", "Çayeli", "Derepazarı", "Fındıklı", "Güneysu", "Hemşin", "İyidere", "Kalkandere", "Merkez", "Pazar"]),
    ("dogu_karadeniz", "Trabzon", ["Akçaabat", "Araklı", "Arsin", "Beşikdüzü", "Çarşıbaşı", "Dernekpazarı", "Düzköy", "Hayrat", "Köprübaşı", "Merkez", "Ortahisar", "Of", "Sürmene", "Şalpazarı", "Tonya", "Vakfıkebir", "Yomra"]),

    # 5. KARASU – ARAS HAVZASI
    ("aras", "Ağrı", ["Diyadin", "Eleşkirt", "Hamur", "Merkez", "Taşlıçay"]),
    ("aras", "Ardahan", ["Çıldır", "Damal", "Göle", "Hanak", "Merkez"]),
    ("aras", "Erzurum", ["Aşkale", "Aziziye", "Çat", "Horasan", "Karayazı", "Köprüköy", "Merkez", "Palandöken", "Pasinler", "Şenkaya", "Tekman", "Yakutiye"]),
    ("aras", "Kars", ["Akyaka", "Arpaçay", "Digor", "Merkez", "Sarıkamış", "Selim", "Susuz"]),

    # 6. KUZEY MARMARA HAVZASI
    ("kuzey_marmara", "Çanakkale", ["Eceabat", "Gelibolu", "Gökçeada"]),
    ("kuzey_marmara", "Edirne", ["Enez", "İpsala", "Keşan"]),
    ("kuzey_marmara", "İstanbul", [
        "Arnavutköy", "Avcılar", "Bağcılar", "Bahçelievler", "Bakırköy", "Başakşehir",
        "Bayrampaşa", "Beşiktaş", "Beylikdüzü", "Beyoğlu", "Büyükçekmece", "Çatalca",
        "Esenler", "Esenyurt", "Eyüp", "Eyüpsultan", "Fatih", "Gaziosmanpaşa",
        "Güngören", "Kağıthane", "Küçükçekmece", "Sarıyer", "Silivri", "Sultangazi",
        "Şişli", "Zeytinburnu",
    ]),
    ("kuzey_marmara", "Tekirdağ", ["Çerkezköy", "Kapaklı", "Çorlu", "Ergene", "Malkara", "Marmara Ereğlisi", "Marmaraereğlisi", "Merkez", "Süleymanpaşa", "Muratlı", "Şarköy"]),

    # 7. BÜYÜK AĞRI HAVZASI
    ("kura", "Ağrı", ["Doğubayazıt"]),
    ("kura", "Iğdır", ["Aralık", "Karakoyunlu", "Merkez", "Tuzluca"]),
    ("kura", "Kars", ["Kağızman"]),

    # 8. SÖĞÜT HAVZASI
    ("sakarya", "Ankara", ["Nallıhan"]),
    ("sakarya", "Bilecik", ["Bozüyük", "Gölpazarı", "İnhisar", "Merkez", "Pazaryeri", "Söğüt", "Yenipazar"]),
    ("sakarya", "Bolu", ["Göynük", "Mudurnu", "Seben"]),
    ("sakarya", "Bursa", ["Büyükorhan", "Harmancık", "İnegöl", "Keles", "Kestel", "Orhaneli", "Yenişehir"]),
    ("sakarya", "Eskişehir", ["Mihalgazi", "Sarıcakaya"]),
    ("sakarya", "Kütahya", ["Domaniç", "Tavşanlı"]),

    # 9. ÇORUH HAVZASI
    ("coruh", "Ardahan", ["Posof"]),
    ("coruh", "Artvin", ["Ardanuç", "Merkez", "Şavşat", "Yusufeli"]),
    ("coruh", "Bayburt", ["Aydıntepe", "Merkez"]),
    ("coruh", "Erzurum", ["İspir", "Narman", "Oltu", "Olur", "Pazaryolu", "Tortum", "Uzundere"]),
    ("coruh", "Gümüşhane", ["Kürtün", "Merkez", "Torul"]),
    ("coruh", "Rize", ["Çamlıhemşin", "İkizdere"]),
    ("coruh", "Trabzon", ["Çaykara", "Maçka"]),

    # 10. YUKARI FIRAT HAVZASI
    ("yukari_firat", "Bayburt", ["Demirözü"]),
    ("yukari_firat", "Erzincan", ["Çayırlı", "İliç", "Kemah", "Merkez", "Otlukbeli", "Refahiye", "Tercan", "Üzümlü"]),
    ("yukari_firat", "Gümüşhane", ["Kelkit", "Köse", "Şiran"]),
    ("yukari_firat", "Sivas", ["İmranlı", "Zara"]),
    ("yukari_firat", "Tunceli", ["Ovacık", "Pülümür"]),

    # 11. KIYI EGE HAVZASI
    ("buyuk_menderes", "Antalya", ["Kaş"]),
    ("buyuk_menderes", "Aydın", ["Çine", "Didim", "Germencik", "İncirliova", "Karpuzlu", "Koçarlı", "Kuşadası", "Merkez", "Efeler", "Söke", "Yenipazar"]),
    ("buyuk_menderes", "Balıkesir", ["Ayvalık", "Burhaniye", "Edremit", "Gömeç", "Havran"]),
    ("buyuk_menderes", "Çanakkale", ["Ayvacık", "Bozcaada", "Ezine"]),
    ("buyuk_menderes", "İzmir", [
        "Aliağa", "Bayraklı", "Balçova", "Bergama", "Bornova", "Buca", "Çeşme", "Çiğli",
        "Dikili", "Foça", "Gaziemir", "Güzelbahçe", "Karabağlar", "Karaburun", "Karşıyaka",
        "Kınık", "Konak", "Menderes", "Menemen", "Narlıdere", "Seferihisar", "Selçuk",
        "Tire", "Torbalı", "Urla",
    ]),
    ("buyuk_menderes", "Muğla", ["Bodrum", "Dalaman", "Datça", "Fethiye", "Seydikemer", "Köyceğiz", "Marmaris", "Merkez", "Menteşe", "Milas", "Ortaca", "Ula"]),

    # 12. VAN GÖLÜ HAVZASI
    ("van_golu", "Ağrı", ["Patnos", "Tutak"]),
    ("van_golu", "Bingöl", ["Adaklı", "Karlıova", "Kiğı", "Yayladere", "Yedisu"]),
    ("van_golu", "Bitlis", ["Adilcevaz", "Ahlat", "Güroymak", "Tatvan"]),
    ("van_golu", "Erzurum", ["Hınıs", "Karaçoban"]),
    ("van_golu", "Muş", ["Bulanık", "Hasköy", "Korkut", "Malazgirt", "Merkez", "Varto"]),
    ("van_golu", "Tunceli", ["Çemişgezek", "Hozat", "Mazgirt", "Merkez", "Nazımiye", "Pertek"]),
    ("van_golu", "Van", ["Çaldıran", "Edremit", "Erciş", "Gevaş", "Merkez", "İpekyolu", "Tuşba", "Muradiye", "Özalp", "Saray"]),

    # 13. ERCİYES HAVZASI
    ("yukari_kizilirmak", "Kayseri", ["Akkışla", "Bünyan", "Develi", "Felahiye", "Hacılar", "Kocasinan", "Melikgazi", "Özvatan", "Pınarbaşı", "Sarıoğlan", "Talas", "Tomarza"]),
    ("yukari_kizilirmak", "Sivas", ["Altınyayla", "Gemerek", "Hafik", "Kangal", "Merkez", "Şarkışla", "Ulaş", "Yıldızeli"]),
    ("yukari_kizilirmak", "Yozgat", ["Akdağmadeni", "Çayıralan"]),

    # 14. KAZ DAĞLARI HAVZASI
    ("kuzey_ege", "Balıkesir", ["Balya", "Bigadiç", "Dursunbey", "İvrindi", "Kepsut", "Merkez", "Altıeylül", "Karesi", "Savaştepe", "Susurluk"]),
    ("kuzey_ege", "Bursa", ["Mustafakemalpaşa"]),
    ("kuzey_ege", "Çanakkale", ["Yenice"]),
    ("kuzey_ege", "Manisa", ["Kırkağaç", "Soma"]),

    # 15. İÇ EGE HAVZASI
    ("ic_ege", "Afyonkarahisar", ["Başmakçı", "Bayat", "Bolvadin", "Çay", "Çobanlar", "Dazkırı", "Dinar", "Evciler", "Hocalar", "İhsaniye", "İscehisar", "Kızılören", "Merkez", "Sandıklı", "Sinanpaşa", "Sultandağı", "Şuhut"]),
    ("ic_ege", "Balıkesir", ["Sındırgı"]),
    ("ic_ege", "Denizli", ["Baklan", "Bekilli", "Bozkurt", "Çal", "Çardak", "Çivril", "Güney"]),
    ("ic_ege", "Eskişehir", ["Han", "Seyitgazi"]),
    ("ic_ege", "Konya", ["Akşehir", "Doğanhisar", "Ilgın", "Tuzlukçu"]),
    ("ic_ege", "Kütahya", ["Altıntaş", "Aslanapa", "Çavdarhisar", "Dumlupınar", "Emet", "Gediz", "Hisarcık", "Merkez", "Pazarlar", "Simav", "Şaphane"]),
    ("ic_ege", "Manisa", ["Demirci", "Gördes", "Köprübaşı", "Kula", "Selendi"]),
    ("ic_ege", "Uşak", ["Banaz", "Eşme", "Karahallı", "Merkez", "Sivaslı", "Ulubey"]),

    # 16. GEDİZ HAVZASI
    ("kucuk_menderes", "Aydın", ["Buharkent", "Köşk", "Kuyucak", "Nazilli", "Sultanhisar"]),
    ("kucuk_menderes", "Denizli", ["Akköy", "Babadağ", "Buldan", "Honaz", "Merkez", "Pamukkale", "Merkezefendi", "Sarayköy"]),
    ("kucuk_menderes", "İzmir", ["Bayındır", "Beydağ", "Kemalpaşa", "Kiraz", "Ödemiş"]),
    ("kucuk_menderes", "Manisa", ["Ahmetli", "Akhisar", "Alaşehir", "Gölmarmara", "Merkez", "Şehzadeler", "Yunusemre", "Salihli", "Sarıgöl", "Saruhanlı", "Turgutlu"]),

    # 17. MERİÇ HAVZASI
    ("meric_ergene", "Edirne", ["Havsa", "Lalapaşa", "Meriç", "Merkez", "Süloğlu", "Süleoğlu", "Uzunköprü"]),
    ("meric_ergene", "Kırklareli", ["Babaeski", "Demirköy", "Kofçaz", "Lüleburgaz", "Merkez", "Pehlivanköy", "Pınarhisar", "Vize"]),
    ("meric_ergene", "Tekirdağ", ["Hayrabolu", "Saray"]),

    # 18. YEŞİLIRMAK HAVZASI
    ("yesilirmak", "Amasya", ["Göynücek", "Gümüşhacıköy", "Hamamözü", "Merkez", "Merzifon", "Suluova", "Taşova"]),
    ("yesilirmak", "Çankırı", ["Ilgaz", "Yapraklı"]),
    ("yesilirmak", "Çorum", ["Bayat", "Dodurga", "İskilip", "Kargı", "Laçin", "Mecitözü", "Merkez", "Oğuzlar", "Ortaköy", "Osmancık"]),
    ("yesilirmak", "Giresun", ["Alucra", "Çamoluk", "Şebinkarahisar"]),
    ("yesilirmak", "Kastamonu", ["Tosya"]),
    ("yesilirmak", "Ordu", ["Mesudiye"]),
    ("yesilirmak", "Samsun", ["Asarcık", "Havza", "Kavak", "Ladik", "Vezirköprü"]),
    ("yesilirmak", "Sinop", ["Boyabat", "Saraydüzü"]),
    ("yesilirmak", "Sivas", ["Akıncılar", "Doğanşar", "Gölova", "Koyulhisar", "Suşehri"]),
    ("yesilirmak", "Tokat", ["Almus", "Artova", "Başçiftlik", "Erbaa", "Merkez", "Niksar", "Pazar", "Reşadiye", "Sulusaray", "Turhal", "Yeşilyurt", "Zile"]),
    ("yesilirmak", "Yozgat", ["Aydıncık", "Çekerek", "Kadışehir", "Kadışehri"]),

    # 19. ORTA KARADENİZ HAVZASI
    ("orta_karadeniz", "Giresun", ["Bulancak", "Çanakçı", "Dereli", "Doğankent", "Espiye", "Eynesil", "Görele", "Güce", "Keşap", "Merkez", "Piraziz", "Tirebolu", "Yağlıdere"]),
    ("orta_karadeniz", "Ordu", ["Akkuş", "Aybastı", "Çamaş", "Çatalpınar", "Çaybaşı", "Fatsa", "Gölköy", "Gülyalı", "Gürgentepe", "İkizce", "Kabadüz", "Kabataş", "Korgan", "Kumru", "Merkez", "Altınordu", "Perşembe", "Ulubey", "Ünye"]),
    ("orta_karadeniz", "Samsun", ["Alaçam", "Atakum", "Ayvacık", "Bafra", "Canik", "Çarşamba", "İlkadım", "Merkez", "19 Mayıs", "Ondokuzmayıs", "Salıpazarı", "Tekkeköy", "Terme", "Yakakent"]),
    ("orta_karadeniz", "Sinop", ["Durağan"]),

    # 20. KARACADAĞ HAVZASI
    ("dicle", "Adıyaman", ["Kahta", "Merkez"]),
    ("dicle", "Batman", ["Beşiri", "Gercüş", "Hasankeyf", "Kozluk", "Merkez"]),
    ("dicle", "Diyarbakır", ["Bağlar", "Bismil", "Çermik", "Çınar", "Eğil", "Ergani", "Hazro", "Kayapınar", "Kocaköy", "Merkez", "Silvan", "Sur", "Yenişehir"]),
    ("dicle", "Mardin", ["Dargeçit", "Mazıdağı", "Midyat", "Ömerli", "Savur"]),
    ("dicle", "Siirt", ["Aydınlar", "Tillo", "Baykan", "Eruh", "Kurtalan", "Merkez"]),
    ("dicle", "Şanlıurfa", ["Siverek"]),

    # 21. ZAP HAVZASI
    ("tuz_golu", "Bitlis", ["Hizan", "Merkez", "Mutki"]),
    ("tuz_golu", "Hakkari", ["Çukurca", "Merkez", "Şemdinli", "Derecik", "Yüksekova"]),
    ("tuz_golu", "Siirt", ["Pervari", "Şirvan"]),
    ("tuz_golu", "Şırnak", ["Beytüşşebap", "Güçlükonak", "Merkez", "Uludere"]),
    ("tuz_golu", "Van", ["Bahçesaray", "Başkale", "Çatak", "Gürpınar"]),

    # 22. GAP HAVZASI
    ("gap_harran", "Adıyaman", ["Samsat"]),
    ("gap_harran", "Mardin", ["Derik", "Kızıltepe", "Merkez", "Artuklu", "Nusaybin", "Yeşilli"]),
    ("gap_harran", "Şanlıurfa", ["Akçakale", "Birecik", "Bozova", "Ceylanpınar", "Halfeti", "Harran", "Hilvan", "Merkez", "Eyyübiye", "Haliliye", "Karaköprü", "Suruç", "Viranşehir"]),
    ("gap_harran", "Şırnak", ["Cizre", "İdil", "Silopi"]),

    # 23. BATI GAP HAVZASI
    ("orta_firat", "Adıyaman", ["Besni"]),
    ("orta_firat", "Gaziantep", ["Araban", "Karkamış", "Kargamış", "Nizip", "Oğuzeli", "Şahinbey", "Şehitkamil", "Yavuzeli"]),
    ("orta_firat", "Kahramanmaraş", ["Pazarcık"]),
    ("orta_firat", "Kilis", ["Elbeyli", "Merkez", "Musabeyli", "Polateli"]),

    # 24. DOĞU AKDENİZ HAVZASI
    ("dogu_akdeniz", "Gaziantep", ["İslahiye", "Nurdağı"]),
    ("dogu_akdeniz", "Hatay", ["Altınözü", "Antakya", "Defne", "Belen", "Hassa", "Kırıkhan", "Kumlu", "Reyhanlı", "Samandağ", "Yayladağı"]),
    ("dogu_akdeniz", "Kahramanmaraş", ["Merkez", "Dulkadiroğlu", "Onikişubat", "Türkoğlu"]),
    ("dogu_akdeniz", "Osmaniye", ["Bahçe", "Hasanbeyli"]),

    # 25. KIYI AKDENİZ HAVZASI
    ("orta_akdeniz", "Adana", ["Ceyhan", "Çukurova", "İmamoğlu", "Karaisalı", "Karataş", "Kozan", "Sarıçam", "Seyhan", "Yumurtalık", "Yüreğir"]),
    ("orta_akdeniz", "Antalya", ["Aksu", "Alanya", "Demre", "Döşemealtı", "Finike", "Gazipaşa", "Kemer", "Kepez", "Konyaaltı", "Kumluca", "Manavgat", "Merkez", "Muratpaşa", "Serik"]),
    ("orta_akdeniz", "Burdur", ["Bucak"]),
    ("orta_akdeniz", "Hatay", ["Dörtyol", "Payas", "Erzin", "İskenderun", "Arsuz"]),
    ("orta_akdeniz", "Mersin", ["Akdeniz", "Anamur", "Aydıncık", "Bozyazı", "Çamlıyayla", "Erdemli", "Gülnar", "Merkez", "Mezitli", "Silifke", "Tarsus", "Toroslar", "Yenişehir"]),
    ("orta_akdeniz", "Osmaniye", ["Düziçi", "Kadirli", "Merkez", "Sumbas", "Toprakkale"]),

    # 26. EGE YAYLA HAVZASI
    ("bati_akdeniz", "Antalya", ["Elmalı", "Korkuteli"]),
    ("bati_akdeniz", "Aydın", ["Bozdoğan", "Karacasu"]),
    ("bati_akdeniz", "Burdur", ["Altınyayla", "Çavdır", "Gölhisar", "Kemer", "Tefenni"]),
    ("bati_akdeniz", "Denizli", ["Acıpayam", "Beyağaç", "Çameli", "Kale", "Serinhisar", "Tavas"]),
    ("bati_akdeniz", "Muğla", ["Kavaklıdere", "Yatağan"]),

    # 27. ORTA KIZILIRMAK HAVZASI
    ("orta_kizilirmak", "Aksaray", ["Ağaçören", "Gülağaç", "Güzelyurt", "Ortaköy", "Sarıyahşi"]),
    ("orta_kizilirmak", "Ankara", ["Evren", "Şereflikoçhisar"]),
    ("orta_kizilirmak", "Çankırı", ["Kızılırmak", "Merkez"]),
    ("orta_kizilirmak", "Çorum", ["Alaca", "Boğazkale", "Sungurlu", "Uğurludağ"]),
    ("orta_kizilirmak", "Kayseri", ["İncesu", "Yeşilhisar"]),
    ("orta_kizilirmak", "Kırıkkale", ["Bahşılı", "Bahşili", "Balışeyh", "Çelebi", "Delice", "Karakeçili", "Keskin", "Merkez", "Sulakyurt", "Yahşihan"]),
    ("orta_kizilirmak", "Kırşehir", ["Akçakent", "Akpınar", "Boztepe", "Çiçekdağı", "Kaman", "Merkez", "Mucur"]),
    ("orta_kizilirmak", "Nevşehir", ["Acıgöl", "Avanos", "Derinkuyu", "Gülşehir", "Hacıbektaş", "Kozaklı", "Merkez", "Ürgüp"]),
    ("orta_kizilirmak", "Niğde", ["Çamardı", "Çiftlik", "Merkez"]),
    ("orta_kizilirmak", "Yozgat", ["Boğazlıyan", "Çandır", "Merkez", "Saraykent", "Sarıkaya", "Şefaatli", "Sorgun", "Yenifakılı", "Yerköy"]),

    # 28. ORTA ANADOLU HAVZASI
    ("konya_kapali", "Afyonkarahisar", ["Emirdağ"]),
    ("konya_kapali", "Aksaray", ["Eskil", "Merkez", "Sultanhanı"]),
    ("konya_kapali", "Ankara", [
        "Akyurt", "Altındağ", "Ayaş", "Bala", "Beypazarı", "Çankaya", "Elmadağ",
        "Etimesgut", "Gölbaşı", "Güdül", "Haymana", "Kalecik", "Kazan", "Kahramankazan",
        "Keçiören", "Mamak", "Polatlı", "Pursaklar", "Sincan", "Yenimahalle",
    ]),
    ("konya_kapali", "Eskişehir", ["Alpu", "Beylikova", "Çifteler", "Günyüzü", "İnönü", "Mahmudiye", "Merkez", "Mihalıççık", "Odunpazarı", "Sivrihisar", "Tepebaşı"]),
    ("konya_kapali", "Karaman", ["Ayrancı", "Kazımkarabekir", "Merkez"]),
    ("konya_kapali", "Konya", ["Altınekin", "Cihanbeyli", "Çeltik", "Çumra", "Emirgazi", "Ereğli", "Güneysınır", "Halkapınar", "Kadınhanı", "Karapınar", "Karatay", "Kulu", "Sarayönü", "Yunak"]),
    ("konya_kapali", "Niğde", ["Altunhisar", "Bor", "Ulukışla"]),

    # 29. FIRAT HAVZASI
    ("malatya_adiyaman", "Adana", ["Aladağ", "Feke", "Pozantı", "Saimbeyli", "Tufanbeyli"]),
    ("malatya_adiyaman", "Adıyaman", ["Çelikhan", "Gerger", "Gölbaşı", "Sincik", "Tut"]),
    ("malatya_adiyaman", "Batman", ["Sason"]),
    ("malatya_adiyaman", "Bingöl", ["Genç", "Merkez", "Solhan"]),
    ("malatya_adiyaman", "Diyarbakır", ["Çüngüş", "Dicle", "Hani", "Kulp", "Lice"]),
    ("malatya_adiyaman", "Elazığ", ["Ağın", "Alacakaya", "Arıcak", "Baskil", "Karakoçan", "Keban", "Kovancılar", "Maden", "Merkez", "Palu", "Sivrice"]),
    ("malatya_adiyaman", "Erzincan", ["Kemaliye"]),
    ("malatya_adiyaman", "Kahramanmaraş", ["Afşin", "Andırın", "Çağlayancerit", "Ekinözü", "Elbistan", "Göksun", "Nurhak"]),
    ("malatya_adiyaman", "Kayseri", ["Sarız", "Yahyalı"]),
    ("malatya_adiyaman", "Malatya", ["Akçadağ", "Arapgir", "Arguvan", "Battalgazi", "Darende", "Doğanşehir", "Doğanyol", "Hekimhan", "Kale", "Kuluncak", "Merkez", "Pötürge", "Pütürge", "Yazıhan", "Yeşilyurt"]),
    ("malatya_adiyaman", "Sivas", ["Divriği", "Gürün"]),

    # 30. GÖLLER HAVZASI
    ("goller_bolgesi", "Antalya", ["Akseki", "Gündoğmuş", "İbradı"]),
    ("goller_bolgesi", "Burdur", ["Ağlasun", "Çeltikçi", "Karamanlı", "Merkez", "Yeşilova"]),
    ("goller_bolgesi", "Isparta", ["Aksu", "Atabey", "Eğirdir", "Gelendost", "Gönen", "Keçiborlu", "Merkez", "Şarkikaraağaç", "Senirkent", "Sütçüler", "Uluborlu", "Yalvaç", "Yenişarbademli"]),
    ("goller_bolgesi", "Karaman", ["Başyayla", "Ermenek", "Sarıveliler"]),
    ("goller_bolgesi", "Konya", ["Ahırlı", "Akören", "Beyşehir", "Bozkır", "Derbent", "Derebucak", "Hadim", "Hüyük", "Meram", "Selçuklu", "Seydişehir", "Taşkent", "Yalıhüyük"]),
    ("goller_bolgesi", "Mersin", ["Mut"]),
]


def _norm(text: str) -> str:
    tr = str.maketrans("İIıÇĞÖŞÜçğöşüÂÎÛâîû", "iiicgosucgosuaiuaiu")
    return re.sub(r"[^a-z0-9]+", "", text.translate(tr).lower())


def build_official_district_map() -> dict[tuple[str, str], str]:
    """(norm_province, norm_district) -> region_id tam resmi eşleşme sözlüğü."""
    out: dict[tuple[str, str], str] = {}
    for region_id, prov, dists in GAZETTE_2009_TABLE:
        p_key = _norm(prov)
        for d in dists:
            out[(p_key, _norm(d))] = region_id
    return out


OFFICIAL_DISTRICT_MAP: dict[tuple[str, str], str] = build_official_district_map()


def resolve_official_basin(province_name: str, district_name: str) -> str | None:
    return OFFICIAL_DISTRICT_MAP.get((_norm(province_name), _norm(district_name)))

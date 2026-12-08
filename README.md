# 🌾 Bölgesel Tarımsal Üretim Planlama Sistemi (HavzaPlan)

Türkiye’deki plansız ekimden kaynaklanan fiyat şoklarını ve su israfını önlemek amacıyla tarımsal üretimi havza bazlı kotalarla planlı ve denetimli hale getiren veri odaklı karar destek platformu.

## ✨ Öne Çıkan Özellikler
- **7 Tarımsal Havza & 36 Bölgesel Ürün:** Akdeniz (Narenciye, Muz, Avokado, Çilek), Ege (İncir, Zeytin, Üzüm), Marmara (Kanola, Şeftali, Ayçiçeği), Karadeniz (Fındık, Çay), İç Anadolu (Patates, Soğan, Hububat), Doğu Anadolu (Kayısı, Hayvancılık & Kaba Yem), GAP (Pamuk, Antep Fıstığı, Karpuz).
- **Kârlılık ve "Fiyat Şoku" Karşılaştırması:** Yığılma uyarısı olan ürünlerde tahmini hasat fiyat düşüşünü (-%), gelir kaybını ve destekli alternatif ürüne geçmenin net kazanç farkını hesaplar.
- **Etkileşimli Harita & İklim Stres Testi:** Leaflet (Harita / Uydu / Şematik SVG) üzerinde sıcaklık ve yağış senaryolarıyla anlık kuraklık ve su bütçesi simülasyonu.
- **Münavebe (Ürün Nöbetleşmesi) & Ekim Takvimi:** Önceki sezon ürününe göre toprak yorgunluğu uyarısı ve baklagil azot katkısı hesabı.
- **JWT Yetkilendirme (3 Rol):** Çiftçi, İl Planlamacısı (onay kuyruğu) ve Bakanlık Yöneticisi (ürün bazlı kriz modu, kota & su bütçesi düzenleme).

## 🔐 Demo Giriş Bilgileri

| Rol | Kullanıcı Adı | Şifre |
| :--- | :--- | :--- |
| **Yönetici** | `admin` | `admin123` |
| **Planlamacı** | `planlamaci` | `plan123` |
| **Çiftçi** | `ciftci` | `ciftci123` |

## 🚀 Yerel Çalıştırma

```bash
pip install -r backend/requirements.txt
python3 -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

- Uygulama: `http://127.0.0.1:8000`
- FastAPI Swagger UI: `http://127.0.0.1:8000/docs`

## ☁️ Render.com Üzerinde Yayınlama
Repo içindeki `render.yaml` Blueprint dosyası sayesinde Render'da **New → Blueprint** (veya **New → Web Service**) ile otomatik olarak ücretsiz yayınlanabilir.

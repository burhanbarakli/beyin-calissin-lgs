# Türkçe Soru Kitabım — MEB'in açık kaynak 8. sınıf Türkçe soru kitapları

Beyin Türkçe'nin soru bankası. Buradaki PDF'lerin hepsi Millî Eğitim Bakanlığı Ölçme, Değerlendirme ve Sınav
Hizmetleri Genel Müdürlüğünün (ODSGM) herkese açık yayımladığı dosyalardır. İndirme tarihi: 7 Aralık 2026.

| Klasör | İçerik | Soru | Kaynak sayfası |
|---|---|---|---|
| `01_MEB_LGS_Calisma_Kitabi/` | **LGS Çalışma Kitabı Türkçe (2026)**: 8 tema, tema tema bölündü. MEB örnek soruları ve kazanım kavrama testleri, cevaplı. | 495 | [LGS Çalışma Kitapları Seti](https://odsgm.meb.gov.tr/www/lgs-calisma-kitaplari-seti/icerik/1583) |
| `00_LGS_Cikmis_Sorular/` | Aynı kitabın sonundaki **2019-2026 LGS Türkçe** soruları (her yıl 20 soru), yıl yıl bölündü, cevaplı. | 160 | (aynı kitap) |
| `03_Calisma_Fasikulleri/` | **8. Sınıf Türkçe Çalışma Fasikülleri** (il ÖDM'leri, 8 tema, 30 kitapçık): etkinlik, eşleştirme, D/Y, boşluk doldurma ve test. Bir kısmının sonunda cevap anahtarı var. | ~1590 madde | [8. Sınıf Çalışma Fasikülleri](https://odsgm.meb.gov.tr/www/8-sinif-calisma-fasikulleri/icerik/568) |
| `02_Kazanim_Kavrama_Testleri/` | **8. Sınıf Türkçe Kazanım Kavrama Testleri** (8 tema + cevap anahtarı). Soruları LGS Çalışma Kitabı'nın tema bölümlerinde aynen olduğu için **indekse girmez** (`katalog.json` → `skip`); arşiv için duruyor. | — | [Ünitelendirilmiş Örnek Sorular](https://odsgm.meb.gov.tr/www/8-sinif-turkce-unitelendirilmis-ornek-sorular/icerik/678) |

- Asıl dosya: `https://cdn.eba.gov.tr/yardimcikaynaklar/2026/04/lgscalismakitabi/lgs_turkce2.pdf` (320 sayfa). Tema
  sayfaları: 7-32, 33-60, 61-94, 95-132, 133-156, 157-180, 181-204, 205-221; tema cevap anahtarı 222-224. Sınavlar:
  2019 s.225, 2020 s.237, 2021 s.249, 2022 s.259, 2023 s.269, 2024 s.281, 2025 s.293, 2026 s.307 (her birinin cevap
  anahtarı kendi sonunda). Bölünmüş dosyaların katalog kaydında `kitap_sayfa` alanı asıl kitaptaki sayfaları verir.
- Tema cevap anahtarları `katalog.json` → `key` alanındadır (indeksleyici oradan okur).
- `katalog.json`: her PDF için `subject: "tur"`, tür (`meb_kitap`, `lgs_cikmis`, `fasikul`, `kazanim_testi`), tema,
  başlık. Sınav kitapçıklarında sayfa altındaki süsler kırpıma girmesin diye `bottom` verilir.

## İndeks

`python -m app.indexer kaynaklar/Turkce_Soru_Kitabim/...` → `data/index/lgs_tur_*.json`. Türkçeye özel:
**ortak metin** ("34 ve 35. soruları aşağıdaki metne göre cevaplayınız.") ilgili sorulara `pre` olarak bağlanır;
görselde ve PDF'te metin sorunun üstünde çıkar.

## Telif

Dosyaların hakları MEB'e aittir. Sistem öğrencinin kişisel eğitimi için kullanılır; dosyaları satmayın.

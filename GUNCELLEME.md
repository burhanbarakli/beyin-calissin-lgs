# Güncelleme Notları

En yeni sürüm en üstte. Kurulu sürüm `VERSION` dosyasında ve arayüzde başlığın yanında yazar.

> **Claude için:** Kullanıcı sistemi güncellediğinde, onun kurulu sürümünden yeni olan bölümleri ona
> kısaca ve Türkçe özetle. Her bölümdeki **"Yapmanız gereken"** satırını mutlaka söyle.
> Güncellemenin nasıl yapılacağı `CLAUDE.md` içindeki "Güncelleme" bölümündedir.

---

## 2.14.1 · 22 Aralık 2026 · Kitap sorularının görselleri

**Düzeltmeler**
- Numarası 40'tan büyük kitap sorularının (ör. Fenomen İkiz Sorular s.30 S52, S53) görseli açılmıyordu; açılıyor.
- Numaraları renkli basılan kitaplarda okunamayan soru numaraları renginden tamamlanıyor: yarım kesilen, altındaki soruyla
  birleşen ya da hiç açılmayan sorular azaldı.
- Yine de ayrılamayan soru olursa çalışma kâğıdına yalnızca adres yerine sayfanın tamamı basılıyor.

**Yapmanız gereken:** Güncellemeden sonra programı yeniden başlatın.

---

## 2.14.0 · 22 Aralık 2026 · Öncelikli zor kaynaklar ve kitap zorluk dereceleri

**Yeni**
- **Öncelikli zor kaynaklar (Matematik):** Beyin pekiştirme ve zor sorular için önce Fenomen 8B, Okyanus Master, Newton
  Allstar, Mozaik ile MEB kitabı, fasikülü ve denemelerine bakar; sonra bütün kitaplığı tarar. Seçimi yine benzerlik
  belirler, öncelik eşit benzerlikte işler. Yeni kitap eklemek için `config.json` → `"oncelikli_kitaplar": ["ad"]`.
  Komut: `python -m app.kitaplik ara --oncelikli ...`
- **Kitap zorluk dereceleri:** Kitaplıktaki her kitap, sorularının 1-5 puanına göre derecelendi (çok zor, zor, orta-zor,
  orta, kolay). Zor soru aranırken eşit eşleşmede daha zor soru ve kitap öne gelir. Komut:
  `python -m app.kitaplik kitap-zorluk` (sonuç özel Drive'da `veri/kitap_zorluk.json`).
- **Daha çok zor soru (Matematik):** Konu başına hedef Normal'de 4 pekiştirme + 5 zor (önceden 3 + 2), Çok'ta 6 + 9
  (önceden 5 + 3), Az'da 2 + 3 (önceden 2 + 1). Türkçe değişmedi.

**Düzeltmeler**
- Basılı kitapların (Fenomen 8A/8B, Ankara Güçlendiren) zorluğu belirsiz görünen 575 kaydı: 543'ü sayfadaki elle verilmiş
  puanlarla derecelendi, soru olmayan 32 sayfa (kapak, içindekiler, cevap anahtarı) aramadan çıkarıldı.
- Ankara Güçlendiren'de pembe soru numaraları renginden bulunuyor; daha çok sorunun görseli kesiliyor.
- Üstü tam genişlikte, altı iki sütunlu sayfalarda (Mozaik, Newton) soru görseline yandaki soru karışmıyor.
- Kitap sorularının açıklaması çalışma kâğıdına basılmıyor (bazen cevabı ele veriyordu); cevapları arkadaki cevap
  anahtarına eklendi.
- Claude uygulaması güncellenince çıkan "Claude Code bulunamadı" hatası: program yeni yeri kendisi bulur.

**Yapmanız gereken:** Güncellemeden sonra programı yeniden başlatın. Kitaplık verisi ortak Drive'dadır, yeniden hesaplamak
gerekmez. Çalışmalar daha çok soruya bakıldığı için biraz daha uzun sürer.

---

## 2.13.0 · 15 Aralık 2026 · Öğretmen kitaplığına üç yeni Türkçe kitap

**Yeni**
- Öğretmen kitaplığının `türkçe` klasörüne eklenen üç kitap okundu ve Beyin Türkçe'ye katıldı, **1543 yeni soru**:
  Palme 8. Sınıf Türkçe Konu Kitabı (937), PDF Yayınları Türkçe Planlı Ders Föyü (486), Model Dikkat 540 Son Tekrar
  kitabının Türkçe bölümü (120). Hepsi kitabın kendi cevabıyla cevaplı. Yayınevi Türkçe sorularının toplamı 2537 oldu.
- Claude her soruya konu, beceri, rol ve 1-5 zorluk verdi: 31 soru 1, 312 soru 2, 1007 soru 3, 176 soru 4, 17 soru 5 zorlukta.
- PDF Yayınları kitabında cevap sorunun altında basılıdır; soru görselinde ve çalışma kâğıdında bu cevap kapatılır.
- `app/kitaplik_tur.py` iki yeni kitap düzenini de okur: numaraları renkli basılmış kitap (`mode: renkli`) ve metni
  olmayan taranmış kitap (`mode: tarama`, Tesseract ile).

**Düzeltmeler**
- Kitaptaki baskı hataları düzeltildi: yanlış basılmış iki soru numarası ve cevap tablosundaki bir yanlış harf.

**Yapmanız gereken:** Güncellemeden sonra sunucuyu yeniden başlatın; Google Drive açık olsun. Kitapların PDF'i, soruları
ve cevapları özel Drive'da durur, GitHub'a gitmez.

---

## 2.12.0 · 7 Aralık 2026 · Öğretmen kitaplığında Türkçe kitaplar

**Yeni**
- **Türkçe yayınevi kitapları Beyin Türkçe'de:** Öğretmen kitaplığının `türkçe` klasöründeki 5 kitap okundu: Paraf Mor
  Türkçe (1-2. bölüm), Yanıt Türkçe (2-3. ünite), Paraf Paragraf ve Sözel Mantık, Elit Karma Türkçe Deneme (Paraf,
  Yanıt, VİP) ve "500'e Giden Yol" MEBİ deneme arşivi. **994 soru**, hepsi kitabın kendi cevap anahtarıyla cevaplı.
  Sorular MEB kitapları gibi tek tek kırpılır, PDF'e konur; Claude her soruya konu, beceri, rol ve zorluk etiketi verdi.
- Yeni soru türleri: `yayin_sb` (Yayınevi Soru Bankası), `yayin_deneme` (Yayınevi Denemesi), `mebi_derleme` (MEBİ
  Deneme Derlemesi).
- Bu kitapların PDF'leri ve soru dizini **yalnızca özel Drive'da** durur (`Öğretmen Kitaplığı/türkçe/` ve
  `veri/index/`); GitHub'a gitmez. Yeni Türkçe kitap eklemek için PDF'i `türkçe` klasörüne koyup klasördeki
  `katalog.json`'a kaydını yazın, sonra `python -m app.kitaplik_tur indeksle` ve `python -m app.kitaplik_tur etiketle`.

**Düzeltmeler**
- Claude'un "hatırlatıcı" (kolay) rol etiketi kaydedilmiyordu; artık kaydedilir.
- Matematik kitaplığı taraması Türkçe klasörünü okumaz.

**Yapmanız gereken:** Güncellemeden sonra sunucuyu yeniden başlatın. Google Drive açık olmalı ve `config.json` →
`kitaplik_dir` Drive'daki "Öğretmen Kitaplığı" klasörünü göstermeli (bu bilgisayarda `G:\Drive'ım\Öğretmen Kitaplığı`,
başka bilgisayarda harf farklı olabilir). Drive kapalıysa Türkçe beyin yalnızca MEB kitaplarıyla çalışır.

---

## 2.11.0 · 7 Aralık 2026 · Beyin Türkçe

**Yeni**
- **Beyin Türkçe:** Artık Türkçe sorularında da çalışır. Ekranda **Ders: Matematik / Türkçe** seçimi var. Türkçe
  seçilince beyin `brain/BRAIN_TURKCE.md` talimatıyla çalışır: soru kökünü (ör. "çıkarılamaz", "boş bırakılan yere"),
  okuma becerisini ve öğrenciyi yanıltan çeldiriciyi bulur; aynı soru tipinde sorular seçer. Denetimi Türkçe
  uzmanı (`soru-analisti-turkce`) yapar.
- **Türkçe Soru Kitabım** (`kaynaklar/Turkce_Soru_Kitabim/`): MEB'in açık kaynak 8. sınıf Türkçe kitapları eklendi.
  LGS Çalışma Kitabı Türkçe 2026 (8 tema, 495 soru), 2019-2026 LGS Türkçe soruları (160 soru) ve 30 Türkçe çalışma
  fasikülü (~1590 madde). Toplam 2246 madde, 1255'i cevaplı.
- Ortak metinli sorular ("34 ve 35. soruları aşağıdaki metne göre…") görselde ve PDF'te metniyle birlikte çıkar.
- Telefondan: `beyin_uzak.py coz ... --ders turkce`.

**Yapmanız gereken:** Güncellemeden sonra sunucuyu yeniden başlatın. Türkçe sorusu için ekranda **Türkçe**'yi seçin.
Güncellemeyi Claude yaparsa `kaynaklar/Turkce_Soru_Kitabim/` klasörünü ve `data/index/lgs_tur_*.json` dosyalarını da
kopyalar; kendi `config.json`'unuzdaki `sources` listesine `"kaynaklar/Turkce_Soru_Kitabim"` eklenmelidir.

---

## 2.10.3 · 19 Kasım 2026 · MEB Tekrar Fasikülü 1 soru bankasında

**Yeni**
- MEB'in (Temel Eğitim Genel Müdürlüğü, MEBİ Komisyonu) Kasım ara tatili için yayımladığı **8. Sınıf Tekrar Fasikülü 1 —
  Matematik** soru bankasına eklendi: Çarpanlar ve Katlar, Üslü İfadeler, Kareköklü İfadeler, **46 soru, cevaplı**
  (yeni tür `meb_fasikul`). Kaynak teyidi: dosya MEBİ'nin resmî sunucusundakiyle birebir aynı (https://ogm-large-cdn.eba.gov.tr/mebi/lgs-worksheet/0421970343.pdf);
  cevap anahtarı fasikülün karekodundaki MEBİ sayfasından alındı.
- Her soruya Claude kazanım, beceri, rol ve 1-5 zorluk verdi (16 Çarpanlar ve Katlar, 12 Üslü İfadeler, 18 Kareköklü
  İfadeler; 37 zorlayıcı, 9 pekiştirme). Beyin bu soruları pekiştirme ve zorlayıcı adaylarına katar.
- Soru bankası toplamı 1725 soru.

**Yapmanız gereken:** Bir şey yapmanız gerekmez. Diğer derslerin fasikülleri (Türkçe, Fen, İnkılap, Din, İngilizce)
şimdilik eklenmedi; sistemde yalnızca matematik var.

---

## 2.10.2 · 4 Kasım 2026 · Kitaplığın tüm verisi Google Drive'da

**Yeni**
- OCR metni, soru indeksi, zorluk ve seviye puanları ile kırpılmış görseller de aynı Drive klasörüne taşındı
  ([Drive klasörü](https://drive.google.com/drive/folders/1Jax5QUF387t22rvtVXUBcWLuhTfPK-pE) → `veri/`). Bilgisayarda kitaplık verisi kalmaz; GitHub'da yalnızca adres vardır.
- Drive kapalıysa beyin bunu söyler ve soru bankası ile basılı kitap adresleriyle devam eder.

**Yapmanız gereken:** Beyni çalıştırırken Google Drive uygulaması açık olsun.

---

## 2.10.1 · 4 Kasım 2026 · Öğretmen kitaplığı Google Drive'da

**Yeni**
- Öğretmen kitaplığının 164 PDF'i özel Google Drive'a taşındı: `H:\Drive'ım\Öğretmen Kitaplığı`
  ([Drive klasörü](https://drive.google.com/drive/folders/1Jax5QUF387t22rvtVXUBcWLuhTfPK-pE), yalnızca sahibi açabilir). Program PDF'leri artık buradan okur (`config.json` → `kitaplik_dir`).

**Yapmanız gereken:** Google Drive uygulaması açık olsun. Yeni PDF'leri Drive'daki klasöre koyun. Güncellemede
`config.json` korunduğu için kendi dosyanıza `"kitaplik_dir": "H:\\Drive'ım\\Öğretmen Kitaplığı"` satırını ekleyin
(bu bilgisayarda ekli).

---

## 2.10.0 · 1 Kasım 2026 · Üç kaynaktan tek havuz, en yakın sorular

**Yeni**
- **Tek havuz:** Beyin her soru için üç kaynağın hepsinde arar: soru bankası, öğrencinin basılı kitapları
  (Fenomen 8A/8B, Ankara) ve öğretmen kitaplığı (164 PDF, 40'tan fazla yayınevi). Bulduğu her adayın görselini açar ve
  hedef soruya yakınlık puanı verir (**uyum 1-5**: 5 aynı kalıp ve aynı kopma adımı, 4 aynı kalıp farklı bağlam,
  3 kopma adımını çalıştırır, 2 tek adım). Önerilenler **kaynağına bakılmadan** en yüksek uyumlu sorulardır.
- **Soru sayısı seçimi üç kaynağa birlikte uygulanır:** Az / Normal / Çok, grup başına öğretici-pekiştirme-zorlayıcı
  sayısını belirler (Az 2-2-1, Normal 3-3-2, Çok 4-5-3). Beyin bu kadarını önerir, yarısı kadar da yedek getirir.
- **Kitap soruları da seçilebilir:** **📘 Kitaplardan çöz** listesinde her sorunun yanında seçim kutusu var; önerilenler
  işaretli gelir, PDF'e yalnızca işaretliler girer. Önerilenler/Tümü/Hiçbiri düğmeleri kitap sorularını da seçer.
  Seçilen sorular yalnızca kitaplardan olsa da PDF oluşturulur.
- Her soruda **uyum x/5** rozeti; denetçi uzman da kendi uyum puanını verir, düşük olanı kullanılır.
- **Zorluk seviyesi üç kaynakta aynı: Kolay / Pekiştirme / Zor.** Ekrandaki **Soru tipi** seçimi (Kolay = öğretici,
  Pekiştirme, Zor = zorlayıcı) her kaynakta o seviyedeki sorularla aranır (`--seviye`).
  - *Öğretmen kitaplığı:* 32.000'den fazla kaydın her birine Claude soru metninden 1-5 zorluk verdi (1-2 kolay,
    3 pekiştirme, 4-5 zor). Yöntem, zorluğu elle etiketlenmiş Fenomen/Ankara sorularıyla seçildi: Claude Sonnet
    3 seviyede %73 doğru, %98'inde en fazla bir basamak fark (sayfa başlığı kuralları yalnızca %8-49 tutturdu).
    Yayınevlerinin zorluk anlayışı farklı olduğu için seviye kitabın adına göre değil sorunun kendisine göre verilir.
  - *Soru bankası:* puanı olmayan 333 kazanım testi sorusu da aynı ölçekle puanlandı; artık bankanın tamamında zorluk var.
  - *Basılı kitaplar:* elle verilmiş zorluk (1-5) aynı üç seviyeye çevrilir.
  - Beyin seviyeyi ön eleme olarak kullanır, sorunun görselini açınca son kararı kendisi verir.

**Düzeltmeler**
- Kitaplık araması sonuçları yayınevlerine yayar; beyin çoğunlukla Fenomen/Ankara öneriyordu (2.9.1).
- Soru kırpma: iki sütunlu sayfada tam genişlikteki soru yarım kalıyordu; "2. ÜNİTE" gibi başlıklar soru numarası
  sanılabiliyordu. İkisi de düzeltildi.
- Beyin öğretmen kitaplığındaki 164 kitaptan çoğunlukla Fenomen ve Ankara sorularını öneriyordu. Veri tarafında sorun
  yoktu (ör. EBOB-EKOK problemlerinde Nartest 153, Mozaik 82, Newton 68, Ata 52, Netbil 47 soru); beyin görsel bakma
  hakkının çoğunu öğrencinin basılı Fenomen/Ankara kitaplarına harcıyordu.
- Kitaplık araması sonuçları yayınevlerine yayar (kitap başına 2, yayınevi başına 4) ve öğrencinin basılı kitaplarının
  PDF'lerini burada tekrar göstermez. Beyin kitaplıktan en az 4 yayınevinden en az 8 soruya görselinden bakar,
  mümkünse 3 farklı yayınevinden aday alır.

**Yapmanız gereken:** Bir şey yapmanız gerekmez.

---

## 2.9.0 · 1 Kasım 2026 · Kitap sorularının görseli, kitaplık araması düzeltmesi

**Yeni**
- **Kitap soruları artık görselli:** Ekrandaki **📘 Kitaplardan çöz** kutusunda ve PDF'teki **Kitaplardan Ek Sorular**
  bölümünde her sorunun kırpılmış görseli çıkar (tıklayınca büyür; **sayfa** bağlantısı sayfanın tamamını açar).
- **Fenomen 8A/8B ve Ankara Güçlendiren PDF'leri bağlandı:** Öğretmen kitaplığındaki PDF'lerin basılı kitapla aynı
  olduğu sayfa sayfa doğrulandı. Basılı kitap indeksindeki 2.923 sorunun hepsi PDF sayfasına bağlandı. Beyin bu
  soruları da görselinden seçer ve ikinci uzman görselinden denetler (**✓ denetlendi**). Adres, öğrencinin basılı
  kitabındaki sayfa ve soru no'su olarak kalır. Eski çalışmalardaki adresler de ekranda görsele bağlanır.
- `python -m app.kitaplik soru <kitap> <sayfa> <soru>`: sorunun kırpılmış görseli.

**Düzeltmeler**
- Beyin öğretmen kitaplığından (yayınevi PDF'leri) neredeyse hiç soru önermiyordu. Arama, kelimeleri sorunun kendi
  metninde değil sayfanın tamamında arıyordu; "eşit", "en az" gibi kelimeler her sayfada geçtiği için sonuçlar
  rastgele sıralanıyor, beyin birkaç sayfaya bakıp vazgeçiyordu.
- Artık sorunun kendi metnindeki eşleşme öne çıkar ve her sonucun altında sorunun ilk satırı görünür. Beyin kalıbı
  ayırt eden kelimelerle (ör. banknot, otobüs, kök) en az 3 arama yapar, 6-10 sayfaya bakar; bulamazsa kaç sayfaya
  baktığını özette yazar.
- Klasördeki iki Newton Kondisyon kitabından ("Kondisyon+" ve "Kondisyon") ikincisi, adı neredeyse aynı olduğu için
  okunmamıştı. Okundu; kitaplıkta 164 kitap var.

**Yapmanız gereken:** `python -m pip install numpy` (soru kırpma için; `baslat.bat` eksik paketi kendisi kurar).
Bir soru görseli ilk açılışta birkaç saniye sürer, sonra önbellekten gelir.

---

## 2.8.1 · 1 Kasım 2026 · İki uzmanlı soru seçimi

**Yeni**
- **İkinci uzman denetimi her çalışmada:** Beyin adayları seçtikten sonra bağımsız bir denetçi uzmana (`soru-analisti`)
  verir. Denetçi hedef soruyu kendisi çözer, her adayın görselini açıp çözer ve ilişkisini sınıflar: **doğrudan**
  (aynı kalıp), **hazırlayıcı** (öğrencinin kopan adımını çalıştırır), zayıf ya da ilgisiz. Yalnızca doğrudan ve
  hazırlayıcı sorular kalır. Tek adımlı hazırlık soruları yalnızca öğretici olur; pekiştirme en az iki adımı
  birlikte kullanır, zorlayıcı aynı kalıptadır. Ekranda **✓ denetlendi** rozeti ve gerekçenin başında `[doğrudan]` / `[hazırlayıcı]` görünür.
- **Teşhis daha keskin:** Beyin işaretlenen yanlış şıkkın hangi hatadan geldiğini bulur (kopma adımı), sorunun
  çekirdek kalıbını ve benzerlik ölçütlerini yazar. "Konusu aynı ama kalıbı farklı" sorular artık elenir.
  Uygun soru azsa sayıyı doldurmak için ilgisiz soru konmaz.
- Kitaplık soruları da denetlenir (sayfa görselinden). Ankara Güçlendiren, görselle denetlenebildiği için kitaplıktan önerilir.

**Düzeltme:** Önceki sürümlerde özellikle çok konulu sorularda (karekök + üslü) tek adımlı, ilgisiz sorular seçiliyordu.

**Yapmanız gereken:** Bir şey yapmanız gerekmez. Beyin her konu grubu için bir denetim daha yaptığından çalışma biraz
uzun sürer ve biraz daha fazla kullanım harcar.

---

## 2.8.0 · 1 Kasım 2026 · Öğretmen kitaplığı (yayınevi PDF'leri)

**Yeni**
- **Öğretmen kitaplığı:** Yayınevlerinin öğretmene verdiği **163 PDF** soru bankası ve deneme (`tuna beyin/soru bankaları/`)
  Türkçe OCR ile okundu: **29.081 sayfa**. Her soruya konu verildi: **23.166 soru** tek tek, toplam **32.262 kayıt**.
  Tüm dersler kitaplarındaki matematik dışı sayfalar elendi. Yeni modül: `app/kitaplik.py`
  (`tara`, `siniflandir`, `ozet`, `ara`, `sayfa`).
- **Beyin** artık bu kitaplıktan da soru öneriyor (BRAIN.md adım 5c). Önce uygun sayfaları bulup görselini açıyor ve
  soruyu kendisi kontrol ediyor, sonra her gruba 2-4 soru veriyor: `<Kitap> s.<PDF sayfası> S<soru no>`.
  Fenomen/Ankara indeksleri ve soru bankası eskisi gibi kullanılıyor.
- **Ekran:** Öneri kutusunun adı **📘 Kitaplardan çöz** oldu. Kitaplık sorularının yanındaki **aç** bağlantısı
  PDF sayfasını gösteriyor (`/api/kitaplik/sayfa`). PDF'teki listenin adı **Kitaplardan Ek Sorular**.

**Önemli:** PDF'ler, OCR metni, sayfa görselleri ve kitaplık indeksi (`data/kitaplik/`) yalnızca bu bilgisayarda kalır.
GitHub'a yalnızca kod gider. Konular OCR'a dayalı tahmindir; beyin her soruyu görselden kontrol eder.

**Yapmanız gereken:** Bu bilgisayarda bir şey yapmanız gerekmez. Kitaplığa yeni PDF eklerseniz Claude'a
*"kitaplığı güncelle"* deyin (`python -m app.kitaplik tara` sonra `siniflandir`). Başka bir bilgisayarda kitaplık
kullanılacaksa Tesseract OCR ve Türkçe dil dosyası kurulmalı, PDF'ler oraya ayrıca konmalı.

---

## 2.7.1 · 31 Ekim 2026 · Kaynaklar ve veri kullanımı belgesi

**Yeni**
- **`docs/KAYNAKLAR_VE_VERI.md`**: hangi kaynakların kullanıldığı (soru bankası PDF'leri ve basılı kitap indeksleri),
  öğrenci verisinin nerede tutulduğu, neyin Claude'a gönderildiği, neyin GitHub'a gittiği, telif ve kullanım sınırları,
  yeni kaynak ekleme.
- README, kılavuz ve `CLAUDE.md` bu belgeye göre güncellendi. Kılavuza soru tipi seçimi, toplu kaldır düğmeleri,
  basılı kitap önerileri ve "bilgisayar yeniden başlayınca" notu eklendi.
- `CLAUDE.md`'ye veri kuralları eklendi: öğrenci verisi GitHub'a gönderilmez, basılı kitaplardan yalnızca adres indeksi tutulur.

**Yapmanız gereken:** Bir şey yapmanız gerekmez. Depo herkese açık; gizlilik isteniyorsa depo sahibi GitHub'da
depoyu **Private** yapmalı.

---

## 2.7.0 · 31 Ekim 2026 · Ankara Güçlendiren Soru Bankası indeksi

**Yeni**
- **2025 Ankara Yayıncılık 8. Sınıf Matematik Güçlendiren Soru Bankası** sayfa sayfa incelenip indekslendi:
  **1009 soru** (`kaynaklar/Ankara/`). Her soru için sayfa ve soru no, test adı (Konu Testi · Geçiş Testi ·
  Beceri Temelli Test), konu, varsa ikinci konu, beceri ve 1–5 zorluk var. Soru metni, görsel ve cevap anahtarı yok.
- Beyin, Fenomen 8A/8B ile birlikte Ankara kitabından da benzer soru önerir (ör. `Ankara s.83 S7`).
  Basılı kitaplarda toplam 2923 soru indeksli.
- Arayüzdeki kutunun adı **"📘 Basılı kitaplardan çöz"** oldu; PDF'teki liste **"Basılı Soru Bankalarından Ek
  Sorular"** başlığıyla iki kitabı birlikte gösterir.
- Elle arama: `python -m app.qbank fenomen --book Ankara ...` (`--book Fenomen` yalnızca 8A/8B).

**Yapmanız gereken:** Sunucuyu yeniden başlatın. Yeni çalışmalarda Ankara önerileri kendiliğinden gelir.

---

## 2.6.0 · 31 Ekim 2026 · Soru tipi seçimi (kolay / pekiştirme / zor)

**Yeni**
- "Beyin Çalışsın"dan önce, soru sayısının yanında **Soru tipi** seçimi: **Kolay**, **Pekiştirme**, **Zor**
  ayrı ayrı açılıp kapatılabilir (birden çok seçilebilir, en az biri seçili kalır, seçim hatırlanır).
- Beyin yalnızca seçilen tiplerde soru arar; seçilmeyen tipler için arama ve doğrulama yapmaz. Böylece daha kısa
  sürede tam istenen tipte sorular gelir. Önceki çalışmalar listesinde başlıkta seçilen tipler yazar (ör. "· zor").

**Yapmanız gereken:** Sunucuyu yeniden başlatın.

---

## 2.5.0 · 31 Ekim 2026 · Fenomen 8A/8B kitaplarından benzer sorular (sayfa ve soru no ile)

**Yeni**
- **2026 Fenomen 8. Sınıf Matematik A ve B** soru bankalarının tamamı (1914 soru) tarandı ve indekslendi.
  Her soru için kitap, sayfa, soru no, tür (Kazanım · Kalıplaşmış İkiz · Yeni Nesil), konu, varsa ikinci konu,
  ölçtüğü beceri ve zorluk kayıtlı. Kitapların soruları ve görselleri sisteme alınmadı; kitap elinizde olduğu için
  soruyu kitaptan bulup çözersiniz.
- Beyin, her konu grubuna yapamadığı soruya benzeyen **3–6 Fenomen sorusu** ekler (ör. `8A s.21 S2`, `8B Ünite 2 s.9 S1`).
- Aday sorular ekranında her grubun altında **"📘 Fenomen kitabından çöz"** kutusu var.
- PDF'te cevap anahtarından önce **"Fenomen Soru Bankasından Ek Sorular"** sayfası yer alır: konu konu, işaretlenebilir liste.
- Yeni komut: `python -m app.qbank fenomen --topic "…" --text "…"` (`--topic-all`, `--book 8A`, `--max 3`, `--topics`).
- Bankada olmayan iki konu Fenomen indeksine eklendi: Piramit ve Koni.

**Yapmanız gereken:** `baslat.bat` penceresini kapatıp yeniden başlatın, sonra sayfayı yenileyin. Yeni çalışmalarda
Fenomen önerileri kendiliğinden gelir; eski çalışmalarda görünmez.
8B'nin 2. ve sonraki ünitelerinde sayfa numarası her ünitede yeniden başlar: `8B Ünite 4 s.12` diye yazılır.

---

## 2.4.0 · 30 Ekim 2026 · Çok konulu soru analizi (karekök + üslü gibi)

**Yeni**
- Beyin, birden çok kazanımı birlikte kullanan soruları tek konuya indirgemez: çözümü adım adım kazanımlara ayırır
  (ör. √(27^(x−2)) / √(3^x) = 9 → kök bölmesi + tam kare + üslü kurallar + üs eşitliği), öğrencinin koptuğu adımı bulur.
- Teşhiste **"Kazanımlar: … + …"** ve **çözüm adımları** görünür.
- Aday set **adım zinciri** olur: her adım için öğretici soru (sırasıyla), sonra kazanımları birlikte kullanan sorular.
- Soru bankasında **ek konu** (`topics2`) etiketi ve birlikte arama: `python -m app.qbank search --topic-all "karekök,üslü"`.
  Karekök/üslü soruları etiketlendi.
- Beyin 8. sınıf müfredatında olmayan yöntem (rasyonel üs vb.) kullanmaz.

**Yapmanız gereken:** Sayfayı yenileyin. Birden çok konulu soruları yeniden "Beyin Çalışsın"a verin.
(Bankada kök içinde üslü ifade içeren soru az; bu tür sorular için yeni kaynak PDF eklemek faydalı olur.)

---

## 2.3.0 · 30 Ekim 2026 · Beyin konu takvimine göre teşhis eder (EKOK kalıbı)

**Yeni**
- Beyin, soruyu yüzeyine göre değil **öğrencinin o tarihe kadar öğrendiği kazanımla** sınıflandırır. 1. dönemde
  (Eylül–Ocak) 2. dönem konularını (Doğrusal Denklemler ve sonrası) teşhis etmez, aday olarak da önermez.
- **"Eşit toplam / değiş tokuş / … den fazla, en az"** problemleri (ör. 20 TL ve 50 TL banknotlar) artık denklem değil
  **EBOB - EKOK Problemleri** olarak teşhis edilir; benzer EKOK soruları (LGS 2023/7, 2019/20, 2024/16, MEB kitabı) gelir.
- Görev dosyasına tarih eklendi; derin analiz ajanı da aynı kurala uyar.

**Yapmanız gereken:** Sunucuyu yeniden başlatın. Daha önce yanlış konuyla teşhis edilen soruları yeniden "Beyin Çalışsın"a verin.

---

## 2.2.0 · 30 Ekim 2026 · Toplu çıkarma düğmeleri, Windows'ta boş görseller

**Yeni**
- Aday sorularda **toplu çıkarma düğmeleri**: "Öğretici soruları kaldır", "Pekiştirme sorularını kaldır", "Orta düzey soruları kaldır"
  (zorluk 2,5 – 3,6) ve "Zor / Zorlayıcı soruları kaldır" (Zorlayıcı rolündekiler ve zorluğu 3,7 ve üstü). Tek tıkla tüm konulardaki uyan aday soruları
  listeden ve seçimden kaldırır; düğmede kaç soru kalkacağı yazar. "Kaldırılanları geri getir" ile geri alınır.

**Düzeltmeler**
- Mac'te üretilen indeksler Mac'in dosya yollarını taşıdığı için Windows'ta soru görselleri boş geliyordu.
  İndeksler artık yolu program klasörüne göre yazar (`kaynaklar/...`); PDF bulunamazsa kaynak klasörünün
  alt klasörlerinde de dosya adıyla aranır. Eski indeksler için: `python -m app.indexer --relink`
  (yeniden indekslemeden yalnızca yolları düzeltir).
- Güncellemeden sonra tarayıcı eski arayüzü göstermez (Ctrl+F5 gerekmez).
- **Kaldırılanları geri getir** artık soruları seçimleriyle birlikte döndürür; önceden sorular dönüyor ama işaretleri kalkıyordu.
- Beyin çalışırken durum dosyası yazılırken okunursa sunucu penceresinde çıkan hata giderildi.

**Yapmanız gereken:** Sunucuyu yeniden başlatın ve sayfayı bir kez Ctrl+F5 ile yenileyin.

---

## 2.1.0 · 28 Ekim 2026 · MEB kitabı ve MEBİ denemeleri

**Yeni**
- Soru bankasına **MEB LGS Çalışma Kitabı (Matematik)** eklendi: 6 ünitede 504 LGS tarzı soru, cevaplı.
  Kitap ünite ünite bölündü (`kaynaklar/LGS_Matematik/14_MEB_Calisma_Kitabi/`); kitabın sonundaki 2018-2026
  merkezî sınav soruları bankada zaten olduğu için alınmadı.
- **12 MEBİ LGS denemesinin** matematik testleri eklendi (240 soru, `13_MEBI_Denemeler/`). 1-11'in cevapları
  kitapçıktaki anahtardan, 12. denemeninki (anahtarı yayımlanmamış) Claude'un çözümünden gelir.
- Yeni 744 sorunun hepsi kazanım, ölçtüğü beceri, rol ve 1-5 zorlukla etiketlendi. Beyin bu soruları
  pekiştirme ve zorlayıcı adaylarda kullanır. Bankada artık 1679 soru var.
- Beyin çalışırken büyük düğme kırmızı **⏹ Beyni Durdur** olur; durdurmadan önce onay sorulur. Beyin
  çalışırken yanlışlıkla ikinci bir çalışma başlatılamaz.

**Düzeltmeler**
- İndeksleyici: iki sütunlu sayfada boydan boya uzanan sorular, sütunlar arası sıralanan numaralar,
  üç basamaklı soru numaraları ve sayfa çerçevesi süsleri artık doğru işleniyor.

**Yapmanız gereken:** Güncellemeden sonra sunucuyu yeniden başlatın. (Güncellemeyi Claude yaparsa yeni PDF'leri,
indeks dosyalarını ve puanları da ekler; bkz. `CLAUDE.md`.)

---

## 2.0.0 · 28 Ekim 2026 · LGS ve tek ekran

**Yeni**
- Sistem artık **LGS (8. sınıf)** için. TYT/AYT kaynakları kaldırıldı; yerine kerimhoca.com'dan LGS
  matematik kaynakları geldi: çalışma kâğıtları, kazanım testleri, konu tarama testleri ve 2018-2026
  LGS çıkmış soruları (84 PDF, 935 soru). Fen sonra eklenecek.
- **Tek ekran, dört adım:** fotoğrafı yükle → 🧠 Beyin Çalışsın → aday soruları seç → 📄 PDF.
  Sınavlar, Kaynaklar, Çıktılar sekmeleri kaldırıldı. Deneme klasörü / dosya adı kuralı yok.
- Fotoğraf sürüklenir, **yapıştırılır** (Ctrl/⌘ + V) ya da seçilir; her fotoğraf için sadece
  **Yapamadı / Yanlış** seçilir. Fotoğraflar `ogrenci/Sorular/<tarih>/` altına kaydedilir.
- Roller: **Öğretici** (çalışma kâğıdı) → **Pekiştirme** (test, tarama) → **Zorlayıcı** (LGS çıkmış).
- **Önceki çalışmalar** listesi: her çalışmanın fotoğrafları ve PDF'leri; tekrar açılabilir, silinebilir.

**Düzeltmeler**
- Soru kırpımları yeniden yapıldı: sağ sütundaki şekillerin kenarı kesilmiyor, alttaki sorunun
  şekli kırpıma girmiyor, sayfa ortasındaki şerit görünmüyor. LGS sorularında numara "7. ." gibi
  çift noktalı çıkmıyor.
- PDF'te bölüm başlığı (ör. "Zorlayıcı Sorular") sayfa dibinde sorusundan ayrı kalmıyor.
- Sağ üstteki durum yazısı Claude Code'da giriş yapılıp yapılmadığını da gösteriyor; giriş yoksa
  beyin başlatılmıyor.

**Kaldırılanlar:** sınav analizi, cevap anahtarı okuma, toplu zorluk puanlama, elle soru arama,
öğrenci sonuç girişi, Kolay/Uygun/Zor geri bildirimi (yalnızca "✕ bir daha önerme" kaldı).

**Yapmanız gereken:** Sunucu penceresini kapatıp yeniden başlatın. Eski `ogrenci/Denemeler/`
klasörü silinmedi ama artık kullanılmıyor.

---

## 1.2.0 · 4 Ekim 2026 · Derin analiz

**Yeni**
- **🔬 Derin analiz:** Beyin panelinde, butonun üstünde yeni bir kutu. İşaretlenirse *soru analisti* ajanı devreye girer:
  - Öğrencinin her yanlış sorusunu baştan çözüp **adım düzeyinde teşhis** koyar: kopma noktası, hata türü (kavram/işlem/okuma/süre), kök neden.
  - Seçilen her adayı da çözerek **denetler**: cevap doğru mu, kesim tam mı, hedef beceriyi ölçüyor mu. Geçenler **✓ denetlendi** rozetiyle görünür.
  - Daha yavaş ve maliyeti normal modun yaklaşık 2-3 katı. Önerilen kullanım: Sonnet + derin analiz, bir deneme için yaklaşık 1-2 $.
- Beynin canlı akışında artık tek bir "Bitti" satırı var (toplam süre ve maliyet).

**Yapmanız gereken:** Güncellemeden sonra siyah pencereyi kapatıp `baslat.bat`'ı yeniden açın.

---

## 1.1.0 · 4 Ekim 2026 · Hızlı yükleme ve model seçimi

**Yeni**
- **Hızlı fotoğraf yükleme (Sınavlar sekmesi):** Sadece durum seçilir:
  - **Yapamadı / Yanlış / Doğru-Tereddütlü**. Fotoğraflar toplu olarak sürüklenip bırakılır, yükleme kendiliğinden başlar.
  - Ders, konu, soru no ve cevap **isteğe bağlı**; beyin bunları fotoğraftan kendisi bulur.
  - **Doğru yapılan soruları yüklemeye gerek yok.**
  - Beyin durumları önceliklendirir: Yapamadı > Yanlış > Doğru-Tereddütlü. Eski "Zorlandı" etiketli fotoğraflar "Tereddütlü" sayılır.
- **Model seçimi:** Beyin panelinde Opus (en iyi) / Sonnet (dengeli) / Haiku (en ucuz). Kalıcı varsayılan Ayarlar'da.
- **Silme:** Çıktılar sekmesinde PDF'ler ve beyin çalışmaları tek tek ya da toplu silinebilir. Silinen PDF'teki sorular tekrar önerilebilir hâle gelir.

**Düzeltmeler**
- PDF'in hep eski seçilen sorularla çıkması düzeltildi. Artık her beyin çalışmasının kendi seçimi var; sepeti boşaltma (🗑) butonu eklendi.
- Claude masaüstü uygulaması güncellenince "Claude Code bulunamadı" hatası çıkıyordu; düzeltildi.

**Yapmanız gereken:** `baslat.bat`'ı yeniden açın. Sağ üstte yeşil **"Claude Code bulundu"** yazısını kontrol edin.

---

## 1.0.0 · 30 Eylül 2026 · İlk sürüm

- Yerel web uygulaması (`baslat.bat` → `http://localhost:8765`).
- MEB kaynaklarından 33.000 soruluk bank, cevap anahtarları, birleşik zorluk (kitap + Claude puanı + öğretmen + öğrenci).
- Beyin: yanlış soru fotoğraflarından teşhis, seviyeli aday listesi, PDF çalışma kâğıdı.
- Öğretmen geri bildirimi (Kolay / Uygun / Zor / ✕ Kullanma) ve öğrenci sonuç girişi.
- Resimli kılavuz: `docs/KILAVUZ.md`.

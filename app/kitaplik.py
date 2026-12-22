"""Öğretmen kitaplığı: yayınevlerinin öğretmene verdiği PDF soru bankaları için sayfa-konu indeksi.

PDF'ler taranmış görüntüdür; Tesseract OCR ile her sayfa okunur, sayfanın konusu (sistemin kazanım adlarıyla) ve
dersi (matematik dışı sayfalar elenir) bulunur. Beyin uygun sayfaları bulup görselini açar, soruyu kendisi seçer.

PDF'ler ve tüm kitaplık verisi (OCR metni, indeks, seviyeler, görseller) kullanıcının özel Drive'ında durur
(config.json → kitaplik_dir, verisi <kitaplik_dir>/veri); GitHub'a gitmez.

    python -m app.kitaplik tara [--workers 6] [--limit N]   -> OCR (kaldığı yerden devam eder)
    python -m app.kitaplik siniflandir                    -> sayfa-konu indeksi (veri/sayfalar.json)
    python -m app.kitaplik ozet                           -> kitap başına sayfa/konu dağılımı
    python -m app.kitaplik ara --topic "ebob,ekok" [--text "eşit,en az"] [--book nartest] [--limit 20]
    python -m app.kitaplik sayfa <kitap_id> <sayfa>       -> sayfanın PNG yolu (Read ile bakılır)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from collections import Counter
from functools import lru_cache
from pathlib import Path

import pymupdf

from . import config
from .fenomen import TOPICS
from .qbank import fold


def kitap_dir() -> Path:
    p = config.get().get("kitaplik_dir") or str(config.ROOT.parent / "soru bankaları")
    return Path(p)


DATA = kitap_dir() / "veri" if config.get().get("kitaplik_dir") else config.DATA / "kitaplik"
OCR_DIR = DATA / "ocr"
PNG_DIR = DATA / "gorsel"
INDEX = DATA / "sayfalar.json"
TESS = os.environ.get("TESSERACT", r"C:\Program Files\Tesseract-OCR\tesseract.exe")
TESSDATA = config.ROOT.parent / "tessdata"


# ------------------------------------------------------------------ kitaplar
def book_id(path: Path) -> str:
    s = fold(path.stem)
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")[:60]


def short_name(path: Path) -> str:
    """Adreslerde görünen kısa ad: 'Nartest Mod Serisi Soru Bankası 2023'."""
    s = path.stem
    s = re.sub(r"^\d+\s+", "", s)
    s = re.sub(r"\b8\s*\.?\s*(SINIF|sınıf|Sınıf)\b", "", s)
    s = re.sub(r"\bMATEMAT[İI]K\b|\bMatematik\b|\bmatematik\b", "", s)
    s = re.sub(r"[()]", " ", s)
    s = re.sub(r"\s+", " ", s).strip(" -")
    fix = {"bankasi": "Bankası", "sinif": "Sınıf", "kitabi": "Kitabı", "donem": "Dönem", "denemelerı": "Denemeleri",
           "seri": "Seri", "ilk": "İlk", "izleme": "İzleme", "sinavi": "Sınavı", "unitesi": "Ünitesi"}
    keep = {"LGS", "SB", "MPS", "VIP", "PSF", "IQ", "BTDS", "KOZ", "KÖK", "YT", "AV", "MEB", "MAT8", "TYT"}
    out = []
    for w in s.split():
        if w.upper() in keep:
            out.append(w.upper())
        elif fold(w) in fix:
            out.append(fix[fold(w)])
        else:
            out.append(w[:1].upper() + w[1:].lower().replace("i̇", "i"))
    return " ".join(out)


def books() -> list[Path]:
    """Matematik kitaplığı. Türkçe klasörü (katalog.json'lu; app/kitaplik_tur.py okur) ve veri/ hariç."""
    d = kitap_dir()
    if not d.is_dir():
        return []
    skip = [x for x in d.iterdir() if x.is_dir() and (x.name == "veri" or (x / "katalog.json").exists())]
    return sorted(p for p in d.rglob("*.pdf") if not any(s in p.parents for s in skip))


# ------------------------------------------------------------------ OCR
def _ocr_png(png: Path) -> str:
    env = dict(os.environ, TESSDATA_PREFIX=str(TESSDATA))
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    r = subprocess.run([TESS, str(png), "stdout", "-l", "tur", "--psm", "3"], capture_output=True, env=env,
                       creationflags=flags, timeout=120)
    return r.stdout.decode("utf-8", "replace")


def _ocr_job(args) -> tuple[str, int, str]:
    path, pno = args
    try:
        d = pymupdf.open(path)
        pix = d[pno].get_pixmap(dpi=120, colorspace=pymupdf.csGRAY)
        d.close()
        with tempfile.TemporaryDirectory() as td:
            f = Path(td) / "p.png"
            pix.save(f)
            return path, pno, _ocr_png(f)
    except Exception as e:  # noqa: BLE001
        return path, pno, f"__HATA__ {e}"


def ocr_path(p: Path) -> Path:
    """OCR dosyası. Adları aynı kimliğe düşen iki kitap ('Kondisyon+' / 'Kondisyon') çakışmasın diye, kimlik başka
    bir dosyaya aitse sonuna dosya adının kısa özeti eklenir."""
    out = OCR_DIR / f"{book_id(p)}.json"
    if out.exists() and json.loads(out.read_text(encoding="utf-8"))["dosya"] != p.name:
        out = OCR_DIR / f"{book_id(p)[:53]}_{hashlib.md5(p.name.encode()).hexdigest()[:6]}.json"
    return out


def tara(workers: int = 6, limit: int = 0, log=print) -> None:
    """Her kitabın her sayfasını OCR'lar; veri/ocr/<id>.json. Biten kitapları atlar."""
    from multiprocessing import Pool
    OCR_DIR.mkdir(parents=True, exist_ok=True)
    ids = Counter(book_id(p) for p in books())
    todo = []
    for p in books():
        out = ocr_path(p) if ids[book_id(p)] > 1 else OCR_DIR / f"{book_id(p)}.json"
        if out.exists():
            continue
        todo.append((p, out))
    if limit:
        todo = todo[:limit]
    log(f"{len(todo)} kitap OCR'lanacak")
    with Pool(workers) as pool:
        for i, (p, out) in enumerate(todo, 1):
            t0 = time.time()
            n = pymupdf.open(p).page_count
            pages = [""] * n
            for _, pno, txt in pool.imap_unordered(_ocr_job, [(str(p), k) for k in range(n)], chunksize=2):
                pages[pno] = txt
            out.write_text(
                json.dumps({"dosya": p.name, "ad": short_name(p), "sayfalar": pages}, ensure_ascii=False),
                encoding="utf-8")
            log(f"[{i}/{len(todo)}] {p.name} — {n} sayfa, {time.time() - t0:.0f} sn")


# ------------------------------------------------------------------ konu bulma
# kod -> anahtar ifadeler (fold'lu). Başlıkta (sayfanın ilk satırları) geçerse daha çok puan alır.
KEYS = {
    "CK1": ["asal carpan", "pozitif tam sayilarin carpan", "carpan agaci", "carpanlar ve katlar", "bolen sayisi",
            "pozitif carpan", "carpan sayisi"],
    "CK2": ["ebob", "ekok", "en buyuk ortak bolen", "en kucuk ortak kat"],
    "CK3": ["ebob - ekok problem", "ebob ve ekok problem", "ortak bolen", "ortak kat", "ayni anda",
            "tekrar birlikte", "tekrar ayni"],
    "CK4": ["aralarinda asal"],
    "U1": ["tam sayilarin tam sayi kuvvet", "uslu ifadeler", "negatif kuvvet", "kuvveti"],
    "U2": ["uslu ifadelerle ilgili temel kural", "uslu ifadelerde carpma", "uslu ifadelerde bolme", "cozumleme",
           "cozumlenmis"],
    "U3": ["rasyonel sayilarin kuvvet"],
    "U4": ["bilimsel gosterim", "10'un kuvvet", "10 un kuvvet", "ondalik gosterim"],
    "K1": ["tam kare", "tamkare", "karekok", "kokunun", "karekoklu sayilarda tahmin"],
    "K2": ["a√b", "a kok b", "katsayiyi karekok", "farkli bicimlerde gosterim"],
    "K3": ["karekoklu ifadelerde toplama", "karekoklu ifadelerle toplama", "toplama ve cikarma"],
    "K4": ["karekoklu ifadelerde carpma", "karekoklu ifadelerle carpma", "karekoklu ifadelerle bolme",
           "karekoklu ifadelerde bolme"],
    "K5": ["ondalik ifadelerin karekok", "ondalik gosterimlerin karekok"],
    "K6": ["gercek sayilar", "irrasyonel"],    # 'gerçek sayı' bilimsel gösterim tanımında da geçer
    "V": ["veri analizi", "sutun grafig", "daire grafig", "cizgi grafig", "grafik"],
    "O": ["olasilik", "olasilig", "olasi durum", "olma olasiligi"],
    "C1": ["cebirsel ifade"],
    "C2": ["ozdeslik"],
    "C3": ["carpanlara ayirma", "carpanlarina ayir"],
    "D1": ["birinci dereceden bir bilinmeyenli", "denklem"],
    "D2": ["koordinat sistemi", "koordinat", "orijin", "apsis", "ordinat"],
    "D3": ["dogrusal denklem", "dogrusal iliski", "dogrusal degis", "dogrusal olarak", "degisimini gosteren grafik", "dogrunun denklem",
           "dogru denklem",
           "dogrunun grafig", "dogrularin grafig", "dogru grafik",
           "denkleminin grafig"],
    "D4": ["egim"],
    "E": ["esitsizlik"],
    "T1": ["kenarortay", "aciortay", "yardimci eleman"],
    "T2": ["ucgenin kenar", "kenar bagint", "ucgen esitsizlig"],
    "T3": ["aci kenar bagint", "aci-kenar"],
    "T4": ["ucgen cizim", "ucgen insa", "ucgen ciz", "pergel"],
    "T5": ["pisagor", "dik ucgen", "hipotenus"],
    "EB": ["eslik", "benzerlik", "benzer"],
    "DG": ["oteleme", "yansima", "donusum geometri", "otelen", "yansit"],
    "G1": ["prizma"],
    "G2": ["silindir"],
    "G3": ["piramit"],
    "G4": ["koni"],
}
# matematik dışı sayfalar (tüm dersler kitapları)
OTHER = {
    "fen": ["periyodik", "kalitim", "dna", "mevsim", "basinc", "elektrik yuk", "asit", "baz ", "madde dongu",
            "enerji donusum", "besin zinciri", "fotosentez", "gen ", "mitoz", "mayoz", "element", "kimyasal"],
    "turkce": ["paragraf", "fiilimsi", "cumle", "yazim", "noktalama", "sozcuk", "anlatim bozuk", "metin"],
    "inkilap": ["ataturk", "inkilap", "milli mucadele", "osmanli", "kurtulus savas", "cumhuriyet"],
    "din": ["din kulturu", "peygamber", "kuran", "ibadet", "ahlak"],
    "ingilizce": [" the ", " you ", " which ", " friend", " what "],
}
UNIT_OF = {c: TOPICS[c].split(":")[0] for c in TOPICS}
# tüm dersler kitaplarında sayfa üstündeki ders adı ('8. Sınıf Fen Bilimleri | Deneme Sınavı')
DERS_RE = re.compile(r"fen bilimleri|turkce|t\.?c\.? inkilap|inkilap tarihi|din kulturu|ingilizce|english")
# sayfanın herhangi bir yerinde ('TÜRKÇE TESTİ BİTTİ')
DERS_ALT_RE = re.compile(r"(turkce|fen bilimleri|inkilap tarihi|ingilizce) testi|testi bitti|fen bilimleri")


# genel geçen (zayıf) ifadeler 1 puan, diğerleri 2 puan
WEAK = {"kuvveti", "denklem", "grafik", "prizma", "benzer", "koordinat", "ortak kat", "ortak bolen", "karekok",
        "toplama ve cikarma", "tam kare", "dogrusu", "olasi durum"}
# kelime başında aranır: 'karekok' içinde 'ekok' geçer
SHORT = {"ebob", "ekok", "egim", "koni", "orijin"}
# OCR'da √ çoğunlukla 'V' olarak okunur; bilimsel gösterim '6,7 -10*' gibi
ROOT_RE = re.compile(r"(?:√|\bV)\s?\d")
TEN_RE = re.compile(r"\d\s*[-·.x]\s*10\s*[-?'*°\d]")
POW_RE = re.compile(r"\b\d{1,2}\^?\s?\(?-\d\)?")


def _score(text: str) -> Counter:
    t = fold(text)
    sc = Counter()
    for code, keys in KEYS.items():
        for k in keys:
            n = len(re.findall(r"(?<![a-z])" + k, t)) if k in SHORT else t.count(k)
            if n:
                sc[code] += min(n, 3) * (1 if k in WEAK else 2)
    if "cozumle" in t:
        sc["U2"] += 3
    roots = len(ROOT_RE.findall(text))
    if roots:
        sc["K1"] += min(roots, 3)
    tens = len(TEN_RE.findall(text))
    if tens >= 2:
        sc["U4"] += 2
    return sc


def _other(text: str) -> Counter:
    t = " " + fold(text) + " "
    return Counter({d: sum(min(t.count(k), 4) for k in keys) for d, keys in OTHER.items()})


# satır başındaki soru numarası: '7.', '7)', OCR'ın önüne eklediği '* 7.' gibi işaretlerle; '1.Kaset' gibi bitişik değil
QNO = re.compile(r"^[^\w\n]{0,4}(\d{1,2})\s*[.)](?:\s|$)")


def _segments(txt: str) -> tuple[str, list[tuple[int, str]]]:
    """Sayfa metnini başlık + soru parçalarına böler. Numaralar sayfa içinde artan sırada olmalı."""
    head, segs = [], []
    for ln in txt.splitlines():
        if not ln.strip():
            continue
        m = QNO.match(ln)
        if (m and 0 < int(m.group(1)) <= 40 and (not segs or int(m.group(1)) > segs[-1][0])
                and not fold(ln[m.end():m.end() + 6]).startswith("sinif")):   # '8. Sınıf Matematik' başlığı
            segs.append([int(m.group(1)), ln])
        elif segs:
            segs[-1][1] += "\n" + ln
        else:
            head.append(ln)
    return "\n".join(head), [(n, s) for n, s in segs]


def _best(sc: Counter, en_az: int) -> tuple[str | None, int]:
    """En yüksek puanlı konu; en az `en_az` puan ve ikinciden açıkça yüksek olmalı (ya da 4+ puan)."""
    top = sc.most_common(2)
    if not top:
        return None, 0
    code, v = top[0]
    second = top[1][1] if len(top) > 1 else 0
    if v >= 4 or (v >= en_az and v > second):
        return code, v
    return None, 0


def _deneme(name: str) -> bool:
    return bool(re.search(r"deneme|dnm|kamp|karma|son \d+ soru|tekrar|izleme|kazanim\b.*sinav", fold(name)))


def siniflandir(log=print) -> list[dict]:
    """OCR metinlerinden her sorunun konusunu çıkarır. Soru metninde konu belli değilse sayfa başlığının konusu,
    o da yoksa (konu kitaplarında) önceki sayfaların başlık konusu kullanılır. Deneme kitaplarında soru tek tek."""
    rows = []
    for f in sorted(OCR_DIR.glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        bid, karma = f.stem, _deneme(d["dosya"])
        prev, prev_age = None, 99
        for i, txt in enumerate(d["sayfalar"], 1):
            if len(txt.strip()) < 40:
                continue
            oth = _other(txt)
            mat_sc = _score(txt)
            if max(oth.values()) >= 4 and max(oth.values()) > sum(mat_sc.values()):
                continue                       # matematik dışı sayfa (tüm dersler kitapları)
            ust = fold(txt[:250])
            if "icindekiler" in fold(txt[:400]):
                continue                       # içindekiler sayfası
            if (DERS_RE.search(ust) and "matematik" not in ust) or (
                    DERS_ALT_RE.search(fold(txt)) and "matematik" not in fold(txt)):
                continue                       # başlıkta başka ders adı
            head, segs = _segments(txt)
            head_code, head_v = _best(_score(head), 1)
            page_code = head_code
            if not page_code and not karma and prev and prev_age <= 3:
                page_code = prev
            if head_code:
                prev, prev_age = head_code, 0
            else:
                prev_age += 1
            base = {"kitap": bid, "ad": d["ad"], "dosya": d["dosya"], "sayfa": i}
            if not segs:
                code, v = _best(mat_sc, 3)
                code = code or page_code
                if code:
                    rows.append({**base, "soru": 0, "kod": code, "konu": TOPICS[code], "ek_konu": [], "guven": v})
                continue
            for no, s in segs:
                sc = _score(s)
                code, v = _best(sc, 1)
                if page_code and (not code or v < 2):
                    code, v = page_code, 1     # zayıf tek kelime, sayfa başlığındaki konuyu geçemez
                if not code:
                    continue
                if code == "CK2" and len(s) > 220:
                    code = "CK3"               # uzun sözel EBOB-EKOK sorusu = problem
                ek = [c for c, x in sc.most_common(3) if c != code and x >= 2 and UNIT_OF[c] != UNIT_OF[code]]
                rows.append({**base, "soru": no, "kod": code, "konu": TOPICS[code],
                             "ek_konu": [TOPICS[c] for c in ek[:1]], "guven": v})
    DATA.mkdir(parents=True, exist_ok=True)
    INDEX.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    load.cache_clear()
    log(f"{len(rows)} soru/sayfa kaydı, {len({r['kitap'] for r in rows})} kitap")
    seviyelendir(log)
    return rows


@lru_cache(maxsize=1)
def load() -> list[dict]:
    rows = json.loads(INDEX.read_text(encoding="utf-8")) if INDEX.exists() else []
    sev = json.loads(SEVIYE.read_text(encoding="utf-8")) if SEVIYE.exists() else {}
    puan = json.loads(ZORLUK.read_text(encoding="utf-8")) if ZORLUK.exists() else {}
    for r in rows:
        key = f"{r['kitap']}|{r['sayfa']}|{r['soru']}"
        r["seviye"], r["seviye_kaynak"] = sev.get(key, ("karma", "yok"))
        r["z"] = puan.get(key)                 # 1-5 zorluk (yoksa None)
    return rows


# ------------------------------------------------------------------ zorluk seviyesi (kolay / pekiştirme / zor)
# Yayınevleri soruları bölüm bölüm dizer ve bölüm başlığı zorluğu belirler. Elle etiketli Fenomen/Ankara'da (2.923 soru,
# 1-5) ortalamalar: Kazanım 2,4 · Konu Testi 2,3 · Kalıplaşmış İkiz 3,6 · Yeni Nesil 3,8 · Geçiş Testi 3,9 ·
# Beceri Temelli 4,7. Sıra: 1) öğrencinin basılı kitaplarında elle etiket, 2) sayfa başlığı (bölüm bitene kadar sonraki
# sayfalara taşınır), 3) kitabın türü (adından), 4) bilinmiyorsa "karma" (beyin görselden karar verir).
SEVIYE = DATA / "seviye.json"
SEVIYELER = ("kolay", "pekistirme", "zor")
BASLIK_SEVIYE = [   # (desen, seviye) — ilk eşleşen; sayfanın ilk satırlarında aranır
    (r"beceri temelli|yeni nesil|rutin olmayan|(?<![a-z])zor(?![a-z])|ileri duzey|ustalas|zirve", "zor"),
    (r"gecis testi|(?<![a-z])ikiz|kaliplasmis|(?<![a-z])orta(?: duzey| seviye)?(?![a-z])|pekistir|uygulama testi", "pekistirme"),
    (r"kazanim|konu testi|(?<![a-z])temel(?![a-z])|baslangic|kavrama|ilk adim|(?<![a-z])kolay|yaprak test|alistirma|etkinlik",
     "kolay"),
]
KITAP_SEVIYE = [    # kitap adından (başlık yoksa)
    (r"beceri temelli|yeni nesil|rutin olmayan|son \d+ soru|gold|(?<![a-z])max(?![a-z])|(?<![a-z])iq(?![a-z])|zeka|"
     r"kanguru|pisa|yarisma|elit|master|allstar|prestij(?! ilk)|efsane|sampiyon|metaword", "zor"),
    (r"ilk adim|kazanim|yaprak test|calisma yapragi|konu anlatim|kok kalici|(?<![a-z])temel|intro|classmate|"
     r"net ogrenme|yesil seri|yazili|konu takip|hadi", "kolay"),
    (r"deneme|dnm|kamp|karma|tekrar|izleme|20 saatte|psf|foy|fasikul|referans|odev", "pekistirme"),
]


def _seviye_bul(pattern_list, text):
    for pat, sev in pattern_list:
        if re.search(pat, text):
            return sev
    return None


ZORLUK = DATA / "zorluk.json"          # Claude'un OCR metninden verdiği 1-5 zorluk {"kitap|sayfa|soru": z}
ZORLUK_RUBRIK = """Sen deneyimli bir LGS matematik öğretmenisin. Aşağıda yayınevi kitaplarından OCR ile okunmuş 8. sınıf
matematik soruları var (OCR hatalı olabilir; bazen metne komşu sorudan parçalar karışır, asıl soruya odaklan).
Her soruya LGS'ye göre 1-5 zorluk ver:
1 = tek adımlı tanım/hatırlatma (ör. "56'nın çarpanı hangisi değildir")
2 = temel uygulama, kazanım/konu testi düzeyi, kısa ve doğrudan
3 = iki-üç adımlı, kalıplaşmış soru; kısa bir bağlam ya da tablo olabilir
4 = yeni nesil: uzun bağlam, görsel/tablo yorumlama, çok adımlı akıl yürütme
5 = LGS'nin en zor soruları, beceri temelli, birkaç kazanımı birlikte kullanan ve dikkat isteyen
Kitap adı ve sayfa başlığı ipucu verir (ör. "Beceri Temelli", "Yeni Nesil" zor; "Kazanım", "Konu Testi" kolay),
ama asıl soruya bak. "soru" alanı boşsa sayfanın tamamıdır: sayfadaki soruların genel zorluğunu ver.
Yalnızca JSON dizi döndür, başka hiçbir şey yazma: [{"id": "...", "z": 3}, ...]
"""


def zorluk_etiketle(model: str = "sonnet", workers: int = 6, limit: int = 0, log=print) -> None:
    """Kitaplık sorularının zorluğunu Claude'a OCR metninden puanlatır (60'lık gruplar, paralel). Kaldığı yerden
    devam eder; sonuç veri/zorluk.json. Fenomen/Ankara elle etiketiyle pilot (120 soru): sonnet 3 seviyede
    %73 doğru, ±1 içinde %98 (haiku %57)."""
    from concurrent.futures import ThreadPoolExecutor, as_completed
    from .fenomen import PDFS
    claude = config.find_claude()
    if not claude:
        raise SystemExit("Claude Code bulunamadı")
    basili = {bid for bid, _ in PDFS.values()}
    done = json.loads(ZORLUK.read_text(encoding="utf-8")) if ZORLUK.exists() else {}
    items, segc = [], {}
    for r in load():
        key = f"{r['kitap']}|{r['sayfa']}|{r['soru']}"
        if key in done or r["kitap"] in basili:
            continue
        sk = (r["kitap"], r["sayfa"])
        if sk not in segc:
            t = _ocr_text(r["kitap"])[r["sayfa"] - 1]
            segc[sk] = (" / ".join(x.strip() for x in t.splitlines()[:2])[:80], dict(_segments(t)[1]), t)
        bas, segs, t = segc[sk]
        s = segs.get(r["soru"]) if r["soru"] else None
        items.append({"id": key, "kitap": r["ad"], "baslik": bas,
                      "soru": " ".join((s or "").split())[:700], **({} if s else {"sayfa": " ".join(t.split())[:900]})})
    if limit:
        items = items[:limit]
    log(f"{len(items)} kayıt puanlanacak ({len(done)} hazır), model {model}")
    batches = [items[i:i + 60] for i in range(0, len(items), 60)]

    def run(batch):
        prompt = ZORLUK_RUBRIK + "\n" + json.dumps(batch, ensure_ascii=False)
        flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        for deneme in range(4):
            if deneme:
                time.sleep(60 * deneme)          # kullanım sınırı / geçici hata: bekleyip yeniden dene
            try:
                pr = subprocess.run([claude, "-p", "--model", model, "--output-format", "json", "--tools", "",
                                     "--system-prompt", "Sen bir LGS matematik öğretmenisin. Yalnızca istenen JSON çıktıyı üret."],
                                    input=prompt.encode("utf-8"), capture_output=True, timeout=900, creationflags=flags)
                out = json.loads(pr.stdout.decode("utf-8"))
                txt = out.get("result", "")
                arr = json.loads(txt[txt.find("["):txt.rfind("]") + 1])
                return {x["id"]: int(x["z"]) for x in arr if 1 <= int(x["z"]) <= 5}, out.get("total_cost_usd", 0)
            except Exception as e:  # noqa: BLE001
                hata[0] = f"{type(e).__name__}: {(pr.stdout or pr.stderr or b'').decode('utf-8', 'replace')[:200] if 'pr' in locals() else e}"
                continue
        return {}, 0

    cost, n, hata = 0.0, 0, [""]
    with ThreadPoolExecutor(workers) as ex:
        for i, fut in enumerate(as_completed([ex.submit(run, b) for b in batches]), 1):
            res, c = fut.result()
            done.update(res)
            cost += c
            n += len(res)
            if i % 5 == 0 or i == len(batches):
                ZORLUK.write_text(json.dumps(done), encoding="utf-8")
                log(f"[{i}/{len(batches)}] {n} puan, ${cost:.2f}" + (f" | son hata: {hata[0]}" if hata[0] else ""))
    ZORLUK.write_text(json.dumps(done), encoding="utf-8")
    seviyelendir(log)


def seviyelendir(log=print) -> dict:
    """Her kayda zorluk seviyesi verir → veri/seviye.json {"kitap|sayfa|soru": [seviye, kaynak]}."""
    from .fenomen import load as basili, PDFS
    etiket, sayfa_z = {}, {}
    for q in basili():
        if q.get("pdf_kitap"):
            z = q["zorluk"]
            sayfa_z.setdefault((q["pdf_kitap"], q["pdf_sayfa"]), []).append(z)
            etiket[(q["pdf_kitap"], q["pdf_sayfa"], q["soru"])] = "kolay" if z <= 2 else "pekistirme" if z == 3 else "zor"
    basili_id = {bid for bid, _ in PDFS.values()}
    llm = json.loads(ZORLUK.read_text(encoding="utf-8")) if ZORLUK.exists() else {}
    rows = json.loads(INDEX.read_text(encoding="utf-8")) if INDEX.exists() else []
    by_book = {}
    for r in rows:
        by_book.setdefault(r["kitap"], []).append(r)
    out, say = {}, Counter()
    for bid, rs in by_book.items():
        sayfalar = _ocr_text(bid)
        kitap_sev = _seviye_bul(KITAP_SEVIYE, fold(rs[0]["ad"]))
        bas, yas, bas_of = None, 99, {}
        for i, txt in enumerate(sayfalar, 1):
            ust = fold(" ".join(txt.splitlines()[:6]))
            b = _seviye_bul(BASLIK_SEVIYE, ust)
            if b:
                bas, yas = b, 0
            else:
                yas += 1
            bas_of[i] = bas if yas <= 6 else None   # bölüm başlığı en fazla 6 sayfa taşınır
        for r in rs:
            key = (bid, r["sayfa"], r["soru"])
            z = llm.get(f"{bid}|{r['sayfa']}|{r['soru']}")
            if bid in basili_id and key in etiket:
                sev, kay = etiket[key], "etiket"
            elif z:
                sev, kay = ("kolay" if z <= 2 else "pekistirme" if z == 3 else "zor"), "claude"
            elif key[:2] in sayfa_z:           # sayfa kaydı ya da OCR'ın yanlış okuduğu numara: sayfadaki elle puanların ortalaması
                zs = sayfa_z[key[:2]]
                o = sum(zs) / len(zs)
                sev, kay = ("kolay" if o < 2.5 else "pekistirme" if o < 3.5 else "zor"), "sayfa"
            elif bid in basili_id:             # kapak, içindekiler, kazanım listesi, cevap anahtarı
                sev, kay = "karma", "soru_yok"
            elif bas_of.get(r["sayfa"]):
                sev, kay = bas_of[r["sayfa"]], "baslik"
            elif kitap_sev:
                sev, kay = kitap_sev, "kitap"
            else:
                sev, kay = "karma", "yok"
            out[f"{bid}|{r['sayfa']}|{r['soru']}"] = [sev, kay]
            say[(sev, kay)] += 1
    SEVIYE.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    load.cache_clear()
    log(f"{len(out)} kayda seviye verildi: " + ", ".join(f"{s}/{k}={n}" for (s, k), n in sorted(say.items())))
    return out


@lru_cache(maxsize=64)
def _ocr_text(bid: str) -> list[str]:
    f = OCR_DIR / f"{bid}.json"
    return json.loads(f.read_text(encoding="utf-8"))["sayfalar"] if f.exists() else []


def _terms(s):
    return [fold(t) for t in (s or "").split(",") if t.strip()]


def _soru_text(r: dict) -> str:
    txt = _ocr_text(r["kitap"])[r["sayfa"] - 1]
    return dict(_segments(txt)[1]).get(r["soru"], txt) if r["soru"] else txt


def yayinevi(r: dict) -> str:
    """Kitap adının ilk kelimesi: 'Nartest Mod Serisi ...' → 'nartest' (çeşitlilik sınırı için)."""
    return re.split(r"[\s.]+", fold(r["ad"]).strip())[0]


KITAP_ZORLUK = DATA / "kitap_zorluk.json"
DERECELER = [(3.7, "çok zor"), (3.4, "zor"), (3.0, "orta-zor"), (2.5, "orta"), (0, "kolay")]


def kitap_zorluk() -> list[dict]:
    """Her kitabın zorluk derecesi: sorularının 1-5 zorluk ortalaması (basılı Fenomen/Ankara'da elle verilen puan).
    veri/kitap_zorluk.json'a yazar; en zordan kolaya."""
    from .fenomen import load as basili
    by, elle, ad = {}, {}, {}
    for r in load():
        ad[r["kitap"]] = r["ad"]
        by.setdefault(r["kitap"], []).append(r["z"])
    for q in basili():
        if q.get("pdf_kitap"):
            elle.setdefault(q["pdf_kitap"], []).append(q["zorluk"])
    out = []
    for bid, zs in by.items():
        toplam, zs = len(zs), elle.get(bid) or [z for z in zs if z]
        if not zs:
            continue
        ort = sum(zs) / len(zs)
        out.append({"kitap": bid, "ad": ad[bid], "kayit": len(elle.get(bid) or []) or toplam, "puanli": len(zs),
                    "ortalama": round(ort, 2), "zor_yuzde": round(100 * sum(z >= 4 for z in zs) / len(zs)),
                    "en_zor": sum(z == 5 for z in zs), "derece": next(d for alt, d in DERECELER if ort >= alt)})
    out.sort(key=lambda k: -k["ortalama"])
    KITAP_ZORLUK.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


@lru_cache(maxsize=1)
def _kitap_ort() -> dict:
    rows = json.loads(KITAP_ZORLUK.read_text(encoding="utf-8")) if KITAP_ZORLUK.exists() else []
    return {k["kitap"]: k["ortalama"] for k in rows}


# Öğretmenin zorlayıcı/pekiştirme için özellikle istediği kitaplar: (grup adı, kitap kimliğinde geçen parça).
# config.json -> "oncelikli_kitaplar": ["parça", ...] ile yenisi eklenir. Fenomen 8B basılı kitaptır: `qbank fenomen --book 8B`.
ONCELIKLI = [("Okyanus Master", "okyanus_8_sinif_matematik_master"), ("Newton Allstar", "allstar"),
             ("Mozaik", "mozaik"), ("Sinan Kuzucu", "kuzucu")]


def oncelik_grubu(bid: str) -> str | None:
    for ad, parca in ONCELIKLI + [(x, fold(x)) for x in config.get().get("oncelikli_kitaplar") or []]:
        if parca in bid or parca.replace(" ", "_") in bid:
            return ad
    return None


def ara(topic=None, text=None, book=None, limit=20, topic_all=None, hepsi=False, seviye=None, oncelikli=False) -> list[dict]:
    """topic: konu adında (VEYA); topic_all: hepsi; text: OCR metninde geçen kelimeler. Sorunun kendi metnindeki
    eşleşme 3 puan, sayfanın geri kalanındaki 1 puan; çok eşleşen öne.
    Öğrencinin basılı kitaplarının PDF'leri (Fenomen 8A/8B, Ankara Güçlendiren) `qbank fenomen` ile önerildiği için
    burada çıkmaz (hepsi=True ya da --book ile çıkar). Sonuçlar yayınevlerine yayılır: kitap başına en fazla 2,
    yayınevi başına en fazla 4 kayıt.
    oncelikli=True: yalnızca ONCELIKLI kitaplar; sonuç gruplara eşit paylaştırılır (kitap başına en fazla 4)."""
    from .fenomen import PDFS
    basili = {bid for bid, _ in PDFS.values()}
    any_t, all_t, txt = _terms(topic), _terms(topic_all), _terms(text)
    res = []
    for r in load():
        if book and fold(book) not in r["kitap"] and fold(book) not in fold(r["ad"]):
            continue
        if not book and not hepsi and r["kitap"] in basili:
            continue
        if r.get("seviye_kaynak") == "soru_yok":
            continue
        if oncelikli and not oncelik_grubu(r["kitap"]):
            continue
        if seviye and r.get("seviye") not in (seviye, "karma"):
            continue                           # "karma" (bilinmeyen) her seviyede çıkar, sona düşer
        hay = fold(r["konu"] + " | " + " ".join(r["ek_konu"]))
        if any_t and not any(t in hay for t in any_t):
            continue
        if all_t:
            # en az biri konu etiketinde, diğerleri etikette ya da sorunun kendi metninde
            if not any(t in hay for t in all_t):
                continue
            if not all(t in hay for t in all_t) and not all(t in hay or t in fold(_soru_text(r)) for t in all_t):
                continue
        score = 0
        if txt:
            body, soru = fold(_ocr_text(r["kitap"])[r["sayfa"] - 1]), fold(_soru_text(r))
            score = sum(3 if t in soru else 1 if t in body else 0 for t in txt)
            if not score:
                continue
        res.append((score, r["guven"], r))
    # eşit eşleşmede: zor aranıyorsa daha zor soru, sonra daha zor kitap öne
    ort = _kitap_ort() if seviye == "zor" else {}
    res.sort(key=lambda x: (-x[0], seviye is not None and x[2].get("seviye") == "karma",
                            -(x[2].get("z") or 0) if ort else 0, -ort.get(x[2]["kitap"], 0), -x[1]))
    # tek yayınevi sonuçları doldurmasın: kitap başına en fazla 2, yayınevi başına en fazla 4 (tek kitap aranırken yok)
    out, per, pub = [], Counter(), Counter()
    if oncelikli:                              # her gruptan sırayla birer: tek yayınevi listeyi doldurmasın
        sira = []
        for x in res:
            g, b = oncelik_grubu(x[2]["kitap"]), x[2]["kitap"]
            if per[b] < 4:
                per[b] += 1
                pub[g] += 1
                sira.append((pub[g], x[2]))
        return [r for _, r in sorted(sira, key=lambda x: x[0])][:limit]
    for _, _, r in res:
        if not book and (per[r["kitap"]] >= 2 or pub[yayinevi(r)] >= 4):
            continue
        per[r["kitap"]] += 1
        pub[yayinevi(r)] += 1
        out.append(r)
        if len(out) >= limit:
            break
    return out


def sayfa_png(bid: str, pno: int, dpi: int = 110) -> Path:
    r = next((x for x in load() if x["kitap"] == bid), None)
    if not r:
        raise SystemExit(f"kitap yok: {bid}")
    PNG_DIR.mkdir(parents=True, exist_ok=True)
    out = PNG_DIR / f"{bid}_s{pno}_{dpi}.png"
    if not out.exists():
        d = pymupdf.open(kitap_dir() / r["dosya"])
        d[pno - 1].get_pixmap(dpi=dpi).save(out)
        d.close()
    return out


# ------------------------------------------------------------------ soru kırpma
QNUM = re.compile(r"^[^\w]{0,2}(\d{1,2})[.,)]$")      # gri okumada '7.'
QNUM_RENK = re.compile(r"^[^\w]{0,2}(\d{1,2})[.,)]?$")  # renkli numaralarda nokta çoğu zaman kaybolur


def _tess_words(pix, psm: str = "11") -> list[tuple]:
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / "p.png"
        pix.save(f)
        env = dict(os.environ, TESSDATA_PREFIX=str(TESSDATA))
        flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        out = subprocess.run([TESS, str(f), "stdout", "-l", "tur", "--psm", psm, "-c", "tessedit_create_tsv=1"],
                             capture_output=True, env=env, creationflags=flags, timeout=120).stdout.decode("utf-8", "replace")
    ws = []
    for ln in out.splitlines()[1:]:
        c = ln.split("	")
        if len(c) == 12 and c[11].strip() and float(c[10]) > 0:
            x, y, w, h = map(int, c[6:10])
            ws.append((x, y, x + w, y + h, c[11].strip()))
    return ws


def _sayfa_kelimeleri(bid: str, pno: int, dpi: int):
    """(tüm kelimeler, soru numarası adayları [(no, kutu, okuma sayısı)], iki_sutun, gri görüntü).
    Yayınevleri soru numarasını çoğu zaman renkli ve bir simgenin yanında basar; Tesseract bunu tek okumada sık
    kaçırır. Bu yüzden numaralar birkaç okumanın birleşimidir: gri sayfa (psm 3 ve 11), eşiklenmiş sayfa ve yalnızca
    renkli pikseller (tam sayfa ve sütun başı şeritleri). Okumalar paralel çalışır."""
    import numpy as np
    from concurrent.futures import ThreadPoolExecutor
    r = next(x for x in load() if x["kitap"] == bid)
    d = pymupdf.open(kitap_dir() / r["dosya"])
    pix = d[pno - 1].get_pixmap(dpi=dpi)
    d.close()
    a = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width, pix.n)[:, :, :3].astype(np.int16)
    H, W = a.shape[:2]
    g = a.mean(2).astype(np.uint8)
    renk = np.where(a.max(2) - a.min(2) > 90, 0, 255).astype(np.uint8)
    esik = np.where(g < 200, 0, 255).astype(np.uint8)

    def px(arr):
        arr = np.ascontiguousarray(arr)
        return pymupdf.Pixmap(pymupdf.csGRAY, arr.shape[1], arr.shape[0], arr.tobytes(), False)

    seritler = [(int(f0 * W), int(f1 * W)) for f0, f1 in ((0, .2), (.45, .62))]
    isler = [(px(g), "3", 0, QNUM), (px(g), "11", 0, QNUM), (px(esik), "3", 0, QNUM), (px(renk), "11", 0, QNUM_RENK)]
    isler += [(px(renk[:, x0:x1]), psm, x0, QNUM_RENK) for x0, x1 in seritler for psm in ("11", "6")]
    isler += [(px(g[:, x0:x1]), "4", x0, QNUM) for x0, x1 in seritler]
    with ThreadPoolExecutor(len(isler)) as ex:
        sonuc = list(ex.map(lambda j: (_tess_words(j[0], j[1]), j[2], j[3]), isler))
    ws = sonuc[0][0]
    nums = []
    for kel, dx, rx in sonuc:
        for w in kel:
            m = rx.match(w[4])
            if m:
                nums.append((int(m.group(1)), (w[0] + dx, w[1], w[2] + dx, w[3], w[4])))
    # numara bir sütunun sol kenarındadır ve yazı boyundadır; aynı yerdeki tekrarları at
    boy = (dpi * 0.07, dpi * 0.3)
    nums = [(n, w) for n, w in nums if 0 < n <= 99 and boy[0] <= w[3] - w[1] <= boy[1] and H * 0.04 < w[1] < H * 0.93
            and (w[0] < W * 0.2 or W * 0.45 < w[0] < W * 0.62)]
    # '2. ÜNİTE', '3. TEST', '7. HAFTA' gibi başlıklar soru numarası değildir
    bas = re.compile(r"(?i)^(ünite|unite|test|hafta|bölüm|bolum|kazanım|sınıf|sinif)")
    nums = [(n, w) for n, w in nums
            if not any(abs(o[1] - w[1]) < dpi * 0.08 and 0 <= o[0] - w[2] < dpi * 0.35 and bas.match(o[4]) for o in ws)]
    tekil = []                         # [(no, kutu, kaç okuma buldu)]
    for n, w in sorted(nums, key=lambda x: x[1][1]):
        es = [i for i, (m, v, _) in enumerate(tekil)
              if n == m and abs(w[1] - v[1]) < dpi * 0.1 and abs(w[0] - v[0]) < dpi * 0.3]
        if es:
            m, v, c = tekil[es[0]]
            tekil[es[0]] = (m, v, c + 1)
        else:
            tekil.append((n, w, 1))
    # iki sütun: sayfa ortasındaki dikey şerit, iki yanındaki şeritlerden belirgin biçimde boş
    ink = lambda f0, f1: float((g[int(.12 * H):int(.88 * H), int(f0 * W):int(f1 * W)] < 150).mean())
    sag = [(n, c) for n, w, c in tekil if w[0] > W * 0.45]
    iki = (ink(.47, .53) < 0.6 * min(ink(.2, .3), ink(.7, .8))
           and (any(c >= 2 for _, c in sag) or len({n for n, _ in sag}) >= 2))
    return ws, tekil, iki, g


def _ankara_numaralari(bid: str, pno: int, dpi: int, okunan=()) -> list[tuple] | None:
    """Ankara Güçlendiren'de numaralar küçük ve pembedir, Tesseract sık kaçırır. Yerleri renkten bulunur; hangi numara
    oldukları basılı kitap indeksinden (sayfadaki sorular). Sayı tutmazsa None. Sıra sütun sütun ya da satır satır
    olabilir (altta tam genişlikte soru varsa): Tesseract'ın okuduğu numaralarla (okunan) daha çok uyuşan seçilir."""
    import numpy as np
    from .fenomen import load as basili, PDFS
    if bid != PDFS["Ankara"][0]:
        return None
    nolar = sorted(q["soru"] for q in basili() if q.get("pdf_kitap") == bid and q["pdf_sayfa"] == pno)
    r = next(x for x in load() if x["kitap"] == bid)
    d = pymupdf.open(kitap_dir() / r["dosya"])
    pix = d[pno - 1].get_pixmap(dpi=dpi)
    d.close()
    a = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width, pix.n)[:, :, :3].astype(np.int16)
    H, W = a.shape[:2]
    pembe = (abs(a - np.array([217, 46, 137])) < 38).all(2)      # turuncu büyüteç/soru işareti simgeleri dışarıda kalır
    kutular = []
    for f0, f1 in ((.06, .13), (.48, .58)):
        x0, serit = int(f0 * W), pembe[:, int(f0 * W):int(f1 * W)]
        obek = []
        for y in np.where(serit.any(1))[0]:
            if not H * .05 < y < H * .93:
                continue
            if obek and y - obek[-1][1] <= 3:
                obek[-1][1] = int(y)
            else:
                obek.append([int(y), int(y)])
        for y0, y1 in obek:
            xs = np.where(serit[y0:y1 + 1].any(0))[0]
            if dpi * .07 <= y1 - y0 <= dpi * .14 and dpi * .05 <= xs.max() - xs.min() <= dpi * .2:
                kutular.append((int(xs.min()) + x0, y0, int(xs.max()) + x0, y1, ""))
    if not nolar or len(kutular) != len(nolar):
        return None
    satir = sorted(kutular, key=lambda w: (round(w[1] / (dpi * .15)), w[0]))
    def uyum(sira):
        return sum(1 if n == m else -1 for n, w in zip(nolar, sira) for m, v, _ in okunan
                   if abs(v[1] - w[1]) < dpi * .1 and abs(v[0] - w[0]) < dpi * .15)
    if satir != kutular:
        a_, b_ = uyum(kutular), uyum(satir)
        if a_ == b_:
            return None                        # hangi sıra doğru belli değil: eski yöntem
        kutular = kutular if a_ > b_ else satir
    return [(n, w, 9) for n, w in zip(nolar, kutular)]


def _renk_tamamla(bid: str, pno: int, dpi: int, nums: list) -> list:
    """Numaraları renkli basılan kitaplarda (Fenomen…) Tesseract'ın kaçırdığı numaraları tamamlar: okunan numaraların
    rengi, boyu ve hizasıyla aynı olan öbekler bulunur, sırayla numaralanır. Numaralama okunanlarla uyuşmuyorsa (ya da
    numaralar siyahsa) liste olduğu gibi döner."""
    import numpy as np
    r = next(x for x in load() if x["kitap"] == bid)
    d = pymupdf.open(kitap_dir() / r["dosya"])
    pix = d[pno - 1].get_pixmap(dpi=dpi)
    d.close()
    a = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width, pix.n)[:, :, :3].astype(np.int16)
    H, W = a.shape[:2]
    kenar = lambda w: w[0] < W * .14 or W * .47 < w[0] < W * .58  # noqa: E731
    def renk(w):
        k = a[w[1]:w[3], w[0]:w[2]].reshape(-1, 3)
        k = k[k.max(1) - k.min(1) > 80]
        return np.median(k, 0) if len(k) > 25 else None
    adaylar = [(n, w, c, renk(w)) for n, w, c in nums if c >= 2 and kenar(w) and dpi * .07 <= w[3] - w[1] <= dpi * .16]
    adaylar = [x for x in adaylar if x[3] is not None]
    if not adaylar:
        return nums
    ana = max(adaylar, key=lambda x: sum(x2[2] for x2 in adaylar if abs(x2[3] - x[3]).max() < 40))[3].astype(np.int16)
    adaylar = [x for x in adaylar if abs(x[3] - ana).max() < 40]
    boy = float(np.median([w[3] - w[1] for _, w, _, _ in adaylar]))
    maske = (np.abs(a - ana) < 45).all(2)
    kutular = []
    for f0, f1 in ((.03, .14), (.47, .58)):
        xs = [w[0] for _, w, _, _ in adaylar if f0 * W <= w[0] <= f1 * W]
        x0 = int(np.median(xs) - boy * .5) if xs else int(f0 * W)
        x1 = int(x0 + boy * 3) if xs else int(f1 * W)
        obek = []
        for y in np.where(maske[:, x0:x1].any(1))[0]:
            if not H * .05 < y < H * .92:
                continue
            if obek and y - obek[-1][1] <= 3:
                obek[-1][1] = int(y)
            else:
                obek.append([int(y), int(y)])
        for y0, y1 in obek:
            kx = np.where(maske[y0:y1 + 1, x0:x1].any(0))[0]
            if .75 * boy <= y1 - y0 <= 1.35 * boy and .25 * boy <= kx.max() - kx.min() <= 2.4 * boy:
                kutular.append((int(kx.min()) + x0, y0, int(kx.max()) + x0, y1, ""))
    if not kutular or len(kutular) > 14:
        return nums
    # okunmuş bir numaranın yerinde öbek yoksa (numara bir kutuya değiyor, logo numara sanılıyor…) renge güvenme
    if any(not any(abs(k[1] - w[1]) < dpi * .08 and abs(k[0] - w[0]) < dpi * .2 for k in kutular) for _, w, _, _ in adaylar):
        return nums
    en_iyi = None
    for sira in (kutular, sorted(kutular, key=lambda w: (round(w[1] / (dpi * .15)), w[0]))):
        for ilk in {n - i for n, w, _, _ in adaylar for i, k in enumerate(sira) if abs(k[1] - w[1]) < dpi * .08}:
            uyan = sum(c for n, w, c, _ in adaylar for i, k in enumerate(sira)
                       if abs(k[1] - w[1]) < dpi * .08 and abs(k[0] - w[0]) < dpi * .2 and n == ilk + i)
            ters = sum(c for n, w, c, _ in adaylar for i, k in enumerate(sira)
                       if abs(k[1] - w[1]) < dpi * .08 and abs(k[0] - w[0]) < dpi * .2 and n != ilk + i)
            if ilk > 0 and (en_iyi is None or uyan - 2 * ters > en_iyi[0]):
                en_iyi = (uyan - 2 * ters, [(ilk + i, k, 9) for i, k in enumerate(sira)])
    if not en_iyi or en_iyi[0] < 2:
        return nums
    yeni = en_iyi[1]
    # öbeklerin yerindeki yanlış okumalar atılır, başka yerdekiler kalır
    return yeni + [(n, w, c) for n, w, c in nums
                   if not any(abs(k[1] - w[1]) < dpi * .1 and abs(k[0] - w[0]) < dpi * .3 for _, k, _ in yeni)
                   and not any(n == m for m, _, _ in yeni)]


CIFT = True      # karma düzenli sayfada yan yana iki soruyu ayır (denemede eski davranışla karşılaştırmak için kapatılabilir)


def soru_kutusu(bid: str, pno: int, soru: int, dpi: int = 200):
    """Sorunun sayfadaki kutusu (PDF noktası cinsinden pymupdf.Rect) ya da None.
    Kutu soru numarasından başlar; aynı sütundaki sonraki numaraya kadar uzanır ve son yazı satırında (varsa D
    şıkkında) biter."""
    ws, nums, iki, g = _sayfa_kelimeleri(bid, pno, dpi)
    H, W = g.shape
    renkli = _ankara_numaralari(bid, pno, dpi, nums)
    if renkli:
        nums, iki = renkli, any(w[0] > W * 0.45 for _, w, _ in renkli)
    else:
        nums = _renk_tamamla(bid, pno, dpi, nums)
    if CIFT and not iki:
        # üstü tam genişlikte, altı iki sütunlu sayfa: iki sütunun başında aynı satırda soru numarası varsa (52 | 53 ya da
        # 65 | 67) sayfa o satırdan aşağısı iki sütunludur
        sol = [(n, w) for n, w, _ in nums if w[0] < W * 0.14]
        sag_ = [(n, w, c) for n, w, c in nums if W * 0.47 < w[0] < W * 0.58]
        bas_y = [min(v[1], w[1]) for n, w in sol for m, v, c in sag_
                 if abs(v[1] - w[1]) < dpi * 0.08 and n < m <= n + 4]
        iki = bool(bas_y) and any(n == soru and w[1] >= min(bas_y) - dpi * 0.08 for n, w, _ in nums)
    hit = [(c, w) for n, w, c in nums if n == soru and (iki or w[0] < W * 0.2)]
    if not hit:
        return None
    # soru numaraları sütunda alt alta hizalıdır: diğer numaralarla hizalı olan, sonra en çok okumanın bulduğu
    def hiza(w):
        xs = [v[0] for n, v, _ in nums if n != soru and (v[0] > W * 0.4) == (w[0] > W * 0.4)]
        return min((abs(w[0] - x) for x in xs), default=0) > dpi * 0.1
    t = min(hit, key=lambda x: (hiza(x[1]), -x[0], x[1][0] > W * 0.4, x[1][1]))[1]
    sag = iki and t[0] > W * 0.4
    if iki and not sag:
        # karma düzen: iki sütunlu sayfada tam genişlikte soru olabilir; sorunun ilk satırları ortayı geçiyorsa tek sütun
        # sorunun ilk satırlarında ortayı sütun boşluğu olmadan geçen bir yazı satırı var mı
        # (yalnızca gerçek kelimeler: sütun arasındaki noktalı çizgi ya da simge kelime sayılmasın)
        harf = lambda w: sum(ch.isalpha() for ch in w[4]) >= 3
        ilk = sorted((w for w in ws if t[1] - dpi * 0.05 <= w[1] <= t[1] + dpi * 0.6 and harf(w)),
                     key=lambda w: (w[1], w[0]))
        def komsu(w, sag_):
            return any(abs(o[1] - w[1]) < dpi * 0.08 and 0 <= ((o[0] - w[2]) if sag_ else (w[0] - o[2])) < dpi * 0.12
                       for o in ilk if o is not w)
        if any(w[0] < W * 0.53 and w[2] > W * 0.47 and komsu(w, True) and komsu(w, False) for w in ilk):
            iki = False
    x0, x1 = ((W * 0.5, W) if sag else (0, W * 0.5)) if iki else (0, W)
    # sınır yalnızca sonraki 1-3 numara (şekil/tablo içindeki rakamlar sınır sanılmasın)
    alt = [w[1] for n, w, _ in nums if soru < n <= soru + 3 and (not iki or (w[0] > W * 0.4) == sag) and w[1] > t[3] + dpi * 0.15
           and (iki or w[0] < W * 0.2)]
    y1 = min(alt) - dpi * 0.06 if alt else H * 0.93
    # alt sınır: sorunun başından aşağı mürekkep bloklarını izle; 0,45 inçten büyük boşlukta dur (çözüm alanı,
    # alt bilgi). Tablo içindeki şıklar Tesseract'ta kelime olarak çıkmasa da böylece kırpıma girer.
    kx0, kx1 = int(x0 + W * 0.03), int(x1 - W * 0.03)
    satir = (g[:, kx0:kx1] < 160).sum(1) > 2
    son, bosluk, y = t[3], 0, t[3]
    while y < int(y1):
        if satir[y]:
            son, bosluk = y, 0
        else:
            bosluk += 1
            if bosluk > dpi * 0.45:
                break
        y += 1
    d_ = [w for w in ws if x0 <= w[0] < x1 and t[1] <= w[1] and w[3] <= y1 and re.match(r"^D[)]", w[4])]
    y1 = max([son] + [w[3] for w in d_]) + dpi * 0.1
    s = 72 / dpi
    return pymupdf.Rect((x0 + dpi * 0.03) * s, (t[1] - dpi * 0.14) * s, (x1 - dpi * 0.03) * s, y1 * s)


def soru_png(bid: str, pno: int, soru: int, dpi: int = 150) -> Path | None:
    """Sorunun kırpılmış görseli (önbellekte). Bulunamazsa None."""
    PNG_DIR.mkdir(parents=True, exist_ok=True)
    out = PNG_DIR / f"{bid}_s{pno}_q{soru}_{dpi}_v3.png"      # v3: kırpma yöntemi değişti, eski önbellek kullanılmaz
    miss = out.with_suffix(".yok")
    if out.exists():
        return out
    if miss.exists():
        return None
    rect = soru_kutusu(bid, pno, soru)
    if rect is None or rect.height < 30:
        miss.write_text("")
        return None
    r = next(x for x in load() if x["kitap"] == bid)
    d = pymupdf.open(kitap_dir() / r["dosya"])
    d[pno - 1].get_pixmap(dpi=dpi, clip=rect).save(out)
    d.close()
    return out


def ref(r: dict) -> str:
    """Kitapta bulmak için adres: 'Nartest Mod Serisi Soru Bankası 2023 s.45 S3' (s = PDF sayfası)."""
    return f"{r['ad']} s.{r['sayfa']}" + (f" S{r['soru']}" if r.get("soru") else "")


def ozet() -> None:
    by = {}
    for r in load():
        by.setdefault(r["kitap"], []).append(r)
    for bid, rs in sorted(by.items()):
        kon = Counter(r["kod"] for r in rs)
        print(f"{rs[0]['ad'][:48]:48} | {len({r['sayfa'] for r in rs}):4} sayfa | {len(rs):5} kayıt | "
              f"{', '.join(f'{k}:{v}' for k, v in kon.most_common(6))}")


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(prog="python -m app.kitaplik")
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("tara"); t.add_argument("--workers", type=int, default=6); t.add_argument("--limit", type=int, default=0)
    sub.add_parser("siniflandir")
    sub.add_parser("ozet")
    a_ = sub.add_parser("ara")
    for x in ("--topic", "--text", "--book"):
        a_.add_argument(x)
    a_.add_argument("--topic-all", dest="topic_all")
    a_.add_argument("--limit", type=int, default=20)
    a_.add_argument("--hepsi", action="store_true", help="öğrencinin basılı kitaplarının PDF'lerini de göster")
    a_.add_argument("--seviye", choices=SEVIYELER, help="kolay (öğretici) / pekistirme / zor (zorlayıcı)")
    a_.add_argument("--oncelikli", action="store_true",
                    help="yalnızca öğretmenin istediği zor kaynaklar (Okyanus Master, Newton Allstar, Mozaik...)")
    sub.add_parser("kitap-zorluk", help="her kitabın zorluk derecesi (en zordan kolaya)")
    sub.add_parser("seviyelendir", help="kayıtlara kolay/pekiştirme/zor seviyesi ver")
    zo = sub.add_parser("zorluk", help="Claude kitaplık sorularının zorluğunu puanlasın (uzun sürer, kaldığı yerden devam)")
    zo.add_argument("--model", default="sonnet"); zo.add_argument("--workers", type=int, default=6)
    zo.add_argument("--limit", type=int, default=0)
    s = sub.add_parser("sayfa"); s.add_argument("kitap"); s.add_argument("sayfa", type=int)
    q = sub.add_parser("soru", help="sorunun kırpılmış görseli; bulunamazsa sayfanın tamamı")
    q.add_argument("kitap"); q.add_argument("sayfa", type=int); q.add_argument("soru", type=int)
    a = ap.parse_args(argv)
    if a.cmd == "tara":
        tara(a.workers, a.limit)
    elif a.cmd == "siniflandir":
        siniflandir()
    elif a.cmd == "seviyelendir":
        seviyelendir()
    elif a.cmd == "zorluk":
        zorluk_etiketle(a.model, a.workers, a.limit)
    elif a.cmd == "ozet":
        ozet()
    elif a.cmd == "kitap-zorluk":
        for k in kitap_zorluk():
            print(f"{k['ad'][:58]:58} | {k['derece']:8} | ortalama {k['ortalama']:.2f} | zor %{k['zor_yuzde']:3} | "
                  f"5'lik {k['en_zor']:3} | {k['kayit']} kayıt")
    elif a.cmd == "ara":
        rows = ara(a.topic, a.text, a.book, a.limit, a.topic_all, a.hepsi, a.seviye, a.oncelikli)
        if not rows:
            print("Eşleşen sayfa yok; terimleri genişletin." if INDEX.exists() else
                  f"Kitaplığa ulaşılamadı ({DATA}): Google Drive açık mı? Diğer kaynaklarla devam edin.")
        for r in rows:
            oz = " ".join(_soru_text(r).split())[:170] if r.get("soru") else ""
            sev = r.get("seviye", "karma") + ("" if r.get("seviye_kaynak") in ("etiket", "claude") else
                                                "?" if r.get("seviye_kaynak") in ("baslik", "kitap") else "")
            print(f"{ref(r):55} | {r['konu'][:55]}{' | ek konu: ' + r['ek_konu'][0] if r['ek_konu'] else ''}"
                  f" | seviye: {sev}"
                  + (f" | zorluk: {r['z']}/5" if r.get("z") else "")
                  + (f"\n    öz (OCR): {oz}" if oz else "")
                  + (f"\n    görsel: python -m app.kitaplik soru {r['kitap']} {r['sayfa']} {r['soru']}" if r.get("soru")
                     else f"\n    görsel: python -m app.kitaplik sayfa {r['kitap']} {r['sayfa']}"))
        if rows:
            print(f"# {len(rows)} kayıt, {len({yayinevi(r) for r in rows})} yayınevi: "
                  + ", ".join(sorted({yayinevi(r) for r in rows})))
    elif a.cmd == "soru":
        f = soru_png(a.kitap, a.sayfa, a.soru)
        print(f if f else f"{sayfa_png(a.kitap, a.sayfa)}  (soru kırpılamadı, sayfanın tamamı)")
    elif a.cmd == "sayfa":
        print(sayfa_png(a.kitap, a.sayfa))


if __name__ == "__main__":
    main()

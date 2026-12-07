"""Öğretmen kitaplığındaki Türkçe yayınevi kitapları → soru indeksi (Beyin Türkçe).

Yayınevi kitapları telifli olduğu için GitHub'a gitmez: PDF'ler kullanıcının özel Drive'ında
(<kitaplik_dir>/türkçe/), indeksleri de aynı yerde (<kitaplik_dir>/veri/index/) durur. İndeks biçimi
data/index ile aynıdır; qbank ikisini birlikte okur, beyin bu soruları MEB kitaplarındaki gibi arar,
kırpar ve PDF'e koyar.

Klasördeki katalog.json her PDF'i tanımlar:
    {"Paraf 8.Sınıf Mor Türkçe 1-2 Üniteler.pdf": {"id": "kit_tur_paraf_mor", "kind": "yayin_sb",
        "title": "Paraf Mor Türkçe", "test_re": "...", "key_label": "before"}}
- test_re: sayfa başındaki test numarasını yakalayan desen (1. grup = numara). Numaralar her testte 1'den
  başlar; soru kimliği sayfa ile ayrıştığı için çakışmaz, cevap anahtarı (grup, test) ile eşleşir.
- key_label: cevap anahtarında "Test - 3" etiketi cevapların önünde mi (before) arkasında mı (after).
- mode "baslikli": soru başlıkları "04 | 2. Deneme" biçiminde (500'e Giden Yol); cevaplar çözüm
  sayfalarındaki "DOĞRU CEVAP C" satırlarından, bölüm bölüm sırayla.

    python -m app.kitaplik_tur indeksle [--kitap <id>]   -> veri/index/<id>.json
    python -m app.kitaplik_tur ozet
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

import pymupdf

from . import config, indexer
from .indexer import TP_FLAGS, content_rect, detect_questions, fix_text, lines_text, norm, page_items, readable

PREFIX = "kitaplik:"          # indeksteki yol: "kitaplik:türkçe/<dosya>.pdf" (Drive harfi bilgisayara göre değişir)
KEY_PAIR = re.compile(r"(?<!\d)(\d{1,2})\s*[-–]\s*([A-E])\b")
KEY_TEST = re.compile(r"(?:TEST|DENEME)\s*[-–]\s*(\d{1,2})\b", re.I)
KEY_GROUP = re.compile(r"(?:BÖLÜM|ÜNİTE|Ünite)\s*(\d{1,2})\b")
TESS = os.environ.get("TESSERACT", r"C:\Program Files\Tesseract-OCR\tesseract.exe")


def kitap_dir() -> Path | None:
    p = config.get().get("kitaplik_dir")
    return Path(p) if p else None


def tur_dirs() -> list[Path]:
    """Kitaplıkta katalog.json'u Türkçe (subject tur) olan klasörler ("türkçe", "Türkçe"...)."""
    root = kitap_dir()
    if not root or not root.is_dir():
        return []
    out = []
    for d in sorted(root.iterdir()):
        cat = d / "katalog.json"
        if d.is_dir() and d.name != "veri" and cat.exists():
            data = json.loads(cat.read_text(encoding="utf-8"))
            if data.get("_subject", "tur") == "tur":
                out.append(d)
    return out


def index_dir() -> Path | None:
    root = kitap_dir()
    return root / "veri" / "index" if root else None


def resolve(path: str) -> str:
    """"kitaplik:türkçe/x.pdf" → bu bilgisayardaki tam yol."""
    root = kitap_dir()
    rest = path[len(PREFIX):]
    if root:
        p = root / rest
        if p.is_file():
            return str(p)
        # Mac/Windows adlandırma farkı (NFC/NFD): klasörde adla ara
        want = unicodedata.normalize("NFC", Path(rest).name).casefold()
        for d in tur_dirs():
            for f in d.rglob("*.pdf"):
                if unicodedata.normalize("NFC", f.name).casefold() == want:
                    return str(f)
    return path


def catalog(d: Path) -> dict:
    data = json.loads((d / "katalog.json").read_text(encoding="utf-8"))
    return {unicodedata.normalize("NFC", k): v for k, v in data.items() if not k.startswith("_")}


def books() -> list[tuple[Path, dict]]:
    out = []
    for d in tur_dirs():
        cat = catalog(d)
        for f in sorted(d.glob("*.pdf")):
            c = cat.get(unicodedata.normalize("NFC", f.name))
            if c and not c.get("skip"):
                out.append((f, c))
    return out


def meta(path: Path, cat: dict) -> dict:
    kind = cat["kind"]
    name, level, rank = indexer.KINDS[kind]
    return {"id": cat["id"], "path": PREFIX + path.relative_to(kitap_dir()).as_posix(), "exam": "LGS",
            "subject": "tur", "subject_name": "Türkçe", "kind": kind, "kind_name": name, "unit": cat.get("unit", ""),
            "code": "", "title": cat["title"], "level": level, "rank": rank, "private": True,
            "yayinevi": cat.get("yayinevi", "")}


# ------------------------------------------------------------------ cevap anahtarı
def is_key_page(text: str) -> bool:
    return len(KEY_PAIR.findall(text)) >= 8 and ("CEVAP" in text.upper() and "ANAHTAR" in text.upper())


def parse_keys(text: str, label: str = "before") -> dict:
    """{(grup, test): {no: şık}}. Grup "BÖLÜM 2"/"ÜNİTE 3" (yoksa 0)."""
    toks = []
    for rx, kind in ((KEY_PAIR, "p"), (KEY_TEST, "t"), (KEY_GROUP, "g")):
        toks += [(m.start(), kind, m) for m in rx.finditer(text)]
    toks.sort(key=lambda t: t[0])
    keys, group, cur, pend = {}, 0, None, {}
    for _, kind, m in toks:
        if kind == "g":
            if label == "before":
                group = int(m.group(1))
        elif kind == "t":
            if label == "before":
                cur = keys.setdefault((group, int(m.group(1))), {})
            else:
                keys[(group, int(m.group(1)))] = pend
                pend = {}
        else:
            target = cur if label == "before" else pend
            if target is not None:
                target[int(m.group(1))] = m.group(2)
    return keys


# ------------------------------------------------------------------ yardımcılar
def page_lines(page, tp):
    d = page.get_text("dict", textpage=tp)
    return [(ln["bbox"], [s for s in ln["spans"] if s["text"].strip()]) for b in d["blocks"] if b.get("type") == 0
            for ln in b["lines"] if any(s["text"].strip() for s in ln["spans"])]


def baslik(text: str, skip: tuple = ()) -> str:
    """Sayfanın konu başlığı (yayınevi adı, sayı, "Test" gibi satırlar atlanır)."""
    for ln in text.splitlines()[:8]:
        s = ln.strip()
        if len(s) < 4 or re.fullmatch(r"[\d\s.|·-]+", s) or re.search(
                r"yay[ıi]n|^test\b|^bölüm\b|^ünite\b|^konu$|soru(lar)?$|@|500.E G[İI]DEN|sözel bölüm|deneme sınavı",
                s, re.I) or s in skip:
            continue
        return s[:80]
    return ""


def ocr_text(page, rect) -> str:
    """Metni olmayan (görsel) sorunun metni: Tesseract ile."""
    if not Path(TESS).exists():
        return ""
    pix = page.get_pixmap(dpi=220, clip=rect, colorspace=pymupdf.csGRAY)
    env = dict(os.environ, TESSDATA_PREFIX=str(config.ROOT.parent / "tessdata"))
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / "q.png"
        pix.save(f)
        r = subprocess.run([TESS, str(f), "stdout", "-l", "tur", "--psm", "6"], capture_output=True, env=env,
                           creationflags=flags, timeout=120)
    return norm(r.stdout.decode("utf-8", "replace"))


def soru(m: dict, page_no: int, q: dict, text: str, extra: dict) -> dict:
    return {"qid": f"{m['id']}|p{page_no}|q{q['n']}", "page": page_no, "n": q["n"], "bbox": q["bbox"],
            "num": q["num"], "topic": "", "level": m["level"], "rank": m["rank"], "osym": "",
            "text": text[:2500], "answer": "", "solved": False, **extra}


# ------------------------------------------------------------------ test test numaralı kitaplar
def index_tests(path: Path, cat: dict, log=print) -> dict:
    m = meta(path, cat)
    doc = pymupdf.open(path)
    test_re = re.compile(cat["test_re"], re.M) if cat.get("test_re") else None
    ignore = [pymupdf.Rect(r) for r in cat.get("ignore_rects", [])]
    questions, key_text, key_pages = [], "", []
    group, test, last_n, shared = 0, 0, 0, []
    for i in range(doc.page_count):
        page = doc[i]
        tp = page.get_textpage(flags=TP_FLAGS)
        text = fix_text(page.get_text(textpage=tp))
        if is_key_page(text):
            key_text += "\n" + text
            key_pages.append(i + 1)
            continue
        if len(text.strip()) < 60:
            continue
        pas = []
        found = sorted(detect_questions(page, tp, ignore, cat.get("bottom", 0.93), pas), key=lambda q: q["n"])
        tm = test_re.search(text[:cat.get("test_bas", 160)]) if test_re else None
        if tm and not tm.groups():          # numarasız başlık ("Bu testte 20 soru vardır"): yeni test
            if last_n or not test:
                test, last_n = test + 1, 0
        elif tm:
            t = int(next(g for g in tm.groups() if g))
            if t != test:
                if t < test:                # numara geri döndü: yeni bölüm/ünite
                    group += 1
                test, last_n = t, 0
        elif found and found[0]["n"] < last_n and not test_re:
            test, last_n = test + 1, 0
        if not test and found:
            test = 1
        head = baslik(text, tuple(cat.get("baslik_atla", [])))
        shared += [{**p, "page": i + 1, "sec": (group, test)} for p in pas]
        for q in found:
            if not last_n < q["n"] <= last_n + 4:
                continue
            txt = q["text"] if readable(q["text"]) else ""
            questions.append(soru(m, i + 1, q, txt, {"sec": [group, test], "baslik": head}))
            last_n = q["n"]
    for q in questions:
        for p in shared:
            if tuple(q["sec"]) == p["sec"] and p["from"] <= q["n"] <= p["to"] and p["page"] <= q["page"] <= p["page"] + 1:
                q["pre"] = [{"page": p["page"], "bbox": p["bbox"], "head": p["head"]}]
                q["shared"] = f"{p['from']}-{p['to']}"
                q["text"] = p["text"][:1500] + " ‖ " + q["text"]
    # cevaplar: kitaptaki grup sırası anahtardaki grup numaralarının sırasına denk gelir
    keys = parse_keys(key_text, cat.get("key_label", "before"))
    if cat.get("key"):
        keys.update({(0, int(t)): {int(n): a for n, a in v.items()} for t, v in cat["key"].items()})
    kgroups = sorted({g for g, _ in keys})
    sorun = []
    secs = {}
    for q in questions:
        secs.setdefault(tuple(q["sec"]), []).append(q)
    for (g, t), qs in secs.items():
        kg = kgroups[g] if g < len(kgroups) else None
        k = keys.get((kg, t)) if kg is not None else None
        if not k:
            sorun.append(f"grup {g} test {t}: anahtar yok ({len(qs)} soru)")
            continue
        if max(q["n"] for q in qs) > max(k):
            sorun.append(f"grup {g} test {t}: soru no {max(q['n'] for q in qs)} > anahtar {max(k)}")
        for q in qs:
            q["answer"] = k.get(q["n"], "")
        eksik = sorted(set(k) - {q["n"] for q in qs})
        if eksik:
            sorun.append(f"grup {g} test {t}: bulunamayan sorular {eksik}")
    return {"book": m, "pages": doc.page_count, "key_pages": key_pages, "questions": questions,
            "answers_filled": bool(keys), "sorunlar": sorun}


# ------------------------------------------------------------------ "04 | 2. Deneme" başlıklı kitap (500'e Giden Yol)
HEAD_RE = re.compile(r"^(\d{2})(?:\s*\|\s*(.+))?$")


def index_baslikli(path: Path, cat: dict, log=print) -> dict:
    m = meta(path, cat)
    doc = pymupdf.open(path)
    bolum_re = re.compile(cat.get("bolum_re", r"BÖLÜM\s*(\d{1,2})"))
    questions, answers, bolum, sorun = [], {}, 0, []
    for i in range(doc.page_count):
        page = doc[i]
        W, H = page.rect.width, page.rect.height
        tp = page.get_textpage(flags=TP_FLAGS)
        text = fix_text(page.get_text(textpage=tp))
        bm = bolum_re.search(text) if len(text) < 400 else None
        if bm and "SORULAR" not in text:
            bolum += 1
            continue
        if re.search(r"ÇÖZÜMLER|Cevap Anahtarı ve Çözümler", text[:200]):
            answers.setdefault(bolum, []).extend(re.findall(r"DOĞRU CEVAP\s*([A-E])", text))
            continue
        lines = page_lines(page, tp)
        heads = []
        for bbox, spans in lines:
            s = norm(" ".join(sp["text"] for sp in spans))
            hm = HEAD_RE.match(s)
            if hm and 50 < bbox[1] < H * 0.95 and bbox[0] < W * 0.8:
                heads.append({"n": int(hm.group(1)), "kaynak": (hm.group(2) or "").strip(), "x0": bbox[0], "y0": bbox[1],
                              "col": 0 if bbox[0] < W / 2 - 20 else 1, "hb": bbox})
        if not heads:
            continue
        konu = baslik(text, tuple(cat.get("baslik_atla", [])))
        items = page_items(page)
        bottom = H * cat.get("bottom", 0.955)
        for h in heads:
            same = [o["y0"] for o in heads if o["col"] == h["col"] and o["y0"] > h["y0"] + 2]
            y1 = min(same, default=bottom) - 4
            # sağ sütunda bu aralıkta başlık yoksa ve içerik sağa taşıyorsa soru tam genişliktedir
            right_free = h["col"] == 0 and not any(o["col"] == 1 and o["y0"] < y1 and o["y0"] + 20 > h["y0"]
                                                   for o in heads)
            x0 = h["x0"] - 8
            x1 = (W / 2 - 4) if h["col"] == 0 else W - 22
            if right_free:
                wide = content_rect(items, pymupdf.Rect(W / 2 + 10, h["y0"] + 14, W - 22, y1))
                if wide is not None and wide.width > 60:
                    x1 = W - 22
            clip = pymupdf.Rect(x0, h["y0"] - 4, x1, y1)
            tight = content_rect(items, clip, next_below=bool(same)) or clip
            rect = pymupdf.Rect(clip.x0, clip.y0, clip.x1, min(clip.y1, tight.y1 + 4))
            txt = lines_text(lines, pymupdf.Rect(rect.x0, h["hb"][3] + 1, rect.x1, rect.y1))
            if len(txt) < 40:
                txt = ocr_text(page, rect)
            q = {"n": h["n"], "bbox": [round(v, 1) for v in rect], "num": [round(v, 1) for v in h["hb"]]}
            questions.append(soru(m, i + 1, q, txt, {"sec": [bolum, 0], "baslik": konu,
                                                     "kaynak": re.sub(r"\s+", " ", h["kaynak"])}))
    for q in questions:
        a = answers.get(q["sec"][0], [])
        q["answer"] = a[q["n"] - 1] if q["n"] <= len(a) else ""
    for b in sorted({q["sec"][0] for q in questions}):
        nq = len([q for q in questions if q["sec"][0] == b])
        na = len(answers.get(b, []))
        if nq != na:
            sorun.append(f"bölüm {b}: {nq} soru, {na} cevap")
    return {"book": m, "pages": doc.page_count, "key_pages": [], "questions": questions,
            "answers_filled": bool(answers), "sorunlar": sorun}



# ------------------------------------------------------------------ Claude etiketi: konu, beceri, rol, zorluk
TOPICS = [
    "Sözcükte Anlam: Gerçek, Mecaz ve Terim Anlam", "Sözcükte Anlam: Deyimler ve Atasözleri",
    "Sözcükte Anlam: Söz Öbekleri", "Sözcükte Anlam: Sözcükler Arası Anlam İlişkileri",
    "Sözcükte Anlam: Bağlamdan Anlam Çıkarma", "Cümlede Anlam: Cümle Yorumlama",
    "Cümlede Anlam: Neden-Sonuç, Amaç-Sonuç, Koşul", "Cümlede Anlam: Karşılaştırma",
    "Cümlede Anlam: Öznel ve Nesnel Yargı", "Cümlede Anlam: Örtülü Anlam ve Çıkarım", "Cümlede Anlam: Cümle Tamamlama",
    "Paragraf: Ana Düşünce ve Konu", "Paragraf: Yardımcı Düşünce", "Paragraf: Başlık", "Paragraf: Paragrafın Yapısı",
    "Paragraf: Paragraf Tamamlama", "Paragraf: Anlatım Biçimleri", "Paragraf: Düşünceyi Geliştirme Yolları",
    "Paragraf: Metinden Çıkarılabilecek/Çıkarılamayacak Yargı", "Metin ve Söz Sanatları: Söz Sanatları",
    "Metin ve Söz Sanatları: Metin Türleri", "Metin ve Söz Sanatları: Şiir Bilgisi", "Dil Bilgisi: Fiilimsiler",
    "Dil Bilgisi: Cümlenin Ögeleri", "Dil Bilgisi: Fiilde Çatı", "Dil Bilgisi: Cümle Türleri",
    "Dil Bilgisi: Anlatım Bozuklukları", "Yazım ve Noktalama: Yazım Kuralları",
    "Yazım ve Noktalama: Noktalama İşaretleri", "Görsel Okuma: Grafik ve Tablo Okuma",
    "Görsel Okuma: Görsel-Metin İlişkisi", "Sözel Mantık: Sözel Mantık ve Muhakeme",
]
RUBRIK = """Sen deneyimli bir LGS 8. sınıf Türkçe öğretmenisin. Aşağıda yayınevi kitaplarından alınmış Türkçe soruları var
(metin PDF'ten çıkarıldı; görselli sorularda görsel yoktur, "baslik" kitabın o sayfadaki konu başlığıdır, "cevap" kitabın
cevap anahtarıdır). Her soruyu oku, kökü ve şıkları düşün; gerekirse çöz. Her soruya şunları ver:
- topic: aşağıdaki listeden TAM OLARAK bir tane, yazımı aynen.
- topics2: soru ikinci bir alanı da belirgin kullanıyorsa o konular, yoksa [].
- skill: sorunun ölçtüğü beceri, soru kökünü de içeren 6-14 kelimelik kısa cümle
  (ör. "olumsuz kök: metinden çıkarılamayan yargıyı bulma", "sıfat-fiilli cümleyi seçme").
- role: hatirlatici (tek adımlı temel tanıma) · pekistirme (orta) · zorlayici (LGS düzeyi: uzun metin, olumsuz kök
  ve çok seçenek eleme, görsel+metin, çok koşullu sözel mantık).
- difficulty: 1-5 (1 tek adımlı tanıma · 2 kısa metin/temel uygulama · 3 ortalama LGS · 4 uzun metin, olumsuz kök,
  görsel+metin · 5 çok koşullu sözel mantık ya da LGS'nin en zorları).
- ok: metin soru olarak anlamlıysa true; metin bozuk, başka soruya ait ya da kök/şık yoksa ve görselsiz anlaşılmıyorsa
  false (görselli olduğu belli olan ama metni eksik sorulara true ver, konuyu başlıktan ve kökten çıkar).
Seçim ipuçları: boşluğa sözcük → Bağlamdan Anlam Çıkarma; boşluğa cümle → Paragraf Tamamlama/Cümle Tamamlama;
"numaralanmış cümlelerden hangisi..." → kökün istediğine göre; grafik/tablo ana veriyse Görsel Okuma: Grafik ve Tablo
Okuma; afiş/infografik + metin → Görsel-Metin İlişkisi; koşul listesi + "kesinlikle/olabilir" → Sözel Mantık.
KONU LİSTESİ:
""" + "\n".join(TOPICS) + """
Yalnızca JSON dizi döndür, başka hiçbir şey yazma:
[{"qid": "...", "topic": "...", "topics2": [], "skill": "...", "role": "pekistirme", "difficulty": 3, "ok": true}]
"""


def etiketle(model: str = "sonnet", workers: int = 4, limit: int = 0, kitap: str | None = None, log=print) -> None:
    """Etiketsiz kitaplık sorularını 20'lik gruplarla Claude'a etiketletir ve `qbank.label` ile işler.
    Kaldığı yerden devam eder (etiketli sorular atlanır)."""
    import time
    from concurrent.futures import ThreadPoolExecutor, as_completed
    from . import qbank
    claude = config.find_claude()
    if not claude:
        raise SystemExit("Claude Code bulunamadı")
    items = []
    for b, q in qbank.iter_questions(subject="tur"):
        if not b.get("private") or q.get("labeled") or (kitap and b["id"] != kitap):
            continue
        items.append({"qid": q["qid"], "kitap": b["title"], "baslik": q.get("baslik", ""), "cevap": q.get("answer", ""),
                      "metin": " ".join(q.get("text", "").split())[:2200] or "(metin yok: görsel soru)"})
    if limit:
        items = items[:limit]
    batches = [items[i:i + 20] for i in range(0, len(items), 20)]
    log(f"{len(items)} soru etiketlenecek, {len(batches)} grup, model {model}")
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    hata = [""]

    def run(batch):
        prompt = RUBRIK + "\nSORULAR:\n" + json.dumps(batch, ensure_ascii=False)
        want = {x["qid"] for x in batch}
        for deneme in range(4):
            if deneme:
                time.sleep(90 * deneme)        # kullanım sınırı / geçici hata: bekleyip yeniden dene
            try:
                pr = subprocess.run([claude, "-p", "--model", model, "--output-format", "json", "--tools", "",
                                     "--system-prompt", "Sen bir LGS Türkçe öğretmenisin. Yalnızca istenen JSON çıktıyı üret."],
                                    input=prompt.encode("utf-8"), capture_output=True, timeout=1200, creationflags=flags)
                out = json.loads(pr.stdout.decode("utf-8"))
                txt = out.get("result", "")
                arr = json.loads(txt[txt.find("["):txt.rfind("]") + 1])
                good = [x for x in arr if x.get("qid") in want and x.get("topic") in TOPICS]
                if len(good) >= len(batch) * 0.8:
                    return good, out.get("total_cost_usd", 0)
                hata[0] = f"eksik yanıt {len(good)}/{len(batch)}"
            except Exception as e:  # noqa: BLE001
                hata[0] = f"{type(e).__name__}: {str(e)[:150]}"
        return [], 0

    done, cost = 0, 0.0
    with ThreadPoolExecutor(workers) as ex:
        futs = [ex.submit(run, b) for b in batches]
        for i, fut in enumerate(as_completed(futs), 1):
            res, c = fut.result()
            if res:
                qbank.label(res)
            done += len(res)
            cost += c
            log(f"[{i}/{len(batches)}] {done} etiket, ${cost:.2f}" + (f" | son hata: {hata[0]}" if hata[0] else ""))
    log(f"bitti: {done}/{len(items)} etiket")


# ------------------------------------------------------------------ çalıştırma
KEEP = indexer.KEEP_ANSWER + indexer.KEEP_LABEL


def indeksle(only: str | None = None, log=print) -> None:
    out_dir = index_dir()
    if not out_dir:
        raise SystemExit("config.json → kitaplik_dir ayarlı değil")
    out_dir.mkdir(parents=True, exist_ok=True)
    for path, cat in books():
        if only and cat["id"] != only:
            continue
        log(f"indeksleniyor: {cat['id']} ({path.name})")
        data = (index_baslikli if cat.get("mode") == "baslikli" else index_tests)(path, cat, log)
        out = out_dir / f"{cat['id']}.json"
        if out.exists():   # etiketler ve sonradan girilen cevaplar korunur
            old = {q["qid"]: q for q in json.loads(out.read_text(encoding="utf-8"))["questions"]}
            for q in data["questions"]:
                o = old.get(q["qid"], {})
                if o.get("labeled"):
                    q.update({f: o[f] for f in KEEP if f in o})
                elif o.get("answer_source") and not q["answer"]:
                    q["answer"], q["answer_source"] = o["answer"], o["answer_source"]
        out.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        n = len(data["questions"])
        log(f"  {n} soru, {sum(1 for q in data['questions'] if q['answer'])} cevaplı, "
            f"{sum(1 for q in data['questions'] if len(q['text']) < 40)} metinsiz")
        for s in data["sorunlar"]:
            log(f"  ! {s}")


def ozet(log=print) -> None:
    d = index_dir()
    for f in sorted(d.glob("*.json")) if d and d.is_dir() else []:
        data = json.loads(f.read_text(encoding="utf-8"))
        qs = data["questions"]
        log(f"{data['book']['id']:28} {len(qs):4} soru, {sum(1 for q in qs if q['answer']):4} cevaplı, "
            f"{sum(1 for q in qs if q.get('labeled')):4} etiketli — {data['book']['title']}")


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(prog="python -m app.kitaplik_tur")
    sub = ap.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("indeksle")
    i.add_argument("--kitap")
    sub.add_parser("ozet")
    e = sub.add_parser("etiketle", help="Claude konu/beceri/rol/zorluk etiketi versin (kaldığı yerden devam eder)")
    e.add_argument("--model", default="sonnet")
    e.add_argument("--workers", type=int, default=4)
    e.add_argument("--limit", type=int, default=0)
    e.add_argument("--kitap")
    a = ap.parse_args(argv)
    if a.cmd == "indeksle":
        indeksle(a.kitap)
    elif a.cmd == "etiketle":
        etiketle(a.model, a.workers, a.limit, a.kitap)
    else:
        ozet()


if __name__ == "__main__":
    main()

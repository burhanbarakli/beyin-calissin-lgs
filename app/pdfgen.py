"""Seçilen soruları A4 çalışma kâğıdı PDF'ine dönüştürür.

Sorular kaynak PDF'ten vektör olarak (show_pdf_page + clip) alınır; kalite kaybı olmaz.
Orijinal soru numarası beyaz kutuyla kapatılıp yeni numara yazılır. Sonda cevap anahtarı yer alır.
"""
import os
import re
from datetime import datetime
from pathlib import Path

import pymupdf

from . import config, qbank

A4 = pymupdf.paper_rect("a4")
M = 34            # kenar boşluğu
GUTTER = 16       # sütun arası
HEADER_H = 22     # sayfa üst bilgisi
FOOTER_H = 18
GAP = 14          # sorular arası boşluk
ROLE_TITLES = {
    "hatirlatici": "Öğretici Sorular",
    "pekistirme": "Pekiştirme Soruları",
    "zorlayici": "Zorlayıcı Sorular",
}
ROLE_COLORS = {"hatirlatici": (0.13, 0.55, 0.35), "pekistirme": (0.15, 0.4, 0.75), "zorlayici": (0.75, 0.25, 0.2)}


def _font_files():
    cands = [
        ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf"),
        ("C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/segoeuib.ttf"),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
        ("/Library/Fonts/Arial.ttf", "/Library/Fonts/Arial Bold.ttf"),
    ]
    for reg, bold in cands:
        if os.path.exists(reg):
            return reg, bold if os.path.exists(bold) else reg
    return None, None


class Writer:
    def __init__(self, title: str, subtitle: str):
        self.doc = pymupdf.open()
        self.title, self.subtitle = title, subtitle
        self.reg, self.bold = _font_files()
        self.colw = (A4.width - 2 * M - GUTTER) / 2
        self.page = None
        self.pageno = 0
        self.new_page()

    # -- yazı
    def text(self, page, pos, s, size=10, bold=False, color=(0, 0, 0)):
        kw = {"fontsize": size, "color": color}
        f = self.bold if bold else self.reg
        if f:
            kw.update(fontname="B" if bold else "R", fontfile=f)
        else:
            kw.update(fontname="hebo" if bold else "helv")
        page.insert_text(pos, s, **kw)

    def text_width(self, s, size, bold=False):
        f = self.bold if bold else self.reg
        font = pymupdf.Font(fontfile=f) if f else pymupdf.Font("helv")
        return font.text_length(s, fontsize=size)

    # -- sayfa
    def new_page(self, divider=True):
        self.page = self.doc.new_page(width=A4.width, height=A4.height)
        self.pageno += 1
        p = self.page
        self.text(p, (M, M - 8), self.title, 9, True, (0.25, 0.25, 0.25))
        right = self.subtitle
        self.text(p, (A4.width - M - self.text_width(right, 8), M - 8), right, 8, False, (0.4, 0.4, 0.4))
        p.draw_line((M, M - 3), (A4.width - M, M - 3), color=(0.75, 0.75, 0.75), width=0.6)
        num = str(self.pageno)
        self.text(p, ((A4.width - self.text_width(num, 8)) / 2, A4.height - M / 2), num, 8, False, (0.4, 0.4, 0.4))
        if divider:
            p.draw_line((A4.width / 2, M + 2), (A4.width / 2, A4.height - M - FOOTER_H + 6), color=(0.88, 0.88, 0.88), width=0.5)
        self.top = M + 6
        self.y = [self.top, self.top]
        self.col = 0

    def bottom(self):
        return A4.height - M - FOOTER_H

    def col_x(self, col):
        return M + col * (self.colw + GUTTER)

    def reserve(self, h, full=False):
        """h yüksekliğinde yer ayırır, (page, x, y, w) döner."""
        if full:
            y = max(self.y)
            if y + h > self.bottom():
                self.new_page()
                y = self.top
            self.y = [y + h, y + h]
            self.col = 0
            return self.page, M, y, A4.width - 2 * M
        for _ in range(3):
            if self.y[self.col] + h <= self.bottom():
                y = self.y[self.col]
                self.y[self.col] += h
                return self.page, self.col_x(self.col), y, self.colw
            if self.col == 0:
                self.col = 1
            else:
                self.new_page()
        # tek başına sayfaya sığmıyor: yine de yerleştir (ölçek küçülecek)
        y = self.y[self.col]
        self.y[self.col] = self.bottom()
        return self.page, self.col_x(self.col), y, self.colw

    def fit(self, s, size, width, bold=False):
        if self.text_width(s, size, bold) <= width:
            return s
        while s and self.text_width(s + "…", size, bold) > width:
            s = s[:-1]
        return s.rstrip() + "…"

    def section(self, title, color=(0.2, 0.2, 0.2), sub="", need=(150, False)):
        """need = (ilk sorunun yüksekliği, tam genişlik mi): başlık sorusundan ayrı düşmesin."""
        h = 34 if sub else 26
        qh, full = need
        qh = min(qh, self.bottom() - self.top - h)
        if full:
            if max(self.y) + h + qh > self.bottom():
                self.new_page()
        elif self.y[self.col] + h + qh > self.bottom():
            if self.col == 0:
                self.col = 1
            if self.y[self.col] + h + qh > self.bottom():
                self.new_page()
        page, x, y, w = self.reserve(h, full=full)
        page.draw_rect(pymupdf.Rect(x, y + 2, x + w, y + h - 6), color=None, fill=color, fill_opacity=0.1)
        page.draw_rect(pymupdf.Rect(x, y + 2, x + 3, y + h - 6), color=None, fill=color)
        self.text(page, (x + 9, y + 15.5), self.fit(title, 11, w - 14, True), 11, True, color)
        if sub:
            self.text(page, (x + 9, y + 25.5), self.fit(sub, 8, w - 14), 8, False, (0.3, 0.3, 0.3))

    # -- soru yerleştirme
    def layout(self, q: dict):
        """(ölçek, yükseklik, tam genişlik mi)"""
        bbox = pymupdf.Rect(q["bbox"])
        full = bbox.width > self.colw * 1.35
        avail_w = (A4.width - 2 * M) if full else self.colw
        scale = min(1.0, avail_w / bbox.width)
        if bbox.width * scale < avail_w * 0.8 and not full:
            scale = min(1.15, avail_w / bbox.width)
        h = bbox.height * scale
        max_h = self.bottom() - self.top
        if h > max_h:
            scale *= max_h / h
            h = max_h
        return scale, h, full

    def question(self, number: int, q: dict, src: pymupdf.Document, show_source: bool):
        bbox = pymupdf.Rect(q["bbox"])
        scale, h, full = self.layout(q)
        extra = 10 if show_source else 0
        page, x, y, w = self.reserve(h + GAP + extra, full=full)
        target = pymupdf.Rect(x, y, x + bbox.width * scale, y + h)
        page.show_pdf_page(target, src, q["page"] - 1, clip=bbox)
        qbank.cover_masks(page, q, x, y, scale)
        # orijinal numarayı kapat, yenisini yaz
        num = q.get("num")
        if num:
            nr = pymupdf.Rect(num)
            cover = pymupdf.Rect(x + (nr.x0 - bbox.x0 - 1) * scale, y + (nr.y0 - bbox.y0 - 1) * scale,
                                 x + (nr.x1 - bbox.x0 + 1) * scale, y + (nr.y1 - bbox.y0 + 1) * scale)
            page.draw_rect(cover, color=None, fill=(1, 1, 1))
            size = max(8, min(11, cover.height * 0.85))
            self.text(page, (cover.x0 + 1, cover.y1 - (cover.height - size) / 2 - 1.5), f"{number}.", size, True)
        else:
            self.text(page, (x - 2, y + 9), f"{number}.", 10, True)
        if show_source:
            label = source_label(q)
            self.text(page, (x, y + h + 7), label, 6.5, False, (0.55, 0.55, 0.55))

    def image(self, path: str, caption: str):
        pix = pymupdf.Pixmap(path)
        w0, h0 = pix.width, pix.height
        full = w0 / h0 > 2.4
        avail = (A4.width - 2 * M) if full else self.colw
        scale = avail / w0
        h = min(h0 * scale, self.bottom() - self.top - 20)
        wimg = w0 * (h / h0)
        page, x, y, w = self.reserve(h + 12 + GAP, full=full)
        self.text(page, (x, y + 8), caption, 7.5, True, (0.6, 0.2, 0.2))
        page.insert_image(pymupdf.Rect(x, y + 11, x + wimg, y + 11 + h), filename=path)
        page.draw_rect(pymupdf.Rect(x, y + 11, x + wimg, y + 11 + h), color=(0.8, 0.8, 0.8), width=0.5)

    def answer_key(self, rows: list[tuple[int, str, str]], title="Cevap Anahtarı", kitap: list[tuple[str, str]] = ()):
        self.new_page(divider=False)
        p = self.page
        self.text(p, (M, M + 18), title, 14, True)
        y = M + 40
        # kompakt tablo: 5 sütun
        cols = 5
        cw = (A4.width - 2 * M) / cols
        for i, (n, ans, _) in enumerate(rows):
            c, r = i % cols, i // cols
            self.text(p, (M + c * cw, y + r * 16), f"{n}.  {ans or '?'}", 11, bool(ans))
        y += ((len(rows) - 1) // cols + 1) * 16 + (24 if rows else 0)
        if kitap:                              # kitap sorularının cevapları (Claude çözdü, ikinci uzman denetledi)
            self.text(p, (M, y), "Kitaplardan Ek Sorular", 10, True)
            y += 15
            for ref, ans in kitap:
                self.text(p, (M, y), f"{ans or '?'}   {ref}", 10, bool(ans))
                y += 14
            y += 12
        if not rows:
            return
        self.text(p, (M, y), "Kaynaklar", 10, True)
        y += 14
        for n, _, src in rows:
            if y > A4.height - M - 10:
                self.new_page(divider=False)
                p = self.page
                y = M + 20
            self.text(p, (M, y), f"{n}. {src}", 7.5, False, (0.3, 0.3, 0.3))
            y += 10.5

    def ref_list(self, refs: list[dict], title="Kitaplardan Ek Sorular"):
        """Kitaptan çözülecek sorular: adres (kitap, sayfa, soru no) ve PDF'i öğretmen kitaplığında olanların
        kırpılmış soru görseli (kitap, sayfa, soru alanları; kırpılamazsa sayfanın tamamı)."""
        from . import kitaplik
        self.new_page(divider=False)
        p = self.page
        self.text(p, (M, M + 18), title, 14, True)
        self.text(p, (M, M + 34), "Soruları burada ya da kitabında çöz: 8A / 8B = Fenomen 8. Sınıf Matematik A / B, "
                  "Ankara = Ankara Güçlendiren; diğerlerinde s. = PDF sayfası.", 9, False, (0.35, 0.35, 0.35))
        y, last = M + 56, None
        for r in refs:
            img, h, tam = None, 0, False
            if r.get("kitap") and r.get("sayfa") and r.get("soru"):
                try:
                    img = kitaplik.soru_png(r["kitap"], int(r["sayfa"]), int(r["soru"]))
                    if not img:                # soru ayrılamadı: sayfanın tamamı basılır
                        img, tam = kitaplik.sayfa_png(r["kitap"], int(r["sayfa"]), dpi=150), True
                except Exception:  # noqa: BLE001
                    img = None
            if img:
                pix = pymupdf.Pixmap(str(img))
                w = min(A4.width - 2 * M - 22, pix.width * 72 / 150)      # kırpım 150 dpi
                h = min(pix.height * w / pix.width, A4.height - 2 * M - 60)
                w = pix.width * h / pix.height
            if y + 26 + h > A4.height - M:     # adres ve görseli aynı sayfada kalsın
                self.new_page(divider=False)
                p, y = self.page, M + 20
            if r.get("group") and r["group"] != last:
                y += 6
                self.text(p, (M, y), self.fit(r["group"], 10.5, A4.width - 2 * M, True), 10.5, True)
                y, last = y + 15, r["group"]
            role = ROLE_TITLES.get(r.get("role", ""), "")
            p.draw_rect(pymupdf.Rect(M + 8, y - 8, M + 16, y), color=(0.4, 0.4, 0.4), width=0.7)
            ref = r.get("ref", "")
            self.text(p, (M + 22, y), self.fit(ref, 10, A4.width - 2 * M - 22, True), 10, True)
            line = role + (f" · Sayfanın tamamı: yalnızca {r['soru']}. soruyu çöz." if tam else "")                        # "why" yazılmaz: öğretmen notudur, cevabı ya da çözüm yolunu ele verebilir
            if len(ref) > 18:                  # uzun kitaplık adresi: açıklama alt satıra
                y += 12
                self.text(p, (M + 22, y), self.fit(line, 9, A4.width - 2 * M - 22), 9, False, (0.3, 0.3, 0.3))
            else:
                self.text(p, (M + 130, y), self.fit(line, 9, A4.width - 2 * M - 130), 9, False, (0.3, 0.3, 0.3))
            y += 14
            if img:
                rect = pymupdf.Rect(M + 22, y - 4, M + 22 + w, y - 4 + h)
                p.insert_image(rect, filename=str(img))
                p.draw_rect(rect, color=(0.8, 0.8, 0.8), width=0.5)
                y += h + 18

    def save(self, path: Path):
        self.doc.subset_fonts()
        self.doc.save(path, garbage=3, deflate=True)


def source_label(q: dict) -> str:
    b = q["book"]
    head = b["title"] if b.get("private") else f"{b['exam']} {b['subject_name']} {b['kind_name']}"
    parts = [head, f"s.{q['page']} no {q['n']}"]
    if q.get("topic"):
        parts.append(q["topic"][:50])
    if q.get("level"):
        parts.append(q["level"])
    if q.get("osym"):
        parts.append(q["osym"])
    return " · ".join(parts)


def flat(q: dict, src: pymupdf.Document, head_text: str | None = None) -> tuple[dict, pymupdf.Document]:
    """Ortak metinli (Türkçe "pre") soruyu tek parçaya indirir: metin + soru alt alta tek sayfada;
    soru numarasının kutusu da yeni yerine kaydırılır. Tek parçalı soru olduğu gibi döner.
    head_text: metnin başlığı ("34 ve 35. soruları…") çalışma kâğıdındaki yeni numaralarla yeniden yazılır."""
    if not q.get("pre"):
        return q, src
    doc = qbank.stack_parts(q, src)
    page = doc[0]
    pre = q["pre"][0]
    if head_text and pre.get("head"):
        pb, hb = pymupdf.Rect(pre["bbox"]), pymupdf.Rect(pre["head"])
        r = pymupdf.Rect(hb.x0 - pb.x0 - 1, hb.y0 - pb.y0 - 1, hb.x1 - pb.x0 + 1, hb.y1 - pb.y0 + 1)
        page.draw_rect(r, color=None, fill=(1, 1, 1), overlay=True)
        reg, bold = _font_files()
        kw = {"fontname": "B", "fontfile": bold} if bold else {"fontname": "hebo"}
        page.insert_text((r.x0 + 2, r.y1 - (r.height - 9.5) / 2 - 2), head_text, fontsize=9.5, **kw)
    qb = pymupdf.Rect(q["bbox"])
    dy = page.rect.height - qb.height  # soru en altta
    num = q.get("num")
    if num:
        num = [num[0] - qb.x0, num[1] - qb.y0 + dy, num[2] - qb.x0, num[3] - qb.y0 + dy]
    return {**q, "mask": [], "page": 1, "bbox": [0, 0, page.rect.width, page.rect.height], "num": num}, doc


def _shared_key(q: dict):
    pre = q.get("pre")
    return (q["book"]["id"], q.get("shared"), pre[0]["page"]) if pre else None


def _shared_heads(items: list[dict]) -> dict[int, str]:
    """Çalışma kâğıdındaki numarayla ortak metin başlığı: {ilk sorunun no: "2 ve 3. soruları …"}."""
    out, run, number, prev = {}, [], 0, None

    def close():
        if run:
            a, b = run[0], run[-1]
            out[a] = (f"{a}. soruyu" if a == b else f"{a} ve {b}. soruları" if b == a + 1 else f"{a}-{b}. soruları") \
                + " aşağıdaki metne göre cevaplayınız."
    for it in items:
        q = qbank.get_question(it["qid"])
        if not q:
            continue
        number += 1
        k = _shared_key(q)
        if k and k == prev:
            run.append(number)
        else:
            close()
            run = [number] if k else []
        prev = k
    close()
    return out


def build(items: list[dict], title: str, student: str, out_name: str | None = None,
          wrong_images: list[dict] | None = None, show_source: bool = False, group_by_role: bool = True,
          book_refs: list[dict] | None = None) -> Path:
    """items: [{"qid", "role"?, "group"?}] sıralı.  wrong_images: [{"path", "caption"}]
    book_refs: basılı kitapta çözülecek sorular [{"ref", "role", "why", "group"}] — cevap anahtarından önce liste."""
    date = datetime.now().strftime("%d.%m.%Y")
    w = Writer(title, f"{student} · {date}")
    docs: dict[str, pymupdf.Document] = {}

    if wrong_images:
        w.section("Hatırla: Yapamadığın sorular", (0.6, 0.2, 0.2))
        for im in wrong_images:
            try:
                w.image(im["path"], im.get("caption", ""))
            except Exception:  # noqa: BLE001
                pass

    rows, number = [], 0
    last_head = None
    heads = _shared_heads(items)
    prev_shared = None
    for it in items:
        q = qbank.get_question(it["qid"])
        if not q:
            continue
        # aynı ortak metne bağlı art arda sorularda metin yalnızca ilkinde gösterilir
        sk = _shared_key(q)
        if sk and sk == prev_shared:
            q = {**q, "pre": None}
        prev_shared = sk
        role = it.get("role", "")
        title = ROLE_TITLES.get(role, "") if group_by_role else ""
        sub = it.get("group", "")
        head = (title, sub)
        path = q["book"]["path"]
        if path not in docs:
            docs[path] = pymupdf.open(path)
        qq, src = flat(q, docs[path], heads.get(number + 1))
        if (title or sub) and head != last_head:
            _, qh, full = w.layout(qq)
            w.section(title or sub, ROLE_COLORS.get(role, (0.2, 0.2, 0.2)), sub if title else "", (qh + GAP, full))
            last_head = head
        number += 1
        w.question(number, qq, src, show_source)
        # çalışma kâğıdı alıştırmaları açık uçludur: tek harfli cevabı yok
        ans = q.get("answer", "") or ("—" if q["book"].get("kind") in ("calisma_kagidi", "fasikul") else "")
        rows.append((number, ans, source_label(q)))

    if book_refs:
        w.ref_list(book_refs)
    def kitap_cevap(r):
        m = re.search(r"[Cc]evap\s*:?\s*([A-D])\b", r.get("why") or "")     # eski çalışmalarda cevap açıklamadaydı
        return (r.get("answer") or (m.group(1) if m else "")).strip()
    w.answer_key(rows, kitap=[(r.get("ref", ""), kitap_cevap(r)) for r in book_refs or []])
    safe = re.sub(r"[^\w\-çğıöşüÇĞİÖŞÜ ]+", "", out_name or title).strip().replace(" ", "_")[:60] or "calisma"
    out = config.OUTPUT_DIR / f"{datetime.now().strftime('%Y%m%d-%H%M')}_{safe}.pdf"
    w.save(out)
    return out

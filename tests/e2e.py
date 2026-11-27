# E2E: vyplnění faktury (neplátce i plátce DPH), stažení PDF, kontrola obsahu a výpočtů, ukládání v prohlížeči.
import os, re, io
from playwright.sync_api import sync_playwright
from pypdf import PdfReader

B = os.environ.get("BASE", "http://127.0.0.1:8790")
CHROME = os.environ.get("CHROME") or None
SHOTS = os.environ.get("SHOTS", "/tmp/faktury-shots"); os.makedirs(SHOTS, exist_ok=True)
PX = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
results = []
def check(name, cond, info=""):
    results.append((name, bool(cond))); print(("OK   " if cond else "FAIL ") + name + ("" if cond or not info else f"  [{info}]"))

def pdf_text(path):
    return "\n".join(p.extract_text() for p in PdfReader(path).pages)

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"], proxy={"server": PX, "bypass": "127.0.0.1,localhost"} if PX else None)
    ctx = b.new_context(viewport={"width": 1280, "height": 900}, accept_downloads=True)
    pg = ctx.new_page(); errs = []; foreign = []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("request", lambda r: foreign.append(r.url) if not r.url.startswith((B, "https://ucet.specai.cz/kit/", "data:", "https://static.cloudflareinsights.com/", "https://cloudflareinsights.com/")) else None)
    r = pg.goto(B + "/"); pg.wait_for_timeout(800)
    h = r.headers
    check("CSP: skripty jen z vlastní domény (+ analytika Cloudflare)", "script-src 'self' https://static.cloudflareinsights.com;" in h.get("content-security-policy", ""))
    check("nejde vložit do cizí stránky", h.get("x-frame-options") == "DENY")
    check("jedno limetkové tlačítko", pg.locator("button.primary").count() == 1)
    check("navržené číslo faktury RRRRnnn", re.fullmatch(r"20\d{2}001", pg.input_value("#i_number")) is not None, pg.input_value("#i_number"))

    # --- neplátce ---
    fill = {"s_name": "Karel Špecián", "s_ico": "27074358", "s_street": "Žižkova 12", "s_zip": "360 01", "s_city": "Karlovy Vary",
            "s_account": "123456789/0100", "s_email": "kaja@example.cz", "s_register": "Fyzická osoba zapsaná v živnostenském rejstříku.",
            "c_name": "Příliš žluťoučký kůň, s.r.o.", "c_ico": "25596641", "c_street": "Ďáblická 5", "c_zip": "182 00", "c_city": "Praha 8"}
    for k, v in fill.items(): pg.fill("#" + k, v)
    pg.fill("#c_ico", "12345678"); pg.wait_for_timeout(100)
    check("neplatné IČO se zvýrazní", "bad" in (pg.get_attribute("#c_ico", "class") or ""))
    pg.fill("#c_ico", "25596641")
    row = pg.locator("#items tr").first
    row.locator('[data-k="desc"]').fill("Správa sociálních sítí – listopad"); row.locator('[data-k="qty"]').fill("12,5")
    row.locator('[data-k="unit"]').fill("hod"); row.locator('[data-k="price"]').fill("850")
    pg.click("#addItem"); r2 = pg.locator("#items tr").nth(1)
    r2.locator('[data-k="desc"]').fill("Grafika (Canva)"); r2.locator('[data-k="price"]').fill("1499,90")
    pg.wait_for_timeout(200)
    check("neplátce: sloupec DPH skrytý", not pg.locator("th.vatonly").is_visible())
    tot = pg.inner_text("#sum")
    check("neplátce: součet 12,5 × 850 + 1 499,90 = 12 124,90 Kč", "12 124,90 Kč" in tot.replace(" ", " ").replace(" ", " "), tot)
    with pg.expect_download() as dl: pg.click("#download")
    path = os.path.join(SHOTS, "neplatce.pdf"); dl.value.save_as(path)
    t = pdf_text(path).replace(" ", " ").replace(" ", " ")
    check("PDF: název souboru", dl.value.suggested_filename.startswith("Faktura_20") and "Prilis_zlutoucky" in dl.value.suggested_filename, dl.value.suggested_filename)
    check("PDF: české znaky (Příliš žluťoučký kůň, Ďáblická, Špecián)", all(x in t for x in ["Příliš žluťoučký kůň", "Ďáblická", "Špecián", "Žižkova"]))
    check("PDF: „Nejsem plátce DPH.“", "Nejsem plátce DPH." in t)
    check("PDF: titul „Faktura“ (ne daňový doklad)", "daňový doklad" not in t and "Faktura" in t)
    check("PDF: celkem 12 124,90 Kč", "12 124,90 Kč" in t)
    check("PDF: zápis v rejstříku, účet, IČO", "živnostenském rejstříku" in t and "123456789/0100" in t and "IČO: 27074358" in t)
    check("PDF: datum splatnosti a VS", "Datum splatnosti" in t and "Variabilní symbol" in t)
    check("PDF: patička „Vytvořeno pomocí nástroje specai.cz“", "Vytvořeno pomocí nástroje specai.cz" in t)
    annots = [a.get_object() for pg_ in PdfReader(path).pages for a in (pg_.get("/Annots") or [])]
    check("PDF: patička odkazuje na https://specai.cz/", any((a.get("/A") or {}).get("/URI") == "https://specai.cz/" for a in annots))

    # --- plátce DPH ---
    pg.check("#s_vat"); pg.fill("#s_dic", "CZ27074358")
    pg.locator("#items tr").nth(1).locator('[data-k="rate"]').select_option("12")
    pg.wait_for_timeout(200)
    check("plátce: sloupec DPH a DUZP viditelné", pg.locator("th.vatonly").is_visible() and pg.locator("#i_duzp").is_visible())
    tot = pg.inner_text("#sum").replace(" ", " ").replace(" ", " ")
    # 10 625,00 × 21 % = 2 231,25 ; 1 499,90 × 12 % = 179,988 → 179,99 ; celkem 12 124,90 + 2 411,24 = 14 536,14
    check("plátce: DPH 21 % = 2 231,25 Kč", "2 231,25 Kč" in tot, tot)
    check("plátce: DPH 12 % = 179,99 Kč", "179,99 Kč" in tot, tot)
    check("plátce: celkem 14 536,14 Kč", "14 536,14 Kč" in tot, tot)
    pg.fill("#s_dic", ""); pg.click("#download"); pg.wait_for_timeout(200)
    check("plátce bez DIČ: stažení odmítnuto s vysvětlením", "DIČ" in pg.inner_text("#msg"))
    pg.fill("#s_dic", "CZ27074358")
    with pg.expect_download() as dl: pg.click("#download")
    path = os.path.join(SHOTS, "platce.pdf"); dl.value.save_as(path)
    t = pdf_text(path).replace(" ", " ").replace(" ", " ")
    check("PDF plátce: „Faktura – daňový doklad“", "daňový doklad" in t)
    check("PDF plátce: DIČ, DUZP, rekapitulace DPH", "DIČ: CZ27074358" in t and "zdanitelného plnění" in t and "DPH 21 %" in t and "DPH 12 %" in t)
    check("PDF plátce: celkem 14 536,14 Kč", "14 536,14 Kč" in t)
    check("PDF plátce: bez věty o neplátci", "Nejsem plátce" not in t)
    pg.screenshot(path=os.path.join(SHOTS, "01-faktury.png"), full_page=True)

    # --- QR platba ---
    f = "window.__faktury"
    check("QR: číslo účtu → IBAN (19-2000145399/0800)", pg.evaluate(f + ".accountToIban('19-2000145399/0800')") == "CZ6508000000192000145399")
    check("QR: neplatné číslo účtu se odmítne", pg.evaluate(f + ".accountToIban('124/0800')") is None)
    check("QR: kontrola IBAN", pg.evaluate(f + ".ibanOk('CZ65 0800 0000 1920 0014 5399')") and not pg.evaluate(f + ".ibanOk('CZ66 0800 0000 1920 0014 5399')"))
    pg.fill("#s_account", "19-2000145399/0800"); pg.wait_for_timeout(100)
    sp = pg.evaluate(f + ".spayd(1453614)")
    check("QR: text platby (SPAYD) s účtem, částkou, VS, splatností", sp and sp.startswith("SPD*1.0*ACC:CZ6508000000192000145399*AM:14536.14*CC:CZK*X-VS:") and "*DT:" in sp and "*MSG:Faktura " in sp, sp)
    check("QR: v UI je potvrzení", "bude QR platba" in pg.inner_text("#qrNote"))
    with pg.expect_download() as dl: pg.click("#download")
    path = os.path.join(SHOTS, "platce-qr.pdf"); dl.value.save_as(path)
    big = os.path.getsize(path)
    pg.select_option("#i_pay", "Hotově"); pg.wait_for_timeout(100)
    check("QR: při platbě hotově se nepřidá", pg.evaluate(f + ".spayd(1453614)") is None and "jen při úhradě převodem" in pg.inner_text("#qrNote"))
    with pg.expect_download() as dl: pg.click("#download")
    p2 = os.path.join(SHOTS, "platce-hotove.pdf"); dl.value.save_as(p2)
    check("QR: PDF s QR je větší než bez něj (QR je v PDF)", big > os.path.getsize(p2) + 2000, f"{big} vs {os.path.getsize(p2)}")
    pg.select_option("#i_pay", "Převodem")

    # --- uložení v prohlížeči ---
    pg.reload(); pg.wait_for_timeout(800)
    check("údaje dodavatele zůstaly v prohlížeči", pg.input_value("#s_name") == "Karel Špecián" and pg.is_checked("#s_vat"))
    check("odběratel se neukládá (nová faktura je čistá)", pg.input_value("#c_name") == "")
    check("další číslo faktury se zvýšilo", pg.input_value("#i_number").endswith("002"), pg.input_value("#i_number"))
    pg.click("#forget"); pg.wait_for_timeout(200); pg.reload(); pg.wait_for_timeout(500)
    check("„Smazat moje uložené údaje“ opravdu smaže", pg.input_value("#s_name") == "" and pg.evaluate("localStorage.getItem('specai.faktury.v1')") is None)

    check("reklama: odkaz Kontaktovat na specai.cz", pg.locator('a[href="https://specai.cz/#kontakt"]').count() >= 1)
    check("žádné požadavky na cizí servery (jen vlastní doména, písma SpecAI, analytika Cloudflare)", not foreign, ", ".join(foreign[:3]))
    check("žádné chyby v konzoli", not errs, "; ".join(errs[:3]))
    m = b.new_page(viewport={"width": 390, "height": 844}); m.goto(B + "/"); m.wait_for_timeout(600)
    m.screenshot(path=os.path.join(SHOTS, "02-mobil.png"), full_page=True)
    check("mobil: bez vodorovného posouvání", m.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"))
    b.close()

ok = sum(1 for _, x in results if x); print(f"\n{ok}/{len(results)} OK"); raise SystemExit(0 if ok == len(results) else 1)

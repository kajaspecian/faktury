# faktury.specai.cz – generátor faktur zdarma

Veřejný nástroj SpecAI: vyplníte údaje a stáhnete fakturu v PDF. Pro plátce i neplátce DPH, bez registrace.

- **Žádná data na serveru.** Výpočet i PDF vznikají v prohlížeči (pdfmake 0.2.20, MIT, servírováno z vlastní domény).
  Údaje dodavatele a číslování se ukládají jen do `localStorage` prohlížeče (`specai.faktury.v1`), odběratel se neukládá.
- **Worker** (`src/index.js`) jen servíruje statické soubory s bezpečnostními hlavičkami (CSP `script-src 'self'`, bez rámců).
- Vzhled: manuál SpecAI „Hledáček“, písma z `ucet.specai.cz/kit/v1/`. Faktura v PDF: neutrální, patička „Vytvořeno pomocí nástroje specai.cz“.

## Struktura
```
src/index.html      stránka
src/app.js.txt      logika (výpočty, kontrola IČO, PDF) – .txt kvůli načtení jako text do Workeru
src/index.js        Worker (servíruje soubory, hlavičky, robots.txt, sitemap.xml)
lib/                pdfmake + písmo Roboto (vfs_fonts), licence
tests/              run.sh + e2e.py (33 kontrol: plátce/neplátce, DPH, české znaky v PDF, ukládání, bez cizích požadavků)
```

## Nasazení
| Větev | Worker | Adresa |
|---|---|---|
| `test` | `faktury-test` | https://faktury-test.kajaspecian.workers.dev |
| `main` | `faktury` | https://faktury.specai.cz |

Deploy: `npx wrangler deploy --env test` / `npx wrangler deploy --env=""`.

## Testy
```bash
npm ci
pip install playwright pypdf && python3 -m playwright install chromium
npm test
```

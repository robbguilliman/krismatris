# Drift på egen server (Docker och HTTPS)

> **Är du spelledare utan servervana?** Då behöver du inte den här sidan — ladda i stället ner den färdiga zip-filen under [Releases](https://github.com/robbguilliman/krismatris/releases) och dubbelklicka på `starta.bat` eller `starta-med-spelare.bat` (se [FORSTA-SPELET.md](FORSTA-SPELET.md)). Den här guiden är skriven för en IT-avdelning eller drifttekniker, så du kan helt enkelt skicka länken vidare till dem om ni vill köra appen på en egen server.

Krigsspelsledaren är byggd för att kunna köras både lokalt på en vanlig laptop (`starta.bat`) och på en egen server eller tillfällig molninstans via Docker. Serverdrift passar särskilt bra för kommuner, myndigheter och företag där arbetsplatsens Wi-Fi blockerar enheter från att prata direkt med en lokal laptop (*client isolation*).

---

## 1. Snabbstart med Docker Compose

Skapa en slumpad spelledarkod:

```bash
python -c "import secrets; print(secrets.token_urlsafe(16))"
```

En slumpad kod är viktigare än en lång. En kod som någon har hittat på själv, till exempel ett ord och ett årtal, går att
gissa även om den är lång, och servern nås av fler än de som sitter i rummet. Koden ovan har 22 tecken som datorn har dragit
helt slumpvis.

Skapa en fil som heter `.env` i projektets rot (bredvid `docker-compose.yml`) och klistra in koden:

```dotenv
GM_CODE=klistra-in-den-slumpade-koden-här
KRISMATRIS_AI=av
```

Starta tjänsten:

```bash
docker compose up -d --build
```

Appen svarar nu på `http://127.0.0.1:8000`, men bara på servern själv (hälsokontroll på `/api/health`). Det är
avsiktligt: trafiken är okrypterad tills en HTTPS-proxy står framför appen. Ställ in proxyn enligt avsnitt 2, så når
deltagarna appen på er HTTPS-adress.

Vill ni prova utan proxy i ett slutet nät som ni litar på, ändrar ni portraden i `docker-compose.yml` till `"8000:8000"`.
Då svarar appen på `http://<serverns-adress>:8000` för alla som når servern, och trafiken är okrypterad. Gör aldrig det
på en server som nås från internet.

---

## 2. Automatisk HTTPS bakom reverse proxy (rekommenderas)

När appen nås via **HTTPS** på en egen domän (t.ex. `https://ovning.erorganisation.se`):
- Använder **Bjud in spelare** automatiskt `https://ovning.erorganisation.se` i alla spelarlänkar, läslänkar, sekreterarlänkar och QR-koder.
- Fungerar kopieringsknapparna i alla webbläsare (kräver HTTPS eller localhost).
- Skyddas alla koder i `X-Access-Code` och spelarnas inlämnade texter under överföring.

### Exempel med Caddy (automatiskt Let's Encrypt-certifikat)

1. Låt portraden i `docker-compose.yml` vara `127.0.0.1:8000:8000`, som från början. Då nås appen bara via proxyn.
2. Lägg till `FORWARDED_ALLOW_IPS: "172.16.0.0/12"` under `environment`, så att skyddet mot gissade koder (`CodeGuard`) räknar per deltagare och inte spärrar hela proxyn. Anropen från en proxy på servern kommer in i containern från Dockers eget nät, inte från `127.0.0.1`.
3. Skapa en enkel `Caddyfile`:

```caddy
ovning.erorganisation.se {
    reverse_proxy 127.0.0.1:8000
}
```

Motsvarande fungerar lika enkelt bakom Nginx, Traefik eller en intern lastbalanserare. Appen använder vanliga HTTP/JSON-anrop (inga WebSockets krävs).

---

## 3. Data och säkerhetskopiering

- All data (omgångar, egna mallar och uppladdade kartbilder) sparas i SQLite-databasen i Docker-volymen `/data/wargame.db` (`KRISMATRIS_DATA_DIR=/data`).
- **Enstaka omgångar:** Använd knappen **Säkerhetskopiera omgång** direkt i gränssnittet (under *Inställningar*, *Efterhandsanalys* eller på omgångskortet) och **Återställ säkerhetskopia** på startsidan. Säkerhetskopian innehåller inga åtkomstkoder.
- **Hela servervolymen:** Stäng containern tillfälligt (`docker compose stop`) och säkerhetskopiera volymen `krismatris_data`, eller använd SQLite:s inbyggda online-backup:

```bash
docker compose exec krismatris python -c "import sqlite3; src=sqlite3.connect('/data/wargame.db'); dst=sqlite3.connect('/data/backup.db'); src.backup(dst); dst.close(); src.close()"
```

---

## 4. AI-hjälpen i serverdrift

Som standard sätter `docker-compose.yml` `KRISMATRIS_AI=av`, vilket låser AI-funktionen i hela appen så att **inga externa anrop kan göras**.

Vill ni använda den valfria AI-hjälpen (Anthropic Claude):

```dotenv
GM_CODE=er-spelledarkod
KRISMATRIS_AI=på
ANTHROPIC_API_KEY=sk-ant-...
AI_MONTHLY_BUDGET=50
```

Se [SÄKERHET.md](SÄKERHET.md) och [KOSTNADER.md](KOSTNADER.md) för exakt vad som skickas och hur månadstaket fungerar.

---

## 5. Säkerhetschecklista före skarp övning

- [ ] `GM_CODE` är slumpad med `secrets.token_urlsafe(16)`, inte påhittad.
- [ ] Portraden är `127.0.0.1:8000:8000`, så att appen bara nås via HTTPS-proxyn.
- [ ] Appen nås enbart via HTTPS (inte öppen HTTP på internet).
- [ ] `FORWARDED_ALLOW_IPS` är satt till er reverse proxy (aldrig `*` om port 8000 är direkt exponerad).
- [ ] `HIDE_DOCS=1` är aktivt (satt som standard i `Dockerfile`, stänger av `/docs` och `/openapi.json`).
- [ ] Säkerhetshuvuden (`Content-Security-Policy`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store` på `/api`) sätts automatiskt av backend.
- [ ] Efter avslutad övning: ladda ner slutrapport/säkerhetskopia och rensa känsliga omgångar ur servern om miljön delas mellan grupper.

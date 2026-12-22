# Drift på egen server (Docker och HTTPS)

> **Är du spelledare utan servervana?** Då behöver du inte den här sidan — ladda i stället ner den färdiga zip-filen under [Releases](https://github.com/robbguilliman/krismatris/releases) och dubbelklicka på `starta.bat` eller `starta-med-spelare.bat` (se [FORSTA-SPELET.md](FORSTA-SPELET.md)). Den här guiden är skriven för en IT-avdelning eller drifttekniker, så du kan helt enkelt skicka länken vidare till dem om ni vill köra appen på en egen server.

Krigsspelsledaren är byggd för att kunna köras både lokalt på en vanlig laptop (`starta.bat`) och på en egen server eller tillfällig molninstans via Docker. Serverdrift passar särskilt bra för kommuner, myndigheter och företag där arbetsplatsens Wi-Fi blockerar enheter från att prata direkt med en lokal laptop (*client isolation*).

---

## 1. Snabbstart med Docker Compose

Skapa en fil som heter `.env` i projektets rot (bredvid `docker-compose.yml`):

```dotenv
GM_CODE=byt-ut-till-en-lang-slumpkod-minst-16-tecken
KRISMATRIS_AI=av
```

Starta tjänsten:

```bash
docker compose up -d --build
```

Appen svarar nu på `http://<serverns-adress>:8000` (hälsokontroll på `/api/health`).
Öppna appen i webbläsaren och ange din `GM_CODE` när dialogen frågar — eller gå direkt till `http://<serverns-adress>:8000/#/start/<din-GM_CODE>`.

---

## 2. Automatisk HTTPS bakom reverse proxy (rekommenderas)

När appen nås via **HTTPS** på en egen domän (t.ex. `https://ovning.erorganisation.se`):
- Använder **Bjud in spelare** automatiskt `https://ovning.erorganisation.se` i alla spelarlänkar, läslänkar, sekreterarlänkar och QR-koder.
- Fungerar kopieringsknapparna i alla webbläsare (kräver HTTPS eller localhost).
- Skyddas alla koder i `X-Access-Code` och spelarnas inlämnade texter under överföring.

### Exempel med Caddy (automatiskt Let's Encrypt-certifikat)

1. Ändra portraden i `docker-compose.yml` till `127.0.0.1:8000:8000` så att appen bara nås via proxyn.
2. Lägg till `FORWARDED_ALLOW_IPS: "127.0.0.1"` (eller proxyns Docker-nätverk, t.ex. `"172.16.0.0/12"`) under `environment`, så att skyddet mot gissade koder (`CodeGuard`) räknar per deltagare och inte spärrar hela proxyn.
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

- [ ] `GM_CODE` är unik och minst 16 tecken lång.
- [ ] Appen nås enbart via HTTPS (inte öppen HTTP på internet).
- [ ] `FORWARDED_ALLOW_IPS` är satt till er reverse proxy (aldrig `*` om port 8000 är direkt exponerad).
- [ ] `HIDE_DOCS=1` är aktivt (satt som standard i `Dockerfile`, stänger av `/docs` och `/openapi.json`).
- [ ] Säkerhetshuvuden (`Content-Security-Policy`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store` på `/api`) sätts automatiskt av backend.
- [ ] Efter avslutad övning: ladda ner slutrapport/säkerhetskopia och rensa känsliga omgångar ur servern om miljön delas mellan grupper.

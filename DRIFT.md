# Drift på egen server (Docker och HTTPS)

**Är du spelledare?** Då behöver du inte den här sidan. Ladda ner zip-filen under
[Releases](https://github.com/robbguilliman/krismatris/releases) och dubbelklicka på `starta.bat` eller
`starta-med-spelare.bat`, se [README](README.md#kom-igång). Den här sidan är skriven för den som sköter en server. Skicka
gärna länken vidare dit.

Appen går att köra på en vanlig dator i rummet eller på en egen server med Docker. En server passar när arbetsplatsens
wifi stoppar mobilerna från att nå en dator i samma nät (client isolation).

## 1. Starta med Docker Compose

Skapa en slumpad spelledarkod:

```bash
python -c "import secrets; print(secrets.token_urlsafe(16))"
```

En slumpad kod är viktigare än en lång. En kod som någon har hittat på, till exempel ett ord och ett årtal, går att
gissa även om den är lång, och servern nås av fler än de som sitter i rummet. Koden ovan har 22 tecken som datorn har
dragit helt slumpvis.

Skapa filen `.env` i projektets mapp, bredvid `docker-compose.yml`, och klistra in koden:

```dotenv
GM_CODE=klistra-in-den-slumpade-koden-här
KRISMATRIS_AI=av
```

Starta tjänsten:

```bash
docker compose up -d --build
```

Appen svarar nu på `http://127.0.0.1:8000`, men bara på servern själv. Hälsokontrollen finns på `/api/health`. Det är
avsiktligt: trafiken är okrypterad tills en HTTPS-proxy står framför appen. Ställ in proxyn enligt avsnitt 2, så når
deltagarna appen på er HTTPS-adress.

Vill ni prova utan proxy i ett slutet nät som ni litar på, ändrar ni portraden i `docker-compose.yml` till
`"8000:8000"`. Då svarar appen på `http://<serverns-adress>:8000` för alla som når servern, och trafiken är okrypterad.
Gör aldrig det på en server som nås från internet.

## 2. HTTPS med en proxy framför appen

När appen nås med HTTPS på en egen adress, till exempel `https://ovning.erorganisation.se`:

- använder **Bjud in spelare** den adressen i alla länkar och QR-koder
- fungerar kopieringsknapparna i alla webbläsare, som kräver HTTPS eller localhost
- skyddas koderna och spelarnas texter på vägen.

### Exempel med Caddy

Caddy hämtar ett certifikat från Let's Encrypt av sig själv.

1. Låt portraden i `docker-compose.yml` vara `127.0.0.1:8000:8000`, som från början. Då nås appen bara genom proxyn.
2. Lägg till `FORWARDED_ALLOW_IPS: "172.16.0.0/12"` under `environment`. Då räknar spärren mot gissade koder varje
   deltagare för sig, och spärrar inte hela proxyn. Anropen från en proxy på servern kommer in i containern från Dockers
   eget nät, inte från `127.0.0.1`.
3. Skapa filen `Caddyfile`:

```caddy
ovning.erorganisation.se {
    reverse_proxy 127.0.0.1:8000
}
```

Nginx, Traefik eller en intern lastbalanserare fungerar på samma sätt. Appen använder vanliga HTTP-anrop, inga
websockets.

## 3. Data och säkerhetskopior

Omgångar, egna mallar och uppladdade kartbilder sparas i databasen `/data/wargame.db`, i Docker-volymen
`krismatris_data`. Docker sätter projektets namn först, till exempel `krismatris_krismatris_data`. `docker volume ls`
visar det riktiga namnet.

En enstaka omgång sparar spelledaren själv i appen, se [Visa och spara](SPELGUIDE.md#visa-och-spara). För hela servern:
stäng containern med `docker compose stop` och kopiera volymen, eller ta en kopia medan appen är igång:

```bash
docker compose exec krismatris python -c "import sqlite3; src=sqlite3.connect('/data/wargame.db'); dst=sqlite3.connect('/data/backup.db'); src.backup(dst); dst.close(); src.close()"
```

## 4. AI-hjälpen

`docker-compose.yml` sätter `KRISMATRIS_AI=av` om inget annat anges. Då är AI:n låst i hela appen, och inga anrop till
Anthropic kan göras.

Vill ni använda AI-hjälpen skriver ni så här i `.env`:

```dotenv
GM_CODE=er-spelledarkod
KRISMATRIS_AI=på
ANTHROPIC_API_KEY=sk-ant-...
AI_MONTHLY_BUDGET=50
```

Vad som skickas står i [SÄKERHET.md](SÄKERHET.md), och vad det kostar i [KOSTNADER.md](KOSTNADER.md).

## 5. Före en skarp övning

- [ ] `GM_CODE` är slumpad med `secrets.token_urlsafe(16)`, inte påhittad.
- [ ] Portraden är `127.0.0.1:8000:8000`, så att appen bara nås genom HTTPS-proxyn.
- [ ] Appen nås bara med HTTPS, aldrig med öppen HTTP från internet.
- [ ] `FORWARDED_ALLOW_IPS` pekar på er proxy. Aldrig `*` om port 8000 nås direkt.
- [ ] `HIDE_DOCS=1` gäller. Det är förvalt i `Dockerfile` och stänger av `/docs` och `/openapi.json`.
- [ ] Säkerhetshuvudena (`Content-Security-Policy`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer` och
      `Cache-Control: no-store` på `/api`) sätts av backend, ni behöver inte göra något.
- [ ] Efter övningen: spara analysen och säkerhetskopian, och ta bort känsliga omgångar om servern delas mellan grupper.

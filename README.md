# Freesbee – pubblicazione automatica su Instagram

Claude prepara ogni giorno 3 post (reel e caroselli) e li mette in `queue/`.
GitHub Actions controlla la coda ogni ora e pubblica su @freesbeeit quelli
il cui orario (`publish_after`) è arrivato. Usa l'API Instagram con Facebook Login
(pagina Facebook Freesbee collegata) e un token di Pagina che non scade.

## Setup (una volta sola)

1. **Repository pubblico.** Crea su GitHub un repository **pubblico** (es.
   `freesbee-autopost`) e carica questi file. Deve essere pubblico perché
   Instagram scarica immagini e video da un indirizzo raggiungibile da tutti.
2. **Secrets** (Settings → Secrets and variables → Actions → New repository secret):
   - `IG_ACCESS_TOKEN` – il token della Pagina Facebook Freesbee (senza scadenza)
   - `IG_USER_ID` – l'ID dell'account Instagram @freesbeeit (instagram_business_account)
3. **Prova.** Actions → "Pubblica su Instagram" → Run workflow. Con la coda
   vuota deve scrivere "Nessun post da pubblicare adesso".

Variabili facoltative (scheda *Variables*): `AI_LABEL` (`true` di default:
segna i post come generati con l'IA) e `MEDIA_BASE_URL` (per servire i file da
un altro indirizzo, es. GitHub Pages).

## Formato di un post

```
queue/2026-12-10_0800_perche-si-vota-di-domenica/
  post.json
  01.jpg  02.jpg  ...        (carosello: da 2 a 10 JPEG, 1080×1350)
  video.mp4  cover.jpg       (reel: MP4 H.264 9:16, copertina facoltativa)
```

```json
{
  "type": "carousel",
  "caption": "Testo del post… #freesbee",
  "media": ["01.jpg", "02.jpg", "03.jpg"],
  "publish_after": "2026-12-10T08:00:00+01:00"
}
```

Dopo la pubblicazione la cartella va in `published/` con `published.json` (link
al post). Se fallisce 3 volte va in `failed/` con il motivo, e la coda prosegue.

## Come si generano i post

- **Caroselli**: `python generator/render.py spec.json --preview anteprima.jpg` (slide disegnate, formato in cima a `generator/render.py`).
- **Reel**: stile cinema (foto vere in bianco e nero, parole a tempo di voce, tagli e transizioni):
  stesso comando, con uno spec a `"scenes"` (formato in cima a `generator/cinema.py`, regole in `EDITORIALE.md`).
  Foto libere con `python generator/foto.py cerca "…"` / `prendi`. Servono in più:
  `pip install "rembg[cpu]" kokoro-onnx soundfile --break-system-packages`.

## Note

- I workflow programmati di GitHub possono partire con qualche minuto di ritardo.
- Instagram ha un limite di post via API ogni 24 ore (si controlla con
  `/<IG_ID>/content_publishing_limit`): con 3 al giorno siamo lontanissimi.
- Test in locale: `python -m unittest tests/test_publish.py`

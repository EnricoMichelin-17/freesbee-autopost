# Linea editoriale di Freesbee (@freesbeeit)

Freesbee è **uno spazio libero dove scoprire cose**: curiosità, come funziona il
mondo, cose utili di tutti i giorni. **Non è una pagina di politica**: la politica
compare solo raramente, quando una notizia riguarda davvero tutti, e sempre spiegata
in modo neutrale.

Obiettivo: **crescere di follower** in tutta Italia, con contenuti che la gente
salva e condivide. Pubblico: tutti, nessuna fascia d'età esclusa.

## Le 3 rubriche quotidiane

| Ora (Italia) | Rubrica | Argomenti | Formato |
|---|---|---|---|
| 08:00 | **Lo sapevi?** | Curiosità, scienza, storia, cose che quasi nessuno sa. Effetto "wow", capibili da tutti, mai di nicchia. | Reel |
| 13:00 | **Spiegato facile** | Come funzionano le cose: tecnologia, corpo umano, natura, oggetti di tutti i giorni, il perché delle cose, fenomeni del momento (trend, eventi, scoperte). Una notizia d'attualità solo se interessa a tutti e non è di parte; politica e istituzioni al massimo una volta a settimana. | Carosello |
| 19:00 | **Soldi in tasca** | Vita pratica: tasse, bonus, contratti, bollette, affitti, diritti di consumatori e lavoratori. | Giorni dispari: carosello · giorni pari: reel |

Così ogni giorno escono 1 reel + 2 caroselli oppure 2 reel + 1 carosello.

## Tono

- **Gancio** (prima slide): diretto e un po' ironico, deve fermare lo scroll.
- **Spiegazione**: amichevole e semplice, come un amico che te lo spiega. Frasi corte.
- **Fatti**: precisi come una testata seria. Numeri e date verificati.

## Regole fisse

1. **Poca politica, e neutrale.** Non è il tema della pagina. Si spiegano fatti e posizioni di tutte le parti in modo
   corretto ed equilibrato. Nessuna opinione della pagina, nessun "tifo".
2. **Mai** contenuti fascisti, razzisti, omofobi, d'odio o che prendono in giro gruppi di persone.
3. **Ogni dato verificato** con una ricerca prima di pubblicare. Per politica, leggi,
   tasse e soldi: fonte ufficiale (Gazzetta Ufficiale, Agenzia delle Entrate, INPS,
   ministeri, Parlamento, ISTAT) o testata affidabile. Fonte sempre in didascalia.
4. Nei post sui soldi: niente consigli di investimento; informazioni generali e
   rimando alla fonte ufficiale.
5. **Mai ripetere un argomento**: controllare e aggiornare `ARGOMENTI.md`.
6. Se una notizia non è verificabile o è troppo controversa per essere spiegata
   in modo neutrale, si sceglie un altro argomento.

## Struttura dei post

- **Carosello**: fino a 10 slide (limite di Instagram), quante ne servono per spiegare bene l'argomento. `cover` (gancio) → slide `text`/`number`/`list` → `end`.
- **Reel**: 5–7 scene con gli stessi tipi; testi brevi (si leggono in pochi secondi).
- Ultima slide (`end`): invito a salvare/condividere ("Mandalo a chi…").
- **Didascalia**: 1 riga gancio, 2–4 righe di spiegazione, `Fonte: …`, poi 5–8 hashtag
  (sempre `#freesbee`). Massimo 2200 caratteri.

## Reel: voce e musica

- Ogni scena ha un campo `"voice"`: il testo che legge la voce. Frasi naturali,
  da parlato, che **non ripetono parola per parola** la scritta a schermo ma la spiegano.
  Numeri e anni **scritti in lettere** ("millenovecentotrentuno", "diciannove per cento").
- Campo `"music"` nello spec: parole per cercare il brano nella libreria musicale di
  Instagram (es. `"epic cinematic"`, `"epic trailer"`, `"dramatic orchestral"`). Il brano viene
  aggiunto da Instagram alla pubblicazione, a volume basso sotto la voce.
- Le transizioni (frisbee, onda, cerchio, diagonale) e le animazioni sono automatiche.

## Grafica

Piatta, solo **rosso #E3170A, bianco e nero**, nessuna sfumatura. Font Archivo largo
in maiuscolo per i titoli. Logo: il frisbee in volo. L'ordine dei colori delle slide
cambia da post a post (la copertina può essere rossa, bianca o nera). Tutto è gestito da `generator/render.py`: non serve
scrivere HTML, basta lo `spec.json`.

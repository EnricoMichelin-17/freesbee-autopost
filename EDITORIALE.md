# Linea editoriale di Freesbee (@freesbeeit)

Freesbee è **uno spazio libero dove scoprire cose**: curiosità, come funziona il
mondo, cose utili di tutti i giorni. **Non è una pagina di politica**: la politica
compare solo raramente, quando una notizia riguarda davvero tutti, e sempre spiegata
in modo neutrale.

Obiettivo: **crescere di follower** in tutta Italia, con contenuti che la gente
salva e condivide. Pubblico: tutti, nessuna fascia d'età esclusa.

## Programmazione: 2 reel + 1 carosello al giorno

I reel arrivano a chi non segue ancora la pagina; i caroselli si fanno salvare.
Su Instagram contano soprattutto: tempo di visione (meglio reel brevi che si riguardano),
**invii in privato** (pesano più dei like), like e salvataggi in proporzione a chi vede.

| Ora (Italia) | Rubrica | Argomenti | Formato |
|---|---|---|---|
| 08:00 | **Lo sapevi?** | Una curiosità con effetto "wow": scienza, storia, natura, cose che quasi nessuno sa. Capibile da tutti, mai di nicchia. | Reel 25–40 s (7–10 scene, stile cinema) |
| 13:00 | **Spiegato facile** | Come funzionano le cose: tecnologia, corpo umano, natura, oggetti di tutti i giorni, il perché delle cose, scoperte e fenomeni del momento. | Carosello 10 slide (il massimo) |
| 19:00 | **Tema del giorno** (sotto) | Cambia ogni giorno, così la gente sa cosa aspettarsi. | Reel 40–60 s (10–15 scene, stile cinema) |

Tema delle 19:00 (giorno della settimana, fuso Europe/Rome):

| Giorno | Rubrica | Contenuto |
|---|---|---|
| Lunedì | **Italia che non conosci** | Curiosità su città, paesi, regioni, dialetti, cibi, primati italiani (la gente tagga i compaesani). |
| Martedì | **Soldi in tasca** | Bonus, diritti di consumatori e lavoratori, bollette, trucchi per risparmiare. Niente consigli d'investimento. |
| Mercoledì | **Il corpo umano** | Curiosità sul corpo e la mente. Mai consigli medici o diete. |
| Giovedì | **Tech e internet** | Come funzionano app, smartphone, internet, IA; trucchi utili. |
| Venerdì | **Vero o falso?** | Un mito comune sfatato (o confermato) con le prove. |
| Sabato | **Storie assurde ma vere** | Episodi storici o di cronaca curiosa incredibili ma documentati. |
| Domenica | **Quiz** | "Indovina prima della fine": domanda, indizi, risposta nell'ultima scena. |

Puntate numerate per rubrica (es. "Italia che non conosci #4"): contare le puntate già
uscite in `ARGOMENTI.md`.

## Tono

- **Gancio** (prima slide/scena): diretto e un po' ironico, deve fermare lo scroll entro il primo secondo.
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

- **Carosello**: fino a 10 slide (limite di Instagram), quante ne servono per spiegare bene l'argomento. Dal 28/12 in **stile cinema** come i reel (sezione «Caroselli in stile cinema» sotto): copertina (gancio) → slide che spiegano passo per passo → slide `end`.
- **Reel**: in **stile cinema** (sezione sotto): una foto vera per scena, la voce spiega e le parole compaiono a tempo.

### Spiegare davvero, non in 3 secondi

Ogni post deve far capire la cosa a chi non ne sa niente, anche se viene più lungo:
- racconta **il perché e il come**, non solo il fatto: contesto → meccanismo passo per passo →
  un esempio concreto o un numero che colpisce → cosa cambia per chi guarda;
- la **figura animata** è il centro della spiegazione: la voce la commenta mentre si muove
  (scena più lunga, 6–12 secondi), e se il meccanismo ha più fasi si possono usare 2 figure;
- **reel corti** (deciso da Enrico il 18/12): chi non segue ancora la pagina molla dopo pochi secondi,
  quindi nei reel si tiene solo il cuore della spiegazione, al massimo 40 s per "Lo sapevi?" e 60 s
  per il tema delle 19 (il generatore avvisa se si sfora). Gli approfondimenti vanno nel carosello
  delle 13, che è fatto per essere salvato (fino a 10 slide).
- Ultima slide (`end`): invito a **mandarlo a qualcuno** ("Mandalo a chi pensa di sapere tutto", "Taggane uno di Napoli"): gli invii sono il segnale che porta più persone nuove.
- **Didascalia**: 1 riga gancio, 2–4 righe di spiegazione, `Fonte: …`, poi 5–8 hashtag
  (sempre `#freesbee`). Massimo 2200 caratteri.

## Oggetti e schemi che aiutano a capire

*(Dal 28/12 queste sezioni, fino a «Testi a schermo», valgono solo per i vecchi post disegnati: reel e caroselli seguono lo stile cinema, sezioni «Reel in stile cinema» e «Caroselli: foto + pannelli geometrici».)*

Ogni post deve **mostrare**, non solo scrivere. In ogni carosello e in ogni reel:
- almeno **metà delle slide** ha un oggetto illustrato (`"icon"`: satellite, heart, coin, clock,
  globe, phone, brain, pin, people, chart-up… elenco in `generator/visuals.py`), scelto perché
  aiuta a capire quella slide (non decorativo a caso);
- almeno **uno schema** quando l'argomento lo permette:
  - `compare` → confronto A contro B (prima/dopo, Italia/estero, mito/realtà);
  - `bars` → numeri da confrontare (2–5 barre che crescono);
  - `steps` → un processo in 2–4 passi con icone e frecce;
  - `timeline` → date in ordine (2–5);
  - `ratio` → "3 italiani su 10" con le figurine che si accendono.
Nei reel icone e schemi sono animati (il cuore batte, il satellite orbita, le barre crescono);
nei caroselli appaiono completi.

## Figura animata su misura (in ogni post)

Ogni post (reel e carosello) ha **almeno una slide `figure`** nel punto in cui si spiega
come funziona la cosa: un disegno fatto apposta per quel post, non un'icona generica.

- **L'oggetto è la spiegazione.** Disegna una cosa vera e riconoscibile il cui movimento *è* il
  concetto: il motore con il pistone che sale e scende, la diga con l'acqua che fa girare la
  turbina, il cuore con le valvole che si aprono, il bancomat che conta le banconote, l'orbita
  vista dall'alto. Niente scatole con frecce e scritte: se serve una parola, al massimo una
  piccola etichetta dentro la figura (es. la fase "1 · SCOPPIO" che cambia).
- **Ricco di parti piccole e precise**: viti come puntini, tacche su un righello, nervature,
  maniglie, giunti, ombra morbida sotto l'oggetto. Pieni, non fil di ferro: ogni parte è
  riempita e copre quelle dietro (si disegna dal fondo verso il davanti).
- **Ombre a toni**: facce in `{B}`, `{L}`, `{M}` con contorni `{I}` spessi 6–10; **una sola parte
  in `{A}`**, quella da guardare. Prospettiva frontale, in sezione o isometrica (30°), come rende
  più chiaro il meccanismo.
- **Colori veri nelle figure animate** (deciso da Enrico): nei disegni che spiegano si possono usare
  altri colori oltre a rosso/bianco/nero, quando aiutano a capire. Segnaposto: `{BLU}` acqua,
  `{AZZURRO}` cielo e ghiaccio, `{VERDE}` piante, `{GIALLO}` luce e sole, `{ARANCIO}` fuoco e calore,
  `{MARRONE}` legno e terra, `{GRIGIO}` metallo, `{PELLE}` pelle, `{VIOLA}`, `{ROSA}`; versione chiara
  con `_C` (`{BLU_C}`) per ombre e riflessi. Toni piatti, sempre con contorno `{I}`, 2–4 colori
  per figura. **Usali sempre quando l'oggetto ha un colore vero** (cielo, acqua, piante, luce,
  metallo, legno, pelle): i disegni diventano più vivi e si capiscono prima. Anche alcune icone
  hanno già il loro colore (sole e lampadina gialli, albero verde, goccia azzurra, fuoco arancio…).
  Titoli, sfondi, sottotitoli e logo restano solo rosso/bianco/nero.
- **Movimento calmo e vero**: cicli che si ripetono (2–4 s), ease-in-out, parti collegate che si
  muovono insieme (per bielle, leve e ingranaggi calcola i valori con Python e usa `<animate>` con
  `keyTimes`). I numeri e il ritmo devono essere veri.
- **Formato** (dettagli in cima a `generator/visuals.py`): `{"kind": "figure", "title", "highlight",
  "caption", "viewBox", "still", "svg", "voice"}`. Solo SVG e CSS, colori solo con i segnaposto.
  Nei caroselli `"still"` è l'istante (ms) più chiaro da fotografare.
- **Controllo**: guarda l'anteprima e, nei reel, 3–4 fotogrammi della scena della figura: niente
  parti che si compenetrano, nulla fuori area, la didascalia non tocca il disegno.

## Copertina (decisa da Enrico il 18/12)

La copertina decide se uno si ferma: deve far venire voglia di sapere, non solo dire l'argomento.
Il generatore la impagina da solo **in modo diverso per ogni rubrica**, così nella griglia del
profilo i post non sembrano tutti uguali:
- **Vero o falso?** → la figura in grande con il timbro "VERO O FALSO?" appoggiato sopra, e sotto
  l'affermazione da verificare (il titolo è la domanda, mai la risposta); senza figura, solo il timbro grande;
- **Quiz** → punto interrogativo gigante e la domanda;
- copertina con `"number"` (es. `"number": "200 €"`, adatto a **Soldi in tasca**) → cifra enorme;
- **tutte le altre** → **la figura animata del post in grande**, con il titolo sotto. Per questo la
  figura va disegnata pensando che sia anche la copertina: la cosa più strana o più bella del post,
  riconoscibile anche in piccolo. `"art": "icon"` nella copertina per usare l'icona invece della figura.
- La copertina può avere **una figura tutta sua**: `"figure": {"viewBox", "still", "svg"}` dentro la slide
  `cover` (es. la Muraglia che si disegna sui monti), se no usa la prima figura del post.
- Titolo della copertina: **massimo 6–7 parole**, una domanda o un'affermazione che sorprende.
  Niente `"subtitle"`: l'etichetta della rubrica è già in alto.

## Si deve VEDERE la cosa (deciso da Enrico il 18/12: "voglio animazioni")

Se il post parla di una cosa, **quella cosa si vede, disegnata e animata**: un post sulla Muraglia
mostra la Muraglia sui monti, uno sulle renne mostra la renna, uno sul GPS i satelliti in orbita.
- Nei reel **almeno metà delle scene sono figure animate su misura** (`figure`), non testo con
  un'icona ferma (regola dei vecchi post disegnati: dal 24/12 per i reel e dal 28/12 per i caroselli valgono le foto in stile cinema). Ogni figura mostra un pezzo diverso della
  spiegazione (il posto, la misura, il confronto, il perché), mai la stessa due volte.
- Le scene `number` e `text` diventano figure quando si può: "400 km d'altezza" = la Stazione spaziale
  che orbita sopra la Terra con la freccia dei 400 km, non solo il numero grande.
- Paesaggi e scene con un fondo (cielo, prato, spazio) vanno dentro una **cornice arrotondata** con
  contorno `{I}`, mai tagliati di netto ai bordi.
- Movimento sempre: cose che si disegnano, girano, orbitano, cambiano colore, lenti che cercano.

## Testi a schermo

- **Mai lo stesso testo due volte nello stesso momento.** Nei reel la voce è già scritta nei
  sottotitoli grandi: il titolo della scena è breve (2–5 parole) e dice una cosa diversa, non
  la frase letta. In copertina non ci sono sottotitoli (il titolo è già il gancio). Nei reel la
  didascalia sotto la figura (`"caption"`) non si vede: serve solo nei caroselli.
- **Poche parole, grandi.** Didascalie delle figure e testi negli schemi: al massimo ~8 parole.
  Se serve dire di più, una slide in più.
- **Ordine delle scene vario**: non sempre copertina → testo → confronto → figura → … Ogni post
  parte in modo diverso dal precedente (per esempio subito con la figura, con un numero, con un
  confronto) e usa almeno un tipo di scena diverso da quelli del post precedente della stessa ora.
- Prima di generare, controlla la grafica con `python generator/anteprima.py spec.json anteprima.jpg`
  (pochi secondi, senza voce): copertina e un fotogramma di ogni scena.

## Reel in stile cinema (deciso da Enrico il 24/12)

Tutti i reel (08:00 e 19:00) sono fatti così, sul modello dei reel "di montaggio" che girano su
Instagram: **foto vere**, **parole giganti che compaiono a tempo con la voce**, accenti rossi, tagli e
transizioni veloci. Niente più slide con figure disegnate.

**Stesso stile in tutti i format** (deciso da Enrico il 28/12: "deve essere armonioso il tutto, questo va
fatto in tutti i format della pagina"): reel e caroselli usano le stesse **foto nei loro colori** (bianco e
nero solo con `"tone": "bn"`), gli stessi **pannelli pieni bianchi, neri e rossi** e le stesse **forme
fluide e geometriche** (bordi ondulati, tagli diagonali, macchie irregolari, fasce diagonali, anelli,
puntini). Nei reel il generatore alterna da solo le impaginazioni delle scene: `full` (foto a tutto
schermo con fascia diagonale e anello), `split` (foto sopra con bordo ondulato, parole sul pannello
sotto), `blob` (foto dentro una macchia fluida), `cutout` (soggetto scontornato su macchia rossa).
La prima scena è sempre `full` (copertina); per sceglierne una: `"layout"` nella scena. Armonia prima di
tutto: poche forme per scena, colori dei pannelli alternati, mai due uguali di fila.
Formato dello spec in cima a `generator/cinema.py`; si genera sempre con `python generator/render.py spec.json --preview …`.

**Foto**
- Una foto per scena (la stessa foto si può riusare con un'inquadratura diversa, `"focus"`).
  La foto deve **mostrare la cosa di cui parla la voce in quel momento**.
- Solo foto con **licenza libera**: pubblico dominio, CC0 o CC BY/BY-SA con il credito. Si cercano e
  si scaricano con `python generator/foto.py cerca "…"` e `python generator/foto.py prendi <codice> <cartella>/foto/nome.jpg`
  (NASA = sempre pubblico dominio; Library of Congress = lo strumento rifiuta da solo le foto senza
  "no known restrictions"; Wikimedia Commons quando risponde). Mai foto prese da siti qualsiasi, giornali,
  Google Immagini, Instagram o stock a pagamento.
- **Niente foto di persone riconoscibili**, nemmeno famose: si mostrano cose, luoghi, natura, spazio,
  oggetti, mani al lavoro, folle viste da lontano, scene storiche senza volti in primo piano.
- Scegli argomenti per cui esistono **belle foto vere** (spazio, storia, natura, città, invenzioni,
  oggetti d'epoca). Se per un argomento non trovi almeno 4–5 foto libere e adatte, cambia argomento.
- Foto grandi (almeno ~1500 px sul lato corto per `"full"`). Lo strumento avvisa se è piccola.
- `"look": "full"` = foto a tutto schermo con zoom lento e tagli interni (per paesaggi, superfici,
  scene ampie); `"look": "cutout"` = soggetto scontornato su un **cerchio rosso** (per un oggetto solo
  su sfondo pulito: un razzo, la Luna, una moka, un animale). Almeno 2 scene `cutout` per reel, se ci sono
  soggetti adatti. Controlla nei fotogrammi che lo scontorno sia pulito, se no usa `"full"`.

**Parole a schermo**
- Le parole sono **la voce stessa**: escono a gruppi di 1–3 mentre vengono dette. Nella voce si
  mette tra asterischi **una parola chiave per frase** (`"Tre astronauti partono verso la *Luna*."`):
  esce gigante, lettera per lettera; la prima di ogni scena su riquadro rosso (nero sui `cutout`).
  Scegli la parola che conta davvero (il numero, la cosa, la sorpresa), mai un articolo o un verbo vuoto.
- Il generatore rimpicciolisce da solo le parole che non ci stanno, ma tieni le parole chiave
  **corte** (meglio "colori" che "contemporaneamente").
- `"words": "low"` quando il soggetto della foto è al centro (es. la Terra che sorge), così le parole
  non lo coprono; nei `cutout` le parole vanno da sole sopra il soggetto. Nella prima scena `"low"`
  sposta in basso anche il titolo della copertina.
- **Copertina**: `"title"` dello spec (massimo 6–7 parole, con `"highlight"` sulla parola che incuriosisce),
  scritto grande sulla prima foto. La prima foto deve essere la più bella e strana del post.

**Ritmo, tagli e transizioni** (automatici)
- Tra una scena e l'altra il generatore alterna da solo: frustata orizzontale e verticale, zoom
  attraverso l'immagine, striscia rossa in diagonale, glitch, otturatore a bande nere, più una scia di
  luce rossa. Per sceglierne una: `"transition"` nella scena.
- Dentro la scena: salti di inquadratura (tagli) ogni ~1,7 s a tempo con la voce, camera "a mano",
  scossa quando arriva la parola grande, barra di avanzamento rossa in alto.
- **Struttura**: scena 1 = gancio (frase corta che crea curiosità) → contesto → il fatto/meccanismo in
  2–5 scene → il dettaglio che sorprende → ultima scena con invito a **mandarlo a qualcuno**.
- **Controllo**: estrai con ffmpeg un fotogramma ogni mezzo secondo e guardali in un mosaico: nessuna
  parola tagliata o fuori schermo, parole leggibili sulla foto, soggetto non coperto, scontorni puliti.
- **Didascalia**: crediti delle foto in fondo (es. "Foto: NASA (pubblico dominio)").

## Caroselli: foto + pannelli geometrici (deciso da Enrico il 28/12)

I caroselli delle 13:00 uniscono **foto vere** (a colori o come sono nell'originale, non forzate in bianco e
nero) e **pannelli pieni bianchi, neri e rossi** con **geometrie dinamiche** che danno vita al post (Enrico:
"pannelli diagonali, forme non del tutto regolari, dinamiche, fluide"): bordi ondulati e tagli in diagonale,
foto dentro una macchia fluida o un cerchio, macchie irregolari, schegge triangolari, fasce diagonali,
anelli, griglie di puntini, strisce oblique, cornici sfalsate. Le forme cambiano da sola a ogni post e a ogni slide.
Titoli in maiuscolo con la parola chiave su riquadro rosso (nero sui pannelli rossi), barra di avanzamento
in alto e numero della slide in basso. Il generatore alterna da solo impaginazioni e colori dei pannelli
(copertina diversa dai 2 post prima, mai due slide uguali di fila).
Esempio: lo spec del carosello `2026-12-28_1300_come-funziona-l-ascensore` (in `queue/` o `published/`).
Formato dello spec in cima a `generator/cinema_carosello.py` (`"type": "carousel", "style": "cinema"`);
si genera sempre con `python generator/render.py spec.json --preview …`.

- **Foto**: stesse regole dei reel (licenza libera, niente persone riconoscibili, foto grandi, crediti
  in didascalia), scaricate con `generator/foto.py`. Servono 5–7 foto diverse per 10 slide (la stessa
  foto si può riusare con un `"focus"` diverso). Ritaglia prima bordi di negativo, margini delle stampe
  e scritte delle cartoline. `"tone": "bn"` (nello spec o nella slide) solo se serve il bianco e nero.
- **Prima slide = copertina**: `"title"` e `"highlight"` dello spec (massimo 6–7 parole) sulla foto più
  bella e strana del post, con «SCORRI →».
- **Slide che spiegano**: `"title"` (massimo ~6 parole, con `"highlight"`), `"text"` (1–2 frasi brevi,
  massimo ~25 parole) e, quando c'è un numero che colpisce, `"number"` (cifra gigante). Impaginazione
  automatica (`split`, `circle`, `card`, `splittop`, `number`); per sceglierla: `"layout"`. La foto deve
  mostrare la cosa di cui parla la slide.
- **Ultima slide** `"kind": "end"`: invito a mandarlo a qualcuno + «SEGUI @FREESBEEIT» (automatico).
- **Controllo**: il generatore avvisa con `[attenzione]` se le scritte escono dalla slide o se una
  foto è piccola; guarda comunque tutte le 10 slide.

## Reel: voce, ritmo e musica

- Ogni scena ha un campo `"voice"`: il testo che legge la voce. Frasi naturali,
  da parlato, che **non ripetono parola per parola** la scritta a schermo ma la spiegano.
  Numeri e anni **scritti in lettere** ("millenovecentotrentuno", "diciannove per cento").
- **Ritmo veloce, mai fermo su un punto**: 1–2 frasi brevi per scena, voce **al massimo
  ~7 secondi** (la scena della figura al massimo ~12). Se c'è altro da dire, si fa **una scena
  in più**, non una scena più lunga. Il generatore stampa un avviso `[attenzione]` per ogni
  scena troppo lunga: va accorciata e rigenerata. Durata totale del reel: guida in tabella sopra.
- **Voce corta per scena**: nello stile cinema ogni scena dura 3–5 secondi (una frase, al massimo
  due brevissime, ~6–14 parole). Il ritmo lo danno i cambi di foto: meglio una scena in più.
- **Colori con significato** (caroselli): l'acqua (gocce, mare, pioggia, ghiaccio) **non è mai rossa**,
  perché sembra sangue: nelle figure si disegna in `{BLU}`/`{AZZURRO}` con contorno `{I}`. Il rosso `{A}`
  si usa per la parte da guardare quando non crea equivoci (sangue, fuoco, allarme sì; acqua no).
- **Musica**: solo brani veri con licenza libera (CC0) in `generator/music/` (mp3/m4a, elenco e fonte in `LEGGIMI.md`);
  se la cartella è vuota i reel escono senza musica. `"music": false` nello spec per un reel senza musica.
- Transizioni, tagli e animazioni sono automatici (dettagli in «Reel in stile cinema»).

## Grafica

Piatta, solo **rosso #E3170A, bianco e nero**, nessuna sfumatura (eccezione: le figure
animate, che possono usare i colori in più descritti sopra). Font Archivo largo
in maiuscolo per i titoli. Logo: il frisbee in volo. I colori vanno **sempre misti**,
mai a blocchi (3 rossi, poi 3 neri, poi 3 bianchi): la copertina di ogni post ha un colore
diverso da quelle dei 2 post precedenti, così la griglia del profilo è varia, e dentro il post
le slide cambiano colore senza schemi fissi. Lo fa da solo `generator/render.py`. Tutto è gestito da `generator/render.py`: non serve
scrivere HTML, basta lo `spec.json`.

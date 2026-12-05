# 03. Ülesehitus ja kujundus

## 1. Tehnoloogia

Veebiliides on tavaline HTML, CSS ja JavaScript, ilma raamistiku ja ehitusetapita. See on kursuse nõue: projekt tuli teha ainult HTML-i, CSS-i, JavaScripti ja Pythoniga, ilma veebiraamistikuta. Failid kaustas `public_html/` serveeritakse brauserile täpselt sellisena, nagu need on hoidlas. Paigaldamiseks piisab kausta kopeerimisest ülikooli serverisse (`tools/deploy.sh`), ja kohalikult serveerib samu faile `tools/dev_server.py`. Node'i, kompileerimist ega pakettide haldust pole vaja.

Väljast laetakse ainult kaks asja:

| Mis | Kust | Milleks |
|---|---|---|
| Chart.js 4 | jsDelivr CDN | Hinnagraafik ja statistikalehe graafikud |
| Nata Sans | Google Fonts | Kogu lehe font |

## 2. Failide jaotus

Iga leht koosneb oma HTML-failist, ühistest CSS-failidest ja lehe enda CSS- ning JS-failist:

| Kiht | CSS | JS |
|---|---|---|
| Kõik lehed | `global.css` (värvid, taust, külgmenüü), `popup.css` | `popup.js` |
| Mängulehed (Simulatsioon, Töölaud, Statistika) | `interface.css` (lehe paigutus, parem paneel, aku) | `global.js` |
| Üks leht | `index.css`, `graph.css`, `intro.css`, `setup.css`, `stats.css`, `info.css` | `chart.js`, `trading.js`, `intro.js`, `setup.js`, `stats.js`, `info.js` |

Info lehel pole paremat paneeli, seega `interface.css` ja `global.js` seal puuduvad.

Kõik skriptid laetakse atribuudiga `defer`: need käivituvad pärast HTML-i laadimist ja täpselt selles järjekorras, nagu need on lehe päises. Moodulisüsteemi pole, seega jagavad failid funktsioone globaalsete nimede kaudu (nt `loeAPI`, `kuvaParemPaneel`, `window.kauplemine`). Laadimisjärjekord on oluline: fail tohib kohe käivitamisel kasutada ainult varem laetud failide funktsioone.

Külgmenüü, parem paneel ja lehe põhistruktuur on igas HTML-failis eraldi kirjas. Ilma ehitusetapita pole lihtsat viisi HTML-i osi jagada, seega tuleb ühise osa muutmisel muuta kõiki lehti.

## 3. Ühised JavaScripti mustrid

- API päringud käivad kahe abifunktsiooni kaudu (`loeAPI` GET-i ja `saadaAPI` POST-i jaoks). Need keelavad vahemälu ja muudavad serveri veavastuse (`{"error": …}`) JavaScripti veaks, mille tekst näidatakse mängijale hüpikteatena. Nii on veakäsitlus igal lehel ühesugune.
- Mängu muutvaid toiminguid ei saadeta paralleelselt: kuni üks toiming on pooleli, on nupud keelatud. Vastuse saabumisel asendatakse kogu kuvatav seis serveri omaga.
- Serverist tulnud tekst (sündmuste nimed, veateated) lisatakse lehele `textContent` kaudu, mitte HTML-ina, et see ei saaks lehele koodi lisada. `innerHTML`-i kasutatakse ainult koodis endas kirjas olevate kujundite (poe kaardid, ikoonid) jaoks.
- Arvud vormindatakse eesti keele reeglite järgi (`toLocaleString('et-EE')`): koma kümnendmurrus ja tühik tuhandete vahel, nt „1 250,40 €“. Kellaajad näidatakse alati Eesti ajavööndis, olenemata mängija arvuti seadetest.

## 4. Kujundus

### Värvid

Leht on tumeda teemaga. Kõik värvid on CSS-muutujatena failis `global.css` ja muudes failides kasutatakse ainult neid (`var(--color-…)`), et kogu värvilahendust saaks muuta ühest kohast.

| Muutuja | Tähendus |
|---|---|
| `--color-bg`, `--color-surface`, `--color-border` | Lehe taust, paneelid ja kaardid, piirjooned |
| `--color-text-primary/secondary/tertiary` | Teksti kolm tähtsuse astet |
| `--color-charging`, `--color-discharging` | Ost (aku laadimine) ja müük (aku tühjenemine) |
| `--color-gain`, `--color-loss` | Kasum või tõus, kahjum või langus |
| `--color-success` | Aku täidis ja saavutused |
| `--color-battery-storage`, `--color-battery-power` | Suure mahuga ja suure võimsusega aku |

Värvidel on läbiv tähendus: ostu ja müügi värv on sama nuppudel, aku animatsioonis ja graafiku tehingumärkidel; kasumi ja kahjumi värv on sama paremas paneelis, statistikas ja sündmuste kaardil. Ka Chart.js graafikud loevad värvid samadest CSS-muutujatest, nii et graafik ja ülejäänud leht ei lähe lahku.

### Paigutus

- Vasakul on kitsas külgmenüü ikoonidega, mis hiirega peale minnes laieneb ja näitab lehtede nimesid ning täispikka logo.
- Mängulehtedel on põhisisu vasakul ja parem paneel (raha, kasum, aku, Taristu) paremal. Paneel on kõigil kolmel lehel sama, et mängija näeks oma seisu igal lehel ühes kohas.
- Mõõdud on enamasti `rem`-ides. Alla 1600 px laiusel ekraanil vähendatakse põhifonti 80%-ni, mis muudab kogu lehe proportsionaalselt väiksemaks.
- Leht on tehtud eeskätt arvutiekraanile. Töölaua, statistika ja tutvustuse paigutus kohandub kitsamale ekraanile, simulatsioonileht mitte.

### Ikoonid ja pildid

Ikoonid on SVG-d, mis on koondatud kahte faili (`img/icons/icons.svg` ja `img/icons/achievements.svg`), ja lehel viidatakse neile elemendiga `<use>`. Üks fail tähendab vähem päringuid, ja SVG värvi saab muuta CSS-iga, nii et sama ikooni saab kasutada eri olekutes. Aku pilt on joonistatud otse HTML-i sisse, et selle täidet saaks JavaScriptiga muuta.

### Animatsioonid

Animatsioonid näitavad olekut, mitte ei kaunista: aku laadimine ja tühjenemine korralduse ajal, tootvate generaatorite juhtmed ja tuuliku rootor, hinna vilkumine uue punkti ilmumisel, sündmusele osutav nool. Pausil peatuvad generaatorite animatsioonid, et leht ei näiks käivat, kui mäng seisab.

## 5. Ligipääsetavus

- Lehe keel on märgitud (`lang="et"`), et ekraanilugeja hääldaks teksti õigesti.
- Valikunuppude olek (kiirus, raskusaste, PEATA) on märgitud atribuudiga `aria-pressed`.
- Hüpikteated, päevaloendur ja Uudised kaart on `aria-live` alad, nii et ekraanilugeja loeb muutused ette.
- Liikumist vähendava eelistusega (`prefers-reduced-motion`) peatatakse vilkumine, põrkamine ja muud liikuvad animatsioonid.
- Tutvustus on HTML-i `<dialog>`, mis hoiab fookuse dialoogi sees. Esimese päeva alguse katte ajal on ülejäänud leht `inert`: seda ei saa klõpsata ega klaviatuuriga fookusesse viia.

## 6. Piirangud

- Ühised HTML-osad (külgmenüü, parem paneel) on igal lehel kopeeritud.
- Poe mudelid on `setup.js`-is käsitsi kopeeritud Pythoni failidest ([02](02-lehed.md)).
- Leht vajab internetiühendust Chart.js ja fondi laadimiseks.
- Automaatseid teste brauseri koodile pole.

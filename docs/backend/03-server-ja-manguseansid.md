# 03. API, CGI-skript ja mänguseansid

## 1. Ülesehitus

Server on kirjutatud puhtas Pythonis, ilma veebiraamistikuta (nt Flask või Django), sest kursuse nõuete järgi tuli kasutada ainult HTML-i, CSS-i, JavaScripti ja Pythonit. Ülikooli serveris käivitab Apache Pythoni skripte CGI kaudu.

Kogu API loogika on moodulis `gridrush/api.py` (funktsioon `kasitle()`). Selle ees on kaks õhukest sisendkihti, mis ainult loevad päringu ja kirjutavad vastuse:

| Sisendkiht | Kus | Mida teeb |
|---|---|---|
| `public_html/cgi-bin/api.py` | Ülikooli server `first.cs.ut.ee` (Apache CGI) | Loeb CGI keskkonnamuutujad ja päringu keha, kutsub `kasitle()` |
| `tools/dev_server.py` | Oma arvuti, `127.0.0.1:8000` | Serveerib `public_html` faile ja suunab `/cgi-bin/api.py/...` samale `kasitle()`-le |

Miks nii? Arenduses ja serveris töötab täpselt sama API-kood ja samad aadressid, seega kohalik testimine vastab päris keskkonnale. Brauser kasutab suhtelisi aadresse (`cgi-bin/api.py/demo/state`), nii et leht töötab ka kasutaja kaustas (`first.cs.ut.ee/~kasutaja/`).

## 2. Mänguseis päringute vahel

CGI käivitab iga päringu jaoks uue Pythoni protsessi, seega ei saa mänguseisu mälus hoida. Lahendus:

1. Iga päring avab seansside andmebaasi (`sessions.sqlite3`) ja alustab tehingu `BEGIN IMMEDIATE`.
2. Küpsise `gridrush_session` järgi laetakse mängija `Kauplemismang` objekt (`pickle`).
3. Päring suunatakse objekti meetodile.
4. Objekt salvestatakse tagasi ja tehing kinnitatakse.

`BEGIN IMMEDIATE` võtab kohe kirjutusluku, nii et samaaegsed päringud ootavad järjekorras. Kaks päringut ei saa kunagi sama mänguseisu korraga muuta. Väikese mängijate arvu juures pole järjekorrast tulenev ootamine märgatav.

Objekt salvestatakse ka siis, kui meetod viskas mängureegli vea. Enne viga võis mängukell edasi liikuda ja ootel korraldus täituda, ning see muutus ei tohi kaduma minna.

Mängukell põhineb `time.time()` väärtusel, mis on eri protsessides sama. Seetõttu ei pea kell protsesside vahel "edasi tiksuma": iga päring arvutab praeguse mänguaja salvestatud algushetke põhjal ([05](05-serveripohine-mangukell.md)).

`pickle`'i kasutamine on ohutu, sest salvestatud baidid tulevad alati serverist endast, mitte brauserist.

## 3. Mängija tunnus ja küpsis

| | Kestus | Miks |
|---|---|---|
| Mänguseanss (`sessions.sqlite3`) | 7 päeva kasutamata | Vanad pooleli mängud kustutatakse automaatselt |
| Küpsis `gridrush_session` | 365 päeva | Mängija tunnus püsib kauem kui mäng, et statistika jääks mängijaga seotuks |

Kui küpsis on olemas, kuid seanss aegunud või lähtestatud (Reset), kasutatakse uue mängu loomisel sama tunnust edasi, juhul kui sellega on mänguajaloos ridu. Nii näeb mängija statistikalehel ka oma varasemaid mänge. Tundmatu tunnuse korral luuakse uus juhuslik tunnus.

Küpsise omadused:

- `HttpOnly`: JavaScript ei saa tunnust lugeda.
- `SameSite=Lax`: piirab küpsise saatmist teistelt saitidelt.
- `Path` on CGI-skripti aadress: ülikooli serveris jagavad kõik kasutajad sama domeeni, ja nii ei saadeta küpsist teiste kasutajate lehtedele.
- `Secure` lisatakse, kui server kasutab HTTPS-i.

Küpsis ei sisalda raha ega hindu, ainult tunnuse, mille järgi server leiab mänguseisu.

## 4. API teekonnad

Kõik andmed liiguvad JSON-ina: andmeid lugevad päringud on `GET`, mänguseisu muutvad `POST`. POST-päringu keha on alati JSON-objekt (vajaduse korral `{}`). Aadressid algavad `cgi-bin/api.py/`.

| Teekond | Sisu | Eesmärk |
|---|---|---|
| `GET demo/state` | – | Mänguseis; mängu puudumisel `{"active": false}` |
| `GET demo/prices` | – | Juba avanenud hinnad, tulevased `null` ([06](06-anti-cheat.md)) |
| `GET stats?scope=all\|game` | – | Statistika ja saavutused ([08](08-statistika-ja-saavutused.md)) |
| `POST demo/start` | `difficulty`, `only_if_missing` | Uus mäng; vajaduse korral luuakse küpsis |
| `POST demo/reset` | – | Kustutab mänguseansi (küpsis jääb) |
| `POST demo/trade` | `action` (`buy`/`sell`), `quantity` (MWh) | Ostu- või müügikorraldus ([04](04-kauplemisloogika.md)) |
| `POST demo/cancel-order` | – | Peatab ootel korralduse |
| `POST demo/resume`, `pause` | – | Käivitab või peatab mängukella |
| `POST demo/speed` | `speed` (0.5, 1, 2, 5) | Kella kiirus |
| `POST demo/next-day` | – | Järgmine päev pärast eelmise lõppu |
| `POST demo/buy-battery`, `switch-battery` | `battery_id` | Aku ost ja vahetus ([07](07-akud-ja-generaatorid.md)) |
| `POST demo/buy-generator` | `generator_id` | Generaatori ost |

Olulised põhimõtted:

- Mängupäeva valib server. `start` arvestab ainult raskusastet; brauseri saadetud kuupäeva ei loeta.
- GET-päringud ei ole puhtalt lugevad. Ka seisu ja hindade küsimine viib mängukella järele, mis võib täita korraldusi, müüa generaatorite toodangut ja salvestada ajalugu. Nii jõuab mäng õigesse seisu ka siis, kui brauser vahepeal päringuid ei teinud.
- Kõik vastused saadetakse päisega `Cache-Control: no-store`, sest mänguseis muutub ajas ja vana vastust ei tohi vahemälust lugeda.

## 5. Vead

Vead tagastatakse kujul `{"error": "<tekst>"}`:

| Olukord | Kood |
|---|---|
| Vigane päring (JSON, pikkus) või mängureegli rikkumine | 400 |
| Hinnad ilma alustatud mänguta | 403 |
| Tundmatu teekond | 404 |
| Andmebaasi viga | 503 |
| Ootamatu viga (traceback läheb Apache vealogisse) | 500 |

Mängureeglite vead (`ManguViga`) on tavalised `ValueError`-id, seega käsitleb `kasitle()` neid ja vigast JSON-it sama haru kaudu. Veateate tekst on mõeldud otse mängijale näitamiseks.

## 6. Turvalisus

- Küpsise väärtus on ühtlasi mängija ainus tunnus: selle teadja pääseb ligi sama mängija mängule ja statistikale. Avalikus serveris kasutatakse HTTPS-i.
- Andmebaasid ja Pythoni moodulid on väljaspool `public_html` kausta, nii et neid ei saa veebi kaudu alla laadida.
- CSRF-kaitset pole. Suurema avaliku teenuse puhul tuleks olekut muutvad POST-päringud selle vastu kaitsta.

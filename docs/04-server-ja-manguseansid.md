# 04. Kohalik HTTP-server, API ja mänguseansid

## 1. Serveri roll

`tools/dev_server.py` sisaldab Gridrushi praegust **kohalikku arendusserverit**. See lahendab korraga neli ülesannet: serveerib `public_html` kaustast HTML/CSS/JavaScripti, võtab vastu mängija tegevused JSON-päringutena, hoiab eri mängijate mänguobjektid lahus ning väljastab SQLite'i salvestatud statistikat ja saavutusi.

Serveri alus on `http.server.ThreadingHTTPServer` ja `SimpleHTTPRequestHandler`; käivitamisel kasutatakse aadressi `127.0.0.1:8000`. Server kuulab ainult kohalikus arvutis – see ei ole tootmiskeskkonna juurutuslahendus.

## 2. Serveri käivitumine

```python
ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT / "public_html")
```

`ROOT` tuletab projekti juurkausta faili asukoha järgi. `os.chdir(...)` seab staatiliste failide serveri töökataloogiks `public_html`, et näiteks `/index.html`, `/css/index.css` ja `/js/chart.js` oleksid brauserile kättesaadavad.

```python
loo_tabelid()
ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
```

`loo_tabelid()` (`gridrush/statistics.py`) loob enne päringute vastuvõtmist statistikatabelid `games`, `daily_stats` ja `transactions`, kui neid veel pole (vt [statistika](10-statistika-ja-saavutused.md)). `ThreadingHTTPServer` võimaldab mitut paralleelset päringut. See seletab ka lukustuse vajaduse: kaks päringut võivad sama kasutaja mänguseisu peaaegu üheaegselt muuta.

## 3. Seansid ja mängijatunnus

Serveris on sõnastik:

```python
seansid = {
    # mängijatunnus: {"game": Kauplemismang(...), "last_access": ...}
}
```

Sõnastiku võti on mänguobjekti `player_id`, mis on ühtlasi küpsise `gridrush_session` väärtus. Sama tunnus seob mängija ka SQLite'i tabeli `games` ridadega, nii et statistika säilib üle mitme mängu.

Serveris on kolm lukku:

| Lukk | Kaitseb |
|---|---|
| `seansid_lukk` | `seansid` sõnastikku (lisamine, otsimine, aegunud kirjete kustutamine) |
| `start_lukk` | `/api/demo/start` ja `/api/demo/reset` päringuid; need käivad järjest, et kaks samaaegset algust ei looks samale brauserile kahte seanssi |
| `Kauplemismang.lukk` | ühe mängija mänguolekut (raha, aku, kell, korraldus) |

Seansi ja küpsise eluiga on erinev:

| Konstant | Väärtus | Tähendus |
|---|---|---|
| `SEANSI_KESTUS` | 7 päeva | Kui kaua kasutamata mänguobjekt serveri mälus püsib |
| `KUPSISE_KESTUS` | 365 päeva | Küpsise `Max-Age`; mängijatunnus püsib brauseris kauem kui mänguobjekt |

### `Handler.leia_mang(self)`

1. Määrab `self.uus_seanss = None` – tavapäringud ei tohi põhjustada uue küpsise saatmist.
2. Loeb päringu `Cookie` päise ja otsib `gridrush_session` väärtust `http.cookies.SimpleCookie` abil. Vigase küpsise korral (`CookieError`) on tunnus `None`.
3. Kasutab `time.monotonic()` väärtust, et hinnata seansi viimast kasutust.
4. Kõige rohkem kord minutis eemaldab seansid, mille `last_access` on üle `SEANSI_KESTUS` vana.
5. Kui tunnusele vastav mäng leiti, värskendab viimase kasutuse aega ning tagastab `Kauplemismang` objekti.
6. Kui tunnus puudub või on aegunud, tagastab `None`, **uut mängu ei loo**.

See eristus on oluline: pelk staatilise lehe või `GET /api/demo/state` avamine ei loo serveris uut mängu.

### `Handler.loe_tunnus(self)`

Loeb küpsisest ainult tunnuse, ilma `seansid` sõnastikku vaatamata. Seda kasutavad `alusta_mang`, `lopeta_mang` ja `/api/stats`, sest statistika ja varasem mänguajalugu võivad olemas olla ka siis, kui mälus pole enam aktiivset mängu.

### `Handler.alusta_mang(self, andmed)`

1. Otsib `leia_mang()` abil olemasolevat mängu. Kui see leiti ja päringus on `only_if_missing: true`, tagastab olemasoleva seisu (`mang.seis()`) ning uut mängu ei alusta.
2. Kui mängu pole, loeb küpsisest tunnuse. Kui `mangija_olemas(tunnus)` leiab selle tunnusega rea tabelist `games`, kasutatakse sama tunnust edasi; muidu luuakse uus `secrets.token_urlsafe(32)`. Seejärel luuakse `Kauplemismang(player_id=tunnus)`.
3. Kutsub `mang.alusta(andmed.get("difficulty", "keskmine"))` – brauser saab valida ainult raskusastme, **mängupäeva valib alati server** ja päringu `date` välja ei loeta. Tundmatu raskusaste annab vastuse 400.
4. Alles eduka alustamise järel kutsub uue mänguobjekti korral `loo_seanss(mang)`. Kui `alusta()` viskab vea (nt andmebaasis pole sobivat päeva), seanssi ei salvestata.

Kui mäng oli juba olemas ja `only_if_missing` puudub, alustab `alusta()` samal objektil uue mängu: eelmise mängu viimane seis salvestatakse, luuakse uus `game_id` ning raha, akud ja generaatorid lähtestatakse (vt [kauplemine](05-kauplemisloogika.md)).

### `Handler.loo_seanss(self, mang)`

Salvestab mänguobjekti ja ajatempli `seansid` sõnastikku võtmega `mang.player_id` ning kirjutab tunnuse välja `self.uus_seanss`. Hiljem lisab `saada_json` vastusele `Set-Cookie` päise. Küpsis saadetakse seega ainult siis, kui uus mänguobjekt seoti seansiga.

### `Handler.lopeta_mang(self)`

Kasutab info lehe lähtestamisnupp (`POST /api/demo/reset`). Eemaldab küpsise tunnusele vastava kirje `seansid` sõnastikust, peatab mängu kella (`peata()`) ja tagastab `{"active": false}`. Küpsist ei kustutata: järgmisel alustamisel kasutatakse sama mängijatunnust ning varasem statistika jääb mängijaga seotuks.

### Küpsise omadused

Vastuse päis moodustatakse kujul:

```http
Set-Cookie: gridrush_session=<tunnus>; Path=/; HttpOnly; SameSite=Lax; Max-Age=31536000
```

- `HttpOnly` – JavaScript ei saa küpsist otse `document.cookie` kaudu lugeda.
- `SameSite=Lax` – piirab osa ristpäritolu küpsisesaatmisolukordi.
- `Path=/` – küpsis saadetakse samale saidile kõigi API-teekondade puhul.
- `Max-Age=31536000` – küpsise maksimaalne eluiga 365 päeva (`KUPSISE_KESTUS`).
- `Secure` **ei ole kohaliku HTTP testserveri küpsisel seadistatud**; HTTPS-i kasutava avaliku serveri korral tuleb see lisada.

Küpsis ise ei sisalda raha ega hindu – see on mängija identifikaator, mille järgi server leiab mälus oleva mängu ja SQLite'i statistika.

## 4. JSON-vastuse koostamine – `saada_json(self, status, andmed)`

See funktsioon teisendab Pythoni objekti `json.dumps(..., ensure_ascii=False).encode("utf-8")` abil HTTP keha baitideks. Lisab päised `Content-Type: application/json; charset=utf-8`, `Cache-Control: no-store`, `Content-Length` ja vajaduse korral uue küpsise. Seejärel saadab keha `self.wfile.write` kaudu.

`Cache-Control: no-store` on oluline, kuna mänguseis ja nähtavad hinnad muutuvad ajas ning neid ei tohi suvaliselt vana vahemälust lugeda.

## 5. API teekonnad

| Meetod | URL | Kutsutav kood | Eesmärk |
|---|---|---|---|
| `GET` | `/api/demo/state` | `mang.seis()` | Olemasoleva mängu seisu tagastamine; seansi puudumisel `{"active": false}` |
| `GET` | `/api/demo/prices` | `mang.hinnad_nahtavad()` | Ainult juba avanenud hindade ja ajakohase seisu väljastamine; seansi puudumisel 403 |
| `GET` | `/api/stats?scope=all\|game` | `loe_statistika()`, `loe_saavutused()` | Mängija statistika ja saavutused (vt [statistika](10-statistika-ja-saavutused.md)) |
| `POST` | `/api/demo/start` | `alusta_mang(andmed)` → `mang.alusta(difficulty)` | Uue mängu alustamine; seansi puudumisel luuakse mäng ja küpsis |
| `POST` | `/api/demo/reset` | `lopeta_mang()` | Mängu eemaldamine serveri mälust |
| `POST` | `/api/demo/trade` | `mang.tehing(action, quantity)` | Ostu- või müügikorralduse loomine |
| `POST` | `/api/demo/cancel-order` | `mang.tuhista_korraldus()` | Ootel korralduse täitmata osa tühistamine |
| `POST` | `/api/demo/resume` | `mang.jatka()` | Mängukella käivitamine või jätkamine |
| `POST` | `/api/demo/pause` | `mang.peata()` | Mängukella peatamine |
| `POST` | `/api/demo/speed` | `mang.muuda_kiirust(speed)` | Kiiruse muutmine lubatud väärtuseks |
| `POST` | `/api/demo/next-day` | `mang.uus_paev()` | Uue päeva alustamine pärast vana lõppu |
| `POST` | `/api/demo/buy-battery` | `mang.osta_aku(battery_id)`, seejärel `mang.seis()` | Aku ostmine (vt [akud ja generaatorid](09-akud-ja-generaatorid.md)) |
| `POST` | `/api/demo/switch-battery` | `mang.vaheta_aku(battery_id)`, seejärel `mang.seis()` | Aktiivse aku vahetamine |
| `POST` | `/api/demo/buy-generator` | `mang.osta_generaator(generator_id)` | Päikesepargi või tuuliku ostmine |

`POST` teekonnad on kirjas hulgas `lubatud`; muud `POST` aadressid saavad 404 vastuse juba enne päringu keha lugemist. Kõik peale `start` ja `reset` nõuavad olemasolevat mängu (`leia_mang()`); selle puudumisel vastatakse 400 ja veaga `"Mäng pole alustatud."`. `GET` teekonnad, mis pole ükski kolmest API teekonnast, lähevad staatiliste failide teenindusse (`super().do_GET()`).

Ka `GET /api/demo/state`, `GET /api/demo/prices` ja `GET /api/stats` ei ole puhtalt lugevad: `seis()` ja `hinnad_nahtavad()` kutsuvad `_uuenda_kell()`, mis võib vahepeal alanud perioodidel täita ootel korraldust, müüa generaatorite toodangut ja salvestada seisu SQLite'i (vt [mängukell](06-serveripohine-mangukell.md)).

## 6. Päringute ja vastuste väljad

POST-päringu keha peab alati olema JSON-objekt, ka siis, kui välju pole vaja (`{}`); brauseri `saadaAPI()` saadab vaikimisi just selle.

| Teekond | Päringu väljad | Edukas vastus |
|---|---|---|
| `start` | `only_if_missing` (valikuline, tõeväärtus), `difficulty` (valikuline: `"kerge"`, `"keskmine"` või `"raske"`, vaikimisi `"keskmine"`) | Mänguseis (`_seis()`) |
| `reset` | – | `{"active": false}` |
| `trade` | `action`: `"buy"` / `"sell"`, `quantity`: MWh | Mänguseis + `message` + `achievements` |
| `cancel-order` | – | Mänguseis + `message` |
| `resume`, `pause` | – | Mänguseis |
| `speed` | `speed`: `0.5`, `1`, `2` või `5` | Mänguseis |
| `next-day` | – | Mänguseis + `achievements` |
| `buy-battery`, `switch-battery` | `battery_id`: võti sõnastikust `AKUD` | Mänguseis |
| `buy-generator` | `generator_id`: võti sõnastikust `GENERAATORID` | Mänguseis |

Mänguseisu väljad on kirjeldatud [kauplemisloogika](05-kauplemisloogika.md) peatükis. Vastustes, mis tulevad `seis()` kaudu (`GET /api/demo/state`, `buy-battery`, `switch-battery`, `start` koos `only_if_missing`), võib olla lisaks `order_notice` – ühekordne teade mitme perioodi korralduse lõppemisest (täitus, tühistati või päev lõppes). `achievements` on `loe_saavutused(loe_statistika(player_id))` tulemus, mille põhjal brauser näitab uute saavutuste hüpikteateid.

`GET /api/demo/prices` tagastab välja `order_notice`, `date`, `total`, `index`, `unit`, `state` (täielik mänguseis) ja `prices` (96 kirjet, tulevaste perioodide `price` on `null`); täpsemalt [anti-cheat'i](08-anti-cheat.md) peatükis. `GET /api/stats` tagastab `stats`, `achievements` ja `active_game`; vaikimisi `scope` on `all`. `achievements` arvutatakse alati kogu mänguajaloo statistikast, ka siis, kui `scope=game`.

## 7. Näited päringutest

Uue mängu alustamine (server valib raskusastmele vastava juhusliku päeva):

```http
POST /api/demo/start
Content-Type: application/json

{"difficulty": "raske"}
```

Ostu näide:

```http
POST /api/demo/trade
Content-Type: application/json

{"action": "buy", "quantity": 0.5}
```

Kiiruse muutmise ja aku vahetamise näited:

```json
{"speed": 2}
```

```json
{"battery_id": "basic"}
```

## 8. Sisendkontroll ja veavastused

`do_POST` kontrollib, et `Content-Length` oleks täisarv vahemikus 1–4096 baiti. Keha loetakse `self.rfile.read(pikkus)` abil, dekodeeritakse UTF-8-na ja peab JSON-ina olema objekt (`dict`). Seejärel suunatakse päring vastavale meetodile. Kõik veavastused on kujul `{"error": "<tekst>"}`.

| Olukord | Kood |
|---|---|
| Tundmatu POST teekond | 404 |
| Vigane `Content-Length`, UTF-8, JSON või mitte-objekt | 400 |
| POST-toiming (peale `start`/`reset`) ilma mänguta | 400, `"Mäng pole alustatud."` |
| Mängureegli rikkumine (`ManguViga`) | 400 |
| `GET /api/demo/prices` ilma mänguseansita | 403 |
| `GET /api/stats` vigase `scope` väärtusega | 400 |
| SQLite'i viga (`sqlite3.Error`) state-, prices-, stats- või POST-päringus | 503 |
| `GET /api/demo/state` ilma seansita | 200, `{"active": false}` |
| Edukas käsk | 200, vastus JSON-ina |

`ManguViga` pärib `ValueError`-ist, mistõttu mängureeglite erindid haaratakse `do_POST` lõpus olevas `except (ValueError, UnicodeDecodeError)` harus. Sama haru püüab ka `int()` ja `json.loads()` vead, sest `json.JSONDecodeError` on samuti `ValueError`. 503 tekib näiteks siis, kui mängukella uuendamisel `_salvesta_ajalugu()` ei saa andmebaasi kirjutada.

## 9. Turvalisus ja avalikule serverile üleviimine

Praegune teostus on arendamiseks sobiv, kuid avaliku serveri jaoks vajavad tähelepanu järgmised punktid:

- Aktiivsed mänguobjektid asuvad ainult RAM-is; protsessi taaskäivitamisel kaovad mängija raha, akud, generaatorid ja mängukell. Mängijast jääb SQLite'i alles ainult statistika.
- Üks protsess hoiab üht `seansid` sõnastikku; mitme serveriprotsessi vahel pole ühisseansside salvestust.
- Küpsise väärtus on ühtaegu mängijatunnus ja statistika võti: selle teadja pääseb ligi sama mängija mängule ja statistikale. Kohaliku testserveri küpsis pole `Secure` ja HTTP ühendus pole krüpteeritud.
- Cookie-põhiseid olekut muutvaid POST-päringuid tuleks avalikul serveril lisaks hinnata CSRF-kaitse vaatenurgast.
- `ThreadingHTTPServer` ei ole iseenesest tootmiskeskkonna asendus spetsiaalsele veebiserverile.

**TÜ CGI majutuse puhul** ei saa eeldada, et pika elueaga `seansid` sõnastik ja monotonic-kella lähteolek säilivad päringute vahel. Selle jaoks on vaja arhitektuuri kohandada või kasutada sobivat püsiva protsessi majutust.

Seotud: [kauplemine](05-kauplemisloogika.md), [mängukell](06-serveripohine-mangukell.md), [anti-cheat](08-anti-cheat.md), [akud ja generaatorid](09-akud-ja-generaatorid.md), [statistika ja saavutused](10-statistika-ja-saavutused.md).

# 04. API, CGI-skript ja mänguseansid

## 1. Ülesehitus

Mängu API loogika asub moodulis `gridrush/api.py` (funktsioon `kasitle()`). Seda kasutavad kaks väga õhukest sisendkihti:

| Fail | Kus töötab | Ülesanne |
|---|---|---|
| `public_html/cgi-bin/api.py` | Ülikooli server `first.cs.ut.ee` (Apache CGI) | Loeb CGI keskkonnamuutujad (`REQUEST_METHOD`, `PATH_INFO`, `QUERY_STRING`, `HTTP_COOKIE`, `CONTENT_LENGTH`) ja päringu keha, kutsub `kasitle()` ning trükib päised ja JSON-vastuse |
| `tools/dev_server.py` | Oma arvuti, `127.0.0.1:8000` | Serveerib `public_html` staatilisi faile ja suunab aadressi `/cgi-bin/api.py/...` samale `kasitle()` funktsioonile |

Kohalik testserver kasutab seega samu API aadresse ja sama koodi nagu avalik leht. Brauser kasutab suhtelisi aadresse kujul `cgi-bin/api.py/demo/state`, nii et leht töötab ka kasutaja kaustas (`https://first.cs.ut.ee/~kasutaja/`). Teekonna osa pärast `api.py` (nt `/demo/state`) jõuab skriptini muutujas `PATH_INFO`.

CGI puhul käivitatakse iga päringu jaoks uus Pythoni protsess, mistõttu ei saa mänguseisu hoida mälus. Seetõttu salvestatakse mänguobjekt iga päringu lõpus andmebaasi (vt allpool) ja mängukell kasutab `time.time()` väärtust, mis on eri protsessides sama.

`loo_tabelid()` (`gridrush/statistics.py`) loob statistikatabelid `games`, `daily_stats` ja `transactions`, kui neid veel pole (vt [statistika](10-statistika-ja-saavutused.md)). Seda kutsutakse testserveri käivitamisel ja CGI-skriptis iga päringu alguses.

## 2. Ühe päringu käik – `kasitle(meetod, tee, paring, keha, kupsise_pais)`

1. Avab seansside andmebaasi `data/sessions.sqlite3` ja alustab tehingu `BEGIN IMMEDIATE`. See on kirjutuslukk: samaaegsed päringud ootavad järjekorras, nii et kaks päringut ei saa sama mänguseisu korraga muuta.
2. Kustutab seansid, mida pole kasutatud üle `SEANSI_KESTUS` (7 päeva).
3. Loeb küpsisest `gridrush_session` mängijatunnuse ja laeb sellele vastava `Kauplemismang` objekti (`pickle`).
4. Suunab päringu õigele meetodile (tabel allpool).
5. Salvestab mänguobjekti tagasi ka siis, kui meetod viskas mängureegli vea, sest kella uuendamisel võisid vahepeal korraldused täituda.
6. Kinnitab tehingu (`COMMIT`) ja tagastab `(status, andmed, uus_tunnus)`.

`Kauplemismang` objektil on `threading.Lock`, mida ei saa `pickle` abil salvestada; seepärast jätab `__getstate__` luku välja ja `__setstate__` loob uue.

## 3. Seansid ja mängijatunnus

Seansid on tabelis `sessions` (`gridrush/sessions.py`):

| Veerg | Sisu |
|---|---|
| `player_id` | Mängijatunnus, sama mis küpsise väärtus ja tabeli `games` `player_id` |
| `game` | `pickle` abil salvestatud `Kauplemismang` objekt |
| `last_access` | Viimase kasutuse aeg (`time.time()`) |

Seansside andmebaas on eraldi failis, et kirjutuslukk ei segaks statistika salvestamist failis `data/gridrush.sqlite3`. Mänguobjekti `pickle` andmed tulevad ainult serverist endast, mitte brauserist.

| Konstant | Väärtus | Tähendus |
|---|---|---|
| `SEANSI_KESTUS` | 7 päeva | Kui kaua kasutamata mänguseanss alles hoitakse |
| `KUPSISE_KESTUS` | 365 päeva | Küpsise `Max-Age`; mängijatunnus püsib brauseris kauem kui mänguseanss |

Kui küpsis puudub või seanss on aegunud, ei looda uut mängu: `GET cgi-bin/api.py/demo/state` vastab siis `{"active": false}`.

### `Kasitleja.alusta(andmed)`

1. Kui mäng on olemas ja päringus on `only_if_missing: true`, tagastab olemasoleva seisu (`mang.seis()`).
2. Kui mängu pole, kasutatakse küpsise tunnust edasi juhul, kui `mangija_olemas(tunnus)` leiab selle tabelist `games`; muidu luuakse uus `secrets.token_urlsafe(32)`. Seejärel luuakse `Kauplemismang(player_id=tunnus)`.
3. Kutsub `mang.alusta(andmed.get("difficulty", "keskmine"))` – brauser saab valida ainult raskusastme, **mängupäeva valib alati server** ja päringu `date` välja ei loeta. Tundmatu raskusaste annab vastuse 400.
4. Alles eduka alustamise järel seotakse uus mäng seansiga ja vastusele lisatakse `Set-Cookie` päis. Kui `alusta()` viskab vea, seanssi ei salvestata.

Kui mäng oli juba olemas ja `only_if_missing` puudub, alustab `alusta()` samal objektil uue mängu: eelmise mängu viimane seis salvestatakse, luuakse uus `game_id` ning raha, akud ja generaatorid lähtestatakse (vt [kauplemine](05-kauplemisloogika.md)).

### `Kasitleja.lopeta()`

Kasutab info lehe lähtestamisnupp (`POST cgi-bin/api.py/demo/reset`). Kustutab seansi, peatab mängu kella (`peata()`) ja tagastab `{"active": false}`. Küpsist ei kustutata: järgmisel alustamisel kasutatakse sama mängijatunnust ning varasem statistika jääb mängijaga seotuks.

### Küpsise omadused

```http
Set-Cookie: gridrush_session=<tunnus>; Path=/~kasutaja/cgi-bin/api.py; HttpOnly; SameSite=Lax; Max-Age=31536000; Secure
```

- `HttpOnly` – JavaScript ei saa küpsist otse `document.cookie` kaudu lugeda.
- `SameSite=Lax` – piirab osa ristpäritolu küpsisesaatmisolukordi.
- `Path` – CGI-skripti aadress (`SCRIPT_NAME`), nii et küpsis saadetakse ainult Gridrushi API-le, mitte teiste sama serveri kasutajate lehtedele. Testserveris on see `/cgi-bin/api.py`.
- `Max-Age=31536000` – küpsise maksimaalne eluiga 365 päeva (`KUPSISE_KESTUS`).
- `Secure` lisatakse, kui server kasutab HTTPS-i (`HTTPS=on`); kohalikus HTTP testserveris seda pole.

Küpsis ise ei sisalda raha ega hindu – see on mängija identifikaator, mille järgi server leiab salvestatud mänguseisu ja SQLite'i statistika.

## 4. JSON-vastus

Vastuse keha koostatakse `json.dumps(..., ensure_ascii=False).encode("utf-8")` abil. Päised on `Content-Type: application/json; charset=utf-8`, `Cache-Control: no-store`, `Content-Length` ja vajaduse korral uus küpsis. CGI-skript lisab ka `Status:` päise, mille Apache muudab HTTP olekukoodiks.

`Cache-Control: no-store` on oluline, kuna mänguseis ja nähtavad hinnad muutuvad ajas ning neid ei tohi suvaliselt vana vahemälust lugeda.

Kui CGI-skriptis tekib ootamatu viga, kirjutatakse traceback Apache vealogisse ja brauser saab vastuse `500 {"error": "Serveri viga."}`.

## 5. API teekonnad

| Meetod | URL | Kutsutav kood | Eesmärk |
|---|---|---|---|
| `GET` | `cgi-bin/api.py/demo/state` | `mang.seis()` | Olemasoleva mängu seisu tagastamine; seansi puudumisel `{"active": false}` |
| `GET` | `cgi-bin/api.py/demo/prices` | `mang.hinnad_nahtavad()` | Ainult juba avanenud hindade ja ajakohase seisu väljastamine; seansi puudumisel 403 |
| `GET` | `cgi-bin/api.py/stats?scope=all\|game` | `loe_statistika()`, `loe_saavutused()` | Mängija statistika ja saavutused (vt [statistika](10-statistika-ja-saavutused.md)) |
| `POST` | `cgi-bin/api.py/demo/start` | `Kasitleja.alusta(andmed)` → `mang.alusta(difficulty)` | Uue mängu alustamine; seansi puudumisel luuakse mäng ja küpsis |
| `POST` | `cgi-bin/api.py/demo/reset` | `Kasitleja.lopeta()` | Mänguseansi kustutamine |
| `POST` | `cgi-bin/api.py/demo/trade` | `mang.tehing(action, quantity)` | Ostu- või müügikorralduse loomine |
| `POST` | `cgi-bin/api.py/demo/cancel-order` | `mang.tuhista_korraldus()` | Ootel korralduse täitmata osa tühistamine |
| `POST` | `cgi-bin/api.py/demo/resume` | `mang.jatka()` | Mängukella käivitamine või jätkamine |
| `POST` | `cgi-bin/api.py/demo/pause` | `mang.peata()` | Mängukella peatamine |
| `POST` | `cgi-bin/api.py/demo/speed` | `mang.muuda_kiirust(speed)` | Kiiruse muutmine lubatud väärtuseks |
| `POST` | `cgi-bin/api.py/demo/next-day` | `mang.uus_paev()` | Uue päeva alustamine pärast vana lõppu |
| `POST` | `cgi-bin/api.py/demo/buy-battery` | `mang.osta_aku(battery_id)`, seejärel `mang.seis()` | Aku ostmine (vt [akud ja generaatorid](09-akud-ja-generaatorid.md)) |
| `POST` | `cgi-bin/api.py/demo/switch-battery` | `mang.vaheta_aku(battery_id)`, seejärel `mang.seis()` | Aktiivse aku vahetamine |
| `POST` | `cgi-bin/api.py/demo/buy-generator` | `mang.osta_generaator(generator_id)` | Päikesepargi või tuuliku ostmine |

Lubatud teekonnad on hulkades `GET_TEED` ja `POST_TEED`; muud aadressid saavad vastuse 404. Kõik POST-teekonnad peale `start` ja `reset` nõuavad olemasolevat mängu; selle puudumisel vastatakse 400 ja veaga `"Mäng pole alustatud."`.

Ka `GET cgi-bin/api.py/demo/state`, `GET cgi-bin/api.py/demo/prices` ja `GET cgi-bin/api.py/stats` ei ole puhtalt lugevad: `seis()` ja `hinnad_nahtavad()` kutsuvad `_uuenda_kell()`, mis võib vahepeal alanud perioodidel täita ootel korraldust, müüa generaatorite toodangut ja salvestada seisu SQLite'i (vt [mängukell](06-serveripohine-mangukell.md)).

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

Mänguseisu väljad on kirjeldatud [kauplemisloogika](05-kauplemisloogika.md) peatükis. Vastustes, mis tulevad `seis()` kaudu (`GET cgi-bin/api.py/demo/state`, `buy-battery`, `switch-battery`, `start` koos `only_if_missing`), võib olla lisaks `order_notice` – ühekordne teade mitme perioodi korralduse lõppemisest (täitus, tühistati või päev lõppes). `achievements` on `loe_saavutused(loe_statistika(player_id))` tulemus, mille põhjal brauser näitab uute saavutuste hüpikteateid.

`GET cgi-bin/api.py/demo/prices` tagastab välja `order_notice`, `date`, `total`, `index`, `unit`, `state` (täielik mänguseis) ja `prices` (96 kirjet, tulevaste perioodide `price` on `null`); täpsemalt [anti-cheat'i](08-anti-cheat.md) peatükis. `GET cgi-bin/api.py/stats` tagastab `stats`, `achievements` ja `active_game`; vaikimisi `scope` on `all`. `achievements` arvutatakse alati kogu mänguajaloo statistikast, ka siis, kui `scope=game`.

## 7. Näited päringutest

Uue mängu alustamine (server valib raskusastmele vastava juhusliku päeva):

```http
POST cgi-bin/api.py/demo/start
Content-Type: application/json

{"difficulty": "raske"}
```

Ostu näide:

```http
POST cgi-bin/api.py/demo/trade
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

`Kasitleja.vasta_post` kontrollib, et päringu keha pikkus oleks vahemikus 1–4096 baiti. Keha dekodeeritakse UTF-8-na ja peab JSON-ina olema objekt (`dict`). Seejärel suunatakse päring vastavale meetodile. Kõik veavastused on kujul `{"error": "<tekst>"}`.

| Olukord | Kood |
|---|---|
| Tundmatu API teekond | 404 |
| Vigane `Content-Length`, UTF-8, JSON või mitte-objekt | 400 |
| POST-toiming (peale `start`/`reset`) ilma mänguta | 400, `"Mäng pole alustatud."` |
| Mängureegli rikkumine (`ManguViga`) | 400 |
| `GET cgi-bin/api.py/demo/prices` ilma mänguseansita | 403 |
| `GET cgi-bin/api.py/stats` vigase `scope` väärtusega | 400 |
| SQLite'i viga (`sqlite3.Error`) state-, prices-, stats- või POST-päringus | 503 |
| `GET cgi-bin/api.py/demo/state` ilma seansita | 200, `{"active": false}` |
| Edukas käsk | 200, vastus JSON-ina |

`ManguViga` pärib `ValueError`-ist, mistõttu mängureeglite erindid haaratakse `kasitle()` funktsiooni `except (ValueError, UnicodeDecodeError)` harus. Sama haru püüab ka `json.loads()` vead, sest `json.JSONDecodeError` on samuti `ValueError`. 503 tekib näiteks siis, kui mängukella uuendamisel `_salvesta_ajalugu()` ei saa andmebaasi kirjutada.

## 9. Turvalisus

- Küpsise väärtus on ühtaegu mängijatunnus ja statistika võti: selle teadja pääseb ligi sama mängija mängule ja statistikale. Avalikus serveris kasutatakse HTTPS-i ja küpsis on `Secure`.
- Kõik päringud käivad seansside andmebaasi kirjutusluku kaudu ükshaaval. Väikese mängijate arvu juures on see piisav ja välistab samaaegsete muudatuste vead.
- Andmebaasid ja Pythoni moodulid asuvad väljaspool `public_html` kausta, nii et neid ei saa veebi kaudu alla laadida.
- Cookie-põhiseid olekut muutvaid POST-päringuid tuleks suurema avaliku teenuse puhul hinnata ka CSRF-kaitse vaatenurgast.

Seotud: [kauplemine](05-kauplemisloogika.md), [mängukell](06-serveripohine-mangukell.md), [anti-cheat](08-anti-cheat.md), [akud ja generaatorid](09-akud-ja-generaatorid.md), [statistika ja saavutused](10-statistika-ja-saavutused.md).

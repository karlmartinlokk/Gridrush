# 01. Gridrushi süsteemi ülesehitus

## 1. Eesmärk ja kasutaja vaade

Gridrush on elektrihindadel põhinev kauplemismäng. Mängija jälgib hinnagraafikut ja otsustab, millal **osta** elektrit, salvestada see **akusse** ning hiljem **müüa**. Teenitud raha eest saab osta suuremaid akusid ning päikeseparke ja tuulikuid, mille toodang müüakse automaatselt turuhinnaga. Kauplemine on simuleeritud; kasutaja päris raha ega elektrit ei liiguta. Uus mäng algab 1000 €-ga (`Kauplemismang.algsumma`) ja Starter-akuga (12 MWh, 4 MW).

Mäng kasutab andmebaasi kogutud **ajaloolisi Eesti elektrihindu**: iga mängupäev on ühe päris kalendripäeva 96 hinnaperioodi. Päeva valib alati server. Mängija valib raskusastme (`kerge`, `keskmine` või `raske`), mis määrab, millise hinnaamplituudiga päevad mängu satuvad. `Kauplemismang.alusta()` ja `uus_paev()` valivad juhusliku päeva raskusastme amplituudivahemikust ning eelistavad selles mängus veel mängimata päevi (vt [mängukell](backend/06-serveripohine-mangukell.md)). Kasutaja ise kuupäeva valida ei saa. Liides näitab päeva järjekorranumbrit (`#day-count`, nt „3. päev“) ja graafikul Eesti kellaaegu. Päris kuupäev (`date` väli) on API vastustes olemas, kuid lehel seda ei näidata.

Oluline arhitektuuriline otsus on eraldada hindade toorandmed, mängureeglid ja kasutajaliides. Ajaloolised hinnad saab server täielikult lugeda, kuid brauserile tohib mängu ajal väljastada ainult juba avanenud perioodide hinnad. Mängija saab JavaScripti muuta, kuid serveris olev kontojääk, aku, seadmed ega mängukell ei tohiks selle tõttu muutuda.

## 2. Komponendid ja vastutus

### Python (server ja andmed)

| Fail või moodul | Vastutus | Kellega suhtleb? |
|---|---|---|
| `gridrush/fetch_day.py` | Küsib Eleringi hinnapäringuga ühe päeva andmed | Eleringi HTTPS API, `day_filter.py` |
| `gridrush/day_filter.py` | Määrab Eesti päeva ajapiirid ning normaliseerib hinnad | `fetch_day.py`, `db.py`, `game.py`, `sync_prices.py` |
| `gridrush/db.py` | Hoiab hinnad SQLite'i tabelis `electricity_prices`, loeb päeva hinnad (`loe_paev`) ja leiab täielikud päevad koos nende hinnaamplituudiga (`paevade_amplituudid`); `yhenda()` ühendust kasutab ka `statistics.py` | `game.py`, `statistics.py`, `sync_prices.py` |
| `tools/sync_prices.py` | Laeb puuduvad päevad ja uuendab hinnabaasi (eraldi käsureatööriist) | `db.py`, `fetch_day.py` |
| `gridrush/game.py` | `Kauplemismang`: ühe mängija raha, aku, ootel korraldus, generaatorid, mängukell, juhuslikud sündmused, vara väärtus ja päeva kasum | `db.py`, `day_filter.py`, `batteries.py`, `generators.py`, `events.py`, `statistics.py`, server |
| `gridrush/events.py` | Juhuslike sündmuste nimekiri `SUNDMUSED` ja päeva sündmuse planeerimine `planeeri_paevane_sundmus()` | `game.py` |
| `gridrush/batteries.py` | Akumudelid `AKUD` (maht, võimsus, hind) ja müügi kasutegur `EFEKTIIVSUS = 0.95` | `game.py` |
| `gridrush/generators.py` | Päikeseparkide ja tuulikute mudelid `GENERAATORID`, deterministlik `tootmistegur()` ja `perioodi_toodang()` | `game.py` |
| `gridrush/statistics.py` | Mänguajaloo tabelid `games`, `transactions`, `daily_stats`; seisu salvestamine (`salvesta_seis`) ja statistika päring (`loe_statistika`) | `db.py`, `game.py`, server |
| `gridrush/achievements.py` | Saavutuste nimekiri `SAAVUTUSED` ja nende edenemise arvutus `loe_saavutused()` | server |
| `gridrush/api.py` | Mängu JSON API: suunab päringud `Kauplemismang` meetoditele, statistika ja saavutused | `game.py`, `sessions.py`, `statistics.py`, `achievements.py` |
| `gridrush/sessions.py` | Salvestab mänguseansid päringute vahel faili `data/sessions.sqlite3` | `api.py` |
| `public_html/cgi-bin/api.py` | CGI-skript ülikooli serveris: loeb päringu ja kutsub `api.kasitle()` | `api.py`, Apache |
| `tools/dev_server.py` | Kohalik testserver: staatilised failid ja sama API aadressil `/cgi-bin/api.py` | `api.py`, brauser |
| `tools/deploy.sh` | Paigaldab lehe ülikooli serverisse `~/public_html` kausta | `public_html/` |

### Brauser (`public_html/`)

| Fail | Vastutus | Kellega suhtleb? |
|---|---|---|
| `js/chart.js` | Hinnagraafik, Play/Pause, kiirus, kohalik taimer `kaivitaTaimer()`, päeva lõpu kate | `cgi-bin/api.py/demo/prices`, `trading.js`, Chart.js |
| `js/trading.js` | Koguse valik, ostu-müügi ja korralduse peatamise päringud, ootel korralduse teade, Uudised kaart, `window.kauplemine` liides | `cgi-bin/api.py/demo/*`, `chart.js`, `global.js`, `popup.js` |
| `js/global.js` | Ühised abifunktsioonid (`loeAPI`, `saadaAPI`, `vormindaEuro`), parem paneel (raha, aku, kasumiprotsent, „Taristu“ kast), päevaloendur, saavutuste kontroll | `cgi-bin/api.py/demo/state`, `cgi-bin/api.py/stats?scope=all` |
| `js/popup.js`, `css/popup.css` | Paremas alanurgas olevad hüpikteated: mänguteated, kõik kasutajale nähtavad veateated ja saavutused | kõik lehed |
| `js/setup.js` | Töölaua pood: akude ost ja vahetus, generaatorite ost, omatud seadmete kuvamine | `cgi-bin/api.py/demo/buy-battery`, `cgi-bin/api.py/demo/switch-battery`, `cgi-bin/api.py/demo/buy-generator` |
| `js/stats.js` | Statistika näitajad, vara- ja kasumigraafik, saavutused, tehingute ajalugu | `cgi-bin/api.py/stats?scope=game\|all`, Chart.js |
| `js/info.js` | Mängu lähtestamine (Reset) | `cgi-bin/api.py/demo/reset` |
| HTML-lehed ja `css/*` | Lehtede elemendid ja kujundus | ülaltoodud skriptid |

## 3. Lehed

| Leht | Menüüs | Sisu | Skriptid |
|---|---|---|---|
| `index.html` | Simulatsioon | Hinnagraafik, Play/Pause, kiirused, MÜÜ/OSTA ja koguse valik, Uudised kaart (juhuslikud sündmused), päeva lõpu kate, parem paneel | `popup.js`, `chart.js`, `global.js`, `trading.js`, Chart.js |
| `setup.html` | Töölaud | Aktiivne aku ja laetus, omatud päikesepargid ja tuulikud koos hetkevõimsusega, pood (akud, päikesepaneelid, tuulegeneraatorid), parem paneel | `popup.js`, `global.js`, `setup.js` |
| `stats.html` | Statistika | Valik „Praegune mäng“ (vaikimisi, `game`) või „Kogu ajalugu“ (`all`), graafikud, ostu-müügi näitajad, saavutused, viimased tehingud, parem paneel | `popup.js`, `global.js`, `stats.js`, Chart.js |
| `info.html` | Mängu kohta | Mängu kirjeldus, Reset-nupp, autorid | `popup.js`, `info.js` |

Parem paneel ja päevaloendur on kolmel esimesel lehel samad. Simulatsiooni lehel uuendab paremat paneeli `trading.js` (`kuvaKauplemine()` → `kuvaParemPaneel()`) ja päevaloendurit `chart.js` (`synkroniseeriKell()`); teistel lehtedel küsib `global.js` seisu lehe avamisel ja käiva mängu korral iga 5 sekundi järel. Info lehel `global.js` puudub, kuid hüpikteadete jaoks on sealgi `popup.js`. Kõik kasutajale nähtavad veateated ja mänguteated kuvatakse ainult paremas alanurgas hüpikteatena. Akude, generaatorite, „Taristu“ kasti ja vara väärtuse täpsem kirjeldus on dokumendis [09](backend/09-akud-ja-generaatorid.md), statistika ja saavutuste oma dokumendis [10](backend/10-statistika-ja-saavutused.md).

## 4. Terviklik andmevoog

```text
Eleringi avalik elektrihindade API
    │ HTTPS, JSON, Eesti hinnakirjed
    ⇓
gridrush/fetch_day.py
    │ aja- ja riigipõhine päring
    ⇓
gridrush/day_filter.py
    │ sorteeritud [{timestamp, price}, ...]
    ⇓
tools/sync_prices.py
    │ kontroll: täielikkus, duplikaadid
    ⇓
gridrush/db.py ── SQLite: data/gridrush.sqlite3
    │               ├─ electricity_prices (hinnad)
    │               └─ games, transactions, daily_stats (mänguajalugu, statistics.py)
    │
    │ mängu alustamisel / päevavahetusel: ühe päeva 96 hinda
    ⇓
gridrush/game.py ── ühe mängija mänguseis (salvestatakse sessions.py abil)
    │   ├─ raha, energia, aktiivne ja omatud akud, ootel korraldus
    │   ├─ generaatorid ja nende automaatne müük
    │   ├─ kell, kiirus, hinnaperioodi indeks
    │   └─ salvesta_seis() → games, transactions, daily_stats
    ⇓
gridrush/api.py ── JSON API ja seansiküpsis gridrush_session
    │   (cgi-bin/api.py serveris, tools/dev_server.py oma arvutis)
    │
    ├── GET  cgi-bin/api.py/demo/state       → praegune mänguseis
    ├── GET  cgi-bin/api.py/demo/prices      → avanenud hinnad, ülejäänud null
    ├── GET  cgi-bin/api.py/stats?scope=…    → statistika ja saavutused
    ├── POST cgi-bin/api.py/demo/start, reset, resume, pause, speed, next-day
    ├── POST cgi-bin/api.py/demo/trade, cancel-order
    └── POST cgi-bin/api.py/demo/buy-battery, switch-battery, buy-generator
    ⇓
Brauser: chart.js, trading.js, global.js, popup.js, setup.js, stats.js, info.js
    └─ graafik, nupud, raha, aku, taristu, statistika ja teated
```

Kõigi teekondade sisend, vastus ja veakoodid on kirjeldatud dokumendis [04](backend/04-server-ja-manguseansid.md).

**Väga oluline:** `tools/sync_prices.py` ja mänguserver on erinevad protsessid. Mänguserver ei too uusi elektrihindu internetist; hindade kogumine toimub eraldi tööriistaga ja mäng loeb need SQLite'ist. Server kirjutab samasse andmebaasifaili ainult mänguajaloo tabeleid, mille loob käivitumisel `loo_tabelid()`.

## 5. Mängu elutsükkel

1. Andmebaasi kogutakse täielikud ajaloolised hinnapäevad (`python -m tools.sync_prices ...`).
2. Serveri käivitumisel loob `loo_tabelid()` vajadusel tabelid `games`, `transactions` ja `daily_stats`.
3. Simulatsiooni leht laadib ja kutsub `alustaGraafik({ automaatne: true })`. `window.kauplemine.taasta()` küsib `GET cgi-bin/api.py/demo/state`, kas küpsisele vastab mäng. Kui mäng on olemas, laeb `laadiGraafik(seis.date)` selle päeva graafiku, käiv kell pannakse pausile ja mäng jääb ootama Play vajutust. Kui mängu pole, jääb hinnarida tühjaks ja avaneb tutvustus koos raskusastme valikuga.
4. Kui Play vajutamisel aktiivset mängu pole, saadab `window.kauplemine.alusta()` päringu `POST cgi-bin/api.py/demo/start`. Server kasutab olemasolevat mängijatunnust, kui `mangija_olemas()` leiab sellele mänguajaloo, muidu loob uue tunnuse. `Kauplemismang.alusta()` valib päringu välja `difficulty` raskusastmele vastava juhusliku päeva, loob `games` kirje (`loo_mang`), lähtestab raha, aku ja generaatorid ning server seob mängu seansiga.
5. `laadiGraafik()` küsib `cgi-bin/api.py/demo/prices`. Vastuses on 96 ajatemplit, aga ainult praeguseks avanenud hinnad; ülejäänud hinnaväärtused on `null`.
6. `POST cgi-bin/api.py/demo/resume` käivitab serveri mängukella. `kaivitaTaimer()` ajastab brauseris hinnakontrolli serveri kella järgi ning teeb ühe hinnaperioodi kohta ühe `cgi-bin/api.py/demo/prices` päringu (vt [06](backend/06-serveripohine-mangukell.md) ja [07](frontend/07-hinnagraafik-ja-frontend.md)).
7. Mängija teeb ostu või müügi. `trading.js` saadab `action` ja `quantity`. `tehing()` kontrollib need ja loob `ootel_korraldus` kirje. Seda täidetakse kohe ja igas järgmises perioodis kuni `max_tehingu_maht = aku_voimsus * 0.25` MWh ulatuses, kuni kogus on täidetud, korraldus peatatakse (`cgi-bin/api.py/demo/cancel-order`), osatehing ebaõnnestub (nt ostul raha puudumisel; teade `order_notice`) või päev lõpeb. Iga osatehing salvestatakse tabelisse `transactions` (vt [05](backend/05-kauplemisloogika.md)).
8. Iga uue perioodi alguses rakendab `_uuenda_kell()` vajadusel päeva juhusliku sündmuse (vt [11](backend/11-juhuslikud-sundmused.md)), müüb funktsiooni `_arvesta_generaatorite_myyk()` kaudu lõppenud perioodide generaatoritoodangu ja täidab ootel korralduse järgmise osa. Töölaual saab mängu ajal osta generaatoreid ning osta ja vahetada akusid; akuoste ja -vahetust ei lubata, kuni korraldus on ootel (vt [09](backend/09-akud-ja-generaatorid.md)).
9. Kui 180 mängusekundit (`PAEVA_PIKKUS`) täitub, seab server `day_finished`, müüb viimaste perioodide toodangu ja tühistab täitmata korralduse (`order_notice`). Päeva tulemus salvestatakse tabelisse `daily_stats`. Brauser kinnitab päeva lõpu serverilt (`kinnitaPaevaLopp()`) ja kuvab katte „Päev läbi“.
10. „Järgmine päev“ saadab `POST cgi-bin/api.py/demo/next-day`. `uus_paev()` säilitab raha, energia, akud, generaatorid ja kiiruse, võtab uue päeva võrdluspunktiks (`day_start_value`) eelmise päeva lõpu vara väärtuse, vahetab hinnapäeva, planeerib uue päeva sündmuse ja nullib päevakella.
11. Info lehe Reset (`POST cgi-bin/api.py/demo/reset`) kustutab mänguseansi. Küpsis jääb alles, nii et järgmine mäng salvestatakse statistikas sama mängija alla.

## 6. Süsteemi olulised tehnilised kokkulepped

- Andmevahetuseks kasutatakse JSON-i ja HTTP-meetodeid GET/POST.
- Elektrihindade ajatemplid on **Unixi sekundid UTC ajaskaalal**, Eesti kalendripäeva määramiseks kasutatakse `Europe/Tallinn` ajavööndit.
- Hindade andmebaas kasutab ühikut **€/MWh**. Mängu energiaühik on **MWh**, võimsusühik **MW** ja rahaühik **€**.
- Brauser ei saada tehingu hinda, kuupäeva ega serveri hinnapunkti indeksit. Tehingu hind ja mängupäev määratakse serveris; `cgi-bin/api.py/demo/start` ei arvesta päringu `date` välja.
- Vara väärtus (`asset_value`) = raha + akus olev energia realiseeritava väärtusega (`max(hind, 0) * EFEKTIIVSUS`) + seadmete väärtus (`SEADMETE_JAAKVAARTUS = 0.8` korda ostuhinnad). Kasumiprotsent (`profit_percent`) arvutatakse päeva algväärtuse (`day_start_value`) suhtes; seadme ostul vähendab `_arvesta_seadme_ost()` päeva algväärtust 20% ostuhinnast, nii et ost ise päevakasumit (`day_profit`) ei muuda.
- Iga API päring laeb mänguseisu andmebaasist, muudab seda ja salvestab tagasi ühe `BEGIN IMMEDIATE` tehingu sees, nii et samaaegsed päringud käivad järjest (vt [server](backend/04-server-ja-manguseansid.md)).
- Mängupäeva fikseeritud kestus ja 96 perioodi piiravad mängitavate päevade valikut. Aja ülemineku päevad ei kuulu tavapärasesse 96-perioodilisse hulka.

Seotud: [dokumentatsiooni sisukord](README.md), [server](backend/04-server-ja-manguseansid.md), [kauplemisloogika](backend/05-kauplemisloogika.md), [akud ja generaatorid](backend/09-akud-ja-generaatorid.md), [statistika ja saavutused](backend/10-statistika-ja-saavutused.md).

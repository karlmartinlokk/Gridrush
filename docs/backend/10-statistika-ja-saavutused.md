# 10. Statistika, mänguajalugu ja saavutused

## 1. Osade roll

Mänguseis ise (raha, aku, generaatorid, kell) on objektis `Kauplemismang`, mis salvestatakse faili `data/sessions.sqlite3`. Mänguajalugu salvestatakse aga püsivalt samasse SQLite'i faili `data/gridrush.sqlite3`, kus on ka elektrihinnad. Nii jääb statistika alles ka siis, kui mäng lähtestatakse või server taaskäivitatakse.

| Fail | Ülesanne |
|---|---|
| `gridrush/statistics.py` | Tabelite loomine, mängu ja seisu salvestamine, statistika arvutamine (`loe_statistika`) |
| `gridrush/achievements.py` | Saavutuste nimekiri `SAAVUTUSED` ja edenemise arvutus `loe_saavutused` |
| `gridrush/game.py` | Kutsub `loo_mang` (meetodis `alusta()`) ja `salvesta_seis` (meetodi `_salvesta_ajalugu` kaudu) |
| `gridrush/api.py` | `GET cgi-bin/api.py/stats`; lisab saavutused ka tehingu ja uue päeva vastusesse |
| `public_html/stats.html`, `js/stats.js` | Statistikaleht: graafikud, kaardid, saavutused, tehingute tabel |
| `public_html/js/global.js` | Uute saavutuste tuvastamine (`kasitleSaavutusi`, `kontrolliSaavutusi`) ja ikoonide kaart `achievementIcons` |
| `public_html/js/popup.js`, `css/popup.css` | Saavutuse hüpikakna kuvamine (`naitaSaavutust`) |

Mängija tunnus `player_id` on sama väärtus, mis küpsises `gridrush_session` (eluiga `KUPSISE_KESTUS` = 365 päeva). `alusta_mang()` kasutab olemasolevat tunnust uuesti ainult siis, kui `mangija_olemas(tunnus)` leiab tabelist `games` vähemalt ühe rea. Muul juhul luuakse uus juhuslik tunnus `secrets.token_urlsafe(32)` abil.

## 2. Andmebaasi tabelid

`loo_tabelid()` loob kolm tabelit ja kaks indeksit (`idx_games_player`, `idx_transactions_game`) käsuga `CREATE TABLE IF NOT EXISTS`. Funktsiooni kutsutakse testserveri käivitamisel ja CGI-skriptis iga päringu alguses. Ühenduse annab kontekstihaldur `uhendus()`: see kasutab `db.yhenda()`, seab `row_factory = sqlite3.Row` ja teeb ploki lõpus commiti (`with db:`).

### `games` – üks rida mängu kohta

| Väli | Tähendus |
|---|---|
| `id` | Mängu ID (`AUTOINCREMENT`), mälus `Kauplemismang.game_id` |
| `player_id` | Mängija tunnus |
| `started_at` | Loomise aeg (`CURRENT_TIMESTAMP`, UTC) |
| `initial_balance` | Algsumma (`Kauplemismang.algsumma` = `1000.0`) |
| `last_value` | Viimati salvestatud vara väärtus (`asset_value`) |
| `peak_value` | Suurim seni nähtud vara väärtus |
| `play_seconds` | Mängu kestus päris sekundites (`tegelik_manguaeg`) |

### `transactions` – üks rida iga täidetud osatehingu kohta

| Väli | Tähendus |
|---|---|
| `game_id`, `day_number` | Mäng ja mängupäeva number |
| `market_timestamp` | Hinnaperioodi algus (Unix-aeg) |
| `action` | `buy` või `sell` (`CHECK`-piirang) |
| `quantity` | Selles osas täidetud kogus MWh-des |
| `price` | Perioodi turuhind EUR/MWh |
| `cash_change` | Tegelik rahamuutus; müügil sisaldab tegurit `EFEKTIIVSUS` (0,95) |
| `balance_after`, `energy_after` | Raha ja aku energia pärast tehingut |
| `capacity` | Tehingu hetkel aktiivse aku maht |
| `created_at` | Salvestamise päris aeg (`CURRENT_TIMESTAMP`, UTC) |

Korraldus, mida täidetakse aku võimsuse piires mitme perioodi jooksul ([05](05-kauplemisloogika.md)), tekitab iga täidetud osa kohta eraldi rea: `_teosta_osatehing` kutsub iga osa järel `_salvesta_ajalugu(tehing=...)`. Generaatorite automaatne müük (`_arvesta_generaatorite_myyk`) tabelisse `transactions` ei jõua. See muudab ainult raha ja seega vara väärtust ([09](09-akud-ja-generaatorid.md)).

### `daily_stats` – üks rida lõpetatud mängupäeva kohta

| Väli | Tähendus |
|---|---|
| `game_id`, `day_number` | Primaarvõti `(game_id, day_number)` |
| `market_date` | Päeva ajalooline kuupäev (`seis["date"]`) |
| `start_value` | Päeva võrdlusväärtus `paeva_algvaartus` |
| `end_value` | Vara väärtus päeva lõpus |
| `profit` | `end_value - start_value`, ümardatud 2 kohani |

## 3. Millal andmeid salvestatakse

`loo_mang(player_id, algsumma)` lisab tabelisse `games` uue rea, kus `last_value` ja `peak_value` võrduvad algsummaga, ning tagastab `lastrowid`. Seda kutsub ainult `Kauplemismang.alusta()`. Kui samas seansis oli juba mäng (`game_id` pole `None`), salvestatakse enne uue rea loomist eelmise mängu viimane seis.

Kõik ülejäänud kirjutamised käivad läbi `Kauplemismang._salvesta_ajalugu(tehing=None, tipp=None)`. Kui `game_id` või `hinnad` puudub, see ei tee midagi. Muul juhul koostab see `_seis()` ja kutsub `salvesta_seis(game_id, seis, manguaeg, tipp, paeva_algvaartus, tehing)`.

| Kutsuja | Millal | Mida lisaks kirjutatakse |
|---|---|---|
| `_uuenda_kell()` lõpus | Iga kellauuendus, kui kell käib (`kaib`) | `tipp` vahele jäänud perioodide põhjal |
| `_teosta_osatehing()` | Iga täidetud osatehing | Rida tabelisse `transactions` |
| `osta_generaator()` | Pärast generaatori ostu | – |
| `uus_paev()` | Enne järgmisele päevale liikumist | – |
| `alusta()` | Enne uue mängu loomist (eelmine mäng) | – |

Kuna `_uuenda_kell()` käivitub peaaegu iga mänguga seotud päringu alguses (`seis()`, `hinnad_nahtavad()`, tehing jne), uueneb käiva mängu rida `games` sisuliselt iga päringuga. Pausi ajal `_uuenda_kell()` kohe lõpetab ja midagi ei salvestata. `osta_aku()` ja `vaheta_aku()` ise `_salvesta_ajalugu` ei kutsu; muutus jõuab andmebaasi järgmise salvestusega (nt käiva kella järgmine uuendus või `uus_paev()`).

`salvesta_seis` teeb ühe ühenduse (ühe transaktsiooni) jooksul kuni kolm sammu:

1. **`UPDATE games`:** `last_value = asset_value`, `peak_value = MAX(peak_value, max(tipp, asset_value))`, `play_seconds = manguaeg`.
2. **`INSERT INTO transactions`**, kui anti `tehing`. Väljad `action`, `quantity` ja `cash_change` tulevad tehingust, ülejäänud väärtused `seis`-ist.
3. **`INSERT OR IGNORE INTO daily_stats`**, kui `seis["day_finished"]` on tõene. Primaarvõtme tõttu jääb alles ainult esimene päeva lõpu salvestus, hilisemad (nt `uus_paev()` oma) jäetakse vahele.

Kui tehingu salvestamisel tekib `sqlite3.Error`, taastab `_teosta_osatehing` raha ja energia eelmised väärtused ning viga jõuab serverisse (vastus 503). `osta_generaator()` võtab samamoodi tagasi ostu ja `paeva_algvaartus` muutuse.

### Vara väärtus, tipp ja mänguaeg

- **`asset_value`** = raha + akus oleva energia realiseeritav väärtus (`energia * max(hind, 0) * EFEKTIIVSUS`) + seadmete väärtus (`SEADMETE_JAAKVAARTUS` = 0,8 ostuhindade summast). Arvutab `_vara_vaartus(hind)`, täpsemalt [09](09-akud-ja-generaatorid.md).
- **`tipp`:** kui kell liigub ühe uuendusega üle mitme perioodi, arvutab `_uuenda_kell()` vara väärtuse iga vahele jäänud perioodi hinnaga (enne ja pärast ootel korralduse täitmist) ning annab suurima `salvesta_seis`-ile. Nii ei jää lühiajaline tipp `peak_value`-st välja ka siis, kui päringuid tuleb harva.
- **`play_seconds`** on `tegelik_manguaeg`, ehk kella käimise ajal möödunud **päris** sekundid. Päeva lõpus piiratakse seda päeva järelejäänud ajaga (`jaanud_aeg / kiirus`), nii et 5× kiirusel kestab mängupäev statistikas umbes 36 sekundit.

### Päevakasum ja seadmeostud

Päeva võrdluspunkt `paeva_algvaartus` on mängu alguses `algsumma`. `uus_paev()` asendab selle eelmise päeva lõpu `asset_value`-ga. Aku või generaatori ostul vähendab `_arvesta_seadme_ost(ostuhind)` võrdluspunkti 20% ostuhinna võrra (`ostuhind * (1 - SEADMETE_JAAKVAARTUS)`). Seega on ostu järel vara väärtus ja võrdluspunkt mõlemad sama palju väiksemad ning ost ei paista päeva kahjumina. Sama väärtust kasutavad ka `day_profit`, `day_start_value` ja `profit_percent` mänguseisus.

## 4. `loe_statistika(player_id, game_id=None)`

Funktsioon teeb ühe transaktsiooni (`BEGIN`) sees neli päringut. Kõik tingimused filtreerivad `g.player_id = ?` järgi, `game_id` andmisel lisandub `AND g.id = ?`. Tulemus on üks sõnastik.

**Tabelist `games`:**

| Väli | Arvutus |
|---|---|
| `games_started` | Mängude arv |
| `total_profit` | `SUM(last_value - initial_balance)`, sisaldab ka käiva mängu hetkeväärtust |
| `best_value` | `MAX(peak_value)` |
| `play_seconds`, `play_minutes` | Mänguaja summa sekundites / minutites |

**Tabelist `transactions`:**

| Väli | Arvutus |
|---|---|
| `total_trades`, `buy_count`, `sell_count` | Osatehingute (ridade) arv |
| `energy_bought`, `energy_sold` | `quantity` summa tegevuse kaupa |
| `lowest_buy`, `highest_sell` | Madalaim ostuhind, kõrgeim müügihind |
| `average_buy`, `average_sell` | Kogusega kaalutud keskmine `price` |
| `negative_buys`, `negative_energy_bought` | Negatiivse hinnaga ostude arv ja kogus |
| `full_battery`, `empty_battery` | Ostud, mille järel aku oli täis; müügid, mille järel tühi |
| `trade_periods` | Erinevate `market_timestamp` väärtuste arv |
| `full_battery_periods`, `empty_battery_periods` | Sama, ainult täis/tühja aku tehingutega perioodid |

Täis ja tühja aku tingimused kasutavad tolerantsi `0.000001` (`energy_after >= capacity - 0.000001`, `energy_after <= 0.000001`). Keskmised hinnad on turuhinnad: müügi tegelik tulu on 5% väiksem, sest `price` veerg ei sisalda tegurit `EFEKTIIVSUS`.

**Tabelist `daily_stats` (Pythonis):**

| Väli | Arvutus |
|---|---|
| `days_played` | Lõpetatud päevade arv |
| `profitable_days`, `profitable_days_percent` | Päevad, kus `profit > 0`, ja nende osakaal (1 koht) |
| `best_day`, `worst_day` | Suurim ja väikseim `profit`, päevade puudumisel `None` |
| `longest_streak` | Pikim järjestikuste kasumlike päevade seeria; uue mänguga algab seeria nullist |
| `daily_history` | Viimased 90 päeva (`game_id`, `day_number`, `start_value`, `end_value`, `profit`) |

**Tehingute ajalugu:** `transactions` sisaldab viimased 100 rida (`ORDER BY t.id DESC`) väljadega `day_number`, `action`, `quantity`, `price`, `cash_change` ja `created_at`. Viimane on `strftime('%s', ...)` abil Unix-sekunditeks teisendatud string.

## 5. `GET cgi-bin/api.py/stats`

| Parameeter | Väärtus | Tähendus |
|---|---|---|
| `scope` | `all` (vaikimisi) | Mängija kogu ajalugu |
| `scope` | `game` | Ainult aktiivne mäng (`mang.game_id`) |

Töökäik `do_GET` harus:

1. Kui `scope` ei ole `all` ega `game`, tuleb vastus `400` (`"Vigane statistikaperiood."`).
2. Aktiivse mängu korral kutsutakse kõigepealt `mang.seis()`. See käivitab `_uuenda_kell()`, mis käiva kella korral salvestab värske seisu, et statistika ei jääks kellast maha. Pausi ajal midagi ei salvestata.
3. `kogu_statistika = loe_statistika(tunnus)` arvutatakse alati.
4. `scope=game` puhul tehakse teine päring `game_id=mang.game_id`-ga. Kui aktiivset mängu pole, kasutatakse `game_id=0`, mis ei vasta ühelegi reale, ja tulemuseks on nullid ning tühjad loendid.
5. `sqlite3.Error` korral tuleb vastus `503`.

Vastus:

```json
{
  "stats": { "...": "loe_statistika väljund valitud ulatuses" },
  "achievements": [ "...loe_saavutused(kogu_statistika)..." ],
  "active_game": true
}
```

**Saavutused arvutatakse alati kogu ajaloo põhjal**, olenemata valitud `scope`-st. Lisaks lisab `Kasitleja.vasta_post` välja `achievements` ka `cgi-bin/api.py/demo/trade` ja `cgi-bin/api.py/demo/next-day` vastustesse (`loe_saavutused(loe_statistika(mang.player_id))`), et simulatsioonileht saaks teavituse kohe näidata.

Info lehe lähtestus (`cgi-bin/api.py/demo/reset`, `Kasitleja.lopeta`) kustutab ainult mänguseansi ja peatab mängu (`peata()`, mis käiva kella korral salvestab enne viimase seisu). Andmebaasi ridu ei kustutata ja küpsis jääb alles, nii et järgmine mäng seotakse sama `player_id`-ga ning kogu ajalugu ja saavutused säilivad.

## 6. Saavutused – `gridrush/achievements.py`

`SAAVUTUSED` on 36 ennikust koosnev loend kujul `(id, nimi, kirjeldus, näitaja, eesmärk)`. `näitaja` on `loe_statistika` väljundi võti. `loe_saavutused(statistika)` käib loendi läbi ja tagastab iga saavutuse kohta:

| Väli | Väärtus |
|---|---|
| `id`, `name`, `description` | Ennikust |
| `current` | `min(väärtus, eesmärk)`, ümardatud 2 kohani |
| `target` | Eesmärk |
| `progress` | Edenemine protsentides (0–100, 1 koht) |
| `unlocked` | `väärtus >= eesmärk` |

Väärtus loetakse kujul `max(0, statistika.get(näitaja, 0) or 0)`, nii et `None` (nt `best_day` ilma päevadeta) ja negatiivne väärtus loevad nulliks. Saavutusi **ei salvestata eraldi**: avatud olek arvutatakse igal päringul ajaloo põhjal uuesti. Kui ajalugu on alles, on ka saavutus avatud.

Saavutused näitajate kaupa:

| Näitaja | Eesmärgid | Teema |
|---|---|---|
| `energy_bought` | 25, 250, 1000 MWh | Ostetud elekter |
| `energy_sold` | 25, 250, 1000, 5000 MWh | Müüdud elekter |
| `negative_energy_bought` | 25, 250 MWh | Negatiivse hinnaga ost |
| `full_battery_periods` | 5, 25 | Aku täis eri perioodidel |
| `empty_battery_periods` | 5, 100 | Aku tühi eri perioodidel |
| `trade_periods` | 50, 250, 1500, 5000 | Kauplemine eri perioodidel |
| `days_played` | 7, 15, 50, 150 | Lõpetatud päevad |
| `profitable_days` | 10, 30, 100 | Kasumlikud päevad |
| `longest_streak` | 10, 20 | Järjestikused kasumlikud päevad |
| `best_day` | 500, 1500 € | Ühe päeva kasum |
| `best_value` | 3000, 10 000, 25 000, 100 000, 250 000 € | Vara tippväärtus |
| `play_minutes` | 30, 120, 600 | Mänguaeg |

Mõne saavutuse `id` ei vasta enam eesmärgile (nt `trades_10` nõuab 50 perioodi, `streak_5` 10 päeva, `double_money` 3000 €). ID-d on püsivad võtmed: neid kasutavad `achievementIcons` ja brauseri `localStorage`. ID muutmisel tunduks juba avatud saavutus uuena.

## 7. Statistikaleht – `stats.html` ja `stats.js`

**Andmete laadimine.** `laadiStatistika()` küsib `GET cgi-bin/api.py/stats?scope=<valik>`. Valik `#stats-scope` on vaikimisi **„Praegune mäng“** (`game`), teine võimalus on „Kogu ajalugu“ (`all`). Leht laadib andmed pärast fondi „Nata Sans“ laadimist, valiku muutmisel ja iga 5 sekundi järel, kui vaheleht on nähtav (`document.hidden`). Loendur `paringuNumber` jätab kõrvale vastuse, mis saabub pärast uuemat päringut. Laadimise ajal eraldi teadet ei näidata; vea korral tuleb hüpikteade `Viga: …`.

**Graafikud** (Chart.js 4, CDN-ist). Nupud `.chart-buttons` vahetavad kahe lõuendi vahel. Kui `daily_history` on tühi, on näha kohatäide „Graafikute kuvamiseks lõpeta esimene mängupäev“.

| Graafik | Funktsioon | Sisu |
|---|---|---|
| Varade väärtuse ajalugu (`#asset-chart`) | `looVaraGraafik` | Joon; iga mäng on eraldi andmeseeria (`leiaManguJooned`), mis algab esimese päeva `start_value`-st ja jätkub iga päeva `end_value`-ga |
| Kasum päevade kaupa (`#profit-chart`) | `looKasumiGraafik` | Tulp päeva `profit` kohta, kahjumipäev värviga `--color-loss`; vähemalt 5 tulbakohta |

X-telg on läbiv päevade järjekorranumber valitud ulatuses (mitte `day_number`). Server saadab ainult viimased 90 päeva, seega nihutatakse algust: `algus = days_played - daily_history.length`. Värvid tulevad CSS-muutujatest (`cssVarv`, `cssVarvAlfaga`).

**Kaardid ja detailid** (`kuvaStatistika`):

| Plokk | Väljad |
|---|---|
| Kuus kaarti | `total_profit`, `best_value`, `total_trades`, `days_played`, `profitable_days_percent`, `play_seconds` |
| MÜÜK | `sell_count`, `energy_sold`, `highest_sell`, `average_sell` |
| PÄEVAD | `best_day`, `worst_day`, `longest_streak`, `games_started` |
| OST | `buy_count`, `energy_bought`, `lowest_buy`, `average_buy` |

Kasumiväljad värvitakse `kuvaKasum` abil (klass `stats-positive` / `stats-negative`). Väljad `full_battery`, `empty_battery`, `negative_buys`, `negative_energy_bought`, `trade_periods`, `full_battery_periods`, `empty_battery_periods`, `profitable_days` ja `play_minutes` tulevad API-st, kuid lehel neid otse ei kuvata. Osa neist kasutavad saavutused.

**Saavutused** (`kuvaSaavutused`). Loendur `#achievement-count` näitab avatud saavutuste arvu kujul `avatud / kokku`. `#achievement-battery` on aku, mille pulkadest on täidetud nii mitu, kui palju saavutusi on avatud. Iga kaart näitab nime, kirjeldust ja ikooni (`looSvgIkoon`, `img/icons/achievements.svg`). Avatud kaardil on linnuke, lukus kaardil `current / target`, `<progress>` ja luku ikoon.

**Tehingute ajalugu** (`kuvaTehingud`). Tabel näitab viimast 100 osatehingut veergudega Päev, Aeg, Tegevus (Ost/Müük), Kogus, Hind ja Raha muutus. Aeg on `created_at` ehk salvestamise **päris** aeg (`Intl.DateTimeFormat`, `Europe/Tallinn`), mitte ajaloolise hinnaperioodi aeg.

## 8. Saavutuste hüpikteated – `global.js` ja `popup.js`

`kasitleSaavutusi(saavutused)` võrdleb avatud saavutuste ID-sid brauseri `localStorage` võtmega `gridrush-unlocked` (`SAAVUTUSTE_VOTI`):

1. `loeTeadaolevad()` loeb salvestatud ID-de massiivi. Puuduva või vigase väärtuse korral tagastab `null`.
2. Kui salvestatud massiiv on olemas, näidatakse iga uue ID kohta `naitaSaavutust(saavutus)` (`popup.js`).
3. `salvestaTeadaolevad()` kirjutab praegu avatud ID-d tagasi.

Esimesel korral (võti puudub) teateid ei näidata, vaid salvestatakse ainult lähteseis. Nii ei tule vanade saavutuste teateid korraga. `localStorage` vead püütakse kinni: kui salvestus pole kättesaadav, tagastab `loeTeadaolevad()` `null` ja teateid lihtsalt ei tule. Teade lisatakse konteinerisse `.popup-container` (`aria-live="polite"`), mida kasutavad ka tavalised mänguteated ([07](../frontend/07-hinnagraafik-ja-frontend.md)). 8 sekundi (`SAAVUTUSE_KESTUS`) pärast saab see klassi `leaving` ja eemaldub pärast animatsiooni (`animationend`).

| Leht | Millal kontrollitakse |
|---|---|
| `index.html` | Lehe laadimisel `kontrolliSaavutusi()` (`cgi-bin/api.py/stats?scope=all`); pärast `cgi-bin/api.py/demo/trade` ja `cgi-bin/api.py/demo/next-day` vastust `kauplemiseAPI` kaudu (`trading.js`). Lisaks kutsub `chart.js` `kontrolliSaavutusi()` välja siis, kui ootel korraldus täitub (`pending_order` kaob hinnapäringu vastusest), päeva lõpus (`kinnitaPaevaLopp`) ning mängu ajal iga 10 s järel (`SAAVUTUSTE_KONTROLL_MS`). Need on vajalikud, sest korralduse osad, vara väärtuse tipp ja päeva kasum salvestatakse mängukella uuenemisel, mille vastused (`cgi-bin/api.py/demo/prices`, `cgi-bin/api.py/demo/state`) saavutusi ei sisalda |
| `setup.html` | Lehe laadimisel `kontrolliSaavutusi()` |
| `stats.html` | Iga `laadiStatistika()` järel (ka 5 s intervalliga). `kontrolliSaavutusi` jäetakse vahele, sest `laadiStatistika` on olemas |
| `info.html` | Ei kontrollita, sest `global.js` pole lehele lisatud (`popup.js` on, kuid ainult lähtestuse teadete jaoks) |

Kell võib ootel korralduse osi täita ka tehingupäringute vahel. Selle tulemusel avanenud saavutuse teade tuleb järgmise tehingu või uue päeva vastusega, lehe laadimisel või statistikalehe järgmise päringuga.

## 9. Piirangud ja tähelepanekud

- `total_trades`, `buy_count` ja `sell_count` loevad **osatehinguid**, mitte mängija antud korraldusi. Mitme perioodi jooksul täidetud korraldus annab mitu tehingut. Mänguseisu `day_trades` (`paeva_tehinguid`) loeb seevastu korraldusi.
- `trade_periods` ja `*_battery_periods` loevad erinevaid `market_timestamp` väärtusi üle kõigi mängude. Kui sama ajalooline päev tuleb mitmes mängus uuesti ette, loeb sama periood ainult üks kord.
- Generaatorite automaatmüük ei lähe müügistatistikasse (`energy_sold`, `sell_count`). See mõjutab ainult `asset_value`, `total_profit`, `best_value` ja päevakasumit.
- `total_profit` arvestab seadmeid 80% väärtusega, nii et seadmeost vähendab kogukasumit 20% ostuhinnast, ehkki päevakasumis seda kadu ei näidata.
- Statistika on seotud küpsisega. Küpsiste kustutamisel saab mängija uue `player_id`. Vana ajalugu jääb andmebaasi, kuid sellele ei pääse enam ligi.
- Ajalugu kirjutab klient ainult serveri kaudu: tehingu hind, kogus ja vara väärtus arvutatakse serveris, mitte brauseris ([08](08-anti-cheat.md)).

Seotud: [SQLite'i andmebaas](03-sqlite-andmebaas.md), [serveri API](04-server-ja-manguseansid.md), [kauplemisloogika](05-kauplemisloogika.md), [mängukell](06-serveripohine-mangukell.md), [akud ja generaatorid](09-akud-ja-generaatorid.md).

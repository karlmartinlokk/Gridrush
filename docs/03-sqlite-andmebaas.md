# 03. SQLite'i andmebaas ja hinnakirjete salvestamine

## 1. Milleks andmebaas?

Mäng vajab ajaloolisi hindu paljude erinevate päevade kohta. Iga brauseriseansi alustamisel Eleringilt hindu uuesti küsimine suurendaks välisest teenusest sõltumist ja aeglustaks mängu. Seetõttu hoitakse eelnevalt kogutud hinnad **SQLite'i failis**.

Samas failis on kaht liiki andmed:

| Andmed | Tabelid | Moodul | Kes kirjutab |
|---|---|---|---|
| Ajaloolised elektrihinnad | `electricity_prices` | `gridrush/db.py` | `tools/sync_prices.py` |
| Mänguajalugu ja statistika | `games`, `transactions`, `daily_stats` | `gridrush/statistics.py` | `gridrush/game.py` mängu ajal |

Mängija **käimasolev** seis (raha, aku, generaatorid, ootel korraldus, mängukell) selles andmebaasis ei asu: `Kauplemismang` objekt salvestatakse eraldi faili `data/sessions.sqlite3` (vt [server](04-server-ja-manguseansid.md)). Siia kirjutatakse sellest seisust ainult statistika jaoks vajalik väljavõte.

## 2. Andmebaasi asukoht ja hinnatabel

Andmebaaside kausta valib `leia_andmekaust()` ning sellest tulevad konstandid `ANDMEKAUST` ja `DB_PATH = ANDMEKAUST / "gridrush.sqlite3"`. Kaust valitakse järgmises järjekorras:

1. keskkonnamuutuja `GRIDRUSH_DATA`, kui see on seatud (CGI-skript seab selle serveris `deploy.sh` poolt kirjutatud tee järgi);
2. `/var/lib/web_data/<kasutajatunnus>`, kui see kaust on olemas – ülikooli serveris `first.cs.ut.ee` saab veebiserver kirjutada ainult sinna, sest kodukaustad on tema jaoks ainult loetavad;
3. muul juhul projekti juurkausta `data/` alamkataloog, sõltumata sellest, millisest töökataloogist Python käivitati.

Sama kausta kasutab ka seansside andmebaas `sessions.sqlite3` (`gridrush/sessions.py`). Allpool ja teistes peatükkides tähendab `data/` seda valitud kausta. `yhenda()` loob vajadusel **kataloogi**, loob SQLite'i ühenduse ja täidab `CREATE TABLE IF NOT EXISTS`.

```sql
CREATE TABLE IF NOT EXISTS electricity_prices (
    timestamp INTEGER PRIMARY KEY,
    price REAL NOT NULL
);
```

| Veerg | SQLite'i tüüp | Tähendus |
|---|---|---|
| `timestamp` | `INTEGER` | Hinnaperioodi alguse Unixi ajatempel sekundites; primaarvõti |
| `price` | `REAL NOT NULL` | Elektrihind eurodes megavatt-tunni kohta (€/MWh) |

**Üks rida = üks 15-minutiline hinnaperiood.** Esitatakse perioodi algus, mitte lõpp. `timestamp` primaarvõtmena ei luba sama ajahetke teist korda lisada. Kuupäeva ega riigi nime ei ole eraldi veerus: päev tuletatakse ajatemplist Eesti ajavööndis; sinna salvestatakse juba Eesti hinnad.

## 3. Hinnatabeli funktsioonid – `db.py`

### `yhenda()`

**Sisend:** puudub. **Tagastus:** avatud `sqlite3.Connection`.

1. Loob andmebaasifaili kausta `mkdir(exist_ok=True)` abil.
2. Avab `sqlite3.connect(DB_PATH)`.
3. Tagab tabeli `electricity_prices` olemasolu.
4. Tagastab ühenduse; selle sulgemine jääb kutsuja vastutuseks.

Tabeli loomine käivitatakse iga ühenduse loomisel, ka siis, kui ühendust kasutab `statistics.py`. See lihtsustab esmast käivitamist, kuid tootmises võiks skeemi loomise ja päringute tegemise lahutada. Statistikatabeleid `yhenda()` ei loo (vt punkt 4).

### `vanim_hind()`

**Tagastus:** esimene `(timestamp, price)` paar või `None`, kui tabel on tühi.

```sql
SELECT timestamp, price
FROM electricity_prices
ORDER BY timestamp ASC
LIMIT 1;
```

Funktsiooni kasutab `sync_prices status` vanima kirje kuvamiseks. Ühendus suletakse `finally` plokis ka vea tekkimisel.

### `salvesta_hinnad(hinnad)`

**Sisend:** sõnastike loend, nt `[{"timestamp": ..., "price": ...}, ...]`.

**Tagastus:** **uute** kirjete arv täisarvuna; ei tagasta kogu tabeli suurust.

```sql
INSERT OR IGNORE INTO electricity_prices (timestamp, price)
VALUES (?, ?);
```

`executemany` lisab kogu loendi ühe ühenduse kaudu. `INSERT OR IGNORE` tähendab, et olemasoleva ajatempliga kirje jäetakse vahele. `db.total_changes` väärtuste vahe enne ja pärast päringut annab lisatud kirjete arvu. `db.commit()` kinnitab muudatused ning `finally` sulgeb ühenduse.

**Oluline nüanss:** olemasoleva ajatembli hinna *muutust* see funktsioon ei salvesta – konfliktis kirje jäetakse teadlikult alles. Kui Elering parandaks ajaloolist hinda, vajaks selle ajakohastamine `UPDATE` või `ON CONFLICT DO UPDATE` lahendust.

### `loe_paev(paev)`

**Sisend:** `date` objekt või ISO-kuupäevatekst.

**Tagastus:** ajatembli järgi kasvavalt järjestatud sõnastike loend. Kui hinnakirjeid pole, tagastatakse tühi loend; selle funktsiooni sees päevapikkust ei kontrollita (seda teevad `sync_prices.taielik_paev` ja `Kauplemismang._loe_taispaev`).

Päeva algus ja lõpp leitakse `paeva_piirid(paev)` abil. Kood kasutab parameetritega SQL-i:

```sql
SELECT timestamp, price
FROM electricity_prices
WHERE timestamp >= ? AND timestamp < ?
ORDER BY timestamp;
```

Ajavahemik `[algus, lopp)` on oluline, sest järgmise päeva täpselt kell 00:00 algav hind ei tohi käesolevasse päeva sattuda. SQL-i küsimärgid seovad väärtused parameetritena ega pane kuupäeva otse SQL-stringi sisse.

Tulemus teisendatakse kujule:

```python
[
    {"timestamp": aeg, "price": hind}
    for aeg, hind in read
]
```

### `statistika()`

```sql
SELECT COUNT(*), MAX(timestamp)
FROM electricity_prices;
```

Tagastab `(kirjete_arv, uusim_timestamp)`; kui tabel on tühi, on uusim ajatempel `None`. Seda kasutavad käsureatööriista seisuteated ja esmakäivituse loogika. Nimest hoolimata ei ole sel funktsioonil seost mängija statistikaga (`statistics.py`).

### `paevade_amplituudid()`

See on üks mängu jaoks olulisimaid funktsioone, sest mitte iga andmebaasis esinev kuupäev ei ole mängukõlblik. Seda kutsuvad `Kauplemismang.alusta()` (alguspäeva valik) ja `Kauplemismang.uus_paev()` (järgmine päev); amplituudi järgi jagatakse päevad raskusastmetesse (vt [mängukell](06-serveripohine-mangukell.md)).

1. Loeb **ühe päringuga** kõik hinnakirjed (`timestamp`, `price`) järjestatult.
2. Teisendab iga ajatembli Eesti kohalikuks kuupäevaks: `datetime.fromtimestamp(aeg, EESTI_AEG).date()`.
3. Rühmitab kirjed Pythonis kuupäevade kaupa.
4. Arvutab iga päeva eeldatavad ajatemplid sammuga 900 sekundit.
5. Lubab ainult päevad, kus oodatud kirjete arv on **96** ja tegelikud ajatemplid langevad täpselt oodatud järjestusega kokku.
6. Arvutab igale sobivale päevale hinnaamplituudi `max(hinnad) - min(hinnad)` (€/MWh).
7. Tagastab sõnastiku `{ISO-kuupäev: amplituud}`.

Kui ühe päeva kirjed on näiteks järjend `[00:00, 00:15, 00:45, ...]` ja 00:30 puudub, siis see päev ei sobi, isegi kui mõni teine timestamp suurendaks kirjete arvu 96-ni. Kontrollitakse täpset järjestust ja väärtusi.

## 4. Mänguajaloo tabelid – `statistics.py`

Tabelid loob `loo_tabelid()` ühe `executescript` käsuga (`CREATE TABLE IF NOT EXISTS`). Seda kutsutakse testserveri käivitamisel ja CGI-skriptis iga päringu alguses. Siin on skeem lühidalt; arvutused, `cgi-bin/api.py/stats` vastus ja saavutused on kirjeldatud dokumendis [statistika ja saavutused](10-statistika-ja-saavutused.md).

### `games` – üks rida ühe mängu kohta

| Veerg | Tüüp | Tähendus |
|---|---|---|
| `id` | `INTEGER PRIMARY KEY AUTOINCREMENT` | Mängu ID (`Kauplemismang.game_id`) |
| `player_id` | `TEXT NOT NULL` | Mängija tunnus, sama väärtus mis küpsises `gridrush_session` |
| `started_at` | `TEXT DEFAULT CURRENT_TIMESTAMP` | Mängu loomise aeg (UTC) |
| `initial_balance` | `REAL NOT NULL` | Algsumma (`Kauplemismang.algsumma`, praegu 1000.0 €) |
| `last_value` | `REAL NOT NULL` | Viimane salvestatud vara väärtus (`asset_value`) |
| `peak_value` | `REAL NOT NULL` | Suurim seni nähtud vara väärtus |
| `play_seconds` | `REAL NOT NULL DEFAULT 0` | Päris sekundid, mil mängukell käis (`tegelik_manguaeg`) |

Rida luuakse `loo_mang(player_id, algsumma)` abil iga `Kauplemismang.alusta()` kutsel; `last_value` ja `peak_value` võrduvad alguses algsummaga. `mangija_olemas(player_id)` kontrollib, kas tunnusega on mõni rida olemas – nii saab server pärast restarti või seansi aegumist sama küpsise tunnust edasi kasutada ja varasem statistika jääb mängijaga seotuks (vt [server](04-server-ja-manguseansid.md)).

### `transactions` – üks rida ühe täidetud osatehingu kohta

| Veerg | Tüüp | Tähendus |
|---|---|---|
| `id` | `INTEGER PRIMARY KEY AUTOINCREMENT` | Tehingu ID |
| `game_id` | `INTEGER NOT NULL REFERENCES games(id)` | Mäng |
| `day_number` | `INTEGER NOT NULL` | Mängupäeva järjekorranumber (1, 2, ...) |
| `market_timestamp` | `INTEGER NOT NULL` | Hinnaperioodi algus (sama mis `electricity_prices.timestamp`) |
| `action` | `TEXT NOT NULL CHECK (action IN ('buy', 'sell'))` | Ost või müük |
| `quantity` | `REAL NOT NULL` | Selles perioodis täidetud kogus (MWh) |
| `price` | `REAL NOT NULL` | Perioodi börsihind (€/MWh) |
| `cash_change` | `REAL NOT NULL` | Raha muutus; müügil sisaldab efektiivsuskadu (`EFEKTIIVSUS`) |
| `balance_after`, `energy_after`, `capacity` | `REAL NOT NULL` | Raha, akus olev energia ja aktiivse aku mahutavus pärast tehingut |
| `created_at` | `TEXT DEFAULT CURRENT_TIMESTAMP` | Päris salvestusaeg (UTC) |

Rida lisatakse `Kauplemismang._teosta_osatehing()` kaudu. Kuna suur korraldus täitub aku võimsuse piires mitme 15-minutilise perioodi jooksul (`ootel_korraldus`), tekib ühest kasutaja korraldusest mitu rida – üks iga perioodi osatehingu kohta (vt [kauplemisloogika](05-kauplemisloogika.md)). Generaatorite automaatne müük (`_arvesta_generaatorite_myyk`) ja seadmete ostud siia tabelisse **ei** satu.

### `daily_stats` – üks rida ühe lõppenud mängupäeva kohta

| Veerg | Tüüp | Tähendus |
|---|---|---|
| `game_id` | `INTEGER NOT NULL REFERENCES games(id)` | Mäng |
| `day_number` | `INTEGER NOT NULL` | Mängupäeva number |
| `market_date` | `TEXT NOT NULL` | Päris kalendripäev, mille Eleringi hinnad mängus olid (ISO `YYYY-MM-DD`) |
| `start_value` | `REAL NOT NULL` | Päeva algväärtus (`paeva_algvaartus`) |
| `end_value` | `REAL NOT NULL` | Vara väärtus päeva lõpus |
| `profit` | `REAL NOT NULL` | `round(end_value - start_value, 2)` |

Primaarvõti on `(game_id, day_number)`. Rida lisatakse `INSERT OR IGNORE` abil siis, kui seisus on `day_finished` tõene, seega salvestatakse iga päev ainult üks kord. `start_value` on esimesel päeval algsumma ja järgmistel päevadel eelmise päeva lõppväärtus; seadme ostmisel vähendab `_arvesta_seadme_ost()` seda ostuhinna mittetagastatava osa võrra (vt [akud ja generaatorid](09-akud-ja-generaatorid.md)). `market_date` salvestatakse, kuid `loe_statistika()` seda praegu päevaajaloos ei tagasta.

### Indeksid ja võõrvõtmed

```sql
CREATE INDEX IF NOT EXISTS idx_games_player ON games(player_id);
CREATE INDEX IF NOT EXISTS idx_transactions_game ON transactions(game_id);
```

Indeksid kiirendavad mängija ja mängu järgi filtreerimist, mida teeb `loe_statistika()`. `REFERENCES games(id)` on skeemis kirjas, kuid SQLite jõustab võõrvõtmeid ainult `PRAGMA foreign_keys = ON` korral, mida kood ei sea; seosed tagab praktikas see, et `game_id` tuleb alati `loo_mang()` tagastusest.

### Millal kirjutatakse?

Peale mängurea loomise (`loo_mang`) käivad kõik kirjutamised `salvesta_seis(game_id, seis, manguaeg, tipp, paeva_algvaartus, tehing=None)` kaudu, mida `game.py` kutsub `_salvesta_ajalugu()` meetodiga:

| Sündmus | Kutsuja | `transactions` |
|---|---|---|
| Mängukella uuendus (ainult kui kell käib) | `_uuenda_kell` | – |
| Ühe perioodi osatehing | `_teosta_osatehing` | uus rida |
| Generaatori ost | `osta_generaator` | – |
| Päeva vahetus (pärast uue päeva hindade lugemist, enne päeva vahetamist) | `uus_paev` | – |
| Uue mängu alustamine (eelmise mängu viimane seis) | `alusta` | – |

Iga kutse uuendab `games` real väljad `last_value`, `peak_value` ja `play_seconds`; kui seisus on `day_finished` tõene, proovitakse lisada ka `daily_stats` rida. `peak_value` arvutatakse `MAX(peak_value, ?)` abil; `_uuenda_kell` annab `tipp` väärtusena suurima vara väärtuse ka nende perioodide kohta, millest kell vahepeal üle liikus. Kui tehingu või generaatori ostu salvestamisel tekib `sqlite3.Error`, võetakse mälus tehtud muudatus tagasi ja server vastab HTTP 503-ga.

## 5. Päringute ja ühenduste eluiga

Iga `db.py` päringufunktsioon avab `yhenda()` kaudu uue SQLite'i ühenduse ning sulgeb selle `finally` plokis. Selline lahendus hoiab funktsioonid lihtsana ja väldib sama ühenduse jagamist paralleelsete HTTP-päringute vahel. SQL-ühenduse elutsükkel on lühike:

```text
Funktsioon kutsutakse → yhenda() → SQL → tulemus → close()
```

`statistics.py` kasutab sama mustrit kontekstihalduri `uhendus()` kaudu: see kutsub `yhenda()`, seab `row_factory = sqlite3.Row` (read on veerunimega loetavad), käivitab ploki `with db:` sees – edu korral `commit`, erindi korral `rollback` – ja sulgeb lõpuks ühenduse. `loe_statistika()` alustab lisaks `BEGIN` käsuga, et kõik neli SELECT-päringut loeksid sama andmebaasiseisu.

Hinnakirjete lisamisel kasutatakse `commit()`; tavaliste SELECT-päringute puhul seda tarvis ei ole. Andmebaasifail püsib kettal ja säilib Python-protsessi sulgemisel.

## 6. Näited tööriista kasutamisest

```powershell
# Üks ajalooline päev
python -m tools.sync_prices day 2025-10-02

# Kogu ajaloo puuduvad päevad
python -m tools.sync_prices backfill

# Andmebaasi seis
python -m tools.sync_prices status
```

Nendes käskudes tähendab `backfill` ajalooliste andmete täitmist ja `status` hinnatabeli üldiseisu kuvamist. Andmebaasifail on `.gitignore` failis (`data/*.sqlite3`), seega hoidlas seda pole ja selle sisu tuleb kohapeal luua. Statistikatabelid tekivad automaatselt esimesel `python -m tools.dev_server` käivitamisel või esimesel API päringul serveris.

## 7. Andmetervikluse reeglid

- Hinnatabeli ajatemplid on unikaalsed: primaarvõti.
- Hinnaväärtus ei tohi olla SQL `NULL`: `NOT NULL`.
- Terve mängupäev peab sisaldama täpselt 96 ootuspärase ajatempliga kirjet.
- Kui päev pole täielik, ei saa `game.py` seda mängupäevana avada (`_loe_taispaev` → `ManguViga`).
- Kellakeeramise eripäevad filtreeritakse välja, sest selles mängumudelis eeldatakse 96 perioodi.
- `transactions.action` on piiratud `CHECK` tingimusega väärtustele `buy` ja `sell`.
- `daily_stats` primaarvõti `(game_id, day_number)` koos `INSERT OR IGNORE`-ga välistab sama päeva topeltsalvestuse.

## 8. Piirangud ja võimalikud parandused

Hinnatabeli skeem on sihilikult väike. Näiteks puuduvad `source`, `region`, `last_updated`, hinna algse täpsuse ja salvestamishetke metaandmed. `paevade_amplituudid()` loeb iga mängu alguse ja päevavahetuse ajal kõik hinnakirjed Pythonisse (374 päeva korral umbes 0,035 s); väikese õppemängu jaoks on see lihtne, kuid väga suure hinnabaasi korral võiks seda tulevikus optimeerida.

Statistikatabelid ei hoia kogu mänguseisu: neis puuduvad näiteks omatud akud, generaatorid ja käimasoleva perioodi indeks. Pooleli mäng taastatakse seetõttu seansside andmebaasist (`data/sessions.sqlite3`), mitte statistikatabelitest.

Seotud: [Eleringi andmed](02-eleringi-api-ja-andmed.md), [server](04-server-ja-manguseansid.md), [kauplemisloogika](05-kauplemisloogika.md), [mängukell](06-serveripohine-mangukell.md), [akud ja generaatorid](09-akud-ja-generaatorid.md), [statistika ja saavutused](10-statistika-ja-saavutused.md).

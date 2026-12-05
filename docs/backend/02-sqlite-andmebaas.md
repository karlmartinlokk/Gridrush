# 02. SQLite'i andmebaas

## 1. Kaks andmebaasifaili

| Fail | Sisu | Kes kirjutab |
|---|---|---|
| `gridrush.sqlite3` | Ajaloolised elektrihinnad (`electricity_prices`) ja mänguajalugu (`games`, `transactions`, `daily_stats`) | `tools/sync_prices.py` hinnad, `statistics.py` ajaloo |
| `sessions.sqlite3` | Käimasolevad mängud: iga mängija `Kauplemismang` objekt tervikuna | `sessions.py` iga API päringu lõpus ([03](03-server-ja-manguseansid.md)) |

Miks eraldi? Käimasolev mänguseis muutub igal päringul ja vananenud seansid kustutatakse. Mänguajalugu peab aga säilima ka siis, kui mäng lähtestatakse või seanss aegub. Ajaloo tabelitesse kirjutatakse ainult statistika jaoks vajalik väljavõte, mitte kogu seis.

Miks SQLite? Ülikooli serveris pole eraldi andmebaasiserverit. SQLite on üks fail, töötab Pythoni standardteegiga ja sobib väikese koormusega õppeprojektile.

### Andmekausta asukoht

Mõlemad failid asuvad samas kaustas, mille `db.py` valib selles järjekorras:

1. keskkonnamuutuja `GRIDRUSH_DATA`, kui see on seatud;
2. `/var/lib/web_data/<kasutajatunnus>`, kui see kaust on olemas;
3. muidu projekti `data/` kaust.

Teine valik on vajalik ülikooli serveris `first.cs.ut.ee`: veebiserver ei tohi kodukausta kirjutada, `/var/lib/web_data` on ainus kirjutatav koht. Kohalikus arenduses kasutatakse `data/` kausta, mis on `.gitignore`-is, seega tuleb andmebaas igas masinas ise luua (`sync_prices`).

## 2. Hinnatabel `electricity_prices`

| Veerg | Tähendus |
|---|---|
| `timestamp` (primaarvõti) | Hinnaperioodi algus, Unixi sekundid (UTC) |
| `price` | Hind €/MWh |

Üks rida on üks 15-minutiline periood. Tabel on teadlikult minimaalne: kuupäeva veergu pole, sest kuupäev tuletatakse ajatemplist Eesti ajavööndis ([01](01-eleringi-api-ja-andmed.md)); riigi veergu pole, sest salvestatakse ainult Eesti hinnad. Ajatempel primaarvõtmena välistab topeltkirjed.

Hinnad lisatakse `INSERT OR IGNORE` abil: olemasolevat kirjet ei muudeta. See teeb korduva laadimise ohutuks, kuid tähendab, et kui Elering ajaloolist hinda parandaks, jääks andmebaasi vana väärtus.

### Mängitavate päevade leidmine

Kõik andmebaasis olevad kuupäevad ei ole mängitavad. `paevade_amplituudid()` loeb kõik hinnad, rühmitab need Eesti kuupäeva järgi ja jätab alles ainult päevad, kus on täpselt 96 oodatud ajatemplit. Igale päevale arvutatakse hinnaamplituud (max − min), mille järgi server valib raskusastmele sobiva päeva ([05](05-serveripohine-mangukell.md)).

Funktsioon loeb iga mängu alguses ja päevavahetusel kogu hinnatabeli Pythonisse. Praeguse andmemahu (paarsada päeva) juures võtab see sajandikke sekundeid; väga suure andmebaasi korral tasuks amplituudid eelnevalt välja arvutada.

## 3. Mänguajaloo tabelid

Tabelid loob `statistics.loo_tabelid()` serveri käivitumisel (CGI-s iga päringu alguses, `CREATE TABLE IF NOT EXISTS`). Mida nendest arvutatakse, on kirjeldatud dokumendis [08](08-statistika-ja-saavutused.md).

| Tabel | Üks rida = | Peamised väljad |
|---|---|---|
| `games` | üks mäng | `player_id` (küpsise tunnus), algsumma, viimane ja suurim vara väärtus, mänguaeg |
| `transactions` | üks täidetud osatehing | mängupäev, hinnaperiood, ost/müük, kogus, hind, raha muutus, seis pärast tehingut |
| `daily_stats` | üks lõppenud mängupäev | päeva number, päris kuupäev, algus- ja lõppväärtus, kasum |

Disainivalikud:

- Osatehing, mitte korraldus. Suur ost või müük täitub mitme perioodi jooksul ([04](04-kauplemisloogika.md)), iga perioodi osa on eraldi rida. Nii on igal real üks konkreetne hind.
- Generaatorite müük ja seadmete ostud ei ole tehingud. Need kajastuvad ainult vara väärtuses, et tehingute statistika näitaks mängija enda kauplemisotsuseid.
- Päev salvestatakse üks kord: `daily_stats` primaarvõti on `(game_id, day_number)` ja lisamine `INSERT OR IGNORE`, seega korduv päringu käsitlemine ei tekita topeltridu.
- Mängija tunnus on sama, mis küpsises. Nii seotakse uus mäng sama mängija varasema ajalooga ka pärast lähtestamist.

Kõik kirjutamised käivad ühe funktsiooni `salvesta_seis()` kaudu, mida mäng kutsub kella uuendamisel, osatehingu järel, generaatori ostul, päevavahetusel ja uue mängu alustamisel. Kui salvestamine ebaõnnestub, võetakse mälus tehtud muudatus tagasi ja API vastab 503-ga, et mänguseis ja ajalugu ei läheks lahku.

Võõrvõtmed on skeemis kirjas, kuid SQLite ei jõusta neid ilma `PRAGMA foreign_keys = ON`-ita. Seoseid hoiab terve kood ise: `game_id` tuleb alati mängu loomisest.

## 4. Ühendused

Iga päring avab lühiajalise ühenduse ja sulgeb selle kohe. CGI-s elab protsess niikuinii ainult ühe päringu, seega püsiühendusest poleks kasu, ja nii ei jagata ühendust kunagi paralleelsete päringute vahel. Statistika lugemine toimub ühe tehingu sees, et kõik päringud näeksid sama andmebaasiseisu.

## 5. Piirangud

- Hinnatabelis pole metaandmeid (allikas, laadimise aeg).
- Ajaloo tabelid ei sisalda kogu mänguseisu (akud, generaatorid, kell). Pooleli mäng taastatakse ainult `sessions.sqlite3`-st.
- `daily_stats.market_date` salvestatakse, kuid statistikavaates seda ei näidata.

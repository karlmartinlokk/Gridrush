# 02. Eleringi API ja elektrihindade töötlemine

## 1. Eesmärk

Andmete hankimise toru peab muutma Eleringi toorvastuse mängule sobivaks ühtlaseks jadaks. Selleks kasutatakse kolme koodiosa: `gridrush/fetch_day.py` teeb HTTP-päringu, `gridrush/day_filter.py` filtreerib ja valideerib aja ning `tools/sync_prices.py` salvestab sobivad päevad andmebaasi. Päeva enda hinnad ei ole juhuslikult genereeritud: need pärinevad Eleringi Eesti hinnakirjetest.

Mänguserver ise Eleringi poole ei pöördu. `gridrush/game.py` loeb hinnad ainult SQLite'i tabelist `electricity_prices` (vt [andmebaas](03-sqlite-andmebaas.md)), seega peab hinnabaas olema enne mängimist `sync_prices` tööriistaga täidetud.

## 2. Päeva piirid – `day_filter.py`

Konstant `EESTI_AEG = ZoneInfo("Europe/Tallinn")` tagab, et päeva mõistetakse **Eesti kalendripäevana**, mitte UTC kuupäevana. Eesti päev algab kohaliku aja järgi kell 00:00 ja lõpeb järgmise kohaliku päeva kell 00:00.

### `paeva_piirid(paev)`

**Sisend:** `datetime.date` objekt või ISO-tekst kujul `YYYY-MM-DD`.

**Tagastus:** `(algus, lopp)` – kaks ajavööndiga `datetime` objekti; `lopp` on järgmise päeva algus, seega päeva andmed valitakse poolavatud vahemikust `[algus, lopp)`.

**Töökäik:** string teisendatakse `date.fromisoformat()` abil; `datetime.combine(..., time.min, tzinfo=EESTI_AEG)` moodustab päeva alguse; `timedelta(days=1)` abil arvutatakse järgmise päeva algus.

**Miks nii?** Kui aluseks võtta lihtsalt 24 tundi UTC-s, võivad Eesti kalendripäeva esimesed või viimased hinnakirjed valesse päeva sattuda. Lisaks kestab Eesti kohaliku aja päev suve-/talveajale üleminekul 23 või 25 tundi.

## 3. Toorandmete puhastamine – `tootle_hinnad(...)`

```python
tootle_hinnad(toorandmed, algus, lopp, kontrolli_taispaeva=True)
```

| Parameeter | Tähendus |
|---|---|
| `toorandmed` | Eleringi Eesti hinnakirjete loend; igal kirjel eeldatakse välju `timestamp` ja `price` |
| `algus`, `lopp` | Eelmise funktsiooni arvutatud Eesti päeva piirid |
| `kontrolli_taispaeva` | Kui `True`, nõutakse kõiki ootuspäraseid 15-minutilisi hinnaperioode |

**Töökäik sammhaaval:**

1. `algus.timestamp()` ja `lopp.timestamp()` teisendatakse Unixi täissekunditeks.
2. Käiakse läbi Eleringi kirjed ja võetakse ainult `algus <= timestamp < lopp`.
3. `timestamp` teisendatakse `int`-iks, hind `float`-iks.
4. Hinnad paigutatakse sõnastikku `hinnad[timestamp] = price`. Kui lähteandmetes on sama ajatempel kaks korda, jääb alles hilisem loetud väärtus.
5. Täielikkuse nõudmisel moodustatakse `set(range(esimene, viimane, 900))`, kus 900 sekundit = 15 minutit.
6. Kui tegelikud ajatemplid ei lange täpselt oodatud hulgaga kokku, tekib `ValueError("Selle päeva hinnakirjed ei ole täielikud.")`.
7. Tulemus sorteeritakse ajatembli järgi ja tagastatakse sõnastike loendina.

Tagastatava elemendi kuju:

```json
{"timestamp": 1759352400, "price": 57.42}
```

*Arvväärtus on näitlik; kood ei defineeri konkreetset hinda.*

**Tähelepanek:** kui `kontrolli_taispaeva=False`, lubab see funktsioon tagastada ka osalise päeva. Mäng ise nõuab `game.py` kaudu täielikku 96-punktilist päeva (vt punkt 6).

## 4. Päring Eleringisse – `fetch_day.py`

Konstant:

```python
API_URL = "https://dashboard.elering.ee/api/nps/price"
```

### `fetch_day(paev, kontrolli_taispaeva=True)`

**Sisend:** päeva kuupäev ja täielikkuse kontrolli lipp. **Väljund:** sama struktuur, mille tagastab `tootle_hinnad`.

1. Kutsutakse `paeva_piirid(paev)`.
2. Sisemine abifunktsioon `utc_tekst(aeg)` teisendab Eesti kuupäevapiiri UTC ISO 8601 kujule, milles on millisekundid ja lõpus `Z`.
3. Koostatakse `start` ja `end` parameetrid. `end` on järgmise päeva algusest **1 millisekund varem**, et päringusse ei kuuluks järgmise päeva esimest hinnapunkti.
4. `urlencode` liidab parameetrid API URL-i külge.
5. `urllib.request.urlopen(url, timeout=20)` saadab HTTPS-päringu; `json.load` loeb vastuse.
6. Kontrollitakse vastuse `success` märki ja võtme `data.ee` olemasolu. Mängule valitakse **ainult Eesti** (`ee`), kuigi API võib pakkuda ka teiste piirkondade kirjeid.
7. `tootle_hinnad` filtreerib ülejäänud andmed Eesti päeva piiresse ja kontrollib vajadusel täielikkust.

API vastuse kuju, mida kood eeldab, on sisuliselt:

```json
{
  "success": true,
  "data": {
    "ee": [
      {"timestamp": 1759352400, "price": 57.42}
    ]
  }
}
```

See on **struktuurinäide**, mitte Eleringi reaalne täielik vastus. Koodi jaoks olulised on `success`, `data.ee`, `timestamp` ja `price` väljad. Kui API struktuur muutub, tuleb vastavat funktsiooni muuta.

### Võimalikud vead

- Elering ei anna `success` või `data.ee` välja → `ValueError`.
- HTTP-, DNS- või võrguviga → `urlopen`-ist pärinev erind (`OSError`-i alamtüüp või HTTP-erind).
- Vigane JSON → JSON-i parsimise erind.
- Puuduv või vigane `timestamp`/`price` → `KeyError` või teisendamisviga.
- Puudulik 15-minutiline aegrida → `ValueError` täielikkuse kontrollist.

### Käsitsi testimine

```powershell
python -m gridrush.fetch_day 2025-10-02
```

Moodulit otse käivitades küsitakse ühe päeva hinnad ning prinditakse kirjete arv ja esimesed viis kirjet. Andmebaasi midagi **ei salvestata**. Kuupäeva puudumisel kasutatakse `date.today() - timedelta(days=1)` ehk arvuti kohaliku kuupäeva järgi eilset päeva.

## 5. Ajalooliste päevade laadimine – `tools/sync_prices.py`

See käsureatööriist ei ole sama mis mängu HTTP-server. Selle ülesanne on andmebaasi ette valmistada ja hiljem täiendada.

### Olulised funktsioonid

| Funktsioon | Tegevus ja tulemus |
|---|---|
| `sobiv_paev(paev)` | Tagastab `True`, kui Eesti kalendripäevas on täpselt 96 × 15-minutilist intervalli |
| `taielik_paev(paev, hinnad)` | Võrdleb olemasolevate kirjete ajatempleid kogu päeva oodatud ajatemplitega |
| `laadi_paev(paev)` | Kasutab olemasolevat täielikku päeva või küsib puuduva päeva Eleringilt ja salvestab |
| `uuenda()` | Kontrollib päevi, mis jäävad tänasest 3, 2 ja 1 päeva taha |
| `backfill()` | Liigub läbi kogu ajavahemiku alates `ALGUS` väärtusest kuni eilseni ja laeb puuduvad sobivad päevad |
| `alusta()` | Tühja andmebaasi korral valib ühe juhusliku sobiva päeva; seejärel teeb tavauuenduse |
| `naita_seisu()` | Kuvab hinnakirjete arvu, uusima ja vanima kirje aja ning vanima kirje hinna |

**Alguskuupäev:** `ALGUS = date(2025, 10, 2)` – esimene päev, millest alates kasutatakse 15-minutilisi hinnaperioode.

### Mida teeb `laadi_paev`?

Kõigepealt välistab funktsioon kellakeeramise eripäeva: sel juhul prinditakse teade ja tagastatakse tühi loend. Seejärel loeb `loe_paev` kaudu andmebaasist olemasolevad hinnad. Kui `taielik_paev` kinnitab, et kõik 96 ajatemplit on olemas, **uut Eleringi päringut ei tehta**. Puuduliku päeva korral tuuakse `fetch_day` abil terve päeva andmestik, salvestatakse `salvesta_hinnad` (`INSERT OR IGNORE`) kaudu ja loetakse andmebaasist uuesti.

### `uuenda` tööjärjekord

Päevad arvutatakse `datetime.now(EESTI_AEG).date()` suhtes. Kellakeeramise ja juba täielikud päevad jäetakse vahele. Iga laaditud päeva järel on **1-sekundiline paus**. Esimese vea (`ValueError`, `OSError`, `KeyError`) korral prinditakse teade ja tsükkel katkestatakse (`break`), ülejäänud päevi sel käivitusel ei proovita.

### `backfill` tööjärjekord

See iteratsioon kontrollib kõiki päevi alates 02.10.2025 kuni eilse kuupäevani, jättes mittekõlblikud päevad vahele. Päeva olemasolu kontrollitakse enne võrku minemist; juba täielikud päevad jäetakse vahele ilma pausita. Iga puuduv päev püütakse Eleringilt laadida ja nii kontrollimisel kui laadimisel tekkinud vead kogutakse `vigased_paevad` loendisse – erinevalt `uuenda`-st jätkatakse järgmise päevaga. Iga laadimiskatse järel on `finally` plokis **1-sekundiline paus** (ka vea korral), mis piirab välise API koormust. Lõpus prinditakse vigaste päevade arv.

### Käsurea käsud

```powershell
python -m tools.sync_prices start
python -m tools.sync_prices update
python -m tools.sync_prices backfill
python -m tools.sync_prices day 2025-10-02
python -m tools.sync_prices status
```

Tähendused: `start` – esmane käivitus / uuendus (ka vaikimisi, kui käsku ei anta); `update` – viimaste lõppenud päevade kontroll; `backfill` – kõik puuduvad päevad; `day` – üks kuupäev; `status` – andmebaasi seis.

## 6. Kuidas mäng hinnapäeva kasutab

| Samm | Kood | Tegevus |
|---|---|---|
| Sobivate päevade leidmine | `db.paevade_amplituudid()` | Tagastab kõik täielikud 96-perioodilised päevad koos hinnaamplituudiga (max − min) |
| Esimese päeva valik | `Kauplemismang.alusta(raskus)` | Server annab ainult raskusastme; päev valitakse `vali_paev()` abil raskusastme `algus` vahemikust |
| Päeva hindade laadimine | `Kauplemismang._loe_taispaev(paev)` | Loeb `loe_paev` kaudu hinnad ja kontrollib uuesti, et ajatemplid on täpselt 96 oodatud väärtust; muidu `ManguViga` |
| Järgmine päev | `Kauplemismang.uus_paev()` | Valib `vali_paev()` abil raskusastme `mang` vahemikust juhusliku, selles mängus veel mängimata päeva |

Mängija kuupäeva ise valida ei saa: `cgi-bin/api.py/demo/start` edastab `mang.alusta()` meetodile ainult raskusastme (`difficulty`) ja päringu `date` välja ei loeta (vt [server](04-server-ja-manguseansid.md), [mängukell](06-serveripohine-mangukell.md)). Valitud päeva ISO-kuupäev on mänguseisu väljal `date` ning salvestatakse päeva lõpus ka tabelisse `daily_stats` (`market_date`).

Elering annab ainult **hinnad**. Päikeseparkide ja tuulikute toodang ei tule Eleringist ega ilmaandmetest: `generators.tootmistegur()` arvutab selle deterministlikult hinnaperioodi ajatemplist (vt [akud ja generaatorid](09-akud-ja-generaatorid.md)).

## 7. Piirangud ja edasiarendus

- API päringu õnnestumine ei tähenda automaatselt, et päev on täielik; kontroll tehakse eraldi.
- Kellakeeramise päevadel võib perioode olla 92 või 100; praegune mäng neid ei aktsepteeri.
- `backfill` ega `update` ei käivitu taustateenusena automaatselt: käsurea tööriist tuleb käivitada ise või seadistada eraldi ajastamine.
- Ajalooliste hindade avalik kättesaadavus tähendab, et hindade peitmine Gridrushi API-s ei saa takistada kõikvõimalikke väliseid otsinguid – eriti kuna mänguseisu `date` väli sisaldab päris kuupäeva.

Seotud: [andmebaas](03-sqlite-andmebaas.md), [server](04-server-ja-manguseansid.md), [mängukell](06-serveripohine-mangukell.md), [anti-cheat](08-anti-cheat.md), [akud ja generaatorid](09-akud-ja-generaatorid.md).

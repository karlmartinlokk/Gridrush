# 09. Akud ja generaatorid: pood, tootmine ja seadmete väärtus

## 1. Ülevaade

Mängija saab teenitud raha eest osta suuremaid akusid ning päikeseparke ja tuulikuid. Aku määrab, kui palju elektrit saab hoida ja kui kiiresti kaubelda. Generaatorid toodavad elektrit ise ja server müüb toodangu automaatselt turuhinnaga. Kõik reeglid ja arvutused on serveris, brauser ainult kuvab seisu ja saadab ostusoove.

| Fail | Roll |
|---|---|
| `gridrush/batteries.py` | Akumudelid `AKUD` ja müügi kasutegur `EFEKTIIVSUS` |
| `gridrush/generators.py` | Generaatorimudelid `GENERAATORID`, `tootmistegur()`, `perioodi_toodang()` |
| `gridrush/game.py` | `osta_aku()`, `vaheta_aku()`, `osta_generaator()`, `_arvesta_generaatorite_myyk()`, `_generaatorite_voimsus()`, `_seadmete_vaartus()`, `_arvesta_seadme_ost()` |
| `gridrush/api.py` | Endpointid `cgi-bin/api.py/demo/buy-battery`, `cgi-bin/api.py/demo/switch-battery`, `cgi-bin/api.py/demo/buy-generator` |
| `public_html/setup.html`, `js/setup.js` | Töölaua leht: pood ja mängija seadmete vaade |
| `public_html/js/global.js` | Parema paneeli „Taristu“ kast (`kuvaTaristu`) kõigil kolmel mängulehel |

Mängija algkapital on `Kauplemismang.algsumma = 1000.0` €. Odavaim ostetav seade on 2500 € maksev päikesepark, seega tuleb esimesed seadmed teenida kauplemisega.

## 2. Akumudelid – `batteries.py`

| ID | `nimi` | `maht` (MWh) | `võimsus` (MW) | `hind` (€) |
|---|---|---|---|---|
| `starter` | Starter | 12 | 4 | 0 |
| `basic` | Basic | 18 | 6 | 4500 |
| `rapid` | Rapid | 20 | 16 | 16000 |
| `storage` | Storage | 40 | 10 | 22500 |
| `advanced` | Advanced | 48 | 16 | 37500 |
| `hypercharge` | Hypercharge | 40 | 32 | 50000 |
| `mega_storage` | Mega Storage | 80 | 20 | 70000 |
| `industrial` | Industrial | 120 | 30 | 120000 |
| `titan` | Titan | 160 | 80 | 225000 |
| `ultragrid` | Ultragrid | 240 | 160 | 500000 |

`EFEKTIIVSUS = 0.95` on aku kasutegur: akust müües saab mängija `kogus × hind × 0.95` eurot. Sama tegurit kasutatakse akus oleva elektri väärtuse arvutamisel (punkt 9).

Aktiivse aku väärtused kopeeritakse mänguobjekti väljadele:

| Väli | Arvutus | Tähendus |
|---|---|---|
| `aktiivne_aku` | algselt `'starter'` | Kasutusel oleva aku ID |
| `aku_maht` | `AKUD[id]['maht']` | Suurim energiakogus akus |
| `aku_voimsus` | `AKUD[id]['võimsus']` | Aku võimsus MW |
| `max_tehingu_maht` | `aku_voimsus * 0.25` | Kõige rohkem ühe 15-minutilise perioodi jooksul ostetav või müüdav kogus MWh |
| `omatud_akud` | algselt `{'starter'}` | Ostetud akude hulk |

Võimsus piirab seega kauplemise kiirust: suurem korraldus täidetakse ootel korraldusena (`ootel_korraldus`) mitme perioodi jooksul, igas perioodis kuni `max_tehingu_maht`. Korralduste täitmist kirjeldab [kauplemisloogika](05-kauplemisloogika.md).

Brauser liigitab aku joonistamiseks tüübi järgi (`leiaAkuTuup()` failis `global.js`): kui täislaadimine võtab `maht / võimsus <= 1.4` tundi, on aku `power`, kui `>= 3.5` tundi, siis `storage`, muidu `balanced`. Akud mahuga vähemalt 150 MWh saavad lisaks klassi `top-tier`. See mõjutab ainult välimust.

## 3. Aku ostmine ja vahetamine

### `osta_aku(aku_id)`

Kontrollid järjekorras:

1. Mäng peab olema alustatud (`self.hinnad` pole tühi).
2. `aku_id` peab olema string ja `AKUD` võti.
3. Akut ei tohi juba omada.
4. Uuendatakse mängukella (`_uuenda_kell()`).
5. Ootel korraldust ei tohi olla.
6. `self.raha >= AKUD[aku_id]['hind']`.

Edu korral lahutatakse hind rahast, ID lisatakse hulka `omatud_akud` ja kutsutakse `_arvesta_seadme_ost(hind)` (punkt 9). **Ostmine ei tee akut aktiivseks**, selleks on eraldi vahetus.

### `vaheta_aku(aku_id)`

1. `aku_id` peab olema `AKUD` võti ja kuuluma hulka `omatud_akud`.
2. Uuendatakse mängukella.
3. Ootel korraldust ei tohi olla.
4. Akus olev energia peab mahtuma uude akusse: `self.energia <= AKUD[aku_id]['maht']`.

Edu korral uuendatakse `aktiivne_aku`, `aku_maht`, `aku_voimsus` ja `max_tehingu_maht`. Energia jääb samaks. Vana aku jääb mängija omandisse ja sellele saab hiljem tagasi vahetada. Vahetus on lubatud ka pausi ajal ja pärast päeva lõppu.

| Veateade | Põhjus |
|---|---|
| `Sellist akut pole olemas.` | Tundmatu või mitte-string ID |
| `Sul on see aku juba olemas.` | Ostetakse juba omatud akut |
| `See aku ei kuulu sulle.` | Vahetatakse ostmata aku vastu |
| `Akut ei saa osta, kuni korraldus on ootel.` / `Akut ei saa vahetada, kuni korraldus on ootel.` | Ootel korraldus kasutab praeguse aku piiranguid |
| `Sul pole piisavalt raha selle aku ostmiseks.` | Raha ei jätku |
| `Energiat on uue aku jaoks liiga palju.` | Energia ületab uue aku mahu |

Akud ja generaatorid kehtivad terve mängu. `uus_paev()` jätab need alles, `alusta()` (uus mäng) lähtestab `omatud_akud = {'starter'}`, `aktiivne_aku = 'starter'` ja `omatud_generaatorid = {}`.

## 4. Generaatorimudelid – `generators.py`

Igal mudelil on `nimi`, `tuup` (`"solar"` või `"wind"`), nimivõimsus `voimsus` (MW) ja `hind` (€). Hinnad on mängu tasakaalu jaoks valitud, mitte päris jaamade ehitushinnad.

| Päikesepargid | `nimi` | MW | € | Tuulikud | `nimi` | MW | € |
|---|---|---|---|---|---|---|---|
| `solar_1` | Mini | 1 | 2500 | `wind_1` | Breeze | 1 | 5700 |
| `solar_2` | Basic | 2 | 4800 | `wind_2` | WindStart | 2 | 11000 |
| `solar_3` | Plus | 3 | 7100 | `wind_3` | Aero | 3 | 16000 |
| `solar_4` | Field | 5 | 11500 | `wind_4` | WindPro | 4 | 21000 |
| `solar_5` | SolarGrid | 8 | 18000 | `wind_5` | Zephyr | 5 | 26000 |
| `solar_6` | Pro | 10 | 22500 | `wind_6` | Storm | 6 | 31000 |
| `solar_7` | Advanced | 15 | 33500 | `wind_7` | Storm Plus | 8 | 41000 |
| `solar_8` | Industrial | 20 | 45000 | `wind_8` | WindMax | 10 | 51000 |
| `solar_9` | Mega Solar | 30 | 68000 | `wind_9` | Offshore | 12 | 60000 |
| `solar_10` | Solar Titan | 50 | 115000 | `wind_10` | Titan Wind | 15 | 75000 |

Iga mudelit saab omada ühe korra, sest `omatud_generaatorid` on sõnastik, mille võti on generaatori ID. Kõigi mudelite peale kokku on päikese nimivõimsus 144 MW ja tuule nimivõimsus 66 MW.

## 5. Tootmismudel – `tootmistegur(tuup, timestamp)`

Funktsioon tagastab arvu vahemikus 0–1, ehk osa nimivõimsusest, mida generaator perioodis toodab. `timestamp` on 15-minutilise hinnaperioodi algus. Tulemus on **deterministlik**: sama ajatempel annab alati sama teguri, nii et lehe värskendamine või päringu kordamine uusi „ilmaolusid“ ei loo. Tegur sõltub hinnapäeva tegelikust kuupäevast ja kellaajast, aga ilmaandmeid ei kasutata, pilvisus ja tuul on valemiga simuleeritud.

### Päike (`"solar"`)

Arvutus tehakse perioodi keskpunkti (`timestamp + 450`) järgi Eesti ajas (`Europe/Tallinn`):

| Samm | Valem | Tulemus |
|---|---|---|
| Aastafaktor | `cos(2π · (päev_aastas − 172) / 365.2425)` | 1 jaanipäeva paiku, −1 talvel |
| Päeva pikkus | `12 + 6.2 · aastafaktor` | ≈ 5,8 h talvel kuni ≈ 18,2 h suvel |
| Päikesekeskpäev | `12.5 + suveaeg` | 12:30 talveajal, 13:30 suveajal |
| Öö | `kaugus >= päevapikkus / 2` | tagastatakse `0.0` |
| Päikesekaar | `cos(π · kaugus / päevapikkus)` | 1 keskpäeval, 0 päikesetõusul ja -loojangul |
| Hooaja lagi | `0.36 + 0.46 · (1 + aastafaktor) / 2` | 0,36 talvel kuni 0,82 suvel |
| Pilvisus | `0.75 + 0.22 · sin²(timestamp / 20137 + 1.7)` | 0,75–0,97, aeglaselt muutuv |

Tegur on `päikesekaar × hooaja_lagi × pilvisus`, piiratud vahemikku 0–1 ja ümardatud kuue komakohani. Suurim võimalik väärtus on umbes 0,8 suvisel keskpäeval.

### Tuul (`"wind"`)

```python
tund = timestamp / 3600
tegur = 0.34 + 0.17 * sin(tund / 7.4) + 0.11 * sin(tund / 2.9 + 1.8)
tegur = max(0.05, min(0.80, tegur))
```

Kaks eri perioodiga siinust panevad tuule sujuvalt muutuma ööpäeva või aastaajast sõltumata. Valemi enda väärtus jääb vahemikku 0,06–0,62, seega piirid 0,05 ja 0,80 praeguste kordajatega tegelikult ei rakendu. Tundmatu `tuup` annab `ValueError`.

### `perioodi_toodang(generaatori_id, timestamp)`

```text
energia_MWh = voimsus_MW × 0.25 × tootmistegur
```

Näide: 10 MW päikesepark tootmisteguriga 0,6 toodab ühes perioodis `10 × 0,25 × 0,6 = 1,5 MWh`. Funktsioon ainult arvutab, mänguseisu see ei muuda.

## 6. Generaatori ostmine – `osta_generaator(generaatori_id)`

1. Mäng peab olema alustatud ja ID peab olema `GENERAATORID` võti.
2. Uuendatakse mängukella. Kui vahepeal lõppes periood, müüakse selle toodang enne ostu ära.
3. Generaatorit ei tohi juba omada ja `self.raha >= hind`.
4. Määratakse esimene tootmisperiood `esimene_periood`:
   - kui päev pole veel alanud (`mangitud_sekundid == 0` ja päev pole läbi), siis `0`;
   - muidu `self.indeks + 1`, ehk generaator ei saa tulu juba osaliselt möödunud perioodi eest.
5. Raha vähendatakse, `omatud_generaatorid[id] = (paevade_arv, esimene_periood)` ja kutsutakse `_arvesta_seadme_ost(hind)`.
6. Seis salvestatakse kohe statistikasse (`_salvesta_ajalugu()`). SQLite'i vea korral võetakse ost tagasi (raha, päeva algväärtus ja omandus taastatakse) ja viga antakse edasi (HTTP 503).

Tingimus `ostupaev == paevade_arv and i < esimene_periood` kehtib ainult ostupäeval. Järgmisel päeval toodab generaator kõigis perioodides alates indeksist 0. Ootel korraldus generaatori ostu ei takista.

| Veateade | Põhjus |
|---|---|
| `Mäng pole alustatud.` | Mängu pole |
| `Sellist generaatorit pole olemas.` | Tundmatu ID |
| `See generaator on juba ostetud.` | Mudel on juba olemas |
| `Generaatori ostmiseks pole piisavalt raha.` | Raha ei jätku |

## 7. Automaatne müük – `_arvesta_generaatorite_myyk()`

Generaatorite toodangut akku ei laeta: kogu toodang müüakse perioodi lõppedes selle perioodi hinnaga. Meetodit kutsub `_uuenda_kell()` iga kord, kui kell liigub uude perioodi, ja veel kord päeva lõpus. Kuna kell võib korraga üle mitme perioodi hüpata, töödeldakse kõik vahepealsed perioodid ükshaaval.

- Viimane lõppenud periood on `self.indeks - 1` või päeva lõppedes `len(self.hinnad) - 1` (95).
- `viimane_muudud_periood` jätab meelde viimase müüdud perioodi (`-1` = veel mitte ühtegi). Iga periood müüakse täpselt üks kord, sama perioodi toodangut ei saa korduvate päringutega teist korda müüa.
- Iga perioodi `i` kohta summeeritakse `perioodi_toodang()` kõigilt generaatoritelt, mis selles perioodis juba toodavad (punkt 6).
- **Negatiivne hind:** kui `hinnad[i]["price"] < 0`, siis selles perioodis ükski generaator ei tooda (`tootjad = ()`), toodang ja tulu on 0. Mängija ei pea seega toodangu eest maksma. Periood märgitakse ikkagi müüduks. Hinnaga täpselt 0 toodetakse, aga tulu on 0.
- Tulu on `round(perioodi_energia × hind, 2)` ja lisatakse kohe `self.raha`-le. Kasutegurit `EFEKTIIVSUS` siin ei rakendata, sest elekter ei läbi akut.

Uuendatavad loendurid:

| Väli | Lähtestamine | Sisu |
|---|---|---|
| `generaatori_tulu` | `alusta()` | Kogu mängu generaatorite tulu € |
| `generaatori_energia` | `alusta()` | Kogu mängu müüdud toodang MWh |
| `paeva_generaatori_tulu` | `alusta()`, `uus_paev()` | Jooksva päeva tulu € |
| `paeva_generaatori_energia` | `alusta()`, `uus_paev()` | Jooksva päeva toodang MWh |
| `viimane_automaatselt_muudud` | `alusta()`, `uus_paev()` | Viimase nullist suurema toodanguga perioodi info |
| `viimane_muudud_periood` | `alusta()`, `uus_paev()` (`-1`) | Viimane arvestatud perioodi indeks |

Generaatorite müük ei loo rida tabelisse `transactions` ega suurenda tehingute arvu. Statistikasse jõuab see vara väärtuse ja päeva kasumi kaudu ([statistika ja saavutused](10-statistika-ja-saavutused.md)).

## 8. Hetketootlus – `generator_output_MW`

`_generaatorite_voimsus()` arvutab praeguse perioodi (`self.indeks`) tootmisvõimsuse tüüpide kaupa:

```text
{"solar": Σ voimsus × tootmistegur, "wind": Σ voimsus × tootmistegur}
```

Väärtused on MW-des (mitte MWh) ja ümardatud kahe komakohani. Tootmist mitte alustanud generaatorid jäetakse välja. Kui päev on läbi või praegune hind on negatiivne, on mõlemad väärtused 0. Arvutuses kasutatakse ainult juba avaldatud praeguse perioodi hinda, seega ei paljasta väli tulevasi hindu ([anti-cheat](08-anti-cheat.md)).

## 9. Seadmete väärtus ja päeva kasum

Vara väärtus (`_vara_vaartus(hind)`) koosneb kolmest osast:

```python
energia = self.energia * max(hind, 0) * EFEKTIIVSUS
vara = self.raha + energia + self._seadmete_vaartus()
```

- Akus olev elekter arvestatakse summana, mille selle müümisel tegelikult saaks. Negatiivse hinnaga on selle väärtus 0, sest elektrit ei pea müüma.
- `_seadmete_vaartus()` on `SEADMETE_JAAKVAARTUS × Σ ostuhinnad` kõigi omatud generaatorite ja akude kohta, kus `SEADMETE_JAAKVAARTUS = 0.8`. Starteri hind on 0. Väärtus ei vähene aja jooksul.

Seadme ostmisel väheneb raha ostuhinna võrra, aga seadmete väärtus kasvab 80% ostuhinnast, seega vara väärtus langeb 20% ostuhinnast. See kadu ei ole kauplemise tulemus, seepärast arvab `_arvesta_seadme_ost(ostuhind)` sama summa maha ka päeva võrdlusväärtusest:

```python
kadu = ostuhind * (1 - SEADMETE_JAAKVAARTUS)
self.paeva_algvaartus = round(self.paeva_algvaartus - kadu, 2)
```

Näide: mängijal on 30 000 € ja ta ostab Storage aku (22 500 €). Raha väheneb 7500 €-ni, seadmete väärtus kasvab 18 000 € võrra ja vara väärtus langeb 4500 €. Kuna `paeva_algvaartus` väheneb samuti 4500 €, jääb `day_profit` samaks. `profit_percent = (vara − paeva_algvaartus) / paeva_algvaartus × 100` arvutatakse uue, väiksema võrdlusväärtuse suhtes.

`uus_paev()` võtab uue päeva võrdlusväärtuseks eelmise päeva lõpu `asset_value`, mis sisaldab ka seadmete väärtust. Brauser (`window.kauplemine.kuvaHind()` failis `trading.js`) arvutab vara väärtuse nähtava hinnaga sama valemiga ja võtab seadmete osa serveri väljast `equipment_value`.

## 10. Mänguseisu väljad

`_seis()` lisab akude ja generaatorite kohta järgmised väljad. Need tulevad `cgi-bin/api.py/demo/state`, `cgi-bin/api.py/demo/prices` (`state` all) ja kõigi mängu POST-toimingute vastustes (välja arvatud `cgi-bin/api.py/demo/reset`, mis tagastab `{"active": false}`).

| Võti | Tüüp | Selgitus |
|---|---|---|
| `active_battery` | string | Aktiivse aku ID |
| `owned_batteries` | string[] | Omatud akude ID-d (järjestus pole fikseeritud, sest allikas on `set`) |
| `capacity` | number | Aktiivse aku maht MWh |
| `battery_power` | number | Aktiivse aku võimsus MW |
| `max_trade_MWh` | number | Ühe perioodi suurim tehingukogus MWh |
| `battery_models` | object | Kogu `AKUD` sõnastik (võtmed `nimi`, `maht`, `võimsus`, `hind`) |
| `generator_models` | object | Kogu `GENERAATORID` sõnastik (võtmed `nimi`, `tuup`, `voimsus`, `hind`) |
| `owned_generators` | string[] | Omatud generaatorite ID-d tähestikulises järjekorras |
| `generator_output_MW` | object | `{"solar": MW, "wind": MW}` praeguses perioodis |
| `generator_revenue_today` / `generator_revenue_total` | number | Päeva / kogu mängu generaatorite tulu € |
| `generator_energy_today_MWh` / `generator_energy_total_MWh` | number | Päeva / kogu mängu toodang MWh |
| `generator_last_sale` | object või `null` | `period_index`, `timestamp`, `energy_MWh`, `price_EUR_MWh`, `revenue_EUR` |
| `equipment_value` | number | Seadmete väärtus € (punkt 9) |
| `sell_efficiency` | number | `EFEKTIIVSUS` (0,95) |
| `asset_value` | number | Raha + akus oleva elektri väärtus + seadmete väärtus € |
| `day_start_value` | number | Päeva võrdlusväärtus (`paeva_algvaartus`) € |
| `day_profit`, `profit_percent` | number | Päeva kasum € ja % päeva võrdlusväärtuse suhtes |

Ostupäeva ja tootmise algusperioodi (`omatud_generaatorid` väärtused) brauserile ei saadeta.

## 11. API

Kõik kolm on POST-päringud JSON-kehaga. Need nõuavad olemasolevat mänguseanssi (küpsis `gridrush_session`). Ilma selleta vastab server `400 {"error": "Mäng pole alustatud."}`. Keha peab olema JSON-objekt pikkusega 1–4096 baiti ([HTTP-server](04-server-ja-manguseansid.md)).

| Endpoint | Keha | Kutsutav meetod | Vastus |
|---|---|---|---|
| `cgi-bin/api.py/demo/buy-battery` | `{"battery_id": "basic"}` | `osta_aku()`, seejärel `seis()` | Mänguseis |
| `cgi-bin/api.py/demo/switch-battery` | `{"battery_id": "basic"}` | `vaheta_aku()`, seejärel `seis()` | Mänguseis |
| `cgi-bin/api.py/demo/buy-generator` | `{"generator_id": "solar_1"}` | `osta_generaator()` | Mänguseis |

Edukas vastus on `200` ja sisaldab täielikku mänguseisu. Näide (väärtused on näitlikud): päeva alguses 3750,40 €-ga mängija ostis `solar_1`, mistõttu `day_start_value` vähenes 500 € võrra. Päeva esimene periood algab keskööl, seega päikesepark veel ei tooda:

```json
{
  "active": true,
  "balance": 1250.4,
  "active_battery": "starter",
  "owned_batteries": ["starter"],
  "owned_generators": ["solar_1"],
  "equipment_value": 2000.0,
  "generator_output_MW": {"solar": 0.0, "wind": 0.0},
  "asset_value": 3250.4,
  "day_start_value": 3250.4,
  "...": "..."
}
```

Reeglirikkumisel on vastus `400` ja `{"error": "<veateade>"}` (punktid 3 ja 6), andmebaasi vea korral `503`. Nende endpointide vastusesse saavutusi (`achievements`) ei lisata.

## 12. Töölaud – `setup.html` ja `setup.js`

Töölaua leht koosneb kahest osast: üleval on mängija praegune seadistus (`.current-setup`) ja selle all pood (`.store`) kolme reaga: akud, päikesepaneelid ja tuulegeneraatorid.

**Pood.** `looPood()` joonistab kaardid konstantidest `POE_AKUD`, `PAIKESEPARGID` ja `TUULIKUD`. Need on Pythoni mudelite koopiad ja tuleb käsitsi `batteries.py` ning `generators.py`-ga kooskõlas hoida (kaks akunime on kirjutatud erinevalt: `HyperCharge`/`UltraGrid` poes, `Hypercharge`/`Ultragrid` serveris). Iga kaart kannab `data-battery-id` või `data-generator-id` ning `data-price` atribuuti. Poe read kerivad horisontaalselt ja `uuendaHajutust()` hajutab serva, kui sinna saab veel kerida.

**Kaartide olekud.**

| Klass | Tähendus |
|---|---|
| `locked` | Seade pole ostetud. Kaart on tuhm ja keskel on nupp „Osta“ |
| `selected` | Aktiivne aku (raam ja silt „(valitud)“) |
| `too-expensive` | `kuvaOstuvoimalus()`: `seis.balance < data-price`, ostunupp on punane, muidu roheline |

Kui mängu pole alustatud, jäävad kõik nupud roheliseks, sest rahajääki pole teada. Ostukatse annab sel juhul serveri vea.

**Ostmine.** Ostunupu klõps:

- generaatori puhul saadab `cgi-bin/api.py/demo/buy-generator` päringu;
- aku puhul saadab `cgi-bin/api.py/demo/buy-battery` ja kohe seejärel `cgi-bin/api.py/demo/switch-battery`, nii et äsja ostetud aku võetakse kohe kasutusele.

Nupp on päringu ajaks keelatud. Vea korral näidatakse hüpikteade „Ost ei õnnestunud: …“ (`naitaTeadet`, vt [veebiliides](../frontend/07-hinnagraafik-ja-frontend.md)). Juba omatud, kuid valimata aku kaardil klõps saadab ainult `cgi-bin/api.py/demo/switch-battery` päringu; selle vea korral tuleb hüpikteade „Viga: …“.

**Seadistuse vaade.** `uuendaSeadistus(tulemus)` uuendab pärast iga vastust:

- `kuvaParemPaneel()`: raha, kasum, aku ja „Taristu“ kast;
- `kuvaSeadistuseLaetus()`: püstine laetustulp `#setup-charge-fill`;
- `kuvaOmatudAkud()`: kaartide `locked`/`selected` klassid. Kui aktiivne aku muutus, joonistab `naitaAkut()` selle pildi (`looAkuIkoon()`: üks element umbes iga 10 MWh kohta, klemmi kõrgus kasvab võimsusega) ning mahu ja võimsuse;
- `kuvaOmatudGeneraatorid()`: eemaldab ostetud generaatorite kaartidelt klassi `locked`, siis kuvab `naitaGeneraatoreid()` ostetud päikesepaneelide ja tuulikute ikoonid veergudes `#setup-solar` ja `#setup-wind`, veergude **nimivõimsuse** summa ning koguvõimsuse `#setup-output-total`. Juhtme animatsioon (`.setup-output.active`) töötab, kui koguvõimsus on üle 0;
- `kuvaOstuvoimalus()`: ostunuppude värv.

Lehe avamisel loeb `global.js` seisu `cgi-bin/api.py/demo/state` kaudu (`laadiParemPaneel()`). Kui mäng käib, kordab ta seda iga 5 sekundi järel.

## 13. Parem paneel: „Taristu“ kast – `kuvaTaristu(s)`

Kast `.ri-setup` on simulatsiooni-, töölaua- ja statistikalehe paremas paneelis. `kuvaParemPaneel()` kutsub `kuvaTaristu()`-t iga seisu uuendusega. Simulatsioonilehel juhtub see `trading.js` kaudu iga serveri vastusega, mängu käies vähemalt kord perioodis.

| Element | Allikas |
|---|---|
| Päikese ja tuule rida: praegune MW | `generator_output_MW.solar` / `.wind` |
| `/ X MW` | Omatud generaatorite nimivõimsuste summa, arvutatud `generator_models` põhjal |
| „N generaatorit“ | Omatud generaatorite arv tüübiti (`generaatoriteArv()` käänab sõna) |
| Kogutoodang | `solar + wind` praegune MW |
| Täna toodetud | `generator_energy_today_MWh` ühe komakohaga |
| Täna teenitud | `+` ja `generator_revenue_today`. Negatiivse hinnaga ei toodeta, seega pole see kunagi negatiivne |

Lisaks:

- kui `owned_generators` on tühi, on Taristu kastis päikese ja tuule read tumendatud ning nende peal vihje „Osta poest generaatoreid…“ (klass `empty`);
- rida saab klassi `producing` (juhe ja ikoon animeeruvad), kui selle tüübi praegune võimsus on üle 0;
- tuuliku rootori kiirus `data-speed` tuleneb suhtest `praegune / nimivõimsus` (`rootoriKiirus()`): alla 0,25 on `slow`, alla 0,5 `medium`, muidu `fast`. Kasutatakse kolme astet, sest animatsiooni kestuse pidev muutmine paneks rootori hüppama;
- kui `running` on väär (paus, päev läbi või mängu pole), saab kast klassi `paused` ja animatsioonid peatuvad.

## 14. Piirangud ja tähelepanekud

- Poe mudelid on brauseris kirjas käsitsi. Kui `batteries.py` või `generators.py` muutub, tuleb ka `setup.js` uuendada. Server kontrollib hinda ja omandust alati ise, seega vale kliendikoopia ei lase odavamalt osta.
- Aku ost ja aktiveerimine on kaks eraldi päringut. Kui ost õnnestub, aga vahetus ebaõnnestub (näiteks energiat on uue aku jaoks liiga palju), jääb aku ostetuks, kuid kasutaja näeb teadet „Ost ei õnnestunud“.
- Omatud aku kaardil tehtud valiku vea korral (`switch-battery` 400) kasutajale teadet ei näidata, sest sellel klõpsul pole veakäsitlust.
- `osta_aku()` ei salvesta seisu ise statistikasse. See jõuab sinna järgmise `_uuenda_kell()` kutsega ajal, mil kell käib. Käiva kella korral juhtub see kohe, sest endpoint kutsub pärast ostu `seis()`-i. Pausi ajal jõuab ost statistikasse alles pärast jätkamist, päeva lõppedes `uus_paev()` kaudu. `osta_generaator()` salvestab kohe ja võtab vea korral ostu tagasi.
- Seadmed ei amortiseeru ja neid ei saa müüa. Jääkväärtus 80% on ainult varaväärtuse arvestus.
- Generaatorite tootmine on simulatsioon. Kuupäev ja kellaaeg on päris hinnapäevast, ilm mitte.

Seotud: [kauplemisloogika](05-kauplemisloogika.md), [mängukell](06-serveripohine-mangukell.md), [veebiliides](../frontend/07-hinnagraafik-ja-frontend.md), [anti-cheat](08-anti-cheat.md), [statistika ja saavutused](10-statistika-ja-saavutused.md).

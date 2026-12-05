# 05. Kauplemisloogika: raha, aku ja tehingud

## 1. Mooduli roll

`gridrush/game.py` sisaldab klassi `Kauplemismang`, mis esindab **ühe kasutaja üht mänguseanssi**. Seda võib käsitleda serveripoolse mängu olekumasinana. Klass ei joonista graafikut ega võta otse vastu HTTP päringuid. Tema ülesanne on hoida mängija raha, aku täituvust, ostetud seadmeid, kuupäeva ja mängukella ning rakendada ostu-müügi reegleid.

Akude ja generaatorite mudelid tulevad failidest `gridrush/batteries.py` (`AKUD`, `EFEKTIIVSUS`) ja `gridrush/generators.py` (`GENERAATORID`); nende ostmist ja toodangut kirjeldab [akude ja generaatorite](09-akud-ja-generaatorid.md) peatükk. Mänguseisu hetkepildid salvestatakse `_salvesta_ajalugu()` kaudu SQLite'i ([statistika](10-statistika-ja-saavutused.md)).

API kihi `gridrush/api.py` ülesanne on leida mänguobjekt ja kutsuda selle meetodeid; brauser kasutab `public_html/js/trading.js` kaudu samu toiminguid.

## 2. `Kauplemismang.__init__` algseadistus

| Väli | Algväärtus | Tähendus |
|---|---|---|
| `self.algsumma` | `1000.0` | Mängija algkapital eurodes |
| `self.raha` | algsumma | Hetke rahajääk eurodes |
| `self.energia` | `0` | Aktiivses akus olev elektrienergia MWh-des |
| `self.aktiivne_aku` | `'starter'` | Kasutusel oleva aku võti sõnastikus `AKUD` |
| `self.aku_maht` | `AKUD['starter']['maht']` = 12 | Aktiivse aku maht MWh-des |
| `self.aku_voimsus` | `AKUD['starter']['võimsus']` = 4 | Aktiivse aku võimsus MW-des |
| `self.max_tehingu_maht` | `aku_voimsus * 0.25` = 1.0 | Ühe 15-minutilise perioodi jooksul kaubeldav kogus MWh-des |
| `self.perioodi_tehingumaht`, `self.viimane_tehinguperiood` | `0.0`, `None` | Selles perioodis juba täidetud kogus ja periood `(paev, indeks)`, millele see kehtib |
| `self.ootel_korraldus` | `None` | Pooleli olev ostu- või müügikorraldus |
| `self.korralduse_teade` | `None` | Ühekordne teade mitme perioodi korralduse lõppemisest |
| `self.omatud_akud` | `{'starter'}` | Ostetud akude võtmed |
| `self.omatud_generaatorid` | `{}` | Generaatori ID → `(ostupäeva number, esimene tootmisperiood)` |
| `self.generaatori_tulu`, `self.paeva_generaatori_tulu` jt | `0.0` | Generaatorite automaatmüügi kogu- ja päevanäitajad |
| `self.paev` | `None` | Käesolev mängupäev ISO-kuupäevana |
| `self.raskus` | `"keskmine"` | Mängu raskusaste (`kerge`, `keskmine`, `raske`); määratakse `alusta()` ajal ja kehtib terve mängu |
| `self.mangitud_paevad` | `[]` | Selles mängus juba mängitud päevad; `vali_paev()` eelistab neist erinevaid |
| `self.hinnad` | `[]` | Päeva 96 ajaloolist elektrihinda; juhuslik sündmus võib neid selle mängu mälus muuta |
| `self.paevane_sundmus`, `self.viimane_sundmus` | `None` | Selle päeva planeeritud ja juba toimunud juhuslik sündmus ([11](11-juhuslikud-sundmused.md)) |
| `self.indeks` | `0` | Praegune hinnaperioodi indeks vahemikus 0–95 |
| `self.paevade_arv` | `0` | Mängitud päevade loendur |
| `self.paeva_tehinguid` | `0` | Selle päeva korralduste arv |
| `self.tehingupunktid` | `{}` | Perioodi indeks → `"buy"`/`"sell"` graafiku tehingumärkide jaoks |
| `self.mangitud_sekundid` | `0.0` | Jooksva mängupäeva möödunud mänguaeg |
| `self.kaib`, `self.paev_labi` | `False` | Käivitus- ja lõpuseis |
| `self.kiirus` | `1.0` | Mängukiiruse kordaja |
| `self.player_id`, `self.game_id` | konstruktori argument `player_id` (server annab küpsise tunnuse) või uus `secrets.token_urlsafe(32)`, `None` | Mängija ja mängu tunnused statistika jaoks |
| `self.tegelik_manguaeg` | `0.0` | Päris elus mängitud sekundid |
| `self.paeva_algvaartus` | algsumma | Päeva kasumi võrdluspunkt |
| `self.lukk` | `Lock()` | Kaitse sama mängu samaaegsete muudatuste eest |

**Esimene mängu alustamine:** `alusta(raskus)` kontrollib raskusastet, valib sellele vastava juhusliku päeva, loob `loo_mang()` abil uue `game_id` ning lähtestab raha algsummale, energia nulliks, aku `starter`-iks, eemaldab ostetud akud ja generaatorid ning seab kiiruse 1.0-ks. **Järgmise päeva alustamine:** `uus_paev()` säilitab raha, energia, akud, generaatorid, kiiruse ja raskusastme, kuid lähtestab päeva loendurid ja seab `paeva_algvaartus` eelmise päeva lõpu vara väärtuseks. Neid kahte toimingut ei tohi segi ajada.

## 3. Korraldus ja tehingu valideerimine – `tehing(tegevus, kogus)`

Tehing ei toimu enam ühe hetkega. `tehing()` loob **korralduse**, mida täidetakse aku võimsuse piires perioodi kaupa.

**Sisend:**

- `tegevus`: täpselt `"buy"` või `"sell"`;
- `kogus`: `int` või `float` (mitte `bool`, sest kontroll kasutab `type()`), lõplik (`math.isfinite`), positiivne ja 0,5 MWh kordne (`kogus % 0.5 == 0`).

**Kontrollid luku all:**

1. Mäng on alustatud ja `_uuenda_kell()` on aja ajakohaseks arvestanud.
2. Päev pole lõppenud (`"Päev on lõppenud."`).
3. Eelmist korraldust pole (`"Eelmine korraldus on juba olemas."`).
4. `kogus` ei ületa aku mahtu (`"Kogus ületab aku mahutavuse."`).
5. Ostul mahub kogus akusse (`energia + kogus <= aku_maht`), müügil on akus piisavalt energiat.

Raha piisavust korralduse loomisel ei kontrollita, sest hind võib järgmistel perioodidel muutuda; seda kontrollitakse iga osatehingu juures.

Seejärel luuakse:

```python
self.ootel_korraldus = {
    'tegevus': tegevus,
    'kogus_kokku': kogus,
    'kogus_alles': kogus
}
```

ning kutsutakse kohe `_taida_ootel_korraldus(anna_viga=True)`. Kui esimene osatehing ebaõnnestub, korraldus kustutatakse ja viga jõuab kliendini (`ManguViga` korral HTTP 400, SQLite'i vea korral 503). Õnnestumisel suureneb `paeva_tehinguid` ühe võrra ja vastusele lisatakse `message`: `"Korraldus 2 MWh vastu võetud, 1.0 MWh ootel."` või `"Korraldus 0.5 MWh täidetud."`.

Oluline põhimõte: **klient ei saada tehingu hinda**. Server kasutab iga osatehingu ajal oma kellaga kehtivat perioodi hinda:

```python
hind = self.hinnad[self.indeks]['price']
```

Seetõttu ei saa mängija odavama hinnaga kaubelda üksnes JavaScriptis `price` muutmise abil.

### 3.1 Võimsuspiirang – `_arvuta_tehinguosa()`

Ühe perioodi (15 min = 0,25 h) jooksul saab aku laadida või tühjendada kuni `max_tehingu_maht = aku_voimsus * 0.25` MWh. `starter` akuga on see 1 MWh perioodis.

`_arvuta_tehinguosa()` nullib `perioodi_tehingumaht`, kui periood `(paev, indeks)` on vahetunud, arvutab vaba mahu `max_tehingu_maht - perioodi_tehingumaht` ning tagastab väiksema väärtuse korralduse jäägist ja vabast mahust, ümardatuna alla 0,25 MWh täpsuseni. Kui selles perioodis on piir juba täis, tagastab 0 ja korraldus jääb ootele järgmise perioodini.

### 3.2 Osatehing – `_teosta_osatehing(tegevus, kogus)`

**Ost (`buy`):**

```python
summa = round(kogus * hind, 2)
if self.energia + kogus > self.aku_maht:
    raise ManguViga('Akus pole piisavalt ruumi.')
if self.raha - summa < -0.000001:
    raise ManguViga('Ostmiseks pole piisavalt raha.')
self.raha = round(self.raha - summa, 2)
self.energia += kogus
```

**Müük (`sell`):**

```python
summa = round(kogus * hind * EFEKTIIVSUS, 2)
```

Müük nõuab, et `self.energia >= kogus`. Rahajääki kontrollitakse ainult siis, kui `summa < 0`: negatiivse hinnaga müük ei tohi viia rahajääki alla nulli (`raha + summa >= -0.000001`, muidu `'Müümiseks pole piisavalt raha.'`). Positiivse hinnaga müük on alati lubatud, ka siis, kui rahajääk on 0. Negatiivse elektrihinna korral on `summa` negatiivne: ostmine **suurendab** rahajääki ja müümise eest tuleb maksta.

Pärast muutust salvestatakse seis ja tehingurida `_salvesta_ajalugu(tehing={...})` abil (väljad `action`, `quantity`, `cash_change`). SQLite'i vea korral taastatakse raha ja energia ning viga antakse edasi (HTTP 503). Edu korral suurendatakse `perioodi_tehingumaht` ja märgitakse `tehingupunktid[indeks] = tegevus`.

### 3.3 Täitmine järgmistel perioodidel

`_uuenda_kell()` käib läbi iga vahepeal alanud perioodi; igaühes müüakse esmalt generaatorite lõppenud perioodi toodang (`_arvesta_generaatorite_myyk()`) ja siis kutsutakse `_taida_ootel_korraldus()` (vt [mängukell](06-serveripohine-mangukell.md)). Seega täitub korraldus ka siis, kui brauser vahepeal päringuid ei saatnud. Kell liigub ainult siis, kui mäng käib; pausil jääb jääk ootele.

Kui hilisem osatehing ebaõnnestub (nt raha ei jätku kõrgema hinna tõttu), korraldus tühistatakse ja `korralduse_teade` saab väärtuse `"Korraldus tühistati: <põhjus> <jääk> MWh jäi täitmata."`. Päeva lõpus kustutatakse täitmata korraldus teatega `"Päev lõppes, <jääk> MWh jäi täitmata."`. Kui korraldus täitub hilisemas perioodis lõpuni, on teade `"Korraldus <kogus> MWh täidetud."`; kohe täituva korralduse puhul seda ei lisata, sest `tehing()` vastuses on juba `message`. Teade antakse kliendile üks kord väljal `order_notice` (`seis()` ja `hinnad_nahtavad()` vastuses) ja seejärel nullitakse.

### 3.4 Tühistamine – `tuhista_korraldus()`

`POST cgi-bin/api.py/demo/cancel-order` kustutab ootel korralduse ja tagastab seisu koos `message` väljaga `"Korraldus peatatud, <jääk> MWh jäi täitmata."`. Juba täidetud osatehinguid tagasi ei pöörata. Kui korraldust pole, visatakse `"Ootel korraldust pole."`.

Ootel korraldus blokeerib ka aku ostmise ja vahetamise: `osta_aku` ja `vaheta_aku` viskavad sel ajal `ManguViga`.

## 4. Efektiivsus

`EFEKTIIVSUS = 0.95` (`gridrush/batteries.py`) tähendab, et aku kaudu müües saab mängija 95% perioodi hinnast. Ost toimub täishinnaga. Sama tegurit kasutatakse akus oleva energia väärtustamisel (jaotis 6). Generaatorite toodang müüakse automaatselt täishinnaga ega läbi akut (vt [akud ja generaatorid](09-akud-ja-generaatorid.md)). Väärtus saadetakse brauserile väljal `sell_efficiency`.

## 5. Numbriline näide

Oletame **näitlikult**, et mängijal on 1000 €, tühi `starter` aku (12 MWh, 4 MW → 1 MWh perioodis) ja järjestikused hinnad on 40, 42, 65 ja 66 €/MWh:

| Periood ja hind | Tegevus | Arvutus | Raha pärast | Energia pärast |
|---|---|---|---|---|
| – | Algseis | – | 1000,00 € | 0 MWh |
| 1: 40 € | Osta 2 MWh → täitub 1 MWh, 1 MWh ootel | `1 × 40 = 40 €` | 960,00 € | 1 MWh |
| 2: 42 € | Ootel osa täitub | `1 × 42 = 42 €` | 918,00 € | 2 MWh |
| 3: 65 € | Müü 1,5 MWh → täitub 1 MWh, 0,5 MWh ootel | `1 × 65 × 0,95 = 61,75 €` | 979,75 € | 1 MWh |
| 4: 66 € | Ootel osa täitub | `0,5 × 66 × 0,95 = 31,35 €` | 1011,10 € | 0,5 MWh |

Neljandas perioodis on vara väärtus `1011,10 + 0,5 × 66 × 0,95 = 1042,45 €` (seadmeid pole, `starter` aku hind on 0). Kui see on esimene päev, on `day_profit` 42,45 € ja `profit_percent` umbes 4,2%. See on arvutusnäide, mitte konkreetse Eleringi päeva hinnajada.

## 6. Vara väärtus, päevakasum ja kasumiprotsent

```python
def _vara_vaartus(self, hind):
    energia = self.energia * max(hind, 0) * EFEKTIIVSUS
    return self.raha + energia + self._seadmete_vaartus()
```

**Vara väärtus** koosneb kolmest osast:

1. rahajääk;
2. akus olev energia **realiseeritava** väärtusega: negatiivse hinna korral loetakse energia väärtuseks 0 ja müügikadu arvestatakse teguriga `EFEKTIIVSUS`;
3. seadmete väärtus `_seadmete_vaartus()` = (ostetud generaatorite + ostetud akude ostuhindade summa) × `SEADMETE_JAAKVAARTUS` (0.8).

**Päevakasum** on `vara_vaartus - paeva_algvaartus`. `paeva_algvaartus` on mängu alguses algsumma ja iga `uus_paev()` järel eelmise päeva lõpu `asset_value`.

Seadme ostmisel langeb vara väärtus 20% ostuhinna võrra (raha väheneb täishinna, seadmete väärtus kasvab 80% võrra). Et see ei näiks kauplemiskahjumina, vähendab `_arvesta_seadme_ost(ostuhind)` sama palju ka `paeva_algvaartus`-t. Seega seadme ost päevakasumit ei muuda.

**Kasumiprotsent** on päevapõhine:

```python
kasum = ((vara_vaartus - self.paeva_algvaartus) / self.paeva_algvaartus) * 100
```

Kui `paeva_algvaartus <= 0`, on `kasum = 0.0`. `initial_balance` tagastatakse endiselt, kuid kasumiprotsendi arvutamisel seda ei kasutata. Kasumiprotsent ei ole ainult rahakonto muutus: hinna tõustes kasvab akus oleva energia väärtus juba enne müüki.

## 7. Mänguseisu väljad – `_seis()`

`_seis()` koostab JSON-vastuseks sobiva sõnastiku. Kui mängu pole, viskab `ManguViga`; avalik `seis()` tagastab sel juhul `{"active": False}`.

| Võti | Tüüp | Selgitus |
|---|---|---|
| `active` | boolean | Mäng on loodud |
| `date` | string | Praeguse päeva ISO-kuupäev |
| `difficulty` | string | Mängu raskusaste: `kerge`, `keskmine` või `raske` |
| `day_number` | integer | Mängupäeva järjekorranumber |
| `index` | integer | Hinnaperioodi indeks 0–95 |
| `total` | integer | Selle päeva hinnakirjete arv (96) |
| `timestamp` | integer | Hetkeperioodi algus Unixi ajana |
| `price` | number | Hetke elektrihind €/MWh |
| `balance` | number | Rahajääk €, ümardatud kahe komakohani |
| `energy` | number | Akus olev energia MWh |
| `capacity` | number | Aktiivse aku maht MWh |
| `active_battery` | string | Aktiivse aku võti |
| `owned_batteries` | array | Ostetud akude võtmed (hulgast tehtud list, järjestus pole määratud) |
| `battery_power` | number | Aktiivse aku võimsus MW |
| `max_trade_MWh` | number | Perioodi tehingupiir MWh |
| `battery_models` | object | Kogu `AKUD` sõnastik (`nimi`, `maht`, `võimsus`, `hind`) |
| `generator_models` | object | Kogu `GENERAATORID` sõnastik |
| `owned_generators` | array | Ostetud generaatorite ID-d sorteeritult |
| `equipment_value` | number | `_seadmete_vaartus()` € |
| `sell_efficiency` | number | `EFEKTIIVSUS` |
| `generator_output_MW` | object | `{"solar": MW, "wind": MW}` hetkevõimsus; päeva lõpus või negatiivse hinna korral 0 |
| `generator_revenue_total`, `generator_revenue_today` | number | Generaatorite automaatmüügi tulu kogu mängus / täna € |
| `generator_energy_total_MWh`, `generator_energy_today_MWh` | number | Automaatselt müüdud energia |
| `generator_last_sale` | object/null | Viimase toodanguga perioodi müük (`period_index`, `timestamp`, `energy_MWh`, `price_EUR_MWh`, `revenue_EUR`) |
| `initial_balance` | number | Algkapital € |
| `asset_value` | number | Vara väärtus €, jaotis 6 |
| `profit_percent` | number | Päevakasum protsendina päeva algväärtusest, üks komakoht |
| `day_trades` | integer | Selle päeva korralduste arv |
| `trade_points` | object | Perioodi indeks → `"buy"`/`"sell"`; JSON-is on võtmed stringid |
| `day_profit` | number | Päevakasum € |
| `day_start_value` | number | `paeva_algvaartus` € |
| `pending_order` | object/null | Ootel korralduse koopia: `tegevus`, `kogus_kokku`, `kogus_alles` |
| `elapsed_seconds` | number | Käesoleva mängupäeva aeg, 0–180 s |
| `speed` | number | Mängukiiruse kordaja |
| `running` | boolean | Serveri kell käib |
| `day_finished` | boolean | Päev on lõpule jõudnud |
| `event` | object/null | Selle päeva toimunud juhuslik sündmus (`id`, `nimi`, `kirjeldus`, `tyyp`, `vaartus`, `kestus`, rahasündmusel ka `summa`); enne sündmust `null` ([11](11-juhuslikud-sundmused.md)) |

Teatud vastustele lisatakse veel `message` (`tehing`, `tuhista_korraldus`), `order_notice` (`seis()`) ja serveris `achievements` (vt [serveri API](04-server-ja-manguseansid.md)).

## 8. Muud avalikud meetodid

| Meetod | Sisend | Põhitulemus |
|---|---|---|
| `seis()` | Puudub | Uuendab kella ja tagastab seisu; ilma mänguta `{"active": False}` |
| `alusta(raskus="keskmine", paev=None)` | Raskusaste ja ISO-päev või `None` | Uus mäng; server annab ainult raskusastme ja esimene päev valitakse `vali_paev()` abil raskusastme `algus` vahemikust. Tundmatu raskusaste → `ManguViga` |
| `jatka()` | Puudub | Käivitab/jätkab mängukella; lõppenud päeva ei jätka |
| `peata()` | Puudub | Peatab mängukella ning säilitab kehtiva hinna |
| `muuda_kiirust(kiirus)` | `0.5`, `1`, `2`, `5` | Arvestab senise aja, määrab uue kiiruse |
| `uus_paev()` | Puudub | Lubatud alles päeva lõppedes, säilitab raha/energia/seadmed/kiiruse |
| `hinnad_nahtavad()` | Puudub | 96 ajatemplit, tulevaste hindade väärtused peidetud, koos `state` ja `order_notice` väljaga |
| `tuhista_korraldus()` | Puudub | Tühistab ootel korralduse jäägi |
| `osta_aku(aku_id)` | `AKUD` võti | Ostab aku; aktiivne aku ei vahetu |
| `vaheta_aku(aku_id)` | `AKUD` võti | Vahetab aktiivse aku; tagastab `None`, seisu küsib server `seis()` abil |
| `osta_generaator(generaatori_id)` | `GENERAATORID` võti | Ostab generaatori ja tagastab seisu |

Seadmete meetodite reeglid on [akude ja generaatorite](09-akud-ja-generaatorid.md) peatükis. Meetodi `uus_paev()` järgmine päev valitakse juhuslikult mängu raskusastme `mang` vahemikust, eelistades selles mängus veel mängimata päevi (vt [mängukell](06-serveripohine-mangukell.md)).

## 9. Ümardamine, tüübid ja piirangud

- Tehingusumma arvutatakse ja rahajääk salvestatakse kahe komakohaga; `asset_value`, `day_profit` ja `day_start_value` ümardatakse kahe, `profit_percent` ühe komakohani.
- Korralduse kogus peab olema 0,5 MWh kordne; osatehingud on 0,25 MWh kordsed. `energy` väärtust ei ümardata.
- Server kasutab tingimust `-0.000001` lubamaks väga väikesi ujukomaarvude ümardusvigu. See on tehniline tolerants, mitte krediidiliin.
- Rahajääk ei lähe negatiivseks: juhusliku sündmuse rahakulu piiratakse nii, et jääk jääb vähemalt 0 (vt [11](11-juhuslikud-sundmused.md)).
- Akus oleva energia väärtus on hetkehinna põhine; realiseeritud ja realiseerimata kasumit eraldi väljadena ei hoita.
- Jooksev mänguseis (raha, energia, seadmed, kell) salvestatakse iga päringu järel faili `data/sessions.sqlite3`; statistika hetkepildid ja tehingud lähevad faili `data/gridrush.sqlite3`.

## 10. Võimalikud testid

Kontrolli ostu ja müügi mõlemat haru, täis akut, tühja akut, ebapiisavat raha, negatiivset hinda, 0,5 kordsest erinevat ja mittelõplikku kogust, vigast tegevust, korralduse jagunemist mitme perioodi peale, teist korraldust ootel korralduse ajal, tühistamist, raha lõppemist korralduse keskel, päevapiiri, seadme ostu mõju päevakasumile, ostu pausil ning kahe samaaegse päringu käitumist. Tõelise turvalisuse jaoks on **serveripoolsed** testid olulisemad kui üksnes keelatud nupud brauseris.

Seotud: [serveri API](04-server-ja-manguseansid.md), [mängukell](06-serveripohine-mangukell.md), [veebiliides](../frontend/07-hinnagraafik-ja-frontend.md), [akud ja generaatorid](09-akud-ja-generaatorid.md), [statistika ja saavutused](10-statistika-ja-saavutused.md).

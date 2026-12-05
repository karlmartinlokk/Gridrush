# 07. Hinnagraafik ja kauplemise veebiliides

## 1. Failide rollid

Simulatsiooni lehe failid on `public_html/index.html`, `public_html/js/popup.js`, `public_html/js/chart.js`, `public_html/js/trading.js`, `public_html/js/intro.js` ja `public_html/js/global.js`. Graafik teostatakse välise **Chart.js 4** teegi abil (`cdn.jsdelivr.net/npm/chart.js@4`). Kõik skriptid laetakse `defer`-atribuudiga järjekorras Chart.js → `popup.js` → `chart.js` → `intro.js` → `global.js` → `trading.js`. HTML sisaldab nuppe ja elemente, JavaScript loeb neid `id` või CSS-klassi järgi ning muudab sisu serverilt saadud mänguseisu põhjal.

| Fail | Vastutus |
|---|---|
| `chart.js` | Hinnagraafik, kiirus, Play/Pause, hinnapäringute ajastus, päeva lõpu kate ja päevavahetus |
| `intro.js` | Uue mängu tutvustus (`#intro-dialog`): mängu kirjeldus, juhised ja raskusastme valik. `avaIntro()` avab selle, kinnitatud valik kutsub `alustaGraafik({ raskus })` |
| `trading.js` | Tehingukogus, ost/müük ja ootel korralduse peatamine, mängu POST-päringud, kuvatava seisu hoidmine (`manguseis`), ootel korralduse elav teade, Uudised kaart ([11](../backend/11-juhuslikud-sundmused.md)) |
| `global.js` | Kõigi lehtede ühised abifunktsioonid: `loeAPI`/`saadaAPI`, `vormindaEuro`, `vormindaNumber` (arvud eesti vormingus komaga), parempoolne paneel (raha, kasum, aku, Taristu), päevaloendur ja saavutuste kontroll |
| `popup.js` | Paremas alanurgas olevad hüpikteated (jaotis 12) ja saavutuse hüpikaken `naitaSaavutust`; laetakse kõigil lehtedel koos `css/popup.css`-iga |
| `info.js` | Info lehe Reset-nupp |

`chart.js` ja `trading.js` suhtlevad `window.kauplemine` objekti ja `window.synkroniseeriManguseis` funktsiooni kaudu. `trading.js` kutsub lisaks globaalseid funktsioone `kuvaParemPaneel` (`global.js`) ja `uuendaNupud` (`chart.js`). `chart.js` ja `intro.js` kutsuvad teineteise globaalseid funktsioone `avaIntro` ja `alustaGraafik`.

Teised lehed kasutavad sama `global.js` faili: Töölaud (`setup.html`, `setup.js`) on akude ja generaatorite pood (vt [akud ja generaatorid](../backend/09-akud-ja-generaatorid.md)) ning Statistika (`stats.html`, `stats.js`) näitab mängu- ja koguajaloo statistikat ja saavutusi (vt [statistika ja saavutused](../backend/10-statistika-ja-saavutused.md)).

## 2. HTML-i tähtsad elemendid

| Element | Eesmärk |
|---|---|
| `#priceChart` | Chart.js joongraafiku `<canvas>` |
| `#play-pause` | Play/Pause nupp. Nupp on tavalist värvi, staatiline sisemine kuma (`box-shadow: inset`) näitab olekut: mängu ajal (`.playing`) roheline, pausil valge, keelatuna kuma pole |
| `#graph-message-price` | Praegune hind (3rem); `data-trend` (`Tõuseb`, `Langeb`, `Stabiilne`) määrab värvi |
| `#graph-message-unit` | Hinnaühik `€/MWh` |
| `#graph-message-change` | Muutus eelmisest punktist, nt „▼ 0,52 (−4,3%)“ (`kuvaHinnaMuutus()`); protsenti näidatakse ainult siis, kui eelmine hind oli positiivne. Värv sama `data-trend` järgi |
| `.graph-message` | Hinna rida; uue punkti ilmumisel lisab `vilgutaHinda()` klassi `flash-up`/`flash-down` (mõlemad kasutavad animatsiooni `flash`, värv tuleb muutujast `--vilkumine`), mis vilgutab tausta 0,5 s roheliselt/punaselt (`prefers-reduced-motion` korral mitte) |
| `#stats` | Seni nähtud hindade min, max ja keskmine |
| `#play-pause` | Mängu juhtimine (Reset on info lehel, `info.js`) |
| `.speed-buttons button` | Kiiruse valikud 0.5×, 1×, 2×, 5× (`data-speed`, `aria-pressed`) |
| `#day-count` | Mängupäeva järjekorranumber kujul `N. päev` (`day_number`) |
| `.battery-buy-button`, `.battery-sell-button` | OSTA ja MÜÜ; ootel korralduse ajal muutub sama suuna nupp **PEATA** nupuks |
| `.target-step-button`, `.target-amount` | Ostetava/müüdava koguse valimine MWh-des |
| `.target-value` | Tehingu summa või hõljumisel rahalise muutuse eelvaade |
| `.event-container` | **Uudised** kaart: juhuslik sündmus või kohatäide „Elektribörsi uudistes on vaikus...“ ([11](../backend/11-juhuslikud-sundmused.md)) |
| `.event-arrow` | Kollane põrkav nool, mis näitab 6 s jooksul uue sündmuse kaardile |
| `#day-end-overlay` | Päeva lõpus graafikut kattev kiht "Päev läbi" |
| `#day-end-summary`, `#next-day-button` | Päeva tehingute arv ja kasum ning "Järgmine päev" nupp; päevavahetuse viga näidatakse hüpikteatena |
| `.ri-gain-percent`, `.ri-money-sum` | Päevapõhine kasumiprotsent ja rahajääk |
| `.battery`, `#battery-fill`, `.battery-label` | Aku SVG, selle täide ja aktiivse aku nimi |
| `.battery-percent`, `.battery-capacity` | Aku täituvus protsendina ja `energia / maht MWh` |
| `.ri-setup` | "Taristu" kast: generaatorite hetkevõimsus ja päeva toodang (vt jaotis 11) |
| `.ri-automatic` | Kohatäide tulevase automatiseerimise jaoks; koodis kasutust pole. Paneel näeb välja nagu lukus poekaart (tume taust ja 25% läbipaistvusega tekst), et oleks näha, et see veel midagi ei tee |

**Ajaloolist kuupäeva kasutajaliides ei kuva.** Graafiku X-teljel on ainult kellaajad ja päises mängupäeva järjekorranumber; ka päevavahetusel kuupäeva teatena ei näidata.

## 3. `chart.js` peamised olekumuutujad

| Muutuja | Tähendus |
|---|---|
| `chart` | Chart.js instants või `null` |
| `hinnad` | 96 elemendiga hinnaloend; tulevaste hindade väärtused `null` |
| `hetkeIndeks` | Graafikul viimati kuvatud hinnapunkt |
| `avaldatudIndeks` | Viimane serveri avaldatud hinnaindeks; võib `hetkeIndeks`-ist veidi ees olla, kuni punkt oma kuvamisaega ootab |
| `graafikuPaev` | Graafikule laetud serveri mängupäev (ISO-kuupäev) või tühi string |
| `serveriSeis` | Viimane `synkroniseeriKell()`-ile antud serveri mänguseis |
| `kiirus` | Kehtiv kiiruse kordaja (serverist või enne mängu kohalik valik) |
| `kellaKinnitus`, `kellaKinnituseAeg` | Serveri kella lähteandmed ja brauseri `performance.now()` hetkeväärtus |
| `taimer` | Järgmise hinnakontrolli `setTimeout` ID või `null`; selle järgi kuvatakse ka Play/Pause'i olekut |
| `avamiseKaader` | Järgmise punkti kuvamise `setTimeout` ID või `null` |
| `hindadeParing` | Pooleliolev hinnapäringu `Promise`, et vältida samal ajal mitut päringut |
| `paringuNumber` | Graafiku laadimiste versiooninumber vananenud vastuste välistamiseks |
| `nahtudIndeksid` | Animeeritud punktide identifikaatorite `Set`, et animatsioon ei lähtestuks juhuslikult |
| `kaivitamine`, `laadimine`, `sammKaib`, `paevLabi` | Erinevate asünkroonsete tegevuste ja päeva lõpu lipud |

## 4. Graafiku laadimine – `laadiGraafik(paev)`

Funktsioon laeb serveri mängupäeva `paev` hinnad graafikule **ilma mängu lähtestamata**. Seda kasutatakse mängu alustamisel, lehe taastamisel ja päevavahetusel. Mängupäeva valib alati server; kasutaja kuupäeva valida ei saa.

Laadimise etapid:

1. Välditakse samaaegset laadimist (`laadimine`).
2. `paringuNumber` abil märgitakse aktiivne päringuversioon ja hinnasildile kirjutatakse `Laen hindu...`.
3. Eelmine Chart.js instants hävitatakse (`chart.destroy()`) ning `hinnad`, `hetkeIndeks`, `avaldatudIndeks`, `avamiseKaader`, `nahtudIndeksid` ja `graafikuPaev` lähtestatakse.
4. Kutsutakse `kysiNahtavadHinnad()`, mis loeb `cgi-bin/api.py/demo/prices` vastuse.
5. Kontrollitakse, et serveri vastuse kuupäev on `paev` (muidu viga `Serveri mängupäev ei vasta oodatud kuupäevale.`).
6. Uue `Chart` objekti X-telje sildid koostatakse ajatemplite põhjal; Y-andmed sisaldavad üksnes avanenud hindu.
7. `kuvaSeis()` uuendab graafikut ja nähtavat statistikat.
8. Vea korral näidatakse hüpikteade `Viga: …`, hinnasilt tühjendatakse ja graafik eemaldatakse, et mitte näidata eksitavat seisundit.

## 5. Serveri hinnavastuse kontroll – `kysiNahtavadHinnad()`

Päring tehakse `global.js` abifunktsiooniga:

```javascript
loeAPI('cgi-bin/api.py/demo/prices', 'Hindu ei saanud laadida.')
// loeAPI: fetch(aadress, { cache: 'no-store' }); vea korral visatakse serveri `error`
```

Kood nõuab, et:

- `date` oleks string;
- `total` oleks 96 ja `prices.length` samuti 96;
- `index` oleks täisarv 0–95;
- igal hinnapunktil oleks lõplik arvuline `timestamp`;
- **avanenud** indeksitel oleks lõplik arvuline `price`;
- **tulevastel** indeksitel oleks `price === null`.

Kui üks neist tingimustest ei kehti, visatakse erind `Server tagastas vigased hinnaandmed.` See on brauseripoolne andmeleping, mis aitab vältida vigase vastuse tõttu vale graafiku joonistamist.

Kui vastuses on `order_notice` (ootel korraldus täitus, tühistati või päev lõppes enne selle täitumist), näidatakse see `teataKorraldusest()` kaudu (jaotis 12). Server saadab teate ainult ühe korra.

## 6. Hindade värskendamine – `uuendaNahtavaidHindu()`

Funktsioon väldib päringut, kui graafikut veel ei ole või laadimine juba käib. Kui hinnapäring on pooleli, ootab see olemasolevat `Promise`'i. Vastasel korral salvestab oodatava kuupäeva, päringu versiooni ja `window.kauplemine.toiminguNumber` väärtuse, pärib serverilt nähtavad hinnad ning kontrollib enne nende rakendamist, et mängupäev ega graafik pole vahepeal vahetunud.

Kui vastus on sobiv:

1. Uuendatakse `hinnad` ja `avaldatudIndeks`. Tulevased väärtused jäävad `null`-iks.
2. Vastuses olev mänguseis (`state`: raha, aku, ootel korraldus, generaatorid) antakse `window.kauplemine.uuendaSeis()`-ile. **Eraldi seisupäringut ei tehta** – üks hinnapäring perioodi kohta katab kõik. `uuendaSeis` lükkab seisu tagasi, kui mõni toiming on pooleli või vahepeal alustati uut toimingut (`toiminguNumber` muutus), sest siis on hinnavastuse seis vanem kui toimingu vastus.
3. Kui seis võeti kasutusele, sünkroniseeritakse brauseri kell sama vastuse järgi (`synkroniseeriKell(seis, aeg)`). Mõõtmise hetkeks loetakse päringu saatmise ja vastuse saabumise keskpunkt.
4. Kui seis võeti kasutusele ja server teatab `state.day_finished`, käivitatakse kohe `kinnitaPaevaLopp()`.
5. Uued punktid antakse kuvamiseks `naitaAvaldatudPunktid()`-ile (vt jaotis 8); kui uut punkti pole, värskendatakse `kuvaSeis()` kaudu.

Sama lubatud hinna jaoks korduvate päringute tegemine ei avalda järgmisi hindu, sest lubatud indeks arvutatakse alati **serveris**.

## 7. Hinnakontrolli ajastus – `kaivitaTaimer()` ja `lisaPunkt()`

`kaivitaTaimer()` ajastab järgmise kontrolli `setTimeout`-iga **järgmise hinnaperioodi algusele + 30 ms** (`PARINGU_VARU_MS`). Perioodi algus arvutatakse funktsiooniga `perioodiAlgus(indeks)` viimase serveri kellakinnituse põhjal. Pärast iga kontrolli ajastab taimer end uuesti. Kiiruse muutmisel taimer peatatakse ja ajastatakse uue kiiruse järgi.

`lisaPunkt()` arvutab `praeguneManguaeg()` abil eeldatava perioodi. Kui see on `avaldatudIndeks`-ist ees, küsitakse serverilt uued hinnad. Kui server polnud veel uude perioodi jõudnud, proovitakse 40 ms pärast uuesti (`KORDUSE_VIIDE_MS`). Kui kohaliku arvestuse järgi on 180 mängusekundit täis, kutsutakse `kinnitaPaevaLopp()`, mis kontrollib lõppu serverilt. Kui päeva lõpu kontroll põrkub pooleliolevale tehingule, proovitakse see varsti uuesti.

Kui server on kella vahepeal peatanud (nt teises vahelehes), taimer end enam ei ajasta ja Play/Pause nupp näitab peatatud olekut.

## 8. Punktide kuvamine – `naitaAvaldatudPunktid()`

Punkt ei ilmu graafikule hetkel, mil serveri vastus juhtub saabuma, vaid **kindla viitega pärast oma perioodi algust**: `perioodiAlgus(k) + kuvamiseViide()`. Viide on kolmandik perioodist, kuid mitte üle 250 ms (5× kiirusel 125 ms). Nii on punktide vahed ühtlased ka siis, kui päringute kestus kõigub.

- Kui punkt saabus oma ajast hiljem, kuvatakse see kohe ja järgmised jäävad oma aegadele.
- Pausil kuvatakse avaldatud punkt kohe.
- Kui maha on jäänud rohkem kui `SUJUVAID_PUNKTE_MAX` (5) punkti, näiteks peidetud vahelehelt naastes, kuvatakse vahepealsed ilma animatsioonita ja animeeritakse ainult viimane.

```text
perioodi algus ──30 ms──► hinnapäring ──~10 ms──► vastus ──► punkt ilmub (algus + 125 ms)
```

### Parandus: punktid tulid paaride kaupa (5× kiirus)

Varem kasutas graafik fikseeritud `setInterval(lisaPunkt, 1875 / kiirus)` taimerit ning iga hinnapäringu järel tehti veel eraldi seisupäring (`taasta()`). Mõõtmised näitasid:

- Päeva alguses langes iga taimeri tikk perioodi piirist vaid 0–12 ms kaugusele.
- Väike kellanihe (tehingu vastus, Windowsi taimeri ~15 ms täpsus, hõivatud brauser) viis tiku piirist ettepoole. Siis ei toonud üks päring uut punkti ja järgmine tõi kaks, mis kuvati ~189 ms vahega, millele järgnes ~560 ms paus.
- Teine seisupäring muutis `toiminguNumber`-it, mistõttu hinnavastuse seis ja kellasünk lükati alati tagasi ning kell ei saanud päeva jooksul end ise parandada.
- Server ei olnud põhjus: päring võttis ~9 ms ega aeglustunud päevadega.

Pärast parandust (perioodi algusele joondatud taimer, üks päring perioodi kohta, kellasünk igast vastusest, kindla viitega kuvamine) olid 5× kiirusel kõik vahed ~367–382 ms (mediaan 375 ms) ja iga vastus tõi täpselt ühe punkti, nii tehingutega kui ilma.

## 9. `kuvaSeis()`, tehingumärgid ja animatsioon

Funktsioon `kuvaSeis()` kontrollib, et praegusel indeksil oleks olemas arvuline hind; tulevast `null`-hinda ei kuvata. Seejärel kirjutab praeguse hinna graafikule, kutsub `chart.update()` ning arvutab **ainult seni avatud hindade** miinimumi, maksimumi ja aritmeetilise keskmise. Kui `trading.js` seis on sama päeva kohta, kutsutakse lõpuks `window.kauplemine.kuvaHind(punkt, indeks)` (vt jaotis 10).

Praegust hinda võrreldakse eelneva perioodiga, et näidata `Tõuseb`, `Langeb` või `Stabiilne` trendi. Kellaaja tekst arvutatakse Unixi ajatemplist `Europe/Tallinn` ajavööndis.

**Tehingumärgid.** Server saadab seisu väljal `trade_points` praeguse päeva perioodid, millel osteti (`buy`) või müüdi (`sell`). Graafik värvib nende perioodide punktid ja sealt algava joonelõigu (`segment.borderColor`) CSS-värviga `--color-charging` või `--color-discharging`. Chart.js plugin `tehinguRiba` joonistab lisaks perioodi laiuse õrna taustatulba ja 4 px riba X-telje alla. Ootel korralduse puhul märgitakse samamoodi iga periood, mil mõni selle osa täideti.

Chart.js animatsioon kestab X/Y liikumisel 300 ms. Abifunktsioon `indeksiVahe(context, axis)` võtab uue punkti liikumise alguskoordinaadi eelmiselt punktilt. `nahtudIndeksid` Set väldib sama animatsiooni uuesti alustamist iga kasutajaliidese värskenduse korral. Graafiku uuestilaadimisel see Set tühjendatakse.

## 10. `trading.js` – tehingud ja nupud

### `kuvaKauplemine()`

Loeb `manguseis` ja `kogus` väärtusi, kuvab valitud koguse, tehingu summa ja nuppude oleku ning kutsub `kuvaParemPaneel(s)` (jaotis 11) ja `uuendaNupud()`.

- Ootel korralduse (`pending_order.tegevus`) ajal muutub sama suuna nupp **PEATA** nupuks (`aria-pressed="true"`), teine nupp keelatakse ning aku laadimise/tühjendamise CSS-animatsioon (`.charging`/`.discharging`) käib kogu korralduse aja.
- Ostunupp keelatakse, kui akus pole ruumi (`energy + kogus > capacity`) või raha ei jätku. Müüginupp keelatakse, kui akus pole piisavalt energiat või negatiivse hinna müük viiks rahajäägi alla nulli.

Need on kasutajaliidese kontrollid – server kontrollib reegleid samuti.

### `kauplemiseAPI(aadress, andmed = {})`

Saadab `saadaAPI` (`global.js`) kaudu JSON POST-päringu, keelab paralleelsed toimingud `paringKaib` kaudu, suurendab `toiminguNumber`-it ning salvestab serveri kinnitatud mänguseisu `manguseis` muutujasse. Kui tegemist oli `cgi-bin/api.py/demo/trade` päringuga, kutsub see `window.synkroniseeriManguseis(tulemus)`, et graafik saaks hinnaperioodi serveriga kooskõlla viia. Kui vastuses on `achievements` (tehing ja päevavahetus), antakse need `kasitleSaavutusi()`-le. `finally` taastab kasutajaliidese nupud sõltumata päringu tulemusest.

### `taastaKauplemine()`

Saadab `GET cgi-bin/api.py/demo/state`, et taastada serveris olev mänguseis. Seda kasutatakse lehe avamisel ja päeva lõpu kinnitamisel, mitte iga hinnapunkti juures. Kui server vastab `active: false`, muudetakse kohalik `manguseis = null`. Seega ei kasutata brauseri varasemat infot mängu autoriteetse seisuna. Ka selle vastuse `order_notice` kuvatakse (`teataKorraldusest()`).

### `teeTehing(tegevus)` ja `peataKorraldus()`

`teeTehing` saadab `cgi-bin/api.py/demo/trade` päringuga tegevuse (`buy` või `sell`) ning koguse `quantity` väljana. Server loob korralduse, täidab kohe aku võimsusega lubatud osa ja jätab ülejäänu ootele ([kauplemisloogika](../backend/05-kauplemisloogika.md)). Kui korraldus täitus kohe, kuvatakse serveri `message` hüpikteatena ja näidatakse 800 ms aku animatsiooni. Kui osa jäi ootele, `message`-it ei näidata: selle asemel näitab elav korralduse teade täitumise edenemist (jaotis 12). Vea korral tuleb hüpikteade `Viga: …`.

`nupuVajutus(tegevus)` otsustab, kas nupp teeb uue tehingu või peatab sama suuna ootel korralduse. `peataKorraldus()` saadab `POST cgi-bin/api.py/demo/cancel-order`; juba täidetud osad jäävad kehtima ja vastuse `message` kuvatakse `teataKorraldusest()` kaudu.

### Koguse valimine ja summa eelvaade

`.target-step-button` elementide `data-step` väärtused on `-10`, `-0.5`, `+0.5`, `+10`; algkogus on 1 MWh. Frontend piirab valitavat kogust vähemalt 0,5 MWh-ni ning kõige rohkem aktiivse aku mahuni (`capacity`). Kui kasutaja viib hiire ostu- või müüginupule, arvutab UI `kogus * s.price` põhjal tehingu **eelvaate** koos märgi ja värviga; ootel korralduse ajal eelvaadet ei näidata. Kui kogus ületab ühe perioodi piiri (`max_trade_MWh`), lisatakse summale `≈`, sest järgmised osad täidetakse hilisemate perioodide hinnaga. Tegelik tulemus arvutatakse serveris. Juhusliku hinnasündmuse ajal on `s.price` juba muudetud hind, seega arvestab eelvaade ka sündmust.

### `window.kauplemine` avalik liides

See objekt võimaldab `chart.js`-il kauplemisloogikat välja kutsuda, ilma et viimane peaks teadma iga HTTP-päringu detaile.

| Liige | Tähendus |
|---|---|
| `aktiivne`, `toimetab`, `toiminguNumber`, `seis` | Kas mäng on olemas, kas toiming on pooleli, toimingute loendur ja viimane seis |
| `taasta` | `taastaKauplemine()` |
| `alusta(ainultPuudumisel, raskus)` | `POST cgi-bin/api.py/demo/start` väljadega `only_if_missing` ja `difficulty` (`kerge`, `keskmine` või `raske`); kuupäeva ei saadeta |
| `jatka`, `peata`, `muudaKiirust`, `uusPaev` | `/resume`, `/pause`, `/speed`, `/next-day` |
| `uuendaSeis(seis, toiming)` | Hinnavastuse seisu rakendamine; tagastab `false`, kui seis on vananenud |
| `kuvaHind(hind, indeks)` | Kuvatava vara ja kasumi arvutamine nähtava hinnaga |
| `teata` | Hüpikteate näitamine (`naitaTeadet`) |
| `teataKorraldusest` | Korralduse lõputeade: asendab elava korralduse teate või näitab uue hüpikteate |

`kuvaHind` arvutab vara väärtuse samal viisil nagu server (`_vara_vaartus`): `balance + energy × max(price, 0) × sell_efficiency + equipment_value`. Päeva kasum ja `profit_percent` arvutatakse päeva algväärtuse `day_start_value` suhtes. Tulemus kirjutatakse ainult brauseri `manguseis` koopiasse (`index`, `price`, `timestamp`, `asset_value`, `day_profit`, `profit_percent`); see ei salvesta midagi serveris ega määra tehingute tegelikku hinda. Toimingu ajal (`paringKaib`) funktsioon midagi ei muuda. Vara väärtuse reeglid: [akud ja generaatorid](../backend/09-akud-ja-generaatorid.md).

## 11. `global.js` – parempoolne paneel ja ühised funktsioonid

`kuvaParemPaneel(s)` kuvab kõigil lehtedel sama paneeli (`s` on mänguseis või `null`):

- `.ri-money-sum` – `balance` eurodes (`vormindaEuro`);
- `.ri-gain-percent` – `profit_percent` märgiga ja värviga (kasum `--color-charging`, kahjum `--color-loss`);
- `.battery-percent`, `.battery-capacity` – `energy / capacity`;
- `.battery-label` – aktiivse aku nimi (`battery_models[active_battery].nimi`);
- `.battery` klass `power`, `balanced` või `storage` täislaadimise aja (`capacity / battery_power`) järgi (`leiaAkuTuup`) ning `top-tier`, kui maht on vähemalt 150 MWh;
- `#battery-fill` laius `184 × energy / capacity` SVG-ühikut.

`kuvaTaristu(s)` täidab **Taristu** kasti (`.ri-setup`) serveri väljadest:

| Väli kastis | Allikas |
|---|---|
| Päike / Tuul: hetkevõimsus ja nimivõimsus (`0 MW / 5 MW`), generaatorite arv | `generator_output_MW.solar`/`.wind`; nimivõimsus `owned_generators` ja `generator_models[id].voimsus` summana |
| Kogutoodang | `generator_output_MW.solar + generator_output_MW.wind` |
| Täna toodetud | `generator_energy_today_MWh` |
| Täna teenitud | `generator_revenue_today` (alati `+`, sest generaatorid müüvad ainult mittenegatiivse hinnaga) |

Tootva allika rida saab klassi `producing` (juhtme ja ikooni animatsioon), tuuliku rootori kiirus (`data-speed` `slow`/`medium`/`fast`) sõltub hetkevõimsuse osakaalust nimivõimsusest ning pausil (`!running`) saab kast klassi `paused`. Kui mängijal pole ühtegi generaatorit, saab `.ri-setup` klassi `empty`: päikese ja tuule read tumendatakse ning nende peal keskel on poe vihje `.ri-setup-hint` (kokkuvõtte read jäävad nähtavale). Esimese generaatori ostmisel klass eemaldatakse ja tuleb tavaline vaade. Toodangu arvutus: [akud ja generaatorid](../backend/09-akud-ja-generaatorid.md).

Simulatsiooni lehel uuendab paneeli `trading.js` iga `kuvaKauplemine()` kutsega. Teistel lehtedel (`window.kauplemine` puudub) loeb `laadiParemPaneel()` seisu `GET cgi-bin/api.py/demo/state` kaudu ja kordab seda iga 5 sekundi järel, kui mäng lehe avamisel käis; sama funktsioon uuendab ka `#day-count` (`kuvaPaevadeLoendur`) ja Töölaua akutulpa. `kasitleSaavutusi()` näitab uute saavutuste hüpikteateid (vt [statistika ja saavutused](../backend/10-statistika-ja-saavutused.md)).

## 12. Hüpikteated – `popup.js`

Kõik kasutajale mõeldud teated ja veateated kuvatakse **ainult** paremas alanurgas hüpikteatena; muud veateate kohta (`alert()`, lehe sisse kirjutatud veatekst) pole. Erand on lähtestuse kinnitusküsimus (`confirm()` info lehel).

| Funktsioon | Tähendus |
|---|---|
| `naitaTeadet(tekst, kestus = TEATE_KESTUS)` | Lisab konteinerisse `.popup-container` teate (`.achievement-popup.message-popup`). Tavaline teade kaob 4 s (`TEATE_KESTUS`) pärast; `kestus = null` jätab teate ekraanile (klass `live`) ja tagastab elemendi |
| `lopetaTeade(teade, tekst)` | Asendab ekraanile jäetud teate teksti ja peidab selle tavalise aja pärast |
| `naitaSaavutust(saavutus)` | Saavutuse hüpikaken, kaob 8 s (`SAAVUTUSE_KESTUS`) pärast; ikoonid tulevad `global.js`-ist ([10](../backend/10-statistika-ja-saavutused.md)) |
| `eemaldaPopup(teade, viide)` | Lisab klassi `leaving` ja eemaldab teate pärast animatsiooni |

Korraga on ekraanil kuni kolm tavalist teadet (`TEADETE_ARV`); neljanda lisamisel lahkub vanim kohe. Ekraanile jäetud (`live`) teateid ja saavutusi see piirang ei puuduta.

**Elav korralduse teade.** Kui korraldus jääb osaliselt ootele, näitab `uuendaKorralduseTeadet()` (`trading.js`) iga uue seisu järel ühte ekraanile jäävat teadet kujul „Ostukorraldus: 2 / 5 MWh täidetud“. Korralduse lõpus asendab `teataKorraldusest()` selle teksti serveri lõputeatega („Korraldus 5 MWh täidetud.“, „Korraldus peatatud, …“, „Korraldus tühistati: …“ või „Päev lõppes, …“) ja teade kaob 4 s pärast. Kui korraldus kaob ilma lõputeateta, eemaldatakse elav teade 3 s pärast.

Kuvatavad teated on seega tehingu- ja korraldusteated ning veateated (`Viga: …`, `Hinnapäringu viga: …`, `Viga päeva lõpetamisel: …`, `Ost ei õnnestunud: …`), lisaks info lehel „Mäng lähtestatud.“.

## 13. Lehe elutsükkel

- `load`: kutsutakse `alustaGraafik({ automaatne: true })`, mis küsib `taasta()` kaudu serveri seisu. **Uut mängu lehe avamine ei loo**: kui mängu pole, jääb hinnarida tühjaks (`kuvaOotel()`) ja avaneb intro. Olemasoleva mängu graafik laetakse; kui kell käis, peatatakse see (`peata()`) ja mäng jääb ootama Play vajutust; lõppenud päeva puhul avatakse päeva lõpu kate. Olekuteateid (nt „Mäng käib.“, „Mäng on pausil.“) ei näidata: olekut näitab Play/Pause nupp.
- **Raskusastme valik**: kui lehe avamisel aktiivset mängu pole või Play vajutatakse ilma aktiivse mänguta, avab `avaIntro()` tutvustuse `#intro-dialog` (`<dialog>` + `showModal()`). Sellel on kolm sammu: mängu kirjeldus, juhised (ost/müük, aku, Töölaud, aeg) ja raskusastme valik. „Jäta vahele“ viib esimeselt sammult otse valikuni. Vaikimisi pole ükski raskusaste valitud: kaardile vajutamine ainult valib selle (`aria-pressed`) ja mäng algab alles nupust „Alusta mängu“, mis on enne valikut keelatud. Esc tutvustust ei sulge (`cancel` ja Escape-klahvi `keydown` sündmuste `preventDefault()`), sest ilma raskusastmeta ei saa mängu alustada.
- **Esimese päeva alguse kate**: pärast „Alusta mängu“ loob server mängu ja graafik laaditakse, kuid mängukell ei käivitu. Graafiku peale tuleb päeva lõpu kattega sarnane nupp `#day-start-overlay` („Vajuta siia, et alustada oma esimest päeva börsil“). Katte ajal märgib `naitaAlguseKatet(true)` lehe pealkirja, graafiku päise, ostu-müügi paneeli, sündmuste kasti ja parempoolse paneeli `inert`-iks: neid ei saa klõpsata ega klaviatuuriga fookusesse viia ja CSS-reegel `main [inert]` tumendab need. Katte vajutamine kutsub `alustaGraafik()`, mis käivitab kella `jatka()` kaudu ja eemaldab katte koos tumendusega. Kate tuleb ka lehe avamisel tagasi, kui taastatud mäng on 1. päeva indeksil 0.
- **Play** ilma aktiivse mänguta pärast raskusastme valimist kutsub `alusta(false, raskus)` (päeva valib server raskusastme järgi), laeb graafiku, käivitab kella `jatka()` kaudu ja ajastab `kaivitaTaimer()`. Aktiivse mängu puhul jätkab Play pausilt.
- **Päeva lõpp**: kui `paevLabi` on tõene, on Play/Pause keelatud ja edasi saab ainult nupuga "Järgmine päev" (`alustaUutPaeva()`). See kutsub `uusPaev()`, laeb uue päeva graafiku ja käivitab kella. Kui päev vahetus serveris, kuid graafiku laadimine ebaõnnestus, ei vii uus katse serverit veel ühte päeva edasi (kontroll `seis.date === graafikuPaev`).
- `pagehide`: peatatakse kohalik taimer, kella kinnitus märgitakse seisvaks ning käiva mängu korral püütakse `navigator.sendBeacon` abil saata `cgi-bin/api.py/demo/pause`. Selle päringu kohalejõudmine pole garanteeritud.
- `pageshow` koos `event.persisted = true`: brauseri Back/Forward Cache'ist naasmisel taastatakse seis serverist uuesti (`alustaGraafik({ automaatne: true })`).

## 14. Piirangud

Veebiliides ei ole turvapiir: DevToolsis saab JavaScripti muuta, kuid serveri raha, aku, hinnaperioodi ja lubatud hindade kontroll jääb serveri ülesandeks. Graafik sõltub CDN-ist laetavast Chart.js teegist; ilma selleta ei looda graafikuobjekti. Reset on lõppkasutajale olemas info lehel: `info.js` küsib kinnitust ja saadab `POST cgi-bin/api.py/demo/reset`, mis eemaldab mängu serveri mälust; mängijaküpsis jääb alles ja uus mäng algab simulatsiooni lehel Play vajutamisel.

Seotud: [mängukell](../backend/06-serveripohine-mangukell.md), [server](../backend/04-server-ja-manguseansid.md), [kauplemisloogika](../backend/05-kauplemisloogika.md), [anti-cheat](../backend/08-anti-cheat.md), [akud ja generaatorid](../backend/09-akud-ja-generaatorid.md), [statistika ja saavutused](../backend/10-statistika-ja-saavutused.md).

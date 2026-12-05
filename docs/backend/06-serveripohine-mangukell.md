# 06. Serveripõhine mängukell ja päevavahetus

## 1. Miks mängukell on serveris?

Elektrihindade mängus on ajahetk osa mängureeglitest: see määrab, milline hind on tehingu ajal kehtiv ja millised hinnad tohib graafikul avaldada. Kui brauser saaks ise öelda, et järgmine hinnaperiood on kätte jõudnud, oleks võimalik mängukella kiirendades hinnajadas ette liikuda. Seetõttu arvutab **tegeliku mänguaja ja indeksi Python**; JavaScript kasutab serveri aega ainult visuaalseks sünkroonimiseks.

Serveri mängukella loogika on klassis `gridrush/game.py::Kauplemismang`. Brauseripoolne vastavus on `public_html/js/chart.js` funktsioonides `synkroniseeriKell`, `praeguneManguaeg`, `kaivitaTaimer` ja `lisaPunkt`.

Kell ei ole ainult hinnaosuti: perioodi vahetumisel täidab server ka ootel ostu- või müügikorralduse järgmise osa ([kauplemisloogika](05-kauplemisloogika.md)), müüb generaatorite toodangu ([akud ja generaatorid](09-akud-ja-generaatorid.md)) ja rakendab päeva juhusliku sündmuse ([juhuslikud sündmused](11-juhuslikud-sundmused.md)).

## 2. Ajamudeli konstandid

```python
PAEVA_PIKKUS = 180.0
PERIOODI_PIKKUS = PAEVA_PIKKUS / 96
LUBATUD_KIIRUSED = (0.5, 1.0, 2.0, 5.0)
```

Ühe mängupäeva 96 hinnaperioodi on aja mõttes tihendatud 180 **mängusekundi** sisse. 1× kiirusel on ühe hinnaperioodi kestus `180 / 96 = 1.875` päriselu sekundit. Ajaloolistes andmetes vastab üks periood 15 päriselu minutile, kuid mängus liigub ajajoon tahtlikult kiiremini.

| Kiirus | Päeva ligikaudne päriselu kestus | Ühe hinnaperioodi kestus |
|---|---:|---:|
| `0.5×` | 360 sekundit (6 min) | 3,75 s |
| `1×` | 180 sekundit (3 min) | 1,875 s |
| `2×` | 90 sekundit (1,5 min) | 0,9375 s |
| `5×` | 36 sekundit | 0,375 s |

Need kestused on **ideaaltingimustes**; API, brauseri ajastamine või süsteemi koormus võib kuvatava punkti värskendamist viivitada, kuid serveri kell mõõdab tegelikult möödunud aega.

## 3. Serveri kella väljad

| Väli | Kirjeldus |
|---|---|
| `mangitud_sekundid` | Juba kogunenud mängusekundid, maksimaalselt 180 |
| `viimane_kell` | Eelmise mõõtmise `time.time()` ajatempel või `None` |
| `kaib` | Kas mängukell liigub |
| `paev_labi` | Kas mängupäeva lõpp on saavutatud |
| `kiirus` | Mänguaja kulgemise kordaja |
| `indeks` | Praegu kehtiva 15-minutilise elektrihinnaperioodi positsioon 0–95 |
| `tegelik_manguaeg` | Kella käimise ajal möödunud **päriselu** sekundid kogu mängu jooksul; statistika `play_seconds` (vt [statistika](10-statistika-ja-saavutused.md)) |

**Miks `time.time()`?** Ülikooli serveris käivitatakse iga päringu jaoks uus CGI protsess ja mänguseis salvestatakse päringute vahel andmebaasi. Seinakella ajatempel on kõigis protsessides sama, seega saab järgmine päring eelmise päringu `viimane_kell` väärtusest möödunud aja õigesti arvutada. Kui serveri kell peaks tagasi liikuma, hoiab `max(0, ...)` ära negatiivse ajavahe.

## 4. `_uuenda_kell()` üksikasjalikult

Kella uuendamise pseudokood vastab lähtekoodi loogikale:

```text
kui kell on pausil:
    tagasta, midagi ei muuda

praegu = time()
eelmine_indeks = indeks
kui varasem mõõtmine eksisteerib:
    vahe = max(0, praegu - viimane_kell)
    tegelik_manguaeg += min(vahe, (180 - mangitud_sekundid) / kiirus)
    mangitud_sekundid += vahe * kiirus

viimane_kell = praegu
paev_loppeb = mangitud_sekundid >= 180
kui paev_loppeb:
    mangitud_sekundid = 180

uus_indeks = min(len(hinnad) - 1, int(mangitud_sekundid / 1.875))

iga vahepeal alanud perioodi i jaoks (eelmine_indeks + 1 … uus_indeks):
    indeks = i
    kui päeva sündmus on planeeritud ja i >= selle periood:
        _rakenda_sundmus()             # muudab hindu või raha, vt dokument 11
    _arvesta_generaatorite_myyk()      # müüb lõppenud perioodide toodangu
    _taida_ootel_korraldus()           # korralduse järgmine osa perioodi i hinnaga
    jäta meelde suurim vara väärtus (tipp)

kui paev_loppeb:
    paev_labi = True, kaib = False, viimane_kell = None
    _arvesta_generaatorite_myyk()      # ka viimane periood
    tühista ootel korraldus, jäta teade "Päev lõppes, X MWh jäi täitmata."

_salvesta_ajalugu(tipp)
```

See algoritm teeb hinnaperioodi indeksi **ainult serveris**. `int` võtab positiivse aja korral täisosa: vahemikus 0–1,875 on indeks 0, vahemikus 1,875–3,75 indeks 1 ja nii edasi. Viimasel piirhetkel väldib `min(..., 95)` indeksit 96, mida massiivis pole.

Indeks liigub tsüklis **ühe perioodi kaupa** ka siis, kui päringute vahel möödus mitu perioodi (näiteks peidetud vahelehe tõttu). Nii ei jää ükski periood generaatorite müügist ega ootel korralduse täitmisest vahele ning iga osa täidetakse just selle perioodi hinnaga. `tegelik_manguaeg` ei kasva pärast päeva lõppu, sest juurde arvestatakse ainult päeva lõpuni jäänud aeg. Tipu (`tipp`) ja mänguaja salvestab `_salvesta_ajalugu()` andmebaasi.

**Kella uuendamine ei toimu omaette pidevas taustatsüklis.** Mänguaeg liigub kontseptuaalselt kogu aeg, kuid `mangitud_sekundid` ja `indeks` arvutatakse värskeks siis, kui serverimeetod `_uuenda_kell()` välja kutsub – seisupäringu, hinnapäringu, tehingu, korralduse peatamise, aku või generaatori ostu, aku vahetuse, kiiruse muutmise ja pause/resume tegevuse ajal. Ka `cgi-bin/api.py/stats` kutsub enne statistika lugemist `mang.seis()`.

## 5. Käivitamine, paus ja jätkamine

### `jatka()`

Võtab mänguluku, kontrollib, kas mäng on alustatud, uuendab senist aega ja välistab lõpetatud päeva (viga `Päev on lõppenud. Alusta uut päeva.`). Kui kell ei käi, seab `viimane_kell = time.time()` ja `kaib = True`. Teistkordne `jatka()` juba käiva kella korral ei käivita seda nullist.

### `peata()`

Enne peatamist kutsutakse `_uuenda_kell()`, et viimase mõõtmise ja pausivajutuse vaheline aeg arvestusse läheks. Seejärel määratakse `kaib = False`, `viimane_kell = None` ning tagastatakse seis. Pausi ajal jääb hinnaperiood samaks.

Kood lubab **pausil kaubelda**, kuid ainult aku võimsuse piires: `tehing()` täidab kohe ühe osa (kuni `max_tehingu_maht` MWh perioodis) ning ülejäänud kogus jääb ootele, kuni kell liigub järgmistesse perioodidesse. Sama perioodi kasutatud maht (`perioodi_tehingumaht`) pausil ei lähtestu. Üksikasjad: [kauplemisloogika](05-kauplemisloogika.md).

### `muuda_kiirust(kiirus)`

Lubatud väärtused on täpselt `0.5`, `1`, `2` ja `5` (Pythoni `int` või `float`). Muutmise ajal tehakse esmalt `_uuenda_kell()` **vana** kiirusega ja alles seejärel salvestatakse uus kordaja. Nii ei rakendata uut kiirust ekslikult juba möödunud ajale.

Näide: kui kell käis 10 sekundit 1× kiirusega, on mänguaega kulunud 10 sekundit. Kui mängija valib 2×, ei muutu need 10 sekundit tagantjärele 20-ks; edasi lisandub 2 mängusekundit iga päriselu sekundi kohta.

Uus mäng (`alusta()`) algab alati kiirusega `1.0`. Kui mängu veel pole, muudab kiirusnupp ainult brauseri kohalikku valikut.

## 6. Päeva lõpp

Kui kogunenud aeg jõuab 180-ni, seab server `paev_labi = True`, `kaib = False` ja `viimane_kell = None`, müüb generaatorite viimase toodangu ja tühistab ootel korralduse. Tühistamise teade (`korralduse_teade`) saadetakse brauserile järgmise hinna- või seisupäringu `order_notice` väljal ühe korra. Seejärel tõrjub `tehing()` uusi korraldusi veaga `Päev on lõppenud.` ja `jatka()` veaga `Päev on lõppenud. Alusta uut päeva.`

Brauseris käivitab `chart.js` funktsioon `kinnitaPaevaLopp()` eraldi seisupäringu (kas kohaliku kella 180 sekundi piiril või kohe, kui hinnavastuse `state.day_finished` on tõene). Selle mõte on vältida olukorda, kus brauser näitab mängupäeva lõppenuna, kuigi server pole veel sama piiri saavutanud. Alles serveri `day_finished` kinnitusel avatakse päeva lõpu kate (`#day-end-overlay`) koos päeva tehingute arvu ja kasumiga (`day_trades`, `day_profit`). Kui server pole veel lõppu jõudnud, ajastatakse taimer uuesti; kui kontroll põrkub pooleliolevale toimingule, proovitakse 40 ms pärast uuesti.

Lõpu eel proovib brauser lisaks laadida viimased avanenud hinnad; selle võrguvea korral ei takistata päeva lõpetamist.

## 7. Mängupäeva valimine – `alusta()` ja `uus_paev()`

### Raskusastmed ja amplituudivahemikud

Päeva **hinnaamplituud** on selle päeva suurima ja väikseima hinna vahe (€/MWh). Mida suurem see on, seda rohkem saab aku odavalt ostes ja kallilt müües teenida. Väikese amplituudiga päeval sööb 5% müügikadu (`EFEKTIIVSUS`) suure osa hinnavahest ära.

Kõik täielikud päevad järjestatakse amplituudi järgi ja igale päevale arvutatakse **protsentiil** ehk koht järjestuses vahemikus 0–1 (0 = väikseim, 1 = suurim amplituud). Raskusaste (`RASKUSASTMED` failis `game.py`) määrab kaks protsentiilivahemikku: `algus` esimese päeva jaoks ja `mang` kõigi järgmiste päevade jaoks.

| Raskusaste | Esimene päev (`algus`) | Järgmised päevad (`mang`) |
|---|---|---|
| `raske` | 0–⅓ (väikseima amplituudiga kolmandik) | 0–⅓ |
| `keskmine` | 0,4–0,6 (mediaani lähedal) | 0,2–0,8 (kattub osaliselt raske ja kergega) |
| `kerge` | ⅔–1 (suurima amplituudiga kolmandik) | ⅔–1 |

Keskmise raskusastme esimene päev on alati tüüpiline päev, aga edasi võib ette tulla ka päevi, mis kuuluvad kerge või raske vahemiku servadesse.

Vahemike piire €/MWh-des koodis kirjas ei ole. Protsentiilid arvutatakse iga kord andmetest, nii et iga vahemiku päevade osakaal jääb samaks ka uute päevade lisandumisel. Päevade arv ja amplituudid muutuvad koos andmetega. 2026-11-30 andmetel (374 päeva) olid need järgmised:

| Vahemik | Osakaal | Päevi | Amplituud (€/MWh) |
|---|---|---|---|
| `raske` (`algus` ja `mang`) | ⅓ | 125 | 6–124 |
| `keskmine`, `algus` | 20% | 75 | 134–164 |
| `keskmine`, `mang` | 60% | 225 | 95–228 |
| `kerge` (`algus` ja `mang`) | ⅓ | 124 | 183–1042 |

Keskmise mänguvahemiku päevad jagunevad nii:

| Protsentiilid | Osakaal mänguvahemikust | Päevi (374 päeva korral) | Kattub |
|---|---|---|---|
| 0,2–⅓ | umbes 22% | 50 | `raske` vahemikuga |
| ⅓–⅔ | umbes 56% | 125 | – |
| ⅔–0,8 | umbes 22% | 50 | `kerge` vahemikuga |

Keskmisel raskusastmel tuleb seega umbes iga neljas-viies päev raske vahemikust ja umbes iga neljas-viies kerge vahemikust.

| Funktsioon | Ülesanne |
|---|---|
| `db.paevade_amplituudid()` | Kõigi täielike päevade amplituudid ühe päringuga (vt [andmebaas](03-sqlite-andmebaas.md)) |
| `leia_protsentiilid(amplituudid)` | Järjestab päevad amplituudi (võrdsuse korral kuupäeva) järgi; protsentiil on `indeks / päevade_arv` |
| `vali_paev(vahemik, amplituudid, mangitud=(), praegune_paev=None)` | Valib protsentiilivahemikust `[alates, kuni)` juhusliku päeva, mis ei ole praegune päev. Eelistab päevi, mida pole selles mängus veel mängitud; kordusi lubab alles siis, kui kogu vahemik on läbi. Kui vahemik on tühi (väga väike andmebaas), valib kõigi päevade seast |

Raskusaste kehtib terve mängu ja seda saab muuta ainult uue mängu alustamisel. Kuna vahemik on kindel, ei saa amplituud päevast päeva triivida.

**Esimese päeva** valib `alusta(raskus)`: kontrollib, et raskusaste on `kerge`, `keskmine` või `raske` (muidu `ManguViga`), valib päeva `vali_paev(RASKUSASTMED[raskus]["algus"], amplituudid)` abil ning salvestab `self.raskus` ja `self.mangitud_paevad = [paev]` ning planeerib päeva juhusliku sündmuse. Server võtab raskusastme päringu väljast `difficulty` (vaikimisi `keskmine`). Brauser kuupäeva ei saada ja `cgi-bin/api.py/demo/start` ei edasta päringu `date` välja (vt [server](04-server-ja-manguseansid.md)).

**Järgmise päeva** valib `uus_paev()`. Selle eeldus on `paev_labi = True`. Seejärel:

1. Hangitakse `paevade_amplituudid()` abil kõigi sobivate päevade amplituudid.
2. Valitakse päev `vali_paev(RASKUSASTMED[self.raskus]["mang"], amplituudid, self.mangitud_paevad, self.paev)` abil ja lisatakse see `mangitud_paevad` lõppu.
3. Laetakse ja kontrollitakse uue päeva 96 hinda `_loe_taispaev` kaudu.
4. Salvestatakse lõppenud päeva seis (`_salvesta_ajalugu()`) ja uue päeva võrdluspunktiks `paeva_algvaartus` võetakse lõppenud päeva vara väärtus. Sellest arvutatakse päevapõhine `profit_percent` ja `day_profit`.
5. Nullitakse `indeks`, `mangitud_sekundid`, `viimane_kell`, `kaib` ja `paev_labi`, päeva tehingute arv ja tehingupunktid ning generaatorite päevanäitajad (`viimane_muudud_periood = -1`, `paeva_generaatori_tulu`, `paeva_generaatori_energia`).
6. Suurendatakse `paevade_arv` väärtust ühe võrra.
7. **Raha, aku energia, ostetud ja aktiivne aku, generaatorid ning mängukiirus säilivad.**

Lisaks planeeritakse uue päeva juhuslik sündmus (`planeeri_paevane_sundmus()`) ja eelmise päeva sündmus nullitakse.

Kasutajaliides (`alustaUutPaeva()`) laeb pärast seda uue päeva graafiku ja käivitab serveri kella `jatka()` kaudu uuesti.

## 8. Brauseripoolne kella sünkroniseerimine

`chart.js` ei küsi serverilt iga animatsioonikaadri jaoks uut kella. Funktsioon `synkroniseeriKell(seis, aeg)` salvestab serveri väljad `elapsed_seconds`, `speed`, `running` ja kohaliku `performance.now()` lähtepunkti ning uuendab ühtlasi päevaloendurit (`day_number`) ja kiirusnuppude `aria-pressed` olekut. Funktsioon `praeguneManguaeg()` lisab sellele brauseris möödunud aja ja piirab tulemuse 180-ga.

Kell sünkroniseeritakse igast hinnapäringu vastusest, kui selle `state` võeti kasutusele, ning iga serveritoimingu (alustamine, Play/Pause, kiirus, tehing, päevavahetus, seisu taastamine) vastusest. Hinnapäringu puhul loetakse lähtepunktiks päringu saatmise ja vastuse saabumise keskpunkt, sest server mõõtis aja umbes päringu keskel. Kui pärast hinnapäringu saatmist alustati mõnda muud serveritoimingut (`trading.js` muutuja `toiminguNumber` muutus) või toiming on veel pooleli, on hinnavastuse seis vanem ning seda ega kella ei rakendata. Selle kella järgi ajastatakse järgmine hinnakontroll perioodi algusele (vt [hinnagraafik](../frontend/07-hinnagraafik-ja-frontend.md), jaotised 7–8).

See on **kuvamise hinnang**, mitte serveri autoriteetne kell. Kui brauser hindab, et uus indeks on kätte jõudnud, küsib ta `GET cgi-bin/api.py/demo/prices`; server ütleb, milline indeks ja hind on tegelikult lubatud.

```text
Serveri seis (elapsed_seconds, speed, running)
      ▼
Brauseri performance.now() vahe
      ▼
Eeldatav järgmise perioodi algus (kaivitaTaimer)
      ▼
GET cgi-bin/api.py/demo/prices
      ▼
Server kontrollib aega uuesti ja väljastab ainult lubatud hinnad
```

## 9. Probleemid, mida see lahendus väldib

- Brauseri tavalise kella muutmine ei muuda serveris lubatud hinda.
- Brauser ei saa otsustada hinnapunkti indeksit pelgalt `/trade` parameetri abil.
- Paus ja kiirus on serveri olek, mitte ainult graafiku kujundus.
- Ootel korralduse osad ja generaatorite müük seotakse perioodidega serveris, mitte brauseri taimeriga.
- Kaks sama seansi päringut ei muuda mänguseisu kontrollimata, sest mängumeetodid kasutavad lukku.

## 10. Piirangud

Brauseri lokaalne ajahinnang võib võrguviivituse tõttu serveriga hetkeks erineda; tegelik tehinguhind määratakse alati uuendatud serverikella järgi. Kuna päevad on ajaloolised ja kuupäev kuvatakse päevavahetusel, ei ole serveripõhine kell üksi täielik kaitse ajalooliste hindade väljastpoolt õppimise vastu (vt [anti-cheat](08-anti-cheat.md)).

Seotud: [kauplemisloogika](05-kauplemisloogika.md), [hinnagraafik](../frontend/07-hinnagraafik-ja-frontend.md), [anti-cheat](08-anti-cheat.md), [akud ja generaatorid](09-akud-ja-generaatorid.md), [statistika](10-statistika-ja-saavutused.md).

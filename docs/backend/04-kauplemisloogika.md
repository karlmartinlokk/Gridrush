# 04. Kauplemisloogika: raha, aku ja tehingud

## 1. Mänguseis serveris

Klass `Kauplemismang` (`gridrush/game.py`) on ühe mängija mäng tervikuna: raha, aku ja selle täituvus, ostetud seadmed, mängupäeva hinnad, mängukell ja ootel korraldus. Kõik reeglid kontrollitakse siin. API ainult leiab mängija objekti ja kutsub selle meetodeid ([03](03-server-ja-manguseansid.md)), brauser ainult kuvab tagastatud seisu.

Uus mäng algab 1000 €-ga ja Starter-akuga (12 MWh, 4 MW). Mängul on kaks erinevat lähtestamist:

| | Uus mäng (`alusta`) | Järgmine päev (`uus_paev`) |
|---|---|---|
| Raha, energia, akud, generaatorid | lähtestatakse | säilivad |
| Raskusaste | valitakse uuesti | säilib |
| Päeva kasumi võrdluspunkt | algsumma | eelmise päeva lõpu vara väärtus |
| Statistikas | uus mäng (`game_id`) | sama mängu järgmine päev |

## 2. Korraldus, mitte hetketehing

Ost või müük on korraldus, mida täidetakse aku võimsuse piires perioodi kaupa. Ühe 15-minutilise perioodi jooksul saab aku laadida või tühjendada kuni `võimsus × 0,25 h` MWh. Starter-akuga on see 1 MWh perioodis, seega 3 MWh ost täitub kolme perioodi jooksul.

Miks nii? Päris akul on maht (kui palju mahub) ja võimsus (kui kiiresti saab laadida). Võimsuspiir teeb võimsamad akud väärtuslikuks ja sunnib mängijat ette planeerima: odavat tundi ei saa kasutada piiramatu kogusega.

Korralduse elutsükkel:

1. Loomine. Server kontrollib, et päev käib, teist korraldust pole ootel, kogus on positiivne 0,5 MWh kordne ning mahub akusse (ost) või on akus olemas (müük). Esimene osa täidetakse kohe.
2. Täitmine. Iga järgmise perioodi alguses täidetakse järgmine osa. See toimub serveri kella uuendamisel ([05](05-serveripohine-mangukell.md)), nii et korraldus täitub ka siis, kui brauser vahepeal päringuid ei saada.
3. Lõpp. Korraldus lõpeb, kui kogus on täidetud, mängija peatab selle (`cancel-order`), osatehing ebaõnnestub (nt raha ei jätku kõrgema hinna tõttu) või päev lõpeb. Mängija saab sellest ühekordse teate (`order_notice`).

Raha piisavust ei kontrollita korralduse loomisel, vaid iga osatehingu juures, sest hind võib järgmistel perioodidel muutuda. Juba täidetud osi tühistamisel tagasi ei pöörata.

Ootel korralduse ajal ei saa akut osta ega vahetada, sest aku maht ja võimsus mõjutavad korralduse täitmist ([07](07-akud-ja-generaatorid.md)).

### Hind tuleb serverist

Brauser saadab ainult tegevuse ja koguse. Hinna määrab server oma kella järgi kehtiva perioodi põhjal. JavaScriptis hinda muutes ei saa odavamalt osta ([06](06-anti-cheat.md)).

### Negatiivne hind

Elektribörsil võib hind olla negatiivne. Siis mängija ostes saab raha ja müües maksab. Negatiivse hinnaga müük ei tohi viia rahajääki alla nulli; positiivse hinnaga müük on alati lubatud.

## 3. Efektiivsus

Müües saab mängija 95% perioodi hinnast (`EFEKTIIVSUS = 0.95`), ostab aga täishinnaga. See jäljendab aku laadimis- ja tühjendamiskadusid ning tähendab, et kasumiks peab hinnavahe olema üle 5%. Generaatorite toodang müüakse otse täishinnaga, sest see ei käi läbi aku.

## 4. Näide

Mängijal on 1000 €, tühi Starter-aku (1 MWh perioodis) ja järjestikused hinnad 40, 42, 65 ja 66 €/MWh:

| Periood ja hind | Tegevus | Raha pärast | Energia pärast |
|---|---|---|---|
| 1: 40 € | Osta 2 MWh → täitub 1 MWh (−40 €), 1 MWh ootel | 960,00 € | 1 MWh |
| 2: 42 € | Ootel osa täitub (−42 €) | 918,00 € | 2 MWh |
| 3: 65 € | Müü 1,5 MWh → täitub 1 MWh (+65 × 0,95 = 61,75 €) | 979,75 € | 1 MWh |
| 4: 66 € | Ootel 0,5 MWh täitub (+31,35 €) | 1011,10 € | 0,5 MWh |

Neljandas perioodis on vara väärtus `1011,10 + 0,5 × 66 × 0,95 = 1042,45 €`, päevakasum 42,45 € (umbes 4,2%).

## 5. Vara väärtus ja kasum

Vara väärtus = raha + akus olev energia + seadmete väärtus:

- Energia hinnatakse sellega, mis selle müümisel praegu saaks: hetkehind × 0,95. Negatiivse hinna korral loetakse energia väärtuseks 0, mitte negatiivseks.
- Seadmed (ostetud akud ja generaatorid) on väärt 80% ostuhinnast.

Päevakasum on vara väärtuse muutus päeva algusest. Kasumiprotsent arvutatakse samuti päeva algväärtuse suhtes, mitte algsumma suhtes, et iga päeva tulemus oleks eraldi võrreldav.

Kuna seadme ostul kaotab mängija kohe 20% ostuhinnast, langeks vara väärtus ja ost paistaks kauplemiskahjumina. Selle vältimiseks vähendatakse sama summa võrra ka päeva algväärtust, nii et seadme ost päevakasumit ei muuda. Päevakasum näitab ainult kauplemise ja tootmise tulemust.

Kuna akus olev energia on vara väärtuse sees, kasvab kasum hinna tõustes juba enne müüki.

## 6. Ühikud ja ümardamine

- Hind €/MWh, energia MWh, võimsus MW, raha €.
- Raha ümardatakse sentideni. Korralduse kogus on 0,5 MWh kordne, osatehingud 0,25 MWh kordsed.
- Rahajäägi kontrollis lubatakse väike ujukomaviga (−0,000001), et ümardus ei keelaks täpselt piisava rahaga ostu. See ei ole krediit.
- Rahajääk ei lähe kunagi negatiivseks, ka mitte juhusliku sündmuse tõttu ([09](09-juhuslikud-sundmused.md)).

Mänguseisu JSON-väljad on näha `Kauplemismang._seis()` meetodis.

## 7. Mida testida

Kõige olulisemad on serveripoolsed testid, sest brauseri nuppe saab mööda minna: ost ja müük täis või tühja akuga, ebapiisav raha, negatiivne hind, vale kogus (0,5 kordsest erinev, mittelõplik), korralduse jagunemine perioodide vahel, teine korraldus ootel korralduse ajal, tühistamine, raha lõppemine korralduse keskel, päeva lõpp ja seadme ostu mõju päevakasumile.

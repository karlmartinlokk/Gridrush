# 01. Hinnagraafik ja kauplemise veebiliides

## 1. Brauseri roll

Brauser ei otsusta midagi: kõik reeglid, raha, hinnad ja mängukell on serveris. Brauser kuvab serverilt saadud seisu, saadab kasutaja tegevused ja hoolitseb, et graafik liiguks sujuvalt. Kõik kontrollid brauseris (nt keelatud nupud) on ainult mugavuseks, sest server kontrollib samu reegleid uuesti ([backend 06](../backend/06-anti-cheat.md)).

Simulatsioonilehe (`index.html`) skriptid:

| Fail | Vastutus |
|---|---|
| `chart.js` | Hinnagraafik (Chart.js 4), Play/Pause, kiirus, hinnapäringute ajastus, päeva lõpp ja päevavahetus |
| `trading.js` | Ost/müük ja korralduse peatamine, mängu POST-päringud, kuvatav mänguseis, Uudised kaart |
| `intro.js` | Uue mängu tutvustus ja raskusastme valik |
| `global.js` | Kõigi lehtede ühine kood: API-abifunktsioonid, eesti vormingus arvud, parem paneel, saavutuste kontroll |
| `popup.js` | Hüpikteated paremas alanurgas |

`chart.js` ja `trading.js` suhtlevad objekti `window.kauplemine` kaudu. Nii ei pea graafik teadma, kuidas tehingupäringud käivad, ja kauplemiskood ei pea teadma graafiku ajastusest.

## 2. Graafik ja hindade laadimine

Mängu alustamisel, lehe avamisel ja päevavahetusel laeb `chart.js` päeva hinnad (`GET demo/prices`). Vastuses on kõik 96 ajatemplit, nii et X-telg (Eesti kellaajad) on kohe terve päeva pikkune; joon kasvab punkt-punkti haaval, kui server uusi hindu avaldab.

Brauser kontrollib vastust: 96 kirjet, avanenud hinnad on arvud, tulevased täpselt `null`. Vigase vastuse korral graafikut ei joonistata, et mängija ei näeks eksitavat pilti.

Graafiku kohal on praegune hind, muutus eelmisest perioodist ning seni nähtud hindade min, max ja keskmine. Uue punkti ilmumisel vilgub hinna rida korraks roheliselt või punaselt, et hinnamuutus jääks silma ka siis, kui mängija vaatab parasjagu ostu-müügi paneeli.

Ajaloolist kuupäeva leht ei näita, ainult päeva järjekorranumbrit („3. päev“). Nii on mängijal raskem päeva hindu mujalt otsida.

### Graafiku joonistamine

Graafik on Chart.js joongraafik, millel on üks andmeseeria: päeva hinnad. Legendi pole, sest seeriaid on ainult üks.

- Telg: X-teljel on kõik 96 perioodi, kuid kellaaeg on kirjas iga kahe tunni järel ja ruudujoon iga tunni järel. 96 silti ei mahuks loetavalt ära.
- Praegune punkt on suurem kui ülejäänud, et oleks näha, kus päev parasjagu on.
- Joon on kergelt silutud, kuid mitte nii palju, et see näitaks hindu, mida tegelikult polnud.
- Hiirega graafiku kohal liikudes näidatakse lähima perioodi hinda, ka siis, kui kursor pole täpselt joonel.
- Värvid loetakse lehe CSS-muutujatest ja telgede arvud on eesti vormingus ([03](03-ulesehitus-ja-kujundus.md)).

Tehingud on märgitud ostu või müügi värviga kolmel viisil: punkt ise, joonelõik sellest punktist järgmiseni ja õrn taustatulp kogu perioodi laiuses. Värvitakse lõik, mitte ainult punkt, sest hind kehtib kogu perioodi: tehing toimus punktist järgmise punktini kehtinud hinnaga. Lisaks on X-telje all kitsas ajariba, kuhu on märgitud kõik päeva tehinguperioodid. See annab kiire ülevaate, millal mängija päeva jooksul ostis ja müüs, ka siis, kui joon on tihe. Ajariba ja taustatulbad joonistab väike Chart.js plugin, sest Chart.js ise selliseid märke ei toeta.

Uus punkt ei ilmu tühjast kohast, vaid libiseb välja eelmise punkti asukohast (300 ms). Chart.js vaikimisi animatsioon alustaks graafiku alt, mis näeks välja nagu hüpe. Iga punkt animeeritakse ainult üks kord: graafikut uuendatakse iga seisu muutusega (nt tehingu järel), ja ilma selle piiranguta algaks sama punkti animatsioon iga kord otsast peale.

## 3. Hinnapunktide ajastus

Graafik peab näitama uut hinda iga perioodi alguses (1× kiirusel iga 1,875 s, 5× kiirusel iga 0,375 s), kuid hind on teada ainult serveris. Lahendus:

1. Brauser arvestab serveri kella. Igast serveri vastusest salvestatakse mänguaeg ja kiirus koos brauseri ajaga. Nende põhjal teab brauser, millal järgmine periood algab. Mõõtmise hetkeks loetakse päringu saatmise ja vastuse saabumise keskpunkt, sest server mõõtis aega umbes seal.
2. Taimer on joondatud perioodi algusele. Järgmine hinnapäring tehakse 30 ms pärast perioodi algust. Kui server polnud veel uude perioodi jõudnud, proovitakse 40 ms pärast uuesti.
3. Üks päring perioodi kohta. Hinnavastuses on kaasas kogu mänguseis (raha, aku, korraldus, generaatorid), seega eraldi seisupäringut pole vaja.
4. Punkt ilmub kindla viitega. Uus punkt kuvatakse perioodi algusest kindla aja pärast (kolmandik perioodist, kuni 250 ms), mitte siis, kui vastus juhtub saabuma. Nii on punktide vahed ühtlased ka siis, kui päringute kestus kõigub. Kui brauser jäi maha (nt peidetud vaheleht), kuvatakse vahepealsed punktid kohe ja animeeritakse ainult viimane.

Miks nii? Lihtsam lahendus oleks fikseeritud intervalliga taimer (`setInterval`) ja iga hinnapäringu järel eraldi seisupäring. Mõõtmised näitasid, et nii langes taimer perioodi piirile liiga lähedale: väike nihe (tehing, Windowsi ~15 ms taimeritäpsus) pani 5× kiirusel punktid tulema paarikaupa, ja teine päring takistas kellal end parandamast. Server ei olnud põhjus (päring ~9 ms). Perioodi algusele joondatud taimeri, ühe päringu ja kindla viitega on 5× kiirusel kõik vahed 367–382 ms ja iga vastus toob täpselt ühe punkti.

Kuidas brauser väldib vananenud vastuste kuvamist, on kirjas dokumendis [04](04-seisu-varskendamine.md).

### Päeva lõpp

Kui brauseri arvestuse järgi on päev läbi, küsib brauser serverilt kinnitust. Kokkuvõte („Päev läbi“, tehingute arv ja kasum) avaneb alles siis, kui server kinnitab, et päev on läbi ([backend 05](../backend/05-serveripohine-mangukell.md)). Seejärel saab edasi ainult nupuga „Järgmine päev“.

## 4. Kauplemine – `trading.js`

- Kogus valitakse nuppudega ±0,5 ja ±10 MWh, vahemikus 0,5 MWh kuni aku maht.
- Ost või müük saadab serverile ainult tegevuse ja koguse. Server täidab kohe aku võimsusega lubatud osa ja jätab ülejäänu ootele ([backend 04](../backend/04-kauplemisloogika.md)).
- Ootel korralduse ajal muutub sama suuna nupp PEATA nupuks ja teine nupp on keelatud. Aku animatsioon näitab laadimist või tühjenemist kogu korralduse aja.
- Summa eelvaade: nupu kohal hõljudes näidatakse tehingu eeldatavat rahamuutust. Kui kogus ületab ühe perioodi piiri, on summa ees `≈`, sest järgmised osad täituvad hilisemate perioodide hinnaga, mida veel ei teata.
- Nupud keelatakse, kui akus pole ruumi, energiat või raha.

Vara väärtus ja kasum arvutatakse brauseris nähtava hinnaga uuesti sama valemiga mis serveris, et paneel uueneks iga punktiga. See on ainult kuvamiseks; serveri arvutus on alati see, mis loeb.

## 5. Parem paneel

Paneel on simulatsiooni-, töölaua- ja statistikalehel ühesugune (`global.js`):

- raha ja päeva kasumiprotsent (värvitud kasumi või kahjumi järgi);
- aku: nimi, täituvus ja pilt, mille kuju sõltub aku tüübist (suure võimsuse, suure mahu või tasakaalus aku);
- Taristu kast: päikese ja tuule praegune võimsus nimivõimsuse kõrval, kogutoodang, täna toodetud energia ja teenitud raha.

Taristu kastis animeeruvad tootvad read; tuuliku rootor pöörleb kolmel kiirusel vastavalt sellele, kui suure osa nimivõimsusest tuulikud praegu toodavad. Kolm astet on valitud pideva kiiruse asemel, sest CSS-animatsiooni kestuse pidev muutmine paneks rootori hüppama. Pausil animatsioonid peatuvad. Kui generaatoreid pole, on read tumendatud ja nende peal on vihje poodi minna.

Simulatsioonilehel uuendab paneeli iga serveri vastus. Teistel lehtedel küsib `global.js` seisu ise ([04](04-seisu-varskendamine.md)).

## 6. Hüpikteated

Kõik teated ja veateated kuvatakse ainult paremas alanurgas hüpikteatena (`popup.js`), et mängija teaks alati, kust neid otsida. Korraga on ekraanil kuni kolm tavalist teadet, mis kaovad 4 sekundi pärast.

Pooleli korraldusel on elav teade („Ostukorraldus: 2 / 5 MWh täidetud“), mis jääb ekraanile ja uueneb iga perioodiga. Korralduse lõppedes asendub see serveri lõputeatega (täidetud, peatatud, tühistatud või päev lõppes).

Saavutuste teated kestavad 8 sekundit ([backend 08](../backend/08-statistika-ja-saavutused.md)).

## 7. Lehe elutsükkel

Mis juhtub lehe avamisel, mängu alustamisel ja lehelt lahkudes, on kirjas dokumendis [05](05-mangu-alustamine.md).

## 8. Piirangud

- Graafik sõltub CDN-ist laetavast Chart.js teegist.
- `sendBeacon` paus ei pruugi kohale jõuda; siis käib serveri kell kuni järgmise avamiseni edasi.
- Lähtestamine (Reset) on info lehel. See kustutab mängu, kuid küpsis ja statistika jäävad alles.

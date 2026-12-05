# 07. Akud ja generaatorid

## 1. Roll mängus

Akud ja generaatorid on mängu progressioon: teenitud raha eest saab osta paremaid seadmeid, mis võimaldavad rohkem teenida. Mängija alustab 1000 € ja tasuta Starter-akuga. Odavaim ost on 2500 € päikesepark, seega tuleb esimesed seadmed teenida kauplemisega.

- Aku määrab, kui palju elektrit saab hoida (maht, MWh) ja kui kiiresti kaubelda (võimsus, MW).
- Generaator toodab elektrit ise ja server müüb toodangu automaatselt. See annab passiivset tulu, mis ei sõltu mängija kauplemisotsustest.

Mudelid on failides `gridrush/batteries.py` ja `gridrush/generators.py`. Hinnad on valitud mängu tasakaalu järgi, mitte päris seadmete hindade järgi.

## 2. Akud

| Aku | Maht (MWh) | Võimsus (MW) | Hind (€) |
|---|---:|---:|---:|
| Starter | 12 | 4 | 0 |
| Basic | 18 | 6 | 4 500 |
| Rapid | 20 | 16 | 16 000 |
| Storage | 40 | 10 | 22 500 |
| Advanced | 48 | 16 | 37 500 |
| Hypercharge | 40 | 32 | 50 000 |
| Mega Storage | 80 | 20 | 70 000 |
| Industrial | 120 | 30 | 120 000 |
| Titan | 160 | 80 | 225 000 |
| Ultragrid | 240 | 160 | 500 000 |

Mõned akud on suure mahu, mõned suure võimsusega (nt Rapid ja Hypercharge). Võimsus määrab, kui palju saab ühe perioodi jooksul osta või müüa (`võimsus × 0,25 h`), seega suure võimsusega aku sobib lühikeste hinnatippude ärakasutamiseks, suure mahuga aku pikemaks hoidmiseks ([04](04-kauplemisloogika.md)).

Ostmine ja vahetamine on eraldi toimingud. Mängija võib omada mitut akut, kuid korraga on kasutusel üks. Vana aku jääb alles ja sellele saab tagasi vahetada. Vahetamisel jääb akus olev energia samaks, seega:

- vahetada saab ainult akule, mille mahtu energia ära mahub;
- ootel korralduse ajal ei saa akut osta ega vahetada, sest korralduse täitmine sõltub aktiivse aku mahust ja võimsusest.

Akud ja generaatorid kehtivad kogu mängu. Järgmisel päeval need säilivad, uus mäng lähtestab need.

## 3. Generaatorid

| Päikesepark | MW | € | Tuulik | MW | € |
|---|---:|---:|---|---:|---:|
| Mini | 1 | 2 500 | Breeze | 1 | 5 700 |
| Basic | 2 | 4 800 | WindStart | 2 | 11 000 |
| Plus | 3 | 7 100 | Aero | 3 | 16 000 |
| Field | 5 | 11 500 | WindPro | 4 | 21 000 |
| SolarGrid | 8 | 18 000 | Zephyr | 5 | 26 000 |
| Pro | 10 | 22 500 | Storm | 6 | 31 000 |
| Advanced | 15 | 33 500 | Storm Plus | 8 | 41 000 |
| Industrial | 20 | 45 000 | WindMax | 10 | 51 000 |
| Mega Solar | 30 | 68 000 | Offshore | 12 | 60 000 |
| Solar Titan | 50 | 115 000 | Titan Wind | 15 | 75 000 |

Iga mudelit saab osta ühe korra. Tuulikud on megavati kohta kallimad, kuid toodavad ka öösel ja talvel; päikesepargid toodavad suvisel päeval palju, talvel ja öösel vähe või üldse mitte.

### Tootmismudel

Generaator toodab perioodis `nimivõimsus × 0,25 h × tootmistegur` MWh, kus tootmistegur (0–1) arvutatakse hinnaperioodi ajatemplist:

- Päike sõltub aastaajast (päeva pikkus ja päikese kõrgus) ja kellaajast (null öösel, suurim keskpäeval). Lisaks on aeglaselt muutuv „pilvisus“. Suurim tegur on umbes 0,8 suvisel keskpäeval, talvel umbes 0,36.
- Tuul on kahe eri perioodiga siinuslaine summa, mis muutub sujuvalt ega sõltu kellaajast. Tegur jääb umbes vahemikku 0,06–0,62.

Miks valem, mitte päris ilmaandmed? Ilmaandmete kogumine ja hinnapäevaga sobitamine oleks lisanud uue andmeallika ja keerukuse. Valem annab usutava kuju (päike päeval, rohkem suvel) ja on deterministlik: sama ajatempel annab alati sama toodangu. Lehe värskendamine või päringu kordamine ei loo uusi „ilmaolusid“, ja tulemust saab testida.

### Automaatne müük

Toodang müüakse iga perioodi lõpus selle perioodi hinnaga ja raha lisandub kohe. Toodangut akku ei laeta.

- Miks mitte akku? Siis täituks aku ise ja segaks mängija kauplemisotsuseid. Eraldi müük hoiab kauplemise ja tootmise selgelt lahus.
- Kasutegurit ei rakendata, sest elekter ei läbi akut.
- Negatiivse hinnaga ei toodeta. Päris tootjad lülitavad end negatiivse hinna korral välja, ja nii ei pea mängija oma toodangu eest maksma.
- Iga periood müüakse täpselt üks kord, ka siis, kui kell hüppab korraga üle mitme perioodi ([05](05-serveripohine-mangukell.md)).
- Generaator hakkab tootma järgmisest perioodist pärast ostu (päeva alguses ostes kohe). Nii ei saa mängija tulu perioodi eest, mis oli ostu ajal juba pooleli.

Generaatorite müük ei ole tehing: see ei teki tehingute tabelisse ega suurenda tehingute arvu. Statistikas kajastub see vara väärtuse ja päeva kasumi kaudu ([08](08-statistika-ja-saavutused.md)).

## 4. Seadmete väärtus

Ostetud seadmed on vara väärtuses arvel 80% ostuhinnast. Ostu hetkel kaotab mängija seega 20% hinnast. See kadu arvatakse maha ka päeva võrdlusväärtusest, nii et ost ei paista päevakasumis kahjumina ([04](04-kauplemisloogika.md)).

Näide: mängijal on 30 000 € ja ta ostab Storage aku (22 500 €). Raha väheneb 7500 €-ni, seadmete väärtus kasvab 18 000 € võrra ja vara väärtus langeb 4500 €. Päeva võrdlusväärtus väheneb samuti 4500 €, seega päevakasum ei muutu.

## 5. Piirangud

- Seadmed ei amortiseeru ja neid ei saa müüa. 80% jääkväärtus on ainult arvestuslik.
- Tootmine on simulatsioon: kuupäev ja kellaaeg on päris hinnapäevast, ilm mitte.
- Brauseris on poe mudelid käsitsi kopeeritud ([frontend 02](../frontend/02-lehed.md)). Server kontrollib hinda ja omandust alati ise, seega vale koopia ei lase odavamalt osta.

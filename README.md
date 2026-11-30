![Gridrush](public_html/img/logo/gridrush-logo.png)

Mathias Mander, Jaak Prommik, Karl-Martin Lokk

### Eesmärk

Gridrush on veebipõhine strateegia- ja kauplemismäng, kus mängija eesmärk on teenida võimalikult palju raha, kasutades ära elektri börsihinna kõikumisi. Mängus kasutatakse päris Eesti elektribörsi 15-minutilisi hindu: iga mängupäev on ühe ajaloolise kalendripäeva 96 hinnaperioodi. Mängija valib raskusastme (kerge, keskmine, raske) ja server valib iga päeva juhuslikult sellele raskusastmele vastavate päevade seast: mida suuremad on päeva hinnakõikumised, seda kergem. Mängija ise kuupäeva ei vali.

Mängija alustab 1000 euro ja väikese Starter-akuga. Ta ostab elektrit madala hinnaga, salvestab selle akusse ja müüb hiljem (loodetavasti) kõrgema hinnaga. Igal akul on oma mahutavus ja võimsus. Võimsus määrab, kui palju saab ühe 15-minutilise perioodi jooksul osta või müüa, suuremad tehingud täituvad mitme perioodi jooksul. Teenitud kasumi eest saab osta suuremaid ja võimsamaid akusid ning ka päikesepaneele ja tuulikuid, mis toodavad ise elektrit. Päikeseparkide tootlus sõltub kellaajast, aastaajast ja simuleeritud pilvisusest, tuulikute oma simuleeritud tuulest; toodang müüakse automaatselt turuhinnaga (negatiivse hinnaga perioodil generaatorid ei tooda).

Mängu ülesehitus on inspireeritud börsikauplemisplatvormidest, kus mängija jälgib reaalajas hinnagraafikut ja teeb selle põhjal ostu- ja müügiotsuseid. Mängu edenemist saab jälgida statistika ja saavutuste kaudu ning mängu saab lähtestada info lehel.

### Tööjaotus

Kokkuvõttes tegid kõik grupiliikmed natukene kõike. Põhitööjaotus oli aga järgnev:
- Karl-Martin: Projektijuhtimine, *frontend*, logode-ikoonide disain, repositooriumi- ja versioonihaldus
- Mathias: *Backend* (server, API ja andmebaas), mänguloogika teostamine, dokumentatsioon
- Jaak: Projekti idee ja n-ö äriloogika, akude ja generaatorite mudelid, *event*id

### Rühmatöö käitumisnormid

Plaanis otsustatud normid on üle vaadatud ja meile jätkuvalt tähtsad, otsustasime need jätta samale kujule. Siiani probleeme ei ole tekkinud ja kõik on aktiivselt kaasa teinud.

### Tehisintellekti kasutamine

Tehisintellekti on projektis kasutatud vastutustundlikult. Kõige enam tuimaks tööks, nagu kommentaaride ja dokumentatsiooni kirjutamine, komplekssemate disainide-animatsioonide realiseerimine SVG kujul ning koodi vorminduse ühtlustamine, kuid tehisintellekti abi on kasutatud ka näiteks koodi ülevaatusel ja äärejuhtude leidmisel.

### Käivitamine oma arvutis

Enne käskluste läbiviimist on soovitatud luua virtuaalkeskkond (virtual environment) ja see tööle panna.

1. Paigalda sõltuvused:
```
   pip install -r requirements.txt
```
2. Et arenduses mängu testida, tuleb esmalt andmed andmebaasi laadida järgneva käsuga (pane tähele, et sellega võib võtta päris kaua, aga testimiseks piisab ka, kui lased ainult paar esimest päeva andmebaasi panna; kiirema valiku `python -m tools.sync_prices` kirjeldus on [dokumentatsioonis](docs/README.md)):
```
   python -m tools.sync_prices backfill
```
3. Käivita lokaalne testserver:
```
   python -m tools.dev_server
```
4. Ava veebibrauseris `http://127.0.0.1:8000/index.html`

### Dokumentatsioon

Tehniline dokumentatsioon (arhitektuur, API, mänguloogika, akud ja generaatorid, statistika) asub kaustas [`docs/`](docs/README.md).

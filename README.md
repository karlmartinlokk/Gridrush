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

Tehisintellekti on projektis kasutatud vastutustundlikult. Kõige enam tuimaks tööks, nagu kommentaaride ja dokumentatsiooni kirjutamine, komplekssemate disainide-animatsioonide realiseerimine SVG kujul, mängu masstestimine (just edenemise või n-ö *progress*i kiiruse katsetamiseks) ning koodi vorminduse ühtlustamine, kuid tehisintellekti abi on kasutatud ka näiteks koodi ülevaatusel, äärejuhtude leidmisel ning *deploy*-skripti kokku panemisel.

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

### Veebilehe ülespanek TÜ serveris

Pythoni backendiga leht peab olema ülikooli serveris `first.cs.ut.ee`, kus Apache käivitab API skripti `public_html/cgi-bin/api.py` CGI-na. Repositoorium ise (Pythoni moodulid ja andmebaas) jääb kodukausta ning veebi kopeeritakse ainult `public_html` sisu.

1. Ühenda TÜ võrku otse või VPN-i kaudu ja logi sisse. Kasuta just serverit `first.cs.ut.ee`, mitte `adalberg.ut.ee`: viimase faile serveerib kodu.ut.ee, mis CGI-skripte ei käivita ja näitab `api.py` faili lihtsalt tekstina.
   ```
   ssh <kasutaja>@first.cs.ut.ee
   ```
2. Laadi repositoorium kodukausta ja paigalda leht. Serveris `first.cs.ut.ee` pole `git`-i, seega laeme repositooriumi alla arhiivina:
   ```
   curl -L https://github.com/karlmartinlokk/Gridrush/archive/refs/heads/main.tar.gz | tar xz && mv Gridrush-main ~/Gridrush
   bash ~/Gridrush/tools/deploy.sh
   ```
   Skript loob virtuaalkeskkonna `~/Gridrush/.venv`, kopeerib `public_html` sisu kausta `~/public_html`, paneb CGI-skripti esimesele reale virtuaalkeskkonna Pythoni ja annab skriptile käivitusõiguse. Kui serveris on SELinux sisse lülitatud, annab skript lisaks veebiserverile õiguse repositooriumi faile lugeda ja Pythonit käivitada.
3. Lisa elektrihinnad **enne**, kui lehte esimest korda avad. Hindade laadimine serverisse võtab veidi aega (umbes 1 päev sekundis, päevi on umbes aastajagu) ning saab teostada järgneva käsuga:
   ```
   cd ~/Gridrush && .venv/bin/python3 -m tools.sync_prices backfill
   ```
   Ühekordsest hindade laadimisest serverisse piisab, et kõik kasutajad saaksid kasutada neid andmeid.
4. Ava veebibrauseris `https://first.cs.ut.ee/~<kasutaja>/index.html`

Hiljem uuendamiseks lae uus versioon alla ja kopeeri see olemasoleva peale (kaustad `data/` ja `.venv/` jäävad alles):
```
cd ~ && curl -L https://github.com/karlmartinlokk/Gridrush/archive/refs/heads/main.tar.gz | tar xz
cp -r Gridrush-main/. Gridrush/ && rm -rf Gridrush-main
bash ~/Gridrush/tools/deploy.sh
```

**Andmete asukoht serveris.** Serveris `first.cs.ut.ee` on kodukaust veebiserveri jaoks ainult loetav, mistõttu ei saa CGI-skript andmebaasi kausta `~/Gridrush/data` kirjutada. Sel juhul kopeerib skript esimesel päringul hinnaandmebaasi veebiserveri privaatsesse `/tmp` kausta ning hoiab seal ka mänguseansse ja statistikat. Need kaovad iga kord, kui Apache või server taaskäivitub; hinnad kopeeritakse järgmisel päringul automaatselt uuesti. Kui laadid hiljem `sync_prices` abil uusi hindu, jõuavad need `/tmp` koopiasse alles pärast Apache taaskäivitust, sest olemasolevat koopiat üle ei kirjutata.

### Valideerimise kohta

W3C CSS-validaator näitab failides `interface.css`, `setup.css` ja `stats.css` vigu, kuid need on "väärpositiivsed", sest validaator lihtsalt ei tunne veel osi uuemaid ja veebibrauserites toetatud CSS-i võimalusi. Reaalsuses on kood vigadeta.

### Dokumentatsioon

Tehniline dokumentatsioon (arhitektuur, API, mänguloogika, akud ja generaatorid, statistika) asub kaustas [`docs/`](docs/README.md).

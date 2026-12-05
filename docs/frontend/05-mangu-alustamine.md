# 05. Mängu alustamine ja lehe elutsükkel

## 1. Lehe avamine

Simulatsioonilehe avamine ei loo kunagi uut mängu. Brauser küsib serverilt, kas küpsisele vastab mäng:

| Olukord | Mis juhtub |
|---|---|
| Mängu pole | Hinnarida jääb tühjaks ja avaneb tutvustus |
| Mäng on olemas ja kell käis | Graafik laetakse ja kell pannakse pausile |
| Mäng on olemas, päev on läbi | Graafik laetakse ja avaneb päeva lõpu kokkuvõte |
| Mäng on esimese päeva alguses | Graafik laetakse ja tuleb tagasi alguse nupp (jaotis 3) |

Käiv kell pannakse lehe avamisel pausile, sest mängija pole veel valmis: muidu jookseks mäng edasi ajal, kui leht alles laeb või mängija vaatab, kus ta pooleli jäi. Edasi läheb mäng Play nupust.

## 2. Tutvustus

Uus mängija näeb kõigepealt tutvustust (`intro.js`, HTML-i `<dialog>`). Sellel on kolm sammu:

1. Mängu idee: osta odavalt, müü kallilt.
2. Juhised: ostmine ja müümine (koos 5% müügikaoga), alguse aku, Töölaud ja pood ning aeg (päev kestab 3 minutit, kiirust saab muuta ja mängu peatada).
3. Raskusastme valik koos selgitusega, et raskusaste määrab, kui palju hinnad päeva jooksul kõiguvad.

Kordaja jaoks viib esimese sammu nupp „Jäta vahele“ otse raskusastme valikuni.

Disainiotsused:

- Raskusastet pole vaikimisi valitud ja fookus läheb sammu pealkirjale, mitte mõnele valikule. Raskusaste kehtib kogu mängu ([backend 05](../backend/05-serveripohine-mangukell.md)), seega peab mängija selle teadlikult valima, mitte kogemata Enterit vajutades.
- Kaardile klõpsamine ainult valib raskusastme. Mäng algab alles nupust „Alusta mängu“, mis on enne valikut keelatud, et mängija saaks valikut enne alustamist muuta.
- Esc tutvustust ei sulge, sest ilma raskusastmeta ei saa mängu alustada ja suletud dialoog jätaks lehe kasutuskõlbmatuks.

Kui mängija vajutab Play ilma aktiivse mänguta (nt pärast lähtestamist), avaneb sama tutvustus.

## 3. Esimese päeva algus

Pärast „Alusta mängu“ loob server mängu ja graafik laetakse, kuid kell ei käivitu. Graafiku peale tuleb nupp „Vajuta siia, et alustada oma esimest päeva börsil“ ja ülejäänud leht (pealkiri, hinna rida, ostu-müügi paneel, uudised, parem paneel) on tumendatud ja `inert`: seda ei saa klõpsata ega klaviatuuriga kasutada.

Miks? Tutvustus sulgub otse mängulehele. Kui kell käivituks kohe, kaotaks mängija esimesed perioodid lehega tutvumise ajal ja võiks kogemata kaubelda enne, kui on valmis. Eraldi nupp annab mängijale aega ja teeb alguse selgeks. Nupu vajutamisel käivitub kell ja tumendus kaob.

## 4. Lehelt lahkumine ja naasmine

- Lehelt lahkudes peatatakse brauseri taimer ja serverile saadetakse pausi päring `sendBeacon`-iga, mis on mõeldud just lehe sulgemise ajal saatmiseks. Kohalejõudmine pole garanteeritud, kuid järgmisel avamisel pannakse mäng niikuinii pausile (jaotis 1).
- Brauseri Back/Forward vahemälust naastes loetakse seis serverist uuesti, sest vahemälus olev leht võib olla ammu vananenud.

## 5. Päevavahetus ja lähtestamine

- Päeva lõpus näeb mängija kokkuvõtet (tehingute arv ja kasum) ja saab edasi ainult nupuga „Järgmine päev“. Server valib uue päeva ja kell käivitub kohe, sest mängija on juba mängus sees ([01](01-hinnagraafik-ja-frontend.md)).
- Kui päev vahetus serveris, kuid uue graafiku laadimine ebaõnnestus, ei vii uus katse serverit veel ühe päeva võrra edasi.
- Lähtestamine (Reset) on Info lehel. See kustutab mängu, kuid küpsis ja statistika jäävad alles. Järgmine simulatsioonilehe avamine näitab jälle tutvustust.

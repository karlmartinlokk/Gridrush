# 02. Lehed

Veebiliides koosneb neljast lehest. Kõik API aadressid algavad `cgi-bin/api.py/`.

| Leht | Sisu | Skriptid | API teekonnad |
|---|---|---|---|
| Simulatsioon (`index.html`) | Hinnagraafik, Play/Pause, kiirused, MÜÜ/OSTA ja koguse valik, Uudised kaart (juhuslikud sündmused), päeva lõpu kate, parem paneel | `popup.js`, `chart.js`, `intro.js`, `global.js`, `trading.js`, Chart.js | `demo/start`, `state`, `prices`, `trade`, `cancel-order`, `resume`, `pause`, `speed`, `next-day` |
| Töölaud (`setup.html`) | Aktiivne aku ja laetus, omatud päikesepargid ja tuulikud koos hetkevõimsusega, pood (akud, päikesepaneelid, tuulegeneraatorid), parem paneel | `popup.js`, `global.js`, `setup.js` | `demo/buy-battery`, `switch-battery`, `buy-generator` |
| Statistika (`stats.html`) | Valik „Praegune mäng“ (vaikimisi) või „Kogu ajalugu“, graafikud, ostu-müügi näitajad, saavutused, viimased tehingud, parem paneel | `popup.js`, `global.js`, `stats.js`, Chart.js | `stats?scope=game` või `all` |
| Mängu kohta (`info.html`) | Mängu kirjeldus, Reset-nupp, autorid | `popup.js`, `info.js` | `demo/reset` |

Lisaks küsib `global.js` kõigil lehtedel peale Info `demo/state` (parem paneel, päevaloendur) ja `stats?scope=all` (saavutuste teated). Simulatsioonilehe toimimist kirjeldab [01](01-hinnagraafik-ja-frontend.md), paremat paneeli selle jaotis 5.

## Töölaud

Ülaosas on mängija praegune seadistus: aktiivne aku koos laetusega ning ostetud päikesepargid ja tuulikud koos nimivõimsusega. Selle all on pood kolme horisontaalselt keritava reaga: akud, päikesepargid ja tuulikud ([backend 07](../backend/07-akud-ja-generaatorid.md)).

- Kaardi olek näitab, kas seade on ostmata (tuhm, nupp „Osta“), aktiivne aku (raam) või liiga kallis (punane ostunupp).
- Aku ostmine saadab kaks päringut: ostu ja kohe seejärel vahetuse. Mängija ostab akut ju selleks, et seda kasutada, seega pole eraldi valikut vaja. Juba omatud akule klõpsamine ainult vahetab.
- Vead (nt raha ei jätku, energia ei mahu uude akusse) näidatakse hüpikteatena.

Poe mudelid on `setup.js`-is kopeeritud Pythoni failidest ja tuleb nendega käsitsi kooskõlas hoida. Server kontrollib hinda ja omandust alati ise, seega vale koopia ei lase odavamalt osta, aga võib näidata vale hinda.

Kui aku ost õnnestub, kuid vahetus mitte (nt energiat on uue aku jaoks liiga palju), jääb aku ostetuks, kuid mängija näeb teadet „Ost ei õnnestunud“.

## Statistika

Leht näitab mängu statistikat ja saavutusi ([backend 08](../backend/08-statistika-ja-saavutused.md)). Vaikimisi on valitud praegune mäng, teine valik on kogu ajalugu. Andmeid värskendatakse iga 5 sekundi järel, kui vaheleht on nähtav.

- Graafikud: vara väärtus päevade kaupa (iga mäng eraldi joonena) ja päeva kasum tulpadena (kahjumipäevad punased). Graafikud ilmuvad pärast esimese päeva lõpetamist.
- Kaardid: kogukasum, parim vara väärtus, tehingute arv, mängitud päevad, kasumlike päevade osakaal, mänguaeg, lisaks ostu, müügi ja päevade detailid.
- Saavutused: avatud saavutuste arv, aku-kujuline edenemisriba ning iga saavutuse kaart koos edenemisega.
- Tehingute ajalugu: viimased 100 osatehingut. Aeg on salvestamise päris aeg, mitte ajaloolise hinnaperioodi aeg.

## Mängu kohta / Info

Mängu kirjeldus ja autorid ning Reset-nupp, mis küsib kinnitust ja kustutab mängu. Küpsis ja statistika jäävad alles, uus mäng algab simulatsioonilehel.

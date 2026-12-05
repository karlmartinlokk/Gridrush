# 04. Seisu värskendamine

## 1. Miks brauser ise küsib

Server ei saa brauserile ise andmeid saata. CGI käivitab iga päringu jaoks eraldi protsessi, mis lõpetab kohe pärast vastust, seega püsiühendust (WebSocket, Server-Sent Events) hoida ei saa ([backend 03](../backend/03-server-ja-manguseansid.md)). Brauser peab seetõttu seisu ise korduvalt küsima.

Iga päring võtab serveris seansside andmebaasi luku ja kõik päringud käivad järjest. Liiga tihe küsimine aeglustaks seega kõigi mängijate päringuid. Seepärast küsib iga leht nii tihti, kui tal tegelikult vaja on.

## 2. Kes ja kui tihti küsib

| Leht | Mida küsitakse | Kui tihti |
|---|---|---|
| Simulatsioon | Hinnad koos mänguseisuga (`demo/prices`) | Üks kord perioodis, kui kell käib (1× kiirusel iga 1,875 s) |
| Simulatsioon | Saavutused (`stats?scope=all`) | Lehe avamisel, korralduse täitumisel, päeva lõpus ja kella käies iga 10 s järel |
| Töölaud ja Statistika | Mänguseis paremale paneelile (`demo/state`) | Lehe avamisel ja seejärel iga 5 s järel, kui mäng avamise ajal käis |
| Töölaud | Saavutused (`stats?scope=all`) | Lehe avamisel |
| Statistika | Statistika ja saavutused (`stats`) | Iga 5 s järel, kui vaheleht on nähtav |
| Info | – | Ei küsi |

Põhjused:

- Simulatsioonileht vajab perioodi täpsust, sest graafik peab liikuma koos serveri kellaga. Eraldi seisupäringut pole, sest hinnavastuses on kogu seis kaasas ([01](01-hinnagraafik-ja-frontend.md)).
- Töölaud ja statistika ainult näitavad seisu, mida mängija seal ise ei muuda (peale ostude, mille vastus tuleb kohe). 5 sekundit on piisavalt sage, et raha ja generaatorite toodang paistaksid elavana.
- Statistikaleht ei küsi peidetud vahelehel, sest keegi ei vaata seda.
- Simulatsioonileht ei küsi pausil midagi, sest pausil mäng ei muutu.

### Saavutused simulatsioonilehel

Tehingu ja päevavahetuse vastuses on saavutused kaasas. Kuid osa saavutusi avaneb ilma mängija tegevuseta: ootel korralduse osad täituvad, vara väärtus jõuab uude tippu, päev lõpeb. Need muutused toimuvad kella uuenemisel, mille vastustes saavutusi pole. Seetõttu kontrollib simulatsioonileht saavutusi ka nendel hetkedel eraldi ja lisaks kord 10 sekundi järel, et ükski teade ei jääks kauaks tulemata ([backend 08](../backend/08-statistika-ja-saavutused.md)).

## 3. Vananenud vastused

Päringud on asünkroonsed ja võivad saabuda teises järjekorras, kui need saadeti. Vana vastus ei tohi uuemat seisu üle kirjutada:

| Kaitse | Kus | Mille vastu |
|---|---|---|
| Graafiku versioon | `chart.js` | Kui päev vahetus hinnapäringu ajal, visatakse vana päeva hinnad kõrvale |
| Toimingute loendur | `trading.js` | Kui mängija tegi hinnapäringu ajal tehingu, on hinnavastuses olev seis vanem kui tehingu vastus ja seda ei rakendata |
| Päringu number | `stats.js` | Kui mängija vahetas statistika ulatust (mäng / kogu ajalugu), ei kirjuta varasem vastus uut üle |

Lisaks ei saadeta mängu muutvaid toiminguid paralleelselt. Kuni üks toiming (tehing, paus, kiirus, päevavahetus) on pooleli, on nupud keelatud. Nii on igal ajahetkel teada, milline vastus on kõige värskem.

## 4. Peidetud vaheleht

Brauser aeglustab peidetud vahelehe taimereid. Simulatsioonilehe kell jookseb serveris edasi, ja kui mängija vahelehe juurde naaseb, jõuab graafik järele: vahepealsed punktid kuvatakse kohe ja animeeritakse ainult viimane ([01](01-hinnagraafik-ja-frontend.md)). Serveris pole midagi kaotsi läinud, sest kell arvutab vahele jäänud perioodid ükshaaval läbi ([backend 05](../backend/05-serveripohine-mangukell.md)).

## 5. Piirangud

- Töölaud ja statistikaleht alustavad mänguseisu korduvat küsimist ainult siis, kui mäng lehe avamise ajal käis. Kui mängija käivitab mängu teises vahelehes, uueneb parem paneel alles lehe värskendamisel.
- Kui mitu vahelehte on samal ajal avatud, küsib igaüks eraldi.

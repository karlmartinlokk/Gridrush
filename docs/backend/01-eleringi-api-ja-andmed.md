# 01. Eleringi API ja elektrihindade töötlemine

## 1. Ülesanne

Mängu hinnad on päris ajaloolised Eesti elektribörsi hinnad Eleringi avalikust API-st (`dashboard.elering.ee/api/nps/price`). Hindade toomine on mängust täiesti eraldi: käsureatööriist `tools/sync_prices.py` laeb päevad SQLite'i andmebaasi ja mänguserver loeb neid ainult sealt ([02](02-sqlite-andmebaas.md)).

Miks eraldi? Kui server küsiks hindu iga mängu alguses Eleringilt, sõltuks mäng välise teenuse kättesaadavusest ja kiirusest. Ülikooli serveris käivitatakse iga päring eraldi CGI-protsessina, seega oleks väline päring igal mängu alustamisel aeglane ja habras. Eelnevalt kogutud andmebaas teeb mängu kiireks ja võrgust sõltumatuks.

Toru koosneb kolmest osast:

| Osa | Roll |
|---|---|
| `gridrush/fetch_day.py` | Küsib Eleringilt ühe päeva hinnad, võtab vastusest ainult Eesti (`ee`) kirjed |
| `gridrush/day_filter.py` | Määrab Eesti kalendripäeva piirid ja kontrollib, et päev on täielik |
| `tools/sync_prices.py` | Otsustab, milliseid päevi laadida, ja salvestab need andmebaasi |

## 2. Päev on Eesti kalendripäev

Mängupäev on Eesti kohaliku aja järgi kesköösest kesköösse (`Europe/Tallinn`), mitte UTC päev. UTC päeva korral satuksid Eesti päeva esimesed või viimased tunnid valesse päeva ja graafik ei algaks kell 00:00.

Ajavööndit on vaja ainult päeva piiride määramiseks. Mujal (andmebaasis, mänguseisus ja API vastustes) on hinnaperioodi algus Unixi sekundites UTC ajaskaalal, mis on üheselt mõistetav ega sõltu ajavööndist.

Mäng nõuab täielikku päeva: täpselt 96 järjestikust 15-minutilist hinnaperioodi. Kui Eleringi vastuses mõni periood puudub, päeva ei salvestata. Suve- ja talveajale ülemineku päevadel on perioode 92 või 100; neid ei laeta, sest mängupäeva kestus ja graafik eeldavad alati 96 punkti ([05](05-serveripohine-mangukell.md)).

## 3. Päevade laadimine – `sync_prices.py`

Andmed algavad 2. oktoobrist 2025, sest alates sellest päevast on Eesti börsihinnad 15-minutilise sammuga. Varasemad tunnipõhised hinnad mängu ajamudeliga ei sobiks.

| Käsk | Mida teeb |
|---|---|
| `start` (vaikimisi) | Tühja andmebaasi korral laeb ühe juhusliku päeva, seejärel teeb `update` |
| `update` | Kontrollib viimast kolme lõppenud päeva |
| `backfill` | Laeb kõik puuduvad päevad alates 2.10.2025 kuni eilseni |
| `day AAAA-KK-PP` | Laeb ühe päeva |
| `status` | Näitab andmebaasi seisu |

Põhimõtted:

- Juba olemasolevat päeva uuesti ei küsita. Enne võrgupäringut kontrollitakse andmebaasist, kas kõik 96 perioodi on olemas.
- Eleringi ei koormata: iga laadimise järel on ühesekundiline paus.
- Vigade käsitlus erineb käsuti: `update` peatub esimese vea juures, sest viga tähendab tavaliselt, et uusimad andmed pole veel avaldatud. `backfill` jätkab järgmise päevaga ja loetleb lõpus vigased päevad, et üks halb päev ei katkestaks pikka laadimist.
- Salvestamine kasutab `INSERT OR IGNORE`, seega korduv käivitamine on ohutu.

Tööriist ei käivitu ise. Uute päevade lisamiseks tuleb `update` käivitada käsitsi või ajastada (nt cron).

## 4. Kuidas mäng hindu kasutab

Mänguserver loeb andmebaasist kõik täielikud päevad koos nende hinnaamplituudiga (suurima ja väikseima hinna vahe). Raskusaste määrab amplituudivahemiku, millest server päeva juhuslikult valib ([05](05-serveripohine-mangukell.md)). Mängija ise kuupäeva valida ei saa. Laaditud päeva täielikkust kontrollitakse mängus veel kord, et poolik päev ei saaks mängu katki teha.

Elering annab ainult hinnad. Päikeseparkide ja tuulikute toodang arvutatakse ajatemplist deterministliku valemiga, mitte ilmaandmetest ([07](07-akud-ja-generaatorid.md)).

## 5. Piirangud

- Ajaloolised hinnad on avalikud. Kui mängija teab päeva kuupäeva, võib ta hinnad mujalt üles leida ([06](06-anti-cheat.md)).
- Kui Eleringi API vastuse struktuur muutub, tuleb `fetch_day.py` kohandada.
- Ühe päeva saab käsitsi kontrollida käsuga `python -m gridrush.fetch_day AAAA-KK-PP`; see prindib hinnad, kuid ei salvesta neid.

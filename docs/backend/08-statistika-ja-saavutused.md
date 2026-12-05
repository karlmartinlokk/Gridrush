# 08. Statistika ja saavutused

## 1. Mänguajalugu

Käimasolev mänguseis elab seansis ja kaob lähtestamisel ([03](03-server-ja-manguseansid.md)). Statistika jaoks salvestatakse seetõttu eraldi, püsivalt mänguajalugu andmebaasi `gridrush.sqlite3` (tabelid `games`, `transactions`, `daily_stats`, skeem dokumendis [02](02-sqlite-andmebaas.md)). Ajalugu on seotud mängija tunnusega küpsisest, seega säilib see mängude vahel, lähtestamisel ja serveri taaskäivitusel.

| Moodul | Roll |
|---|---|
| `gridrush/statistics.py` | Kirjutab ajalugu (`salvesta_seis`) ja arvutab sellest statistika (`loe_statistika`) |
| `gridrush/achievements.py` | Saavutuste nimekiri ja edenemise arvutus |

### Mida ja millal salvestatakse

Mäng salvestab oma seisu kella uuendamisel (kui kell käib), iga osatehingu järel, generaatori ostul, päevavahetusel ja uue mängu alustamisel. Iga salvestus:

- uuendab mängu viimast ja suurimat vara väärtust ning mänguaega;
- lisab osatehingu korral rea tehingute tabelisse;
- lisab lõppenud päeva korral rea päevade tabelisse (iga päev üks kord).

Kaks detaili, mis mõjutavad statistika täpsust:

- Tippväärtus ei jää vahele. Kui kell liigub ühe päringuga üle mitme perioodi, arvutatakse vara väärtus iga vahepealse perioodi kohta ja salvestatakse suurim. Muidu jääks lühiajaline tipp kahe harva tehtud päringu vahele märkamata.
- Mänguaeg on päris aeg. Arvestatakse ainult aega, mil kell käis, päris sekundites. 5× kiirusel kestab päev statistikas umbes 36 sekundit.

## 2. Mis arvutatakse

Statistika arvutatakse igal päringul ajaloo tabelitest uuesti, eraldi koondtabelit pole. Andmemaht on väike ja nii ei saa koondandmed ajalooga vastuollu minna.

| Rühm | Näitajad |
|---|---|
| Üldine | mängude arv, kogukasum, parim vara väärtus, mänguaeg |
| Kauplemine | ostude ja müükide arv ja kogus, madalaim ost, kõrgeim müük, kogusega kaalutud keskmised hinnad, negatiivse hinnaga ostud, täis ja tühja aku tehingud |
| Päevad | mängitud ja kasumlikud päevad, parim ja halvim päev, pikim kasumlike päevade seeria |
| Ajalugu | viimased 90 päeva graafikute jaoks, viimased 100 tehingut |

Keskmised hinnad on turuhinnad. Müügi tegelik tulu on 5% väiksem, sest efektiivsuskadu hinna sisse ei arvestata.

`GET stats?scope=game|all` annab statistika kas ainult käimasoleva mängu või kogu ajaloo kohta. Enne arvutamist viiakse mängukell järele, et statistika ei jääks mängust maha.

## 3. Saavutused

Saavutused on mängu pikaajaline eesmärk: need suunavad mängijat proovima eri strateegiaid (negatiivse hinnaga ostmine, aku täielik kasutamine) ja mängima kauem.

| Teema | Eesmärgid |
|---|---|
| Ostetud elekter | 25, 250, 1000 MWh |
| Müüdud elekter | 25, 250, 1000, 5000 MWh |
| Negatiivse hinnaga ost | 25, 250 MWh |
| Aku täis eri perioodidel | 5, 25 |
| Aku tühi eri perioodidel | 5, 100 |
| Kauplemine eri perioodidel | 50, 250, 1500, 5000 |
| Lõpetatud päevad | 7, 15, 50, 150 |
| Kasumlikud päevad | 10, 30, 100 |
| Järjestikused kasumlikud päevad | 10, 20 |
| Ühe päeva kasum | 500, 1500 € |
| Vara tippväärtus | 3000, 10 000, 25 000, 100 000, 250 000 € |
| Mänguaeg | 30, 120, 600 min |

Kokku 36 saavutust. Iga saavutus on paar (statistika näitaja, eesmärk).

Saavutusi ei salvestata eraldi. Avatud olek ja edenemine arvutatakse igal päringul statistikast. Nii ei saa saavutus ajalooga vastuollu minna ja uue saavutuse lisamisel avaneb see kohe kõigile, kes tingimuse juba täitsid.

Saavutused arvutatakse alati kogu ajaloo põhjal, ka siis, kui statistikaleht näitab ainult praegust mängu. Simulatsioonilehe jaoks lisatakse saavutused ka tehingu ja päevavahetuse vastusesse, et teade tuleks kohe.

Saavutuste ID-d on püsivad võtmed (neid kasutavad ikoonid ja brauser), seega ei vasta mõne ID nimi enam eesmärgile (nt `trades_10` nõuab 50 perioodi). ID muutmisel näeks mängija juba avatud saavutust uuena.

### Teated uutest saavutustest

Server ei tea, millist saavutust mängija on juba näinud. Brauser hoiab avatud saavutuste ID-sid `localStorage`-is ja näitab teadet iga uue ID kohta. Esimesel korral (salvestatud nimekirja pole) teateid ei näidata, vaid salvestatakse ainult lähteseis, et vanu saavutusi ei tuleks korraga kümneid.

Kuna ootel korraldus ja tippväärtus võivad muutuda ka kella uuenemisel, kontrollib simulatsioonileht saavutusi lisaks korralduse täitumisel, päeva lõpus ja mängu ajal iga 10 sekundi järel. Kuidas statistikaleht neid näitab, on kirjas dokumendis [frontend 02](../frontend/02-lehed.md).

## 4. Piirangud

- Tehingute arv loeb osatehinguid, mitte mängija korraldusi: mitme perioodi jooksul täitunud korraldus annab mitu tehingut. Simulatsioonilehe päeva tehingute arv loeb aga korraldusi.
- Perioodipõhised näitajad loevad erinevaid ajatempleid üle kõigi mängude. Kui sama ajalooline päev tuleb mitmes mängus ette, loetakse sama periood üks kord.
- Generaatorite müük ei kajastu müügistatistikas, ainult vara väärtuses ja kasumis.
- Kogukasum arvestab seadmeid 80% väärtusega, seega seadme ost vähendab seda 20% ostuhinnast, kuigi päevakasumis seda ei näidata.
- Statistika on seotud küpsisega. Küpsise kustutamisel saab mängija uue tunnuse ja vana ajalugu jääb kättesaamatuks.

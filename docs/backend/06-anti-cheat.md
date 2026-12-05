# 06. Anti-cheat: tulevaste hindade peitmine

## 1. Probleem

Lihtsaim lahendus oleks saata brauserile kogu päeva 96 hinda korraga ja peita tulevased punktid ainult graafikul. Siis näeks mängija DevTools → Network vaates kõiki tulevasi hindu ja teaks täpselt, millal osta ja müüa.

Seetõttu otsustab server, milliseid hindu brauser näeb: brauserisse jõuavad ainult hinnad, mille aeg on serveri kella järgi juba käes.

## 2. Usalduspiir

```text
USALDATUD SERVER
  kogu päeva 96 hinda, mängukell, tehingute hind ja tulemus
       ↓ JSON: ainult avanenud hinnad
MITTEUSALDATUD BRAUSER
  kuvab saadud hinnad, saadab ainult kasutaja kavatsuse (ost/müük, kogus, seadme ID)
```

Server ei usalda brauseri kella, hinnaperioodi ega hinda. Brauser võib uut hinda küsida, kuid server otsustab, kas see on juba avaldatav.

## 3. Kuidas hinnad peidetakse

`GET demo/prices` tagastab alati kõik 96 ajatemplit, kuid tulevaste perioodide hind on `null`. Ajatemplid on vajalikud, et graafik saaks kogu päeva telje kohe joonistada; ajatemplid ise midagi ei reeda.

Reeglid, mis peavad kehtima:

- Ükski API vastus ei tohi sisaldada tulevast hinda. See kehtib ka mänguseisu (`state`) kohta, mis tuleb kaasa iga hinnapäringuga: seal on ainult jooksva perioodi hind. Uute väljade lisamisel tuleb seda kontrollida.
- Teist teekonda, mis väljastaks kogu päeva hinnad, ei tohi olla. `cgi-bin` kaustas on ainult `api.py`.
- Hinnapäringute arv ei mõjuta midagi: kui serveri kell pole järgmisse perioodi jõudnud, on vastus sama.

Brauser kontrollib vastust (96 kirjet, tulevikus täpselt `null`), kuid see on vigade püüdmiseks, mitte turvalisuseks ([frontend 01](../frontend/01-hinnagraafik-ja-frontend.md)).

## 4. Hinda määrab server

Anti-cheat'i teine pool on see, et kõik rahalised otsused teeb server:

| Toiming | Brauser saadab | Server otsustab |
|---|---|---|
| Ost/müük | tegevus, kogus | hind (kehtiv periood), täitmine järgmistel perioodidel nende hinnaga |
| Aku ost/vahetus | aku ID | hind ja omadused, raha piisavus, kas energia mahub |
| Generaatori ost | generaatori ID | hind, tootmise algus |
| Generaatorite müük | – | toodang ja hind |
| Uus mäng | raskusaste | mängupäev |

Kui suur korraldus täitub mitme perioodi jooksul, tehakse hilisemad osad nende perioodide hinnaga, mida mängija korralduse andmisel veel ei teadnud ([04](04-kauplemisloogika.md)). Ka vara väärtuse ja kasumi arvutab server.

## 5. Mille eest see kaitseb ja mille eest mitte

| Võte | Tulemus |
|---|---|
| Vaata hinnapäringu vastust DevToolsis | Tulevased hinnad on `null` |
| Saada hinnapäringuid väga tihti | Hinnad avanevad ainult serveri aja järgi |
| Muuda arvuti kella | Serveri kell sellest ei sõltu |
| Muuda brauseris hinda või saada oma hind | Server arvutab hinna ise |
| Saada `start` päringuga soovitud kuupäev | Ei arvestata, päeva valib server |
| Otsi päeva hinnad välisest allikast | Ei ole takistatud |
| Mängi päev kiirelt läbi, tee Reset ja proovi uuesti | Ei ole takistatud, kuid uus päev valitakse juhuslikult ega pruugi korduda |
| Ava teises brauseris uus mäng | Ei ole takistatud |

## 6. Teadlikud piirangud

Ajaloolised hinnad on avalikud. Leht kuupäeva ei näita, kuid see on API vastustes olemas. Kes kuupäeva DevToolsist leiab, saab selle päeva hinnad Eleringist üles otsida. Järgmise päeva kuupäeva ette ei tea, ja juhusliku sündmuse muudetud hindu väljastpoolt ei leia ([09](09-juhuslikud-sundmused.md)). Anti-cheat kaitseb Gridrushi enda API-t, avalikke andmeid see saladuseks ei muuda.

Korduvmäng ja mitu seanssi. Nende vältimine eeldaks võistlusreegleid: kasutajakontosid, piiranguid sama päeva kordamisele või kõigile ühist päeva. Õppeprojekti jaoks pole seda tehtud.

## 7. Mida testida

1. Uus mäng: hinnapäringus on avatud ainult esimene hind, ülejäänud 95 on `null`.
2. Aja möödudes avaneb järgmine hind; pausil mitte.
3. Kiired korduvpäringud ei ava hindu enne aega.
4. Hinnapäring ilma küpsiseta annab 403.
5. `start` koos kuupäevaga: vastuses on serveri valitud päev.
6. Mänguseisus (`state`) pole praegusest hilisemaid hindu.
7. Mitme perioodi korralduse iga osa raha muutus vastab selle perioodi hinnale.

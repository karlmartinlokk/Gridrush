# 05. Serveripõhine mängukell ja päevavahetus

## 1. Miks kell on serveris?

Mängus on aeg osa reeglitest: see määrab, milline hind kehtib tehingu hetkel ja milliseid hindu tohib graafikul näidata. Kui brauser otsustaks, millal järgmine periood algab, saaks mängija kella kiirendades tulevasi hindu näha või kaubelda vana hinnaga. Seetõttu arvutab mänguaja ja hinnaperioodi ainult server. Brauser kasutab serveri aega ainult graafiku sujuvaks liikumiseks ([frontend 01](../frontend/01-hinnagraafik-ja-frontend.md)).

Kell ei ole ainult hinnaosuti. Iga uue perioodi alguses server:

- rakendab vajaduse korral päeva juhusliku sündmuse ([09](09-juhuslikud-sundmused.md));
- müüb generaatorite eelmise perioodi toodangu ([07](07-akud-ja-generaatorid.md));
- täidab ootel korralduse järgmise osa ([04](04-kauplemisloogika.md)).

## 2. Ajamudel

Päeva 96 hinnaperioodi on tihendatud 180 mängusekundi sisse. 1× kiirusel kestab üks periood 1,875 sekundit. 180 sekundit valiti selleks, et üks päev oleks piisavalt lühike ühe mängukorra jaoks, aga piisavalt pikk, et mängija jõuaks hinnamuutustele reageerida.

| Kiirus | Päeva kestus | Ühe perioodi kestus |
|---|---:|---:|
| 0,5× | 6 min | 3,75 s |
| 1× | 3 min | 1,875 s |
| 2× | 1,5 min | 0,94 s |
| 5× | 36 s | 0,375 s |

## 3. Kell arvutatakse päringu ajal

Serveris pole pidevalt töötavat taimerit: CGI-protsess elab ainult ühe päringu. Selle asemel salvestab mäng viimase mõõtmise hetke (`time.time()`) ja iga päring arvutab, kui palju mänguaega on vahepeal möödunud:

```text
möödunud mänguaeg = (praegune aeg − viimane mõõtmine) × kiirus
uus periood = mänguaeg / 1,875
```

`time.time()` on kõigis protsessides sama, seega töötab arvutus ka siis, kui iga päringut käsitleb eri protsess.

Kui päringute vahel möödus mitu perioodi (nt brauseri vaheleht oli peidetud), käiakse need ükshaaval läbi. Nii saab iga periood oma generaatorimüügi ja korralduse osa just selle perioodi hinnaga ning midagi ei jää vahele.

Kella uuendatakse peaaegu iga API päringu alguses, ka seisu ja hindade küsimisel ([03](03-server-ja-manguseansid.md)).

## 4. Paus ja kiirus

- Paus arvestab enne peatamist seni möödunud aja ja jätab perioodi samaks. Pausil saab kaubelda, kuid ainult jooksva perioodi võimsuspiiri ulatuses; ülejäänud kogus ootab, kuni kell edasi liigub.
- Kiiruse muutmisel arvestatakse seni möödunud aeg vana kiirusega ja alles siis võetakse kasutusele uus kiirus. Nii ei muutu juba möödunud aeg tagantjärele.
- Uus mäng algab alati 1× kiirusega.

## 5. Päeva lõpp

Kui 180 mängusekundit on täis, server peatab kella, müüb generaatorite viimase toodangu ja tühistab täitmata korralduse. Pärast seda ei saa enam kaubelda ega kella käivitada, enne kui mängija alustab järgmist päeva.

Brauser ei kuuluta päeva lõppenuks oma kella järgi. Ta küsib serverilt kinnituse ja avab kokkuvõtte katte („Päev läbi“) alles siis, kui server ütleb, et päev on läbi. See väldib olukorda, kus brauseri ja serveri kella väike erinevus annaks mängijale vale lõpu.

## 6. Mängupäeva valimine

### Raskusaste ja hinnaamplituud

Päeva hinnaamplituud on päeva suurima ja väikseima hinna vahe. Mida suurem see on, seda rohkem saab aku odavalt ostes ja kallilt müües teenida. Väikese amplituudiga päeval sööb 5% müügikadu suure osa hinnavahest ära, seega on see raskem.

Kõik täielikud päevad järjestatakse amplituudi järgi ja igale päevale antakse protsentiil (0 = väikseim, 1 = suurim amplituud). Raskusaste määrab kaks protsentiilivahemikku: üks esimese päeva ja teine järgmiste päevade jaoks.

| Raskusaste | Esimene päev | Järgmised päevad |
|---|---|---|
| raske | 0–⅓ | 0–⅓ |
| keskmine | 0,4–0,6 (tüüpiline päev) | 0,2–0,8 |
| kerge | ⅔–1 | ⅔–1 |

Miks protsentiilid, mitte kindlad eurosummad? Hinnad muutuvad aastaajati ja andmebaas kasvab. Protsentiilid hoiavad iga raskusastme osakaalu samana, ilma et piire peaks käsitsi uuendama.

Miks keskmisel kaks vahemikku? Esimene päev on alati tüüpiline, et mängija saaks rahulikult alustada. Edasi tuleb umbes iga neljas-viies päev kerge ja iga neljas-viies raske vahemiku servast, mis teeb mängu vaheldusrikkamaks.

Näiteks 2026-11-30 seisuga (374 päeva) jäi raske vahemiku päevade amplituud vahemikku 6–124 €/MWh, kerge vahemikus 183–1042 €/MWh.

### Valiku reeglid

- Server valib vahemikust juhusliku päeva. Esmalt valitakse päevade seast, mida selles mängus pole veel mängitud; kordused tulevad alles siis, kui vahemik on läbi.
- Raskusaste kehtib kogu mängu ja muutub ainult uue mängu alustamisel.
- Mängija kuupäeva valida ei saa. Brauser saadab ainult raskusastme.

Järgmise päeva alustamisel säilivad raha, aku energia, akud, generaatorid ja kiirus. Päeva kasumi võrdluspunktiks saab eelmise päeva lõpu vara väärtus ([04](04-kauplemisloogika.md)).

## 7. Piirangud

- Fikseeritud 96-perioodiline päev tähendab, et suve- ja talveajale ülemineku päevi ei saa mängida ([01](01-eleringi-api-ja-andmed.md)).
- Brauseri ajahinnang võib võrguviivituse tõttu serveriga hetkeks erineda. Tehinguhind määratakse alati serveri kella järgi.
- Lehel kuupäeva ei näidata, kuid see on API vastustes olemas. Kes kuupäeva teab, võib päeva hinnad mujalt üles leida ([06](06-anti-cheat.md)).

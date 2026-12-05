# 11. Juhuslikud sündmused (uudised)

## 1. Osade roll

Mängupäeva võib tabada juhuslik sündmus, mis muudab mõneks ajaks elektrihinda või mängija rahajääki. Sündmused on kirjeldatud failis `gridrush/events.py`, neid rakendab server (`gridrush/game.py`) ja brauser näitab neid simulatsiooni lehe **Uudised** kaardil.

| Fail | Ülesanne |
|---|---|
| `gridrush/events.py` | Sündmuste nimekiri `SUNDMUSED`, tõenäosus `SUNDMUSE_TOENAOSUS`, päeva sündmuse planeerimine `planeeri_paevane_sundmus()` |
| `gridrush/game.py` | Planeerib sündmuse iga päeva alguses, rakendab selle mängukella uuendamisel (`_rakenda_sundmus`) ja lisab mänguseisu välja `event` |
| `public_html/js/trading.js` | Kuvab sündmuse Uudised kaardil (`kuvaSundmus`, `sundmuseMoju`) ja näitab põrkavat noolt (`naitaSundmuseNoolt`) |
| `public_html/index.html`, `css/index.css` | Uudised kaart (`.event-container`), kohatäide, helilained ja nool (`.event-arrow`) |

## 2. Sündmuste nimekiri – `SUNDMUSED`

Igal sündmusel on väljad `id`, `nimi`, `kirjeldus`, `tyyp`, `vaartus` ja `kestus`. Kestus on hinnaperioodides (1 periood = 15 min mänguaega ≈ 1,875 s 1× kiirusel); rahasündmustel on kestus 0.

| `id` | `tyyp` | `vaartus` | `kestus` | Mõju |
|---|---|---|---|---|
| `auvere` | `hind` | `1.5` | 4 | Hinnad +50% 1 h jooksul |
| `paks_napp` | `kindel_hind` | `-500` | 3 | Hind −500 €/MWh 45 min jooksul |
| `estlink` | `hind` | `1.3` | 8 | Hinnad +30% 2 h jooksul |
| `paikese_uputus` | `hind` | `0.3` | 8 | Hinnad −70% 2 h jooksul |
| `kass` | `raha` | `-0.075` | 0 | −7,5% rahajäägist |
| `vargus` | `raha` | `-0.10` | 0 | −10% rahajäägist |
| `kivimuuk` | `raha` | `0.15` | 0 | +15% rahajäägist |
| `alltoovotja` | `raha` | `-0.20` | 0 | −20% rahajäägist |

Rahasündmuste `vaartus` on osa mängija hetke rahajäägist, mitte kindel eurosumma. Algkapitali 1000 € juures vastab see summadele −75 €, −100 €, +150 € ja −200 €.

## 3. Planeerimine – `planeeri_paevane_sundmus()`

`alusta()` ja `uus_paev()` kutsuvad päeva alguses `planeeri_paevane_sundmus()` ja nullivad eelmise päeva sündmuse (`viimane_sundmus = None`):

1. Tõenäosusega `SUNDMUSE_TOENAOSUS = 0.4` päeval sündmust ei ole ja funktsioon tagastab `None`.
2. Muul juhul valitakse `vali_sundmus()` abil juhuslik sündmus ja juhuslik periood `random.randint(1, 95)`.
3. Tulemus `{"periood": …, "sundmus": …}` jääb väljale `self.paevane_sundmus`.

Seega on päevas **kõige rohkem üks** sündmus ja keskmiselt toimub see umbes igal 2,5. päeval.

## 4. Rakendamine – `_uuenda_kell()` ja `_rakenda_sundmus()`

`_uuenda_kell()` käib läbi iga vahepeal alanud perioodi `i` (vt [mängukell](06-serveripohine-mangukell.md)). Kui `i >= paevane_sundmus["periood"]`, kutsutakse **enne** generaatorite müüki ja ootel korralduse täitmist `_rakenda_sundmus()`, selle tulemus salvestatakse väljale `viimane_sundmus` ja plaan nullitakse. Seetõttu kasutavad sama perioodi osatehingud ja generaatorite müük juba muudetud hinda.

| `tyyp` | Mõju |
|---|---|
| `hind` | Perioodides `indeks … indeks + kestus − 1` (päeva lõpus lühem): `hind + abs(hind) × (vaartus − 1)`, ümardatuna 2 kohani. `abs()` tagab, et „tõus“ tõstab ja „langus“ langetab hinda ka negatiivse hinna korral: −20 × 1,5 → −10 ja −50 × 0,3 → −85 |
| `kindel_hind` | Samades perioodides seatakse hinnaks `vaartus` |
| `raha` | `summa = round(max(raha, 0) × vaartus, 2)`, uus rahajääk `max(raha + summa, 0)`. Tagastatakse sündmuse koopia koos väljaga `summa` (tegelik eurosumma) |

Hinnad muudetakse otse loendis `self.hinnad`, mis on selle mängu enda koopia. `loe_paev()` loeb andmebaasist iga kord uue loendi, seega andmebaas ja teised mängud muutust ei näe. Kuna sündmus rakendatakse samal hetkel, kui periood algab, on hind muudetud juba enne, kui `hinnad_nahtavad()` selle brauserile avaldab. Muudetud hinda kasutavad tehingud, generaatorite müük, vara väärtus, hinnagraafik ja tehingusumma eelvaade; eraldi koodi selleks pole.

Rahasündmus ei vii rahajääki alla nulli. See on oluline, sest negatiivne rahajääk blokeeriks ostud.

## 5. Mänguseisu väli `event`

`_seis()` lisab väljale `event` väärtuse `viimane_sundmus`: `null`, kuni selle päeva sündmus pole toimunud, ja pärast seda sündmuse sõnastik (rahasündmusel koos `summa` väljaga). Uue päeva alguses on väli taas `null`. Sündmusi SQLite'i ega statistikasse eraldi ei salvestata.

## 6. Kuvamine brauseris

**Uudised kaart.** Ostu-müügi paneeli all on kaart `.event-container` pealkirjaga „Uudised“. Kui sündmust pole, on näha kohatäide „Elektribörsi uudistes on vaikus...“ (CSS peidab selle, kui `.random-event` pole tühi).

**`uuendaSeis()`** võrdleb sündmuse tunnust `${day_number}:${date}:${id}` muutujaga `kuvatudSundmus`. Uue sündmuse korral kutsutakse `kuvaSundmus(sundmus)` ja `naitaSundmuseNoolt()`; kui `event` on `null`, tühjendatakse kaart.

**`kuvaSundmus(sundmus)`** ehitab kaardile:

- mõlemale poole sama ikooni (`SUNDMUSE_IKOONID`: hinnatõus, hinnalangus, raha, kindel hind), et tekst püsiks visuaalselt keskel;
- sündmuse nime, kirjelduse ja mõju „pilli“, mille teksti ja suuna arvutab `sundmuseMoju()`, nt „Hinnad +50% 1 h jooksul“, „Hind −500 €/MWh 45 min jooksul“ või „Raha −74,25 € (−7,5%)“. Tõus on roheline (`--color-gain`), langus punane (`--color-loss`);
- külgedele hallid helilained (`.random-event::before`/`::after`, CSS-mask `--event-waves`), mis ulatuvad peaaegu kaardi ülevalt alla.

Sündmuse tekst lisatakse `textContent` kaudu; ikoonid on koodis olevad kindlad SVG-kujundid.

**Nool.** `naitaSundmuseNoolt()` näitab 6 sekundit kollast põrkavat noolt `.event-arrow`, mis osutab kaardile. Nool on `position: sticky; bottom: 1.5rem`: kui kaart on ekraanist allpool, jääb nool ekraani alaserva ja liigub kerimisel oma kohale kaardi kohal. `prefers-reduced-motion` korral nool ei põrka.

## 7. Piirangud

- Sündmusest ei hoiatata ette: hinnamuutus algab samal perioodil, kui teade ilmub.
- Päeva lõpu lähedal toimunud hinnasündmus jääb lühemaks, sest muutused ei ulatu järgmisse päeva.
- `paks_napp` kasu piirab aku võimsus: ühes perioodis saab kaubelda kuni `max_tehingu_maht` MWh (stardiakuga 1 MWh), seega 3 perioodi jooksul kuni 3 MWh.
- Rahasündmused sõltuvad ainult rahajäägist, mitte akudest ega generaatoritest.
- `kuvatudSundmus` on ainult brauseri mälus: lehe uuesti laadimisel näidatakse selle päeva juba toimunud sündmust ja noolt uuesti.

Seotud: [kauplemisloogika](05-kauplemisloogika.md), [mängukell](06-serveripohine-mangukell.md), [veebiliides](../frontend/07-hinnagraafik-ja-frontend.md).

// Kauplemine. Raha ja aku muutusi arvutab Python.
// Autorid: Mathias Mander, Karl-Martin Lokk, Jaak Prommik

let manguseis = null;
let kuvatudSundmus = null;
let korralduseTeade = null;
let nooleTaimer = null;
let kogus = 1;
let paringKaib = false;
let eelvaade = null;
let hetkeAnimatsioon = null;

// Suureneb iga serveritoimingu alguses. Hinnapäring jätab selle meelde,
// et vastuse saabudes teada, kas vahepeal alustati mõnda toimingut.
let toiminguNumber = 0;

// Leiame kasutajaliidese elemendid.
const leia = valija => document.querySelector(valija);
const teata = tekst => naitaTeadet(tekst);
const sammuNupud = document.querySelectorAll('.target-step-button');


// Muudab sündmuse kestuse perioodidest mänguajaks (1 periood = 15 min).
function sundmuseKestus(kestus) {
    const minutid = kestus * 15;
    return minutid >= 60 ? `${minutid / 60} h` : `${minutid} min`;
}

// Koostab sündmuse mõju kirjelduse ja suuna.
function sundmuseMoju(sundmus) {
    const v = sundmus.vaartus;

    if (sundmus.tyyp === 'raha') {
        const protsent = (Math.abs(v) * 100).toLocaleString('et-EE');
        const mark = v > 0 ? '+' : '−';
        return {
            tekst: `Raha ${mark}${vormindaEuro(Math.abs(sundmus.summa))} (${mark}${protsent}%)`,
            tous: v > 0
        };
    }

    if (sundmus.tyyp === 'hind') {
        const protsent = Math.round((v - 1) * 100);
        return {
            tekst: `Hinnad ${protsent > 0 ? '+' : '−'}${Math.abs(protsent)}% ` +
                `${sundmuseKestus(sundmus.kestus)} jooksul`,
            tous: v > 1
        };
    }

    return {
        tekst: `Hind ${v < 0 ? '−' : ''}${Math.abs(v)} €/MWh ` +
            `${sundmuseKestus(sundmus.kestus)} jooksul`,
        tous: v >= 0
    };
}

// Sündmuse ikoonid: hinnatõus, hinnalangus, raha ja kindel hind.
const SUNDMUSE_IKOONID = {
    tous: '<path d="M3 17l6-6 4 4 8-8"/><path d="M14 7h7v7"/>',
    langus: '<path d="M3 7l6 6 4-4 8 8"/><path d="M14 17h7v-7"/>',
    raha: '<circle cx="12" cy="12" r="9"/><path d="M15.5 8.5a4 4 0 1 0 0 7"/><path d="M7.5 11h6M7.5 13h6"/>',
    kindel_hind: '<path d="M13 2 4 14h7l-1 8 9-12h-7z"/>'
};

// Kuvame juhusliku sündmuse sündmuste kaardil.
function kuvaSundmus(sundmus) {
    const plokk = leia('.random-event');
    plokk.replaceChildren();

    if (!sundmus) {
        return;
    }

    const moju = sundmuseMoju(sundmus);
    const suund = moju.tous ? 'tous' : 'langus';

    const ikoon = document.createElement('div');
    ikoon.className = `random-event-icon ${suund}`;
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('viewBox', '0 0 24 24');
    svg.setAttribute('aria-hidden', 'true');
    svg.innerHTML = SUNDMUSE_IKOONID[sundmus.tyyp === 'hind' ? suund : sundmus.tyyp] ?? '';
    ikoon.append(svg);

    const tekst = document.createElement('div');
    tekst.className = 'random-event-text';
    const read = [
        ['random-event-name', sundmus.nimi],
        ['random-event-description', sundmus.kirjeldus],
        [`random-event-impact ${suund}`, moju.tekst]
    ];

    read.forEach(([klass, sisu]) => {
        const rida = document.createElement('span');
        rida.className = klass;
        rida.textContent = sisu;
        tekst.append(rida);
    });

    // Sama ikoon mõlemal pool hoiab teksti visuaalselt keskel.
    plokk.append(ikoon, tekst, ikoon.cloneNode(true));
}

// Näitab sündmuse kaardi kohal mõne sekundi jooksul põrkavat noolt.
function naitaSundmuseNoolt() {
    const nool = leia('.event-arrow');

    clearTimeout(nooleTaimer);
    nool.classList.remove('leaving');
    nool.hidden = false;

    nooleTaimer = setTimeout(() => {
        nool.classList.add('leaving');
        nooleTaimer = setTimeout(() => {
            nool.hidden = true;
            nool.classList.remove('leaving');
        }, 400);
    }, 6000);
}

// Vormindab MWh koguse, nt 2,25.
function vormindaMWh(arv) {
    return Number(arv).toLocaleString('et-EE', { maximumFractionDigits: 2 });
}

// Hoiab ootel korralduse teate serveri seisuga kooskõlas.
function uuendaKorralduseTeadet() {
    const korraldus = manguseis?.pending_order;

    if (!korraldus) {
        // Kui lõputeadet ei tule, peidame teate mõne aja pärast.
        const teade = korralduseTeade;
        if (teade) {
            setTimeout(() => {
                if (korralduseTeade === teade) {
                    korralduseTeade = null;
                    eemaldaPopup(teade, 0);
                }
            }, 3000);
        }
        return;
    }

    const nimi = korraldus.tegevus === 'buy' ? 'Ostukorraldus' : 'Müügikorraldus';
    const taidetud = korraldus.kogus_kokku - korraldus.kogus_alles;
    const tekst = `${nimi}: ${vormindaMWh(taidetud)} / ` +
        `${vormindaMWh(korraldus.kogus_kokku)} MWh täidetud`;

    if (korralduseTeade?.isConnected) {
        korralduseTeade.textContent = tekst;
    } else {
        korralduseTeade = naitaTeadet(tekst, null);
    }
}

// Näitab korralduse lõputeadet, elava teate olemasolul asendab selle.
function teataKorraldusest(tekst) {
    const teade = korralduseTeade;
    korralduseTeade = null;

    if (teade?.isConnected) {
        lopetaTeade(teade, tekst);
    } else {
        naitaTeadet(tekst);
    }
}

// Kuvame serverist saadud mänguseisu.
function kuvaKauplemine() {
    const s = manguseis;

    // Kuvame valitud elektrikoguse.
    leia('.target-amount').textContent =
        kogus.toFixed(1).replace('.', ',');

    // Piirame koguse valimist aku mahutavusega.
    sammuNupud.forEach(nupp => {
        const samm = Number(nupp.dataset.step);
        nupp.disabled = !s || paringKaib ||
            (samm < 0 ? kogus <= 0.5 : kogus >= s.capacity);
    });

    // Arvutame valitud koguse väärtuse hetkehinnaga.
    const summa = s ? kogus * s.price : 0;

    // Ootel korralduse suund ('buy' või 'sell'), muidu null.
    const ootel = s?.pending_order?.tegevus ?? null;

    // Hõljumisel näitame kui palju raha muutuks nupuvajutusel.
    // PEATA nupu peal eelvaadet pole, sest see ei tee uut tehingut.
    const rahaMuutus =
        ootel ? null :
        eelvaade === 'buy' ? -summa :
        eelvaade === 'sell' ? summa : null;

    const vaartusElement = leia('.target-value');

    // Üle ühe perioodi piiri jagatakse korraldus osadeks,
    // mis täituvad järgmiste perioodide hinnaga.
    const ligikaudne = s && kogus > s.max_trade_MWh ? '≈ ' : '';

    // Eelvaates lisame summale märgi, muidu kuvame tehingu väärtuse.
    if (!s) {
        vaartusElement.textContent = '- €';
    } else if (rahaMuutus === null) {
        vaartusElement.textContent = `${ligikaudne}${vormindaEuro(summa)}`;
    } else {
        const mark = rahaMuutus > 0 ? '+' : rahaMuutus < 0 ? '-' : '';
        vaartusElement.textContent =
            `${ligikaudne}${mark}${vormindaEuro(Math.abs(rahaMuutus))}`;
    }

    vaartusElement.classList.toggle('gain', Boolean(s) && rahaMuutus > 0);
    vaartusElement.classList.toggle('loss', Boolean(s) && rahaMuutus < 0);

    const ostuNupp = leia('.battery-buy-button');
    const myygiNupp = leia('.battery-sell-button');

    // Ootel korralduse suunaga nupp muutub PEATA nupuks.
    ostuNupp.textContent = ootel === 'buy' ? 'PEATA' : 'OSTA';
    myygiNupp.textContent = ootel === 'sell' ? 'PEATA' : 'MÜÜ';
    ostuNupp.setAttribute('aria-pressed', String(ootel === 'buy'));
    myygiNupp.setAttribute('aria-pressed', String(ootel === 'sell'));

    // Aku animatsioon käib terve ootel korralduse aja.
    const animatsioon = ootel ?? hetkeAnimatsioon;
    const aku = leia('.battery');

    aku.classList.toggle('charging', animatsioon === 'buy');
    aku.classList.toggle('discharging', animatsioon === 'sell');

    // Keelame nupud, kui aku mahust, energiast või rahast ei piisa.
    ostuNupp.disabled = ootel === 'buy' ? paringKaib :
        !s || paringKaib || Boolean(ootel) ||
        s.energy + kogus > s.capacity ||
        s.balance - summa < -0.000001;

    myygiNupp.disabled = ootel === 'sell' ? paringKaib :
        !s || paringKaib || Boolean(ootel) ||
        s.energy < kogus ||
        s.balance + summa < -0.000001;

    kuvaParemPaneel(s);

    // Lukustame vajadusel graafiku juhtnupud.
    if (typeof uuendaNupud === 'function') uuendaNupud();
}


// Saadame tegevuse Pythonile ja salvestame kinnitatud vastuse.
async function kauplemiseAPI(aadress, andmed = {}) {
    if (paringKaib)
        throw new Error('Eelmine toiming on pooleli.');

    paringKaib = true;
    toiminguNumber++;

   // Lukustame nupud päringu töötlemise ajaks.
    kuvaKauplemine();

    try {
        const tulemus = await saadaAPI(aadress, andmed);

        // Salvestame Pythonist saadud mänguseisu.
        manguseis = tulemus;
        uuendaKorralduseTeadet();

        // Pärast ostu või müüki sünkroonime graafiku serveri kellaga.
        // Nii kasutab graafik sama hinnapunkti, millega tehing tehti.
        if (
            aadress === 'cgi-bin/api.py/demo/trade' &&
            typeof window.synkroniseeriManguseis === 'function'
        ) {
            window.synkroniseeriManguseis(tulemus);
        }

        if (
            tulemus.achievements &&
            typeof kasitleSaavutusi === 'function'
        ) {
            kasitleSaavutusi(tulemus.achievements);
        }

        return tulemus;

    } finally {
        paringKaib = false;
        kuvaKauplemine();
    }
}


// Küsime Pythonilt, kas mäng on juba käimas.
async function taastaKauplemine() {

    // Väldime mitut samaaegset päringut.
    if (paringKaib) {
        throw new Error('Eelmine toiming on pooleli.');
    }

    paringKaib = true;
    toiminguNumber++;
    kuvaKauplemine();

    try {
        // Küsime olemasoleva mänguseisu ilma seda muutmata.
        const tulemus = await loeAPI(
            'cgi-bin/api.py/demo/state',
            'Mänguseisu ei saanud taastada.'
        );

        // Kui mäng on olemas, salvestame serveri kinnitatud seisu.
        // Muidu jätame mänguseisu tühjaks.
        manguseis = tulemus.active ? tulemus : null;
        uuendaKorralduseTeadet();

        // Server teatab, kui korraldus lõppes mängukella käigus.
        if (tulemus.order_notice) teataKorraldusest(tulemus.order_notice);

        return manguseis;

    } finally {
        // Uuendame rahajäägi, aku ja tehingunupud.
        paringKaib = false;
        kuvaKauplemine();
    }
};


// Ostame või müüme valitud koguse elektrit.
async function teeTehing(tegevus) {
    try {
        const tulemus = await kauplemiseAPI('cgi-bin/api.py/demo/trade', {
            action: tegevus,
            quantity: kogus
        });

        // Kohe täitunud korralduse puhul näitame teadet ja animatsiooni hetkeks.
        // Ootel korralduse teadet ja animatsiooni hoiab käigus kuvaKauplemine.
        if (!tulemus.pending_order) {
            teata(tulemus.message);
            hetkeAnimatsioon = tegevus;
            kuvaKauplemine();

            setTimeout(() => {
                hetkeAnimatsioon = null;
                kuvaKauplemine();
            }, 800);
        }

    } catch (viga) {
        teata(`Viga: ${viga.message}`);
    }
}


// Peatame ootel korralduse, juba täidetud osad jäävad kehtima.
async function peataKorraldus() {
    try {
        const tulemus = await kauplemiseAPI('cgi-bin/api.py/demo/cancel-order');
        teataKorraldusest(tulemus.message);
    } catch (viga) {
        teata(`Viga: ${viga.message}`);
    }
}


// Suured nupud muudavad kogust 10 kaupa, väikesed 0,5 kaupa.
sammuNupud.forEach(nupp => {
    nupp.addEventListener('click', () => {
        if (manguseis && !paringKaib) {
            const samm = Number(nupp.dataset.step);
            kogus = Math.min(
                Math.max(0.5, kogus + samm),
                manguseis.capacity
            );
        }

        kuvaKauplemine();
    });
});


// Seome OSTA ja MÜÜ nupud Pythoni tehingutega.
// Kui sama suuna korraldus on ootel, peatab nupp selle.
function nupuVajutus(tegevus) {
    if (manguseis?.pending_order?.tegevus === tegevus) {
        peataKorraldus();
    } else {
        teeTehing(tegevus);
    }
}

leia('.battery-buy-button').addEventListener(
    'click', () => nupuVajutus('buy')
);

leia('.battery-sell-button').addEventListener(
    'click', () => nupuVajutus('sell')
);


// Hõljumisel kuvame tehingu eelvaate
const maaraEelvaade = tegevus => {
    eelvaade = tegevus;
    kuvaKauplemine();
};

leia('.battery-buy-button').addEventListener(
    'mouseenter', () => maaraEelvaade('buy')
);

leia('.battery-sell-button').addEventListener(
    'mouseenter', () => maaraEelvaade('sell')
);

leia('.battery-buy-button').addEventListener(
    'mouseleave', () => maaraEelvaade(null)
);

leia('.battery-sell-button').addEventListener(
    'mouseleave', () => maaraEelvaade(null)
);


// Graafik kasutab neid funktsioone mänguaja juhtimiseks.
window.kauplemine = {
    // Kas mäng on alustatud?
    get aktiivne() {
        return manguseis !== null;
    },

    // Kas serveripäring on pooleli?
    get toimetab() {
        return paringKaib;
    },

    // Mitu serveritoimingut on seni alustatud.
    get toiminguNumber() {
        return toiminguNumber;
    },

    // Taastab Pythonis olemasoleva mänguseisu.
    taasta: taastaKauplemine,

    // Uue mängu päeva valib Python raskusastme järgi juhuslikult.
    alusta: (ainultPuudumisel = false, raskus) => kauplemiseAPI(
        'cgi-bin/api.py/demo/start',
        { only_if_missing: ainultPuudumisel, difficulty: raskus }
    ),

    // Viimane teadaolev mänguseis
    get seis() {
    return manguseis;
},
   
// Uuendame brauseris kuvatavat mänguseisu kohaliku hinnapunktiga.
// See funktsioon ei saada serverisse ühtegi päringut.
kuvaHind: (hind, indeks) => {
    if (!manguseis || paringKaib) return;

    // Arvutame kuvatava vara väärtuse ning päeva kasumi ja kasumiprotsendi.
    // Akus oleva elektri väärtus on summa, mille selle müümisel päriselt saaks:
    // hind korda aku kasutegur, negatiivse hinnaga aga 0, sest siis jääks elekter lihtsalt akku.
    // Akude ja generaatorite väärtus ei sõltu hinnast, seega võtame selle serveri seisust.
    const vara = manguseis.balance
        + manguseis.energy * Math.max(hind.price, 0) * manguseis.sell_efficiency
        + (manguseis.equipment_value || 0);

    // Kasumiprotsent on päevapõhine nagu serveris: võrdleme päeva alguse vara väärtusega.
    const paevaAlgus = manguseis.day_start_value;
    const protsent = paevaAlgus > 0 ? (vara - paevaAlgus) / paevaAlgus * 100 : 0;

    // Uuendame ainult brauseri kuvamisandmeid.
    // Päris tehinguhinna määrab endiselt Python.
    manguseis = {
        ...manguseis,
        index: indeks,
        price: hind.price,
        timestamp: hind.timestamp,
        asset_value: Math.round(vara * 100) / 100,
        day_profit: Math.round((vara - paevaAlgus) * 100) / 100,
        profit_percent: Math.round(protsent * 10) / 10
    };

    kuvaKauplemine();
},

    // Tagastab true, kui seis võeti kasutusele.
    uuendaSeis: (uusSeis, saatmiseToiming) => {

        // Kui käsitsi ostu- või müügipäring on pooleli,
        // ei kirjuta me selle tulemust teise päringuga üle.
        if (paringKaib) {
            return false;
        }

        // Kui pärast hinnapäringu saatmist alustati mõnda toimingut,
        // võis server hinnapäringu enne seda töödelda. Siis on
        // hinnapäringu seis vanem kui toimingu vastus.
        if (saatmiseToiming !== toiminguNumber) {
            return false;
        }

        // Vigast või mitteaktiivset mänguseisu ei kasuta.
        if (!uusSeis?.active) {
            return false;
        }

        manguseis = uusSeis;
        uuendaKorralduseTeadet();

        if (uusSeis.event) {
            const sundmus = uusSeis.event;
            const tunnus = `${uusSeis.day_number}:${uusSeis.date}:${sundmus.id}`;

            if (tunnus !== kuvatudSundmus) {
                kuvaSundmus(sundmus);
                naitaSundmuseNoolt();
                kuvatudSundmus = tunnus;
            }
        } else {
            kuvaSundmus(null);
            kuvatudSundmus = null;
        }

        kuvaKauplemine();
        return true;
    },



    // Jätkame serveripõhist mängukella.
    jatka: () => kauplemiseAPI('cgi-bin/api.py/demo/resume'),

    // Paneme serveripõhise mängukella pausile.
    peata: () => kauplemiseAPI('cgi-bin/api.py/demo/pause'),

    // Muudame serveris mängukiirust.
    muudaKiirust: speed => kauplemiseAPI(
        'cgi-bin/api.py/demo/speed',
        { speed }
    ),

    // Alustame järgmist päeva pärast eelmise päeva lõppu.
    uusPaev: () => kauplemiseAPI('cgi-bin/api.py/demo/next-day'),

    // Kuvab mängijale teate.
    teata,

    // Kuvab korralduse lõputeate.
    teataKorraldusest
};


// Kuvame algseisu.
// Mängu käivitab chart.js pärast lehe laadimist.
kuvaKauplemine();

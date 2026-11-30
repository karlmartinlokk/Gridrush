// Hüpikteated paremas alanurgas. Kõik kasutajale nähtavad vead kuvatakse siin.
// Autor: Karl-Martin Lokk

const TEATE_KESTUS = 4000;
const SAAVUTUSE_KESTUS = 8000;
const TEADETE_ARV = 3;

// Leiab paremas alanurgas oleva hüpikakende konteineri või loob selle.
function leiaPopupKonteiner() {
    let konteiner = document.querySelector('.popup-container');

    if (!konteiner) {
        konteiner = document.createElement('div');
        konteiner.className = 'popup-container';
        konteiner.setAttribute('aria-live', 'polite');
        document.body.append(konteiner);
    }

    return konteiner;
}


// Peidab hüpikakna animatsiooniga pärast antud viidet.
function eemaldaPopup(teade, viide) {
    setTimeout(() => {
        teade.classList.add('leaving');
        teade.addEventListener('animationend', () => teade.remove(), {
            once: true
        });
    }, viide);
}


// Näitab mänguteadet, kestus null jätab selle ekraanile kuni lopetaTeade kutsumiseni.
function naitaTeadet(tekst, kestus = TEATE_KESTUS) {
    const konteiner = leiaPopupKonteiner();

    const teade = document.createElement('div');
    teade.className = 'achievement-popup message-popup';
    teade.textContent = tekst;
    konteiner.append(teade);

    // Ekraanile jäävad teated ei loe piirangu hulka.
    const teated = konteiner.querySelectorAll('.message-popup:not(.leaving):not(.live)');
    if (teated.length > TEADETE_ARV) {
        eemaldaPopup(teated[0], 0);
    }

    if (kestus === null) {
        teade.classList.add('live');
    } else {
        eemaldaPopup(teade, kestus);
    }

    return teade;
}


// Asendab ekraanile jäetud teate teksti ja peidab selle tavalise aja pärast.
function lopetaTeade(teade, tekst) {
    teade.textContent = tekst;
    teade.classList.remove('live');
    eemaldaPopup(teade, TEATE_KESTUS);
}


// Näitab avatud saavutuse hüpikakent, ikoonid tulevad global.js-ist.
function naitaSaavutust(saavutus) {
    const konteiner = leiaPopupKonteiner();

    const teade = document.createElement('div');
    teade.className = 'achievement-popup';

    const silt = document.createElement('div');
    silt.className = 'achievement-popup-label';
    silt.textContent = 'Saavutus avatud!';

    const nimi = document.createElement('div');
    nimi.className = 'achievement-popup-name';
    nimi.textContent = saavutus.name;

    const kirjeldus = document.createElement('div');
    kirjeldus.className = 'achievement-popup-description';
    kirjeldus.textContent = saavutus.description;

    const tekst = document.createElement('div');
    tekst.className = 'achievement-popup-text';
    tekst.append(silt, nimi, kirjeldus);

    teade.append(
        looSvgIkoon(
            achievementIcons[saavutus.id] || 'trend',
            'achievement-popup-icon'
        ),
        tekst
    );
    konteiner.append(teade);

    eemaldaPopup(teade, SAAVUTUSE_KESTUS);
}


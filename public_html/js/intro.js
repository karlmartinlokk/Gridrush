// Esmakülastuse tutvustus: sammud ja raskusastme valik.
// Autor: Karl-Martin Lokk

const introDialoog = document.getElementById('intro-dialog');
const introSammud = introDialoog.querySelectorAll('.intro-step');
const introPunktid = introDialoog.querySelectorAll('.intro-dots span');
const introValikud = introDialoog.querySelectorAll('.intro-option');
const introTagasi = document.getElementById('intro-back');
const introEdasi = document.getElementById('intro-next');

let introSamm = 0;
let valitudRaskus = null;


// Näitame tutvustusest ühte sammu korraga.
function naitaIntroSammu(samm) {
    const viimane = samm === introSammud.length - 1;
    introSamm = samm;

    introSammud.forEach((osa, i) => {
        osa.hidden = i !== samm;
    });

    introPunktid.forEach((punkt, i) => {
        punkt.classList.toggle('active', i === samm);
    });

    introTagasi.textContent = samm === 0 ? 'Jäta vahele' : 'Tagasi';
    introEdasi.textContent = viimane ? 'Alusta mängu' : 'Edasi';
    introEdasi.disabled = viimane && !valitudRaskus;

    // Fookus läheb pealkirjale, et ükski raskusaste poleks vaikimisi esile tõstetud.
    const pealkiri = introSammud[samm].querySelector('h2');
    introDialoog.setAttribute('aria-labelledby', pealkiri.id);
    pealkiri.focus();
}


// Raskusaste on ainult valitud, mäng algab alles "Alusta mängu" nupust.
function valiRaskusaste(nupp) {
    valitudRaskus = nupp.dataset.difficulty;

    introValikud.forEach(valik => {
        valik.setAttribute('aria-pressed', String(valik === nupp));
    });

    introEdasi.disabled = false;
}


// Avame tutvustuse, kui mängijal pole aktiivset mängu.
function avaIntro() {
    if (introDialoog.open) return;

    valitudRaskus = null;
    introValikud.forEach(valik => {
        valik.setAttribute('aria-pressed', 'false');
    });

    introDialoog.showModal();
    naitaIntroSammu(0);
}


function introTagasiSamm() {
    // Esimesel sammul viib nupp otse raskusastme valikuni.
    naitaIntroSammu(
        introSamm === 0 ? introSammud.length - 1 : introSamm - 1
    );
}


function introJargmineSamm() {
    if (introSamm < introSammud.length - 1) {
        naitaIntroSammu(introSamm + 1);
        return;
    }

    if (!valitudRaskus) return;

    introDialoog.close();
    void alustaGraafik({ raskus: valitudRaskus });
}


introValikud.forEach(nupp => {
    nupp.addEventListener('click', () => valiRaskusaste(nupp));
});

introTagasi.addEventListener('click', introTagasiSamm);
introEdasi.addEventListener('click', introJargmineSamm);

// Ilma raskusastet valimata ei saa mängu alustada, seega Esc tutvustust ei sulge.
introDialoog.addEventListener('cancel', event => event.preventDefault());
introDialoog.addEventListener('keydown', event => {
    if (event.key === 'Escape') event.preventDefault();
});

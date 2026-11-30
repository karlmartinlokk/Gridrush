// Info leht: mängu lähtestamine.
// Autor: Karl-Martin Lokk

const resetNupp = document.getElementById('reset');

// Lõpetab serveris praeguse mängu. Mängijaküpsis jääb alles,
// nii et uus mäng läheb statistikas sama mängija alla.
// Uus mäng algab simulatsiooni lehel Play vajutamisel.
async function lahtestaMang() {
    // Reset kustutab raha, akud ja päevad, seega küsime enne kinnitust.
    if (!confirm('Kas lähtestada mäng? Kõik senine progress kaob.')) {
        return;
    }

    resetNupp.disabled = true;
    try {
        const vastus = await fetch('cgi-bin/api.py/demo/reset', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: '{}'
        });

        if (!vastus.ok) {
            throw new Error('Mängu ei saanud lähtestada.');
        }

        naitaTeadet('Mäng lähtestatud.');

    } catch (viga) {
        naitaTeadet(`Viga: ${viga.message}`);

    } finally {
        resetNupp.disabled = false;
    }
}

resetNupp.addEventListener('click', lahtestaMang);

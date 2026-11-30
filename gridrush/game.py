"""Gridrushi kauplemismäng ja serveripõhine mängukell."""

import random
import time
from datetime import date
from threading import Lock
import sqlite3
import secrets
import math

from gridrush.statistics import loo_mang, salvesta_seis
from gridrush.db import loe_paev, paevade_amplituudid
from gridrush.day_filter import paeva_piirid
from gridrush.batteries import AKUD, EFEKTIIVSUS
from gridrush.generators import GENERAATORID, perioodi_toodang, tootmistegur
from gridrush.events import planeeri_paevane_sundmus


# Üks mängupäev kestab tavakiirusel kolm minutit.
# Iga päev sisaldab 96 elektrihinna perioodi.
PAEVA_PIKKUS = 180.0
PERIOODI_PIKKUS = PAEVA_PIKKUS / 96

# Ostetud seadmed lisavad 80% oma ostuhinnast vara väärtusesse juurde.
SEADMETE_JAAKVAARTUS = 0.8 

LUBATUD_KIIRUSED = (0.5, 1.0, 2.0, 5.0)


# Vahemikud on protsentiilid amplituudi järgi: 0 on kõige väiksema,
# 1 kõige suurema hinnakõikumisega päev. Väike kõikumine on raskem.
# Esimene päev tuleb "algus" vahemikust, järgmised "mang" vahemikust.
RASKUSASTMED = {
    "raske": {"algus": (0, 1 / 3), "mang": (0, 1 / 3)},
    "keskmine": {"algus": (0.4, 0.6), "mang": (0.2, 0.8)},
    "kerge": {"algus": (2 / 3, 1), "mang": (2 / 3, 1)},
}


def leia_protsentiilid(amplituudid):
    # Võrdse amplituudi korral järjestab kuupäev, et jaotus oleks alati sama.
    jarjestatud = sorted(
        amplituudid,
        key=lambda paev: (amplituudid[paev], paev)
    )

    # Protsentiili määrab päeva koht järjestuses, mitte amplituud ise,
    # seega jääb iga vahemiku päevade osakaal samaks ka uute päevade lisandumisel.
    return {
        paev: indeks / len(jarjestatud)
        for indeks, paev in enumerate(jarjestatud)
    }


def vali_paev(vahemik, amplituudid, mangitud=(), praegune_paev=None):
    protsentiilid = leia_protsentiilid(amplituudid)
    alates, kuni = vahemik

    kandidaadid = [
        paev
        for paev, protsentiil in protsentiilid.items()
        if alates <= protsentiil < kuni and paev != praegune_paev
    ]

    # Väga väikese andmebaasi korral võib vahemik tühi olla.
    if not kandidaadid:
        kandidaadid = [
            paev
            for paev in amplituudid
            if paev != praegune_paev
        ] or [praegune_paev]

    mangitud = set(mangitud)
    mangimata = [
        paev
        for paev in kandidaadid
        if paev not in mangitud
    ]

    # Kordusi lubame alles siis, kui kogu vahemik on selles mängus läbi mängitud.
    return random.choice(mangimata or kandidaadid)


# Mängureegli rikkumine või vigane sisend; server vastab sellele koodiga 400.
class ManguViga(ValueError):
    pass


# Ühe brauseriseansi iseseisev mäng koos serveri kellaga.
class Kauplemismang:

    def __init__(self, player_id=None):
        # Iga mängija saab oma mänguobjekti ja luku.
        self.lukk = Lock()

        self.algsumma = 1000.0
        self.raha = self.algsumma
        self.energia = 0
        self.aktiivne_aku = 'starter'
        self.aku_maht = AKUD[self.aktiivne_aku]['maht']
        self.aku_voimsus = AKUD[self.aktiivne_aku]['võimsus']
        self.max_tehingu_maht = self.aku_voimsus * 0.25
        self.perioodi_tehingumaht = 0.0
        self.viimane_tehinguperiood = None
        self.ootel_korraldus = None
        self.korralduse_teade = None

        self.omatud_akud = {'starter'}

        # Mängijale kuuluvad päikesepaneelid ja tuulikud.
        # Sõnastiku võti: generaatori ID, nt "wind_1".
        # Väärtus: (ostmise mängupäeva number, esimene tootmisperiood).
        # Näide:
        # "wind_1": (1, 10)
        # Tähendab, et tuulik osteti 1. mängupäeval
        # ja hakkab tootma 10. hinnaperioodist.
        self.omatud_generaatorid = {}

        # Viimane hinnaperiood, mille toodang on juba müüdud.
        # -1 tähendab, et ühtegi perioodi pole veel müüdud.
        self.viimane_muudud_periood = -1

        # Kogu mängu jooksul generaatoritega teenitud tulu.
        self.generaatori_tulu = 0.0

        # Kogu mängu jooksul toodetud ja müüdud energia.
        self.generaatori_energia = 0.0

        # Käesoleva mängupäeva generaatorite müügitulu.
        self.paeva_generaatori_tulu = 0.0

        # Käesoleval mängupäeval müüdud energiakogus.
        self.paeva_generaatori_energia = 0.0

        # Viimase automaatmüügi info kasutajaliidese jaoks.
        self.viimane_automaatselt_muudud = None

        self.paev = None
        self.paevane_sundmus = None
        self.viimane_sundmus = None
        self.raskus = "keskmine"
        self.mangitud_paevad = []
        self.hinnad = []
        self.indeks = 0
        self.paevade_arv = 0
        self.paeva_tehinguid = 0
        self.tehingupunktid = {}

        self.mangitud_sekundid = 0.0
        self.viimane_kell = None
        self.kaib = False
        self.paev_labi = False
        self.kiirus = 1.0
        # Mänguajaloo jaoks vajalikud muutujad.
        self.player_id = player_id or secrets.token_urlsafe(32)
        self.game_id = None

        self.tegelik_manguaeg = 0.0
        self.paeva_algvaartus = self.algsumma

    def __getstate__(self):
        seis = self.__dict__.copy()
        del seis["lukk"]
        return seis

    def __setstate__(self, seis):
        self.__dict__.update(seis)
        self.lukk = Lock()


    def _salvesta_ajalugu(self, tehing=None, tipp=None):
        """Salvestab mänguseisu ja vajadusel tehingu."""

        if self.game_id is None or not self.hinnad:
            return

        seis = self._seis()

        salvesta_seis(
            game_id=self.game_id,
            seis=seis,
            manguaeg=self.tegelik_manguaeg,
            tipp=seis["asset_value"] if tipp is None else tipp,
            paeva_algvaartus=self.paeva_algvaartus,
            tehing=tehing
        )

    
    def osta_generaator(self, generaatori_id):

        with self.lukk:

            if not self.hinnad:
                raise ManguViga(
                    "Mäng pole alustatud."
                )

            if (
                not isinstance(generaatori_id, str)
                or generaatori_id not in GENERAATORID
            ):
                raise ManguViga(
                    "Sellist generaatorit pole olemas."
                )

            # Enne ostu uuendame mängukella.
            # Kui vahepeal lõppes hinnaperiood, müüme
            # selle perioodi toodangu kõigepealt ära.
            self._uuenda_kell()

            if generaatori_id in self.omatud_generaatorid:
                raise ManguViga(
                    "See generaator on juba ostetud."
                )

            mudel = GENERAATORID[generaatori_id]

            ostuhind = mudel["hind"]

            if self.raha < ostuhind:
                raise ManguViga(
                    "Generaatori ostmiseks pole piisavalt raha."
                )

            # Mängu päris alguses ostetud generaator
            # toodab juba esimeses hinnaperioodis.
            if (
                self.mangitud_sekundid == 0
                and not self.paev_labi
            ):
                esimene_periood = 0

            else:
                # Keset perioodi ostes ei saa mängija
                # juba osaliselt möödunud aja eest toodangut.
                esimene_periood = self.indeks + 1

            # Jätame raha meelde, et andmebaasivea korral
            # oleks võimalik ost tagasi võtta.
            eelmine_raha = self.raha
            eelmine_algvaartus = self.paeva_algvaartus

            # Arvestame ostuhinna mängijalt maha.
            self.raha = round(
                self.raha - ostuhind,
                2
            )

            # Lisame generaatori mängija omandisse.
            self.omatud_generaatorid[generaatori_id] = (
                self.paevade_arv,
                esimene_periood
            )
            self._arvesta_seadme_ost(ostuhind)

            try:
                # Uuendame mängu vara väärtust statistikas.
                self._salvesta_ajalugu()

            except sqlite3.Error:
                # Kui salvestamine ebaõnnestus,
                # võtame ostu tagasi.
                self.raha = eelmine_raha
                self.paeva_algvaartus = eelmine_algvaartus

                del self.omatud_generaatorid[
                    generaatori_id
                ]

                raise

            # Tagastame serveris kinnitatud mänguseisu.
            return self._seis()

    def osta_aku(self, aku_id):
        with self.lukk:
            if not self.hinnad:
                raise ManguViga("Mäng pole alustatud.")

            if not isinstance(aku_id, str) or aku_id not in AKUD:
                raise ManguViga("Sellist akut pole olemas.")

            if aku_id in self.omatud_akud:
                raise ManguViga("Sul on see aku juba olemas.")

            self._uuenda_kell()

            if self.ootel_korraldus is not None:
                raise ManguViga("Akut ei saa osta, kuni korraldus on ootel.")

            aku_hind = AKUD[aku_id]['hind']

            if self.raha < aku_hind:
                raise ManguViga("Sul pole piisavalt raha selle aku ostmiseks.")

            self.raha = round(self.raha - aku_hind, 2)
            self.omatud_akud.add(aku_id)
            self._arvesta_seadme_ost(aku_hind)
            return self._seis()


    def vaheta_aku(self, aku_id):
        with self.lukk:

            if not isinstance(aku_id, str) or aku_id not in AKUD:
                raise ManguViga("Sellist akut pole olemas.")

            if aku_id not in self.omatud_akud:
                raise ManguViga("See aku ei kuulu sulle.")

            self._uuenda_kell()

            if self.ootel_korraldus is not None:
                raise ManguViga("Akut ei saa vahetada, kuni korraldus on ootel.")

            uue_aku_maht = AKUD[aku_id]['maht']

            if self.energia > uue_aku_maht:
                raise ManguViga("Energiat on uue aku jaoks liiga palju.")

            self.aktiivne_aku = aku_id
            self.aku_maht = AKUD[self.aktiivne_aku]['maht']
            self.aku_voimsus = AKUD[self.aktiivne_aku]['võimsus']
            self.max_tehingu_maht = self.aku_voimsus * 0.25

    def _arvuta_tehinguosa(self):
        if self.ootel_korraldus is None:
            return 0.0

        praegune_periood = (self.paev, self.indeks)

        if praegune_periood != self.viimane_tehinguperiood:
            self.perioodi_tehingumaht = 0.0
            self.viimane_tehinguperiood = praegune_periood

        vaba_maht = max(0.0, self.max_tehingu_maht - self.perioodi_tehingumaht)

        kogus = min(self.ootel_korraldus['kogus_alles'], vaba_maht)

        return math.floor((kogus + 1e-9) * 4) / 4.0  # ümardame 0.25 MWh täpsuseni


    def _teosta_osatehing(self, tegevus, kogus):

        hind = self.hinnad[self.indeks]['price']
        summa = round(kogus * hind, 2)

        eelmine_raha = self.raha
        eelmine_energia = self.energia

        if tegevus == 'buy':
            if self.energia + kogus > self.aku_maht:
                raise ManguViga('Akus pole piisavalt ruumi.')
            if self.raha - summa < -0.000001:
                raise ManguViga('Ostmiseks pole piisavalt raha.')
            self.raha = round(self.raha - summa, 2)
            self.energia += kogus
        elif tegevus == 'sell':
            if self.energia < kogus:
                raise ManguViga('Akus pole piisavalt elektrit.')

            summa = round(kogus * hind * EFEKTIIVSUS, 2)

            if summa < 0 and self.raha + summa < -0.000001:
                raise ManguViga('Müümiseks pole piisavalt raha.')

            self.raha = round(self.raha + summa, 2)
            self.energia -= kogus

        raha_muutus = round(self.raha - eelmine_raha, 2)

        try:
            self._salvesta_ajalugu(tehing={
                'action': tegevus,
                'quantity': kogus,
                'cash_change': raha_muutus
            })
        except sqlite3.Error:
            self.raha = eelmine_raha
            self.energia = eelmine_energia
            raise
        self.perioodi_tehingumaht += kogus
        self.tehingupunktid[self.indeks] = tegevus


    def _taida_ootel_korraldus(self, *, anna_viga=False):
        if self.ootel_korraldus is None:
            return

        kogus = self._arvuta_tehinguosa()

        if kogus <= 0.0:
            return

        tegevus = self.ootel_korraldus['tegevus']

        try:
            self._teosta_osatehing(tegevus, kogus)

        except ManguViga as viga:
            # Kui tehing ebaõnnestub, tühistame ootel korralduse.
            alles = self.ootel_korraldus['kogus_alles']
            self.ootel_korraldus = None
            if anna_viga:
                raise
            self.korralduse_teade = (
                f'Korraldus tühistati: {viga} {alles} MWh jäi täitmata.'
            )
            return
        self.ootel_korraldus['kogus_alles'] = round(
            self.ootel_korraldus['kogus_alles'] - kogus, 6
        )

        if self.ootel_korraldus['kogus_alles'] <= 0.0:
            if not anna_viga:
                self.korralduse_teade = (
                    f"Korraldus {self.ootel_korraldus['kogus_kokku']} MWh täidetud."
                )
            self.ootel_korraldus = None


    def _uuenda_kell(self):
        """Uuendab mängukella ja täidab ootel korraldusi."""

        if not self.kaib:
            return

        praegu = time.time()
        eelmine_indeks = self.indeks

        if self.viimane_kell is not None:
            vahe = max(0.0, praegu - self.viimane_kell)

            jaanud_aeg = max(0.0,
                PAEVA_PIKKUS - self.mangitud_sekundid
            )

            tegelik_vahe = min(
                vahe,
                jaanud_aeg / self.kiirus
            )

            self.tegelik_manguaeg += tegelik_vahe
            self.mangitud_sekundid += vahe * self.kiirus

        self.viimane_kell = praegu

        # Kontrollime, kas mängupäev sai läbi.
        paev_loppeb = self.mangitud_sekundid >= PAEVA_PIKKUS

        if paev_loppeb:
            self.mangitud_sekundid = PAEVA_PIKKUS

        uus_indeks = min(
            len(self.hinnad) - 1,
            int(self.mangitud_sekundid / PERIOODI_PIKKUS)
        )

        # Leiame suurima vara väärtuse ka vahepealsetel
        # hinnapunktidel, millest kell võis üle liikuda.
        tipp = self._vara_vaartus(self.hinnad[eelmine_indeks]["price"])

        # Täidame korraldust igal vahepeal alanud perioodil.
        for i in range(eelmine_indeks + 1, uus_indeks + 1):
            self.indeks = i

            if (
                self.paevane_sundmus is not None
                and i >= self.paevane_sundmus["periood"]
            ):
                self.viimane_sundmus = self._rakenda_sundmus(
                    self.paevane_sundmus["sundmus"]
                )
                self.paevane_sundmus = None
            self._arvesta_generaatorite_myyk()

            tipp = max(tipp, self._vara_vaartus(self.hinnad[i]["price"]))

            self._taida_ootel_korraldus()

            tipp = max(tipp, self._vara_vaartus(self.hinnad[i]["price"]))

        # Päeva lõpus peatame mängu.
        if paev_loppeb:
            self.paev_labi = True
            self.kaib = False
            self.viimane_kell = None

            self._arvesta_generaatorite_myyk()

            if self.ootel_korraldus is not None:
                alles = self.ootel_korraldus['kogus_alles']
                self.korralduse_teade = (
                    f'Päev lõppes, {alles} MWh jäi täitmata.'
                )
            self.ootel_korraldus = None

        self._salvesta_ajalugu(tipp=round(tipp, 2))

    def _vara_vaartus(self, hind):
        energia = self.energia * max(hind, 0) * EFEKTIIVSUS
        return self.raha + energia + self._seadmete_vaartus()

    def _arvesta_seadme_ost(self, ostuhind):
        kadu = ostuhind * (1 - SEADMETE_JAAKVAARTUS)
        self.paeva_algvaartus = round(self.paeva_algvaartus - kadu, 2)

    def _seadmete_vaartus(self):
        ostuhinnad = sum(
            GENERAATORID[generaatori_id]["hind"]
            for generaatori_id in self.omatud_generaatorid
        ) + sum(AKUD[aku_id]["hind"] for aku_id in self.omatud_akud)

        return round(ostuhinnad * SEADMETE_JAAKVAARTUS, 2)

    def _generaatorite_voimsus(self):
        voimsus = {"solar": 0.0, "wind": 0.0}
        hind = self.hinnad[self.indeks]

        if self.paev_labi or hind["price"] < 0:
            return voimsus

        for generaatori_id, (ostupaev, esimene_periood) in self.omatud_generaatorid.items():
            if ostupaev == self.paevade_arv and self.indeks < esimene_periood:
                continue

            mudel = GENERAATORID[generaatori_id]
            voimsus[mudel["tuup"]] += mudel["voimsus"] * tootmistegur(mudel["tuup"], hind["timestamp"])

        return {tuup: round(mw, 2) for tuup, mw in voimsus.items()}

    def _arvesta_generaatorite_myyk(self):

        if not self.hinnad:
            return

        # Kui mängupäev on läbi, on kõik 96 perioodi lõppenud.
        if self.paev_labi:
            viimane_loppenud = len(self.hinnad) - 1

        else:
            # Kui oleme jõudnud näiteks indeksini 5,
            # siis hinnaperiood 4 on viimane lõppenud periood.
            viimane_loppenud = self.indeks - 1

        # Kui midagi uut pole lõppenud, pole vaja müüa.
        if viimane_loppenud <= self.viimane_muudud_periood:
            return

        # Töötleme kõik veel müümata lõppenud perioodid.
        for i in range(
            self.viimane_muudud_periood + 1,
            viimane_loppenud + 1
        ):

            # Selle konkreetse 15-minutilise perioodi börsihind.
            hind = self.hinnad[i]["price"]

            # Perioodi alguse Unix timestamp.
            timestamp = self.hinnad[i]["timestamp"]

            perioodi_energia = 0.0

            tootjad = (
                self.omatud_generaatorid.items() if hind >= 0 else ()
            )

            # Käime kõik mängija generaatorid läbi.
            for generaatori_id, ostu_info in tootjad:

                ostupaev, esimene_periood = ostu_info

                # Kui generaator osteti käesoleval mängupäeval,
                # ei anna see varasemate perioodide eest tulu.
                if (
                    ostupaev == self.paevade_arv
                    and i < esimene_periood
                ):
                    continue

                # Arvutame ühe generaatori elektritoodangu.
                toodang = perioodi_toodang(
                    generaatori_id,
                    timestamp
                )

                perioodi_energia += toodang

            # ==========================================
            # AUTOMAATNE MÜÜK
            # ==========================================

            # Müüme elektri selle perioodi hinnaga.
            #
            # Näide:
            # 0.2 MWh * 70 €/MWh = 14 €
            perioodi_tulu = round(
                perioodi_energia * hind,
                2
            )

            # Raha lisandub kohe serveripoolsele mänguseisule.
            self.raha = round(
                self.raha + perioodi_tulu,
                2
            )

            # Suurendame kogu mängu müügitulu.
            self.generaatori_tulu = round(
                self.generaatori_tulu + perioodi_tulu,
                2
            )

            # Suurendame käesoleva päeva müügitulu.
            self.paeva_generaatori_tulu = round(
                self.paeva_generaatori_tulu + perioodi_tulu,
                2
            )

            # Salvestame müüdud energiakogused.
            self.generaatori_energia += perioodi_energia

            self.paeva_generaatori_energia += (
                perioodi_energia
            )

            # Märgime perioodi lõplikult arvestatuks.
            #
            # Tänu sellele ei saa sama perioodi
            # elektrit teist korda müüa.
            self.viimane_muudud_periood = i

            # Viimase tegeliku tootmisega perioodi info.
            if perioodi_energia > 0:

                self.viimane_automaatselt_muudud = {
                    "period_index": i,
                    "timestamp": timestamp,
                    "energy_MWh": round(
                        perioodi_energia,
                        4
                    ),
                    "price_EUR_MWh": hind,
                    "revenue_EUR": perioodi_tulu
                }

    def _rakenda_sundmus(self, sundmus):
        tuup = sundmus["tyyp"]
        vaartus = sundmus["vaartus"]
        kestus = sundmus["kestus"]

        if tuup == "raha":
            summa = round(max(self.raha, 0) * vaartus, 2)
            self.raha = round(max(self.raha + summa, 0), 2)
            return {**sundmus, "summa": summa}

        elif tuup == "hind":
            for i in range(self.indeks, min(self.indeks + kestus, len(self.hinnad))):
                hind = self.hinnad[i]["price"]
                self.hinnad[i]["price"] = round(
                    hind + abs(hind) * (vaartus - 1), 2
                )

        elif tuup == "kindel_hind":
            for i in range(self.indeks, min(self.indeks + kestus, len(self.hinnad))):
                self.hinnad[i]["price"] = vaartus

        return sundmus

    def _seis(self):
        """Koostab mängija praeguse mänguseisu."""

        if not self.hinnad:
            raise ManguViga("Mäng pole alustatud.")

        hind = self.hinnad[self.indeks]

        seadmete_vaartus = self._seadmete_vaartus()
        vara_vaartus = self._vara_vaartus(hind["price"])

        if self.paeva_algvaartus > 0:
            kasum = (
                (vara_vaartus - self.paeva_algvaartus)
                / self.paeva_algvaartus
            ) * 100
        else:
            kasum = 0.0

        return {
            "active": True,
            "date": self.paev,
            "difficulty": self.raskus,
            "day_number": self.paevade_arv,
            "index": self.indeks,
            "total": len(self.hinnad),
            "timestamp": hind["timestamp"],
            "price": hind["price"],
            "balance": round(self.raha, 2),
            "energy": self.energia,
            "capacity": self.aku_maht,

            "active_battery": self.aktiivne_aku,
            "owned_batteries": list(self.omatud_akud),
            "battery_power": self.aku_voimsus,
            "max_trade_MWh": self.max_tehingu_maht,
            "battery_models": AKUD,


            # Kõik poes müüdavad generaatorimudelid.
            "generator_models": GENERAATORID,

            # Mängijale kuuluvate generaatorite ID-d.
            "owned_generators": sorted(
                self.omatud_generaatorid
            ),

            "equipment_value": seadmete_vaartus,
            "sell_efficiency": EFEKTIIVSUS,
            "generator_output_MW": self._generaatorite_voimsus(),

            # Kogu mängu jooksul teenitud generaatorite tulu.
            "generator_revenue_total": self.generaatori_tulu,

            # Ainult käesoleva päeva generaatorite tulu.
            "generator_revenue_today": (
                self.paeva_generaatori_tulu
            ),

            # Kogu mängu jooksul automaatselt müüdud energia.
            "generator_energy_total_MWh": round(
                self.generaatori_energia,
                4
            ),

            # Käesoleva päeva automaatselt müüdud energia.
            "generator_energy_today_MWh": round(
                self.paeva_generaatori_energia,
                4
            ),

            # Kõige hiljutisema automaatmüügi andmed.
            "generator_last_sale": (
                self.viimane_automaatselt_muudud
            ),


            "initial_balance": self.algsumma,
            "asset_value": round(vara_vaartus, 2),
            "profit_percent": round(kasum, 1),
            "day_trades": self.paeva_tehinguid,
            "trade_points": dict(self.tehingupunktid),
            "day_profit": round(vara_vaartus - self.paeva_algvaartus, 2),
            "day_start_value": round(self.paeva_algvaartus, 2),
            'pending_order': (dict(self.ootel_korraldus) if self.ootel_korraldus is not None else None),

            "elapsed_seconds": round(self.mangitud_sekundid, 6),
            "speed": self.kiirus,
            "running": self.kaib,
            "day_finished": self.paev_labi,

            "event": self.viimane_sundmus
        }

    def hinnad_nahtavad(self):
        """Tagastab ainult serveri mängukella järgi avanenud hinnad."""

        with self.lukk:
            if not self.hinnad:
                raise ManguViga("Mäng pole alustatud.")

            self._uuenda_kell()

            teade = self.korralduse_teade
            self.korralduse_teade = None

            # Ajatemplid võib ette teada, kuid tulevased hinnad
            # jäävad peidetuks kuni vastava perioodi alguseni.
            return {
                "order_notice": teade,
                "date": self.paev,
                "total": len(self.hinnad),
                "index": self.indeks,
                "unit": "EUR/MWh",
                "state": self._seis(),
                "prices": [
                    {
                        "timestamp": hind["timestamp"],
                        "price": hind["price"] if i <= self.indeks else None
                    }
                    for i, hind in enumerate(self.hinnad)
                ]
            }

    def seis(self):
        """Tagastab olemasoleva mänguseisu seda lähtestamata."""

        with self.lukk:
            if not self.hinnad:
                return {"active": False}

            self._uuenda_kell()

            vastus = self._seis()

            if self.korralduse_teade is not None:
                vastus['order_notice'] = self.korralduse_teade
                self.korralduse_teade = None

            return vastus

    def _loe_taispaev(self, paev):
        """Laeb ja kontrollib ühe päeva kõik 96 hinnaperioodi."""

        hinnad = loe_paev(paev)
        algus, lopp = paeva_piirid(paev)

        oodatud = list(range(
            int(algus.timestamp()),
            int(lopp.timestamp()),
            900
        ))

        ajatemplid = [h["timestamp"] for h in hinnad]

        if len(oodatud) != 96 or ajatemplid != oodatud:
            raise ManguViga(
                "Päeva hinnad puuduvad või on mittetäielikud."
            )

        return hinnad

    def alusta(self, raskus="keskmine", paev=None):
        """Alustab ainult selle mängija jaoks uue mängu."""

        if (
            not isinstance(raskus, str)
            or raskus not in RASKUSASTMED
        ):
            raise ManguViga(
                "Lubatud raskusastmed: kerge, keskmine, raske."
            )

        if paev is None:
            amplituudid = paevade_amplituudid()

            if not amplituudid:
                raise ManguViga(
                    "Andmebaasis pole sobivaid hinnapäevi."
                )

            paev = vali_paev(RASKUSASTMED[raskus]["algus"], amplituudid)

        try:
            if (
                not isinstance(paev, str)
                or date.fromisoformat(paev).isoformat() != paev
            ):
                raise ValueError

        except ValueError:
            raise ManguViga("Vigane kuupäev.")

        hinnad = self._loe_taispaev(paev)

        with self.lukk:
            # Salvestame eelmise mängu viimase seisu.
            if self.game_id is not None:
                self._uuenda_kell()
                self._salvesta_ajalugu()

            # Loome andmebaasi uue mängu.
            self.game_id = loo_mang(
                self.player_id,
                self.algsumma
            )

            self.tegelik_manguaeg = 0.0
            self.paeva_algvaartus = self.algsumma
            # Lähtestame raha, aku ja hinnapunkti.
            self.paev = paev
            self.paevane_sundmus = planeeri_paevane_sundmus()
            self.viimane_sundmus = None
            self.raskus = raskus
            self.mangitud_paevad = [paev]
            self.hinnad = hinnad
            self.paevade_arv = 1
            self.paeva_tehinguid = 0
            self.tehingupunktid = {}
            self.indeks = 0
            self.raha = self.algsumma
            self.energia = 0
            self.aktiivne_aku = 'starter'
            self.omatud_akud = {'starter'}

            # Uue mängu alustamisel ei säili eelmise
            # mängu päikesepargid ega tuulikud.
            self.omatud_generaatorid = {}
            self.viimane_muudud_periood = -1
            self.generaatori_tulu = 0.0
            self.generaatori_energia = 0.0
            self.paeva_generaatori_tulu = 0.0
            self.paeva_generaatori_energia = 0.0
            self.viimane_automaatselt_muudud = None
            
            self.aku_maht = AKUD[self.aktiivne_aku]['maht']
            self.aku_voimsus = AKUD[self.aktiivne_aku]['võimsus']
            self.max_tehingu_maht = self.aku_voimsus * 0.25
            self.perioodi_tehingumaht = 0.0
            self.viimane_tehinguperiood = None
            self.ootel_korraldus = None
            self.korralduse_teade = None

            self.mangitud_sekundid = 0.0
            self.viimane_kell = None
            self.kaib = False
            self.paev_labi = False
            self.kiirus = 1.0

            return self._seis()

    def jatka(self):
        """Käivitab või jätkab serveripõhist mängukella."""

        with self.lukk:
            if not self.hinnad:
                raise ManguViga("Mäng pole alustatud.")

            self._uuenda_kell()

            if self.paev_labi:
                raise ManguViga(
                    "Päev on lõppenud. Alusta uut päeva."
                )

            if not self.kaib:
                self.viimane_kell = time.time()
                self.kaib = True

            return self._seis()

    def peata(self):
        """Peatab mängukella ja jätab hinna samaks."""

        with self.lukk:
            if not self.hinnad:
                return {"active": False}

            # Arvestame enne peatamist möödunud aja sisse.
            self._uuenda_kell()

            self.kaib = False
            self.viimane_kell = None

            return self._seis()

    def muuda_kiirust(self, kiirus):
        """Muudab mängukiirust ilma senist mänguaega kaotamata."""

        if (
            type(kiirus) not in (float, int)
            or kiirus not in LUBATUD_KIIRUSED
        ):
            raise ManguViga(
                "Lubatud kiirused: 0.5, 1, 2, 5."
            )

        with self.lukk:
            if not self.hinnad:
                raise ManguViga("Mäng pole alustatud.")

            # Arvestame senise aja veel vana kiirusega.
            self._uuenda_kell()

            self.kiirus = float(kiirus)

            return self._seis()

    def uus_paev(self):
        """Alustab järgmise päeva, säilitades raha ja aku."""

        with self.lukk:
            if not self.hinnad:
                raise ManguViga("Mäng pole alustatud.")

            self._uuenda_kell()

            if not self.paev_labi:
                raise ManguViga(
                    "Praegune päev pole veel lõppenud."
                )

            amplituudid = paevade_amplituudid()

            if not amplituudid:
                raise ManguViga(
                    "Järgmist hinnapäeva ei leitud."
                )

            uus_paev = vali_paev(
                RASKUSASTMED[self.raskus]["mang"],
                amplituudid,
                self.mangitud_paevad,
                self.paev
            )

            uued_hinnad = self._loe_taispaev(uus_paev)

            self._salvesta_ajalugu()

            # Uue päeva võrdluspunkt on eelmise päeva lõppväärtus.
            self.paeva_algvaartus = self._seis()["asset_value"]

            # Vahetame päeva ja alustame indeksist 0.
            self.paev = uus_paev
            self.paevane_sundmus = planeeri_paevane_sundmus()
            self.viimane_sundmus = None
            self.mangitud_paevad.append(uus_paev)
            self.hinnad = uued_hinnad
            self.indeks = 0
            self.paevade_arv += 1
            self.paeva_tehinguid = 0
            self.tehingupunktid = {}

            # Uuel päeval alustame elektri müügi arvestamist
            # uuesti 0. hinnaperioodist.
            self.viimane_muudud_periood = -1

            # Lähtestame ainult uue päeva näitajad.
            self.paeva_generaatori_tulu = 0.0
            self.paeva_generaatori_energia = 0.0
            self.viimane_automaatselt_muudud = None


            self.mangitud_sekundid = 0.0
            self.viimane_kell = None
            self.kaib = False
            self.paev_labi = False

            return self._seis()



    def tehing(self, tegevus, kogus):
        """Loob ostu- või müügikorralduse, mida täidetakse mitme perioodi jooksul."""

        if tegevus not in ('buy', 'sell'):
            raise ManguViga("Tundmatu tehing.")

        if (type(kogus) not in (int, float)) or not math.isfinite(kogus) or kogus <= 0 or kogus % 0.5 != 0:

            raise ManguViga("Vigane elektrikogus.")

        with self.lukk:
            if not self.hinnad:
                raise ManguViga("Mäng pole alustatud.")

            self._uuenda_kell()

            if self.paev_labi:
                raise ManguViga(
                    "Päev on lõppenud."
                )

            # Uut korraldust ei saa luua, kuni eelmine on täitmata.
            if self.ootel_korraldus is not None:
                raise ManguViga("Eelmine korraldus on juba olemas.")

            self.korralduse_teade = None

            if kogus > self.aku_maht:
                raise ManguViga("Kogus ületab aku mahutavuse.")

            if tegevus == 'buy':
                if self.energia + kogus > self.aku_maht:
                    raise ManguViga("Akus pole piisavalt ruumi.")
            else:
                if self.energia < kogus:
                    raise ManguViga("Akus pole piisavalt elektrit.")

            self.ootel_korraldus = {
                'tegevus': tegevus,
                'kogus_kokku': kogus,
                'kogus_alles': kogus
            }

            try:
                self._taida_ootel_korraldus(anna_viga=True)
            except Exception:
                self.ootel_korraldus = None
                raise
            self.paeva_tehinguid += 1

            alles = (self.ootel_korraldus['kogus_alles']
                if self.ootel_korraldus is not None
                else 0.0
            )

            vastus = self._seis()

            if alles > 0:
                vastus['message'] = (
                    f'Korraldus {kogus} MWh vastu võetud,'
                    f' {alles} MWh ootel.'
                )
            else:
                vastus['message'] = f'Korraldus {kogus} MWh täidetud.'

            return vastus

    def tuhista_korraldus(self):
        with self.lukk:
            if not self.hinnad:
                raise ManguViga("Mäng pole alustatud.")

            self._uuenda_kell()

            if self.ootel_korraldus is None:
                raise ManguViga("Ootel korraldust pole.")

            alles = self.ootel_korraldus['kogus_alles']
            self.ootel_korraldus = None

            vastus = self._seis()
            vastus['message'] = f'Korraldus peatatud, {alles} MWh jäi täitmata.'

            return vastus
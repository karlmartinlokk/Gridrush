import random

# Gridrushi juhuslikud sündmused.
# Igal sündmusel on nimi, kirjeldus ja mõju mängule.

SUNDMUSE_TOENAOSUS = 0.4

SUNDMUSED = [
    {
        "id": "auvere",
        "nimi": "Auvere töötas tervelt 60 minutit!",
        "kirjeldus": "Auvere elektrijaam läks jälle rikki. Elektrihinnad tõusevad!",
        "tyyp": "hind",
        "vaartus": 1.5,
        "kestus": 4
    },
    {
        "id": "paks_napp",
        "nimi": "Paks näpp Excelis!",
        "kirjeldus": "Kaupleja tegi vea ja elektrihind kukkus -500 euroni!",
        "tyyp": "kindel_hind",
        "vaartus": -500,
        "kestus": 3
    },
    {
        "id": "estlink",
        "nimi": "Ankur läks lohisema!",
        "kirjeldus": "EstLinki merekaabel sai kahjustada. Elektrihinnad tõusevad!",
        "tyyp": "hind",
        "vaartus": 1.3,
        "kestus": 8
    },
    {
        "id": "paikese_uputus",
        "nimi": "Ilus suveilm ajab päikesemehed nutma!",
        "kirjeldus": "Päikeseelektrit on liiga palju. Elektrihinnad langevad!",
        "tyyp": "hind",
        "vaartus": 0.3,
        "kestus": 8
    },
    {
        "id": "kass",
        "nimi": "Kass Kassisaba alajaamas!",
        "kirjeldus": "Kass põhjustas lühise ja remont läks kalliks.",
        "tyyp": "raha",
        "vaartus": -0.075,
        "kestus": 0
    },
    {
        "id": "vargus",
        "nimi": "Naaber varastab alajaamast!",
        "kirjeldus": "Elektrivarguse tõttu kaotasid osa oma rahast.",
        "tyyp": "raha",
        "vaartus": -0.10,
        "kestus": 0
    },
    {
        "id": "kivimuuk",
        "nimi": "Salvestit veel pole, aga müüme auku!",
        "kirjeldus": "Müüsid ehitusest üle jäänud killustikku ja teenisid lisaraha!",
        "tyyp": "raha",
        "vaartus": 0.15,
        "kestus": 0
    },
    {
        "id": "alltoovotja",
        "nimi": "Alltöövõtja kadus koos garantiiga!",
        "kirjeldus": "Peale halba ehitustööd tuli maksta suur remondikulu.",
        "tyyp": "raha",
        "vaartus": -0.20,
        "kestus": 0
    }
]

def vali_sundmus():
    """Valib juhusliku sündmuse."""
    return random.choice(SUNDMUSED)


def planeeri_paevane_sundmus():
    """Planeerib juhusliku sündmuse päeva jooksul."""

    if random.random() >= SUNDMUSE_TOENAOSUS:
        return None

    return {
        "periood": random.randint(1, 95),
        "sundmus": vali_sundmus()
    }


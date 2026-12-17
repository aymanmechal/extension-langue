"""F09, quiz : le popup et la page du quiz, dans un vrai Chromium.

Fiche : docs/features/F09-quiz.md
"""

import pytest
from playwright.sync_api import expect

MOTS = {"walnut": "noix", "kettle": "bouilloire", "squirrel": "écureuil", "pebble": "caillou"}


@pytest.fixture
def ana(inscrire, db):
    db.execute("TRUNCATE mots CASCADE")
    return inscrire("ana@exemple.fr")


def enregistrer(client, entetes, mots, langue="en"):
    for mot, traduction in mots.items():
        corps = {
            "langue": langue,
            "mot": mot,
            "statut": "a_apprendre",
            "traduction": traduction,
            "phrase": f"We have a {mot}.",
        }
        assert client.put("/mots", json=corps, headers=entetes).status_code == 200


@pytest.fixture
def popup(navigateur, ana):
    navigateur.connecter(ana)

    def _ouvrir():
        page = navigateur.contexte.new_page()
        base = navigateur.extension.url.removesuffix("fond/service-worker.js")
        page.goto(f"{base}popup/popup.html")
        expect(page.get_by_role("button", name="Apprendre cette page")).to_be_visible()
        return page

    return _ouvrir


@pytest.fixture
def ouvrir_quiz(navigateur, ana):
    navigateur.connecter(ana)

    def _ouvrir(langue="en"):
        page = navigateur.contexte.new_page()
        base = navigateur.extension.url.removesuffix("fond/service-worker.js")
        page.goto(f"{base}quiz/quiz.html?langue={langue}")
        return page

    return _ouvrir


def question(quiz, mots):
    """Le mot de la question affichée et sa bonne réponse, lus comme un joueur."""
    consigne = quiz.locator("#consigne")
    expect(consigne).not_to_be_empty()
    texte = consigne.inner_text()
    if texte.startswith("Écoute"):
        expect(quiz.locator("#invite")).to_be_hidden()
        quiz.evaluate(
            "() => { speechSynthesis.speak = (u) => { window.dits = [...(window.dits ?? []), u.text]; }; }"
        )
        quiz.get_by_role("button", name="Écouter").click()
        mot = quiz.evaluate("window.dits.at(-1)")
        return mot, mots[mot]
    invite = quiz.locator("#invite").inner_text()
    if texte.startswith("Quel est le mot"):
        mot = {t: m for m, t in mots.items()}[invite]
        return mot, mot
    return invite, mots[invite]


def choisir(quiz, texte):
    quiz.locator("#choix").get_by_role("button", name=texte, exact=True).click()


def test_ca10_jouer_depuis_le_popup_et_tout_reussir(popup, navigateur, client, ana, db):
    enregistrer(client, ana, MOTS)
    page = popup()

    with navigateur.contexte.expect_page() as nouvelle:
        page.get_by_role("button", name="Jouer", exact=True).click()
    quiz = nouvelle.value

    for numero in range(4):
        _, bonne = question(quiz, MOTS)
        choisir(quiz, bonne)
        expect(quiz.locator("#retour")).to_contain_text("Juste")
        expect(quiz.locator("#serie")).to_contain_text(str(numero + 1))
        quiz.locator("#suivant").click()

    fin = quiz.locator("#fin")
    expect(fin).to_contain_text("70 points")
    expect(fin).to_contain_text("Nouveau record !")
    assert db.execute("SELECT score, nb_questions FROM parties").fetchall() == [(70, 4)]
    assert db.execute("SELECT count(*) FROM revisions WHERE reussie").fetchone() == (4,)


def test_ca11_une_erreur_montre_la_bonne_reponse_et_le_mot_rate(ouvrir_quiz, client, ana, db):
    mots = MOTS | {"walnut": "<b>gras</b>"}
    enregistrer(client, ana, mots)
    corps = {"langue": "en", "mot": "pebble", "statut": "a_apprendre",
             "traduction": "caillou", "phrase": "<img src=x onerror=alert(1)>"}  # fmt: skip
    assert client.put("/mots", json=corps, headers=ana).status_code == 200
    quiz = ouvrir_quiz()

    rate, bonne = question(quiz, mots)
    mauvaise = next(t for t in quiz.locator("#choix button").all_inner_texts() if t != bonne)
    choisir(quiz, mauvaise)
    expect(quiz.locator("#retour")).to_contain_text("Raté")
    expect(quiz.locator("#retour")).to_contain_text(bonne)
    expect(quiz.locator("#serie")).to_contain_text("0")
    assert quiz.locator("main img, main b").count() == 0
    quiz.locator("#suivant").click()

    for _ in range(3):
        _, bonne = question(quiz, mots)
        choisir(quiz, bonne)
        assert quiz.locator("main img, main b").count() == 0
        quiz.locator("#suivant").click()

    fin = quiz.locator("#fin")
    expect(fin).to_contain_text("45 points")
    expect(quiz.locator("#rates")).to_contain_text(rate)
    expect(quiz.locator("#rates")).to_contain_text(mots[rate])
    assert quiz.locator("main img, main b").count() == 0
    assert db.execute("SELECT score FROM parties").fetchall() == [(45,)]


def test_moins_de_quatre_mots_le_quiz_le_dit(ouvrir_quiz, client, ana):
    enregistrer(client, ana, {"walnut": "noix"})

    quiz = ouvrir_quiz()

    expect(quiz.locator("body")).to_contain_text("Enregistre au moins 4 mots pour jouer")
    expect(quiz.locator("#choix")).to_be_hidden()


def test_des_mots_dans_les_deux_langues_un_bouton_par_langue(popup, client, ana):
    enregistrer(client, ana, MOTS)
    enregistrer(client, ana, {"perro": "chien"}, langue="es")

    page = popup()

    expect(page.get_by_role("button", name="Jouer en anglais")).to_be_visible()
    expect(page.get_by_role("button", name="Jouer en espagnol")).to_be_visible()
    expect(page.get_by_role("button", name="Jouer", exact=True)).to_be_hidden()

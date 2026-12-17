"""F05 : défauts relevés par le contrôle indépendant du 2026-12-17."""

from playwright.sync_api import expect

from tests.conftest import MOT_DE_PASSE
from tests.test_f05_popup import ana, apprendre, niveau_a1, nombre_de_mots, ouvrir  # noqa: F401

SURLIGNES = (
    "() => [...(CSS.highlights.get('mots-a-apprendre') ?? [])].map(String).sort().join()"
    " === 'lantern,walnut'"
)


def se_connecter_dans_le_popup(popup, email):
    popup.get_by_label("Email").fill(email)
    popup.get_by_label("Mot de passe").fill(MOT_DE_PASSE)
    popup.get_by_role("button", name="Se connecter", exact=True).click()
    expect(apprendre(popup)).to_be_visible()


def changer_de_compte(popup, email):
    popup.get_by_role("button", name="Se déconnecter").click()
    se_connecter_dans_le_popup(popup, email)


def test_un_autre_compte_ne_voit_pas_les_mots_ajoutes(ouvrir, niveau_a1, inscrire):  # noqa: F811
    inscrire("bob@exemple.fr")
    _, popup = ouvrir()
    apprendre(popup).click()
    expect(popup.locator("body")).to_contain_text("fr-walnut")

    changer_de_compte(popup, "bob@exemple.fr")

    expect(popup.locator("body")).not_to_contain_text("walnut")
    expect(popup.locator("body")).not_to_contain_text("ajouté")


def test_une_reponse_en_retard_n_apparait_pas_dans_un_autre_compte(
    ouvrir,  # noqa: F811
    niveau_a1,  # noqa: F811
    inscrire,
    claude,
):
    inscrire("bob@exemple.fr")
    claude.lenteurs = {"walnut": 1.5}
    _, popup = ouvrir()
    apprendre(popup).click()
    expect(popup.locator("body")).to_contain_text("en cours")

    changer_de_compte(popup, "bob@exemple.fr")
    popup.wait_for_timeout(2500)  # La réponse destinée à l'ancien compte est arrivée.

    expect(popup.locator("body")).not_to_contain_text("walnut")
    expect(popup.locator("body")).not_to_contain_text("ajouté")
    expect(apprendre(popup)).to_be_enabled()


def test_un_article_cache_n_est_pas_lu(ouvrir, niveau_a1, claude):  # noqa: F811
    _, popup = ouvrir(
        "<article hidden><p>We have a walnut.</p></article><p>The lantern is old.</p>"
    )

    apprendre(popup).click()

    expect(popup.locator("body")).to_contain_text("fr-lantern")
    assert "lantern" in claude.texte_recu()
    assert "walnut" not in claude.texte_recu()


def test_un_article_cache_seul_ne_donne_aucun_texte(ouvrir, niveau_a1, claude, db):  # noqa: F811
    _, popup = ouvrir("<article hidden><p>We have a walnut.</p></article>")

    apprendre(popup).click()

    expect(popup.get_by_role("alert")).to_contain_text("texte")
    assert claude.requetes == []
    assert nombre_de_mots(db) == 0


def test_un_mot_coupe_par_une_balise_est_surligne_entier(ouvrir, niveau_a1):  # noqa: F811
    article, popup = ouvrir("<p>We have a wal<strong>nut</strong>.</p><p>The lantern is old.</p>")

    apprendre(popup).click()

    expect(popup.locator("body")).to_contain_text("fr-walnut")
    article.wait_for_function(SURLIGNES)


def test_les_mots_hors_des_30_000_premiers_sont_tries_par_frequence(
    client,
    ana,  # noqa: F811
    niveau_a1,  # noqa: F811
    claude,
):
    # Aucun de ces mots n'a de rang : seule leur fréquence les départage.
    # « lyrebird » est le plus rare (Zipf 1,22), « dandelion » le plus fréquent (2,90).
    rares = "lyrebird marmoset gherkin tapir ocelot pangolin aardvark muskrat parsnip trowel"
    rares = rares.split() + ["dandelion"]
    frequents = [
        "kitchen", "garden", "bridge", "mountain", "island", "forest", "village", "window",
        "bottle", "hospital", "doctor", "teacher", "farmer", "soldier", "engine", "ticket",
        "dinner", "butter", "cheese", "chicken", "pocket", "shoulder", "finger", "mirror",
        "blanket", "candle", "hammer", "ladder", "basket",
    ]  # fmt: skip
    texte = " ".join(f"We have a {mot}." for mot in rares + frequents)
    claude.repond(
        {
            "traductions": [
                {"mot": m, "traduction": f"fr-{m}", "nom_propre": False} for m in rares + frequents
            ]
        }
    )
    corps = {"langue": "en", "url": "http://article.test/", "titre": "T", "texte": texte}

    r = client.post("/pages", json=corps, headers=ana)

    assert r.status_code == 200, r.text
    ajoutes = {a["mot"] for a in r.json()["ajoutes"]}
    assert ajoutes == set(frequents) | {"dandelion"}
    assert r.json()["restants"] == 10

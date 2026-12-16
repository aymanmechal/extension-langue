"""F03 : défaut trouvé par le contrôle indépendant du 2026-12-16.

Un script de la page ne doit ni traduire (l'appel est payant) ni enregistrer un mot.
"""

import pytest
from playwright.sync_api import expect


@pytest.fixture
def page(navigateur, inscrire, db):
    db.execute("TRUNCATE mots CASCADE")
    navigateur.connecter(inscrire("ana@exemple.fr"))
    return navigateur.ouvrir("<p>She left the <b id='mot'>bank</b>.</p>")


def test_un_double_clic_simule_par_la_page_est_ignore(page, claude):
    page.evaluate("""() => {
        const mot = document.querySelector("#mot");
        getSelection().selectAllChildren(mot);
        mot.dispatchEvent(new MouseEvent("dblclick", { bubbles: true, composed: true }));
    }""")

    page.wait_for_timeout(500)
    expect(page.get_by_role("dialog", name="Traduction")).to_have_count(0)
    assert claude.requetes == []


def test_un_clic_simule_par_la_page_n_enregistre_rien(page, db):
    page.dblclick("#mot")
    apprendre = page.get_by_role("button", name="Apprendre", exact=True)
    expect(apprendre).to_be_visible()

    apprendre.evaluate("bouton => bouton.click()")

    page.wait_for_timeout(500)
    assert db.execute("SELECT count(*) FROM mots").fetchone() == (0,)

"""F04 : défauts trouvés par le contrôle indépendant du 2026-12-16."""

import pytest

from tests.test_f04_surligner import (  # noqa: F401
    _aucun_mot,
    ana,
    analyser,
    analyses,
    attendre_surlignes,
    connecte,
    enregistrer,
)


@pytest.mark.parametrize(
    "rendre_modifiable",
    ["document.body.contentEditable = 'true'", "document.designMode = 'on'"],
)
def test_une_page_entierement_modifiable_n_est_pas_lue(connecte, analyses, rendre_modifiable):  # noqa: F811
    page = connecte.ouvrir("")
    page.evaluate(rendre_modifiable)
    page.click("html")

    page.keyboard.type("secretword run")

    page.wait_for_timeout(1200)
    assert page.evaluate("document.body.innerText.trim()") == "secretword run"
    assert analyses() == []


def test_un_echec_en_retard_n_annule_pas_le_surlignage(navigateur, connecte, client, ana):  # noqa: F811
    navigateur.extension.evaluate("""() => {
        self.vraiFetch = self.fetch;
        self.premiere = true;
        self.fetch = async (url, options) => {
            if (!String(url).endsWith("/analyses") || !self.premiere) {
                return self.vraiFetch(url, options);
            }
            self.premiere = false;
            await new Promise(suite => setTimeout(suite, 2000));
            throw new TypeError("API éteinte");
        };
    }""")
    try:
        page = connecte.ouvrir("<p>They <b id='mot'>run</b>.</p>")
        page.dblclick("#mot")
        page.get_by_role("button", name="Apprendre", exact=True).click()

        attendre_surlignes(page, ["run"])
    finally:
        navigateur.extension.evaluate("() => { self.fetch = self.vraiFetch; }")


@pytest.mark.parametrize("forme", ["", "'s"])
def test_une_forme_sans_mot_est_ignoree(client, ana, forme):  # noqa: F811
    enregistrer(client, ana, "run")

    r = analyser(client, ana, [forme, "run"])

    assert r.status_code == 200
    assert r.json() == {"a_apprendre": ["run"]}

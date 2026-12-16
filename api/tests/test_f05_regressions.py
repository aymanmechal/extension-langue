"""F05 : un brouillon n'est pas un article, même s'il remplit l'élément lu."""

import pytest
from playwright.sync_api import expect

from tests.test_f05_popup import ana, apprendre, niveau_a1, ouvrir  # noqa: F401


@pytest.mark.parametrize(
    "corps",
    [
        "<article contenteditable>We have a walnut.</article>",
        "<div contenteditable><article>We have a walnut.</article></div>",
    ],
)
def test_un_article_en_cours_d_ecriture_n_est_pas_envoye(ouvrir, niveau_a1, claude, corps):  # noqa: F811
    _, popup = ouvrir(corps)

    apprendre(popup).click()

    expect(popup.get_by_role("alert")).to_contain_text("texte")
    assert claude.requetes == []

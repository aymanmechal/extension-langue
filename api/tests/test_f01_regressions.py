"""F01 : défauts trouvés par le contrôle indépendant du 2026-12-16."""

from tests.conftest import MOT_DE_PASSE


def test_un_caractere_nul_est_une_entree_invalide(client, inscrire):
    # PostgreSQL ne sait pas stocker ce caractère : c'était une erreur 500.
    r = client.post("/connexion", json={"email": "a\0b", "mot_de_passe": MOT_DE_PASSE})
    assert r.status_code == 422

    entetes = inscrire("ana@exemple.fr")
    r = client.put("/niveaux/%00", json={"niveau": "B1"}, headers=entetes)
    assert r.status_code == 422

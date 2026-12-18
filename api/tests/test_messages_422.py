"""Messages des erreurs 422 des révisions et du quiz (contrôles F12 et F13, lot 4 du PLAN).

Fiches : docs/features/F06-reviser.md et docs/features/F09-quiz.md, section « Cas d'erreur ».
Avant, ces demandes recevaient seulement « La demande est invalide. ».
"""

import pytest

REPONSES = "Il faut de 1 à 10 réponses, chaque mot une seule fois."
MOT_ID = "Le mot est désigné par un nombre entier."
REUSSIE = "La réponse doit valoir vrai ou faux."


@pytest.fixture
def ana(inscrire):
    return inscrire("ana@exemple.fr")


@pytest.mark.parametrize(
    "corps",
    [
        {"reponses": [{"mot_id": 1, "reussie": True}, {"mot_id": 1, "reussie": False}]},
        {"reponses": []},
        {"reponses": [{"mot_id": i, "reussie": True} for i in range(1, 12)]},
        {},
    ],
)
def test_quiz_des_reponses_invalides_disent_pourquoi(client, ana, corps):
    r = client.post("/quiz/en/parties", json=corps, headers=ana)

    assert r.status_code == 422
    assert r.json()["detail"] == REPONSES


def test_quiz_une_reponse_sans_reussie_le_dit(client, ana):
    r = client.post("/quiz/en/parties", json={"reponses": [{"mot_id": 1}]}, headers=ana)

    assert r.status_code == 422
    assert r.json()["detail"] == REUSSIE


@pytest.mark.parametrize(
    ("corps", "message"),
    [
        ({"mot_id": 1}, REUSSIE),
        ({"mot_id": 1, "reussie": "peut-être"}, REUSSIE),
        ({"mot_id": "x", "reussie": True}, MOT_ID),
    ],
)
def test_revision_invalide_dit_pourquoi(client, ana, corps, message):
    r = client.post("/revisions", json=corps, headers=ana)

    assert r.status_code == 422
    assert r.json()["detail"] == message

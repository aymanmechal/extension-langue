"""F10 : tests de régression ajoutés après le contrôle indépendant.

Fiche : docs/features/F10-claude-cle-budget-vitesse.md
"""

import pytest


@pytest.mark.parametrize("valeur", [0.001, 0.004])
def test_budget_de_moins_d_un_centime_refuse(client, inscrire, valeur):
    entetes = inscrire("ana@exemple.fr")

    r = client.put("/claude/budget", json={"budget_usd": valeur}, headers=entetes)

    assert r.status_code == 422
    assert isinstance(r.json()["detail"], str)
    assert client.get("/claude/compte", headers=entetes).json()["budget_usd"] is None

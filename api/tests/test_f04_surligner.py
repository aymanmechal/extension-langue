"""F04, surligner mes mots : l'API, puis la page dans un vrai Chromium.

Fiche : docs/features/F04-surligner.md
"""

import pytest
from playwright.sync_api import expect


@pytest.fixture(autouse=True)
def _aucun_mot(db):
    db.execute("TRUNCATE mots CASCADE")


@pytest.fixture
def ana(inscrire):
    return inscrire("ana@exemple.fr")


def enregistrer(client, entetes, mot, statut="a_apprendre", langue="en"):
    corps = {"langue": langue, "mot": mot, "statut": statut, "traduction": "traduction"}
    assert client.put("/mots", json=corps, headers=entetes).status_code == 200


def analyser(client, entetes, formes, langue="en"):
    return client.post("/analyses", json={"langue": langue, "formes": formes}, headers=entetes)


# --- API ---


def test_ca1_toutes_les_formes_d_un_mot_sont_renvoyees(client, ana):
    enregistrer(client, ana, "run")

    r = analyser(client, ana, ["run", "Running", "cat"])

    assert r.status_code == 200
    assert sorted(r.json()["a_apprendre"]) == ["Running", "run"]


def test_ca2_un_mot_connu_n_est_pas_renvoye(client, ana):
    enregistrer(client, ana, "run", statut="connu")

    assert analyser(client, ana, ["run"]).json() == {"a_apprendre": []}


def test_ca3_les_mots_d_un_autre_ne_sont_pas_renvoyes(client, ana, inscrire):
    enregistrer(client, ana, "run")

    assert analyser(client, inscrire("bob@exemple.fr"), ["run"]).json() == {"a_apprendre": []}


def test_ca4_un_mot_espagnol_n_est_pas_renvoye_en_anglais(client, ana):
    enregistrer(client, ana, "casa", langue="es")

    assert analyser(client, ana, ["casa"], "en").json() == {"a_apprendre": []}
    assert analyser(client, ana, ["casas"], "es").json() == {"a_apprendre": ["casas"]}


@pytest.mark.parametrize("nombre, code", [(0, 422), (1, 200), (5000, 200), (5001, 422)])
def test_ca8_une_demande_contient_de_1_a_5000_formes(client, ana, nombre, code):
    assert analyser(client, ana, ["run"] * nombre).status_code == code


def test_langue_non_geree_ou_session_absente(client, ana):
    assert analyser(client, ana, ["run"], "de").status_code == 422
    assert analyser(client, {}, ["run"]).status_code == 401


def test_claude_n_est_pas_appele(client, claude, ana):
    enregistrer(client, ana, "run")
    analyser(client, ana, ["run"])

    assert claude.requetes == []


# --- Page ---


@pytest.fixture
def connecte(navigateur, ana):
    navigateur.connecter(ana)
    return navigateur


@pytest.fixture
def analyses(navigateur):
    """Corps des demandes d'analyse envoyées par l'extension."""
    navigateur.extension.evaluate("""() => {
        self.vraiFetch = self.fetch;
        self.analyses = [];
        self.fetch = (url, options) => {
            if (String(url).endsWith("/analyses")) self.analyses.push(options.body);
            return self.vraiFetch(url, options);
        };
    }""")
    yield lambda: navigateur.extension.evaluate("() => self.analyses")
    navigateur.extension.evaluate("() => { self.fetch = self.vraiFetch; }")


SURLIGNES = """() => [...(CSS.highlights.get("mots-a-apprendre") ?? [])]
    .map(plage => plage.toString()).sort()"""


def attendre_surlignes(page, attendus):
    page.wait_for_function(
        f"attendus => JSON.stringify(({SURLIGNES})()) === attendus",
        arg=page.evaluate("mots => JSON.stringify(mots.sort())", attendus),
    )


def test_les_mots_a_apprendre_sont_surlignes_a_l_ouverture(connecte, client, ana):
    enregistrer(client, ana, "run")
    enregistrer(client, ana, "cat", statut="connu")

    page = connecte.ouvrir("<p>Running is fun.</p><ul><li>They run, the cat too.</li></ul>")

    attendre_surlignes(page, ["Running", "run"])


def test_ca5_enregistrer_un_mot_surligne_ses_formes_sans_recharger(connecte, claude):
    claude.repond({"traduction": "courir", "nature": "verbe"})
    page = connecte.ouvrir("<p>They <b id='mot'>run</b> here.</p><p>She is running.</p>")
    page.dblclick("#mot")
    bulle = page.get_by_role("dialog", name="Traduction")

    bulle.get_by_role("button", name="Apprendre", exact=True).click()
    attendre_surlignes(page, ["run", "running"])

    bulle.get_by_role("button", name="Je connais", exact=True).click()
    attendre_surlignes(page, [])


def test_ca6_le_html_de_la_page_ne_change_pas(connecte, client, ana):
    enregistrer(client, ana, "run")
    corps = '<p class="x">They <i>run</i> and run.</p>'

    page = connecte.ouvrir(corps)

    attendre_surlignes(page, ["run", "run"])
    assert page.evaluate("document.body.outerHTML") == f"<body>{corps}</body>"


def test_ca7_le_texte_ajoute_apres_le_chargement_est_surligne(connecte, client, ana):
    enregistrer(client, ana, "run")
    page = connecte.ouvrir("<p>They run.</p>")
    attendre_surlignes(page, ["run"])

    page.evaluate("document.body.insertAdjacentHTML('beforeend', '<p>She runs.</p>')")
    attendre_surlignes(page, ["run", "runs"])

    page.evaluate("document.querySelector('p').firstChild.data = 'They sleep.'")
    attendre_surlignes(page, ["runs"])


def test_les_changements_rapproches_sont_regroupes(connecte, client, ana, analyses):
    enregistrer(client, ana, "run")
    page = connecte.ouvrir("<p>They run.</p>")
    attendre_surlignes(page, ["run"])
    avant = len(analyses())

    page.evaluate("""async () => {
        for (let i = 0; i < 20; i++) {
            const mot = "word" + String.fromCharCode(97 + i);
            document.body.insertAdjacentHTML("beforeend", `<p>${mot} runs</p>`);
            await new Promise(suite => setTimeout(suite, 10));
        }
    }""")

    attendre_surlignes(page, ["run"] + ["runs"] * 20)
    assert len(analyses()) - avant <= 5


def test_zones_de_saisie_scripts_styles_et_code_sont_ignores(connecte, client, ana, analyses):
    enregistrer(client, ana, "run")

    page = connecte.ouvrir(
        "<p>They run.</p><div contenteditable>run draftword</div><textarea>run areaword</textarea>"
        "<pre>run preword</pre><code>run codeword</code>"
        "<script>var scriptword = 'run'</script><style>.styleword { color: red }</style>"
    )

    attendre_surlignes(page, ["run"])
    envoye = " ".join(analyses())
    for mot in ("draftword", "areaword", "preword", "codeword", "scriptword", "styleword"):
        assert mot not in envoye


def test_ni_phrase_ni_adresse_ne_sont_envoyees(connecte, client, ana, analyses):
    enregistrer(client, ana, "run")

    page = connecte.ouvrir("<p>They run, they run.</p>")

    attendre_surlignes(page, ["run", "run"])
    [corps] = analyses()
    assert corps.count('"run"') == 1
    assert "they run" not in corps.lower()
    assert "article.test" not in corps


def test_une_page_dans_une_autre_langue_n_envoie_rien(connecte, client, ana, analyses):
    enregistrer(client, ana, "run")

    page = connecte.ouvrir("<p>Le run du matin.</p>", langue="fr")

    page.wait_for_timeout(1000)
    assert analyses() == []
    assert page.evaluate(SURLIGNES) == []


def test_sans_connexion_la_page_reste_normale(navigateur):
    page = navigateur.ouvrir("<p>They run.</p>")

    page.wait_for_timeout(1000)
    assert page.evaluate(SURLIGNES) == []
    expect(page.get_by_role("dialog")).to_have_count(0)

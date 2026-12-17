"""Outils des tests à partir de F02 : un faux Claude et un vrai navigateur."""

import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

EXTENSION = Path(__file__).resolve().parent.parent / "extension"


class FauxClaude:
    """Imite l'API de Claude sur un port local et garde les requêtes reçues."""

    def __init__(self):
        self.reinitialiser()

    def reinitialiser(self):
        self.requetes = []
        self.entetes = []  # en-têtes de chaque requête, pour vérifier la clé utilisée
        self.lenteurs = {}  # texte présent dans la requête -> secondes d'attente
        self.repond({"traduction": "banque", "nature": "nom"})

    def repond(self, contenu, arret="end_turn"):
        """Réponse normale. `contenu` est un objet JSON, ou un texte brut."""
        texte = contenu if isinstance(contenu, str) else json.dumps(contenu)
        self.statut = 200
        self.corps = {
            "id": "msg_test",
            "type": "message",
            "role": "assistant",
            "model": "claude-opus-5-5",
            "content": [{"type": "text", "text": texte}] if texte else [],
            "stop_reason": arret,
            "stop_sequence": None,
            "usage": {"input_tokens": 1, "output_tokens": 1},
        }

    def tombe_en_panne(self, statut):
        self.statut = statut
        self.corps = {
            "type": "error",
            "error": {"type": "api_error", "message": "detail interne de Claude"},
        }

    def texte_recu(self):
        """Tout ce qui a été envoyé, pour vérifier ce qui sort de la machine."""
        return "\n".join(json.dumps(r, ensure_ascii=False) for r in self.requetes)


@pytest.fixture(scope="session", autouse=True)
def _serveur_claude():
    """Actif pour tous les tests : aucun ne peut joindre le vrai Claude, qui est payant."""
    faux = FauxClaude()

    class Reponse(BaseHTTPRequestHandler):
        def do_POST(self):
            requete = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            faux.requetes.append(requete)
            entetes = {k.lower(): v for k, v in self.headers.items()}
            # Le SDK 2.x envoie la clé dans « Authorization: Bearer » : la ranger sous x-api-key.
            cle = entetes.get("authorization", "").removeprefix("Bearer ")
            faux.entetes.append({"x-api-key": cle, **entetes})
            statut, corps = faux.statut, json.dumps(faux.corps).encode()
            recu = json.dumps(requete, ensure_ascii=False)
            time.sleep(max((s for t, s in faux.lenteurs.items() if t in recu), default=0))
            self.send_response(statut)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(corps)))
            self.end_headers()
            self.wfile.write(corps)

        def log_message(self, *_):
            pass

    serveur = ThreadingHTTPServer(("127.0.0.1", 0), Reponse)
    threading.Thread(target=serveur.serve_forever, daemon=True).start()
    os.environ["ANTHROPIC_BASE_URL"] = f"http://127.0.0.1:{serveur.server_port}"
    os.environ["ANTHROPIC_API_KEY"] = "cle-de-test"
    yield faux
    serveur.shutdown()


@pytest.fixture
def claude(_serveur_claude):
    _serveur_claude.reinitialiser()
    return _serveur_claude


@pytest.fixture(scope="session")
def _api_lancee():
    """L'API sur le port que l'extension appelle."""
    import uvicorn

    from app.main import app

    serveur = uvicorn.Server(uvicorn.Config(app, port=8000, log_level="warning"))
    fil = threading.Thread(target=serveur.run, daemon=True)
    fil.start()
    limite = time.time() + 10
    while not serveur.started:
        assert time.time() < limite and fil.is_alive(), "L'API ne démarre pas sur le port 8000"
        time.sleep(0.05)
    yield
    serveur.should_exit = True
    fil.join()


@pytest.fixture(scope="session")
def _chromium(_api_lancee, tmp_path_factory):
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        contexte = p.chromium.launch_persistent_context(
            tmp_path_factory.mktemp("profil"),
            channel="chromium",
            headless=True,
            args=[
                f"--disable-extensions-except={EXTENSION}",
                f"--load-extension={EXTENSION}",
                # Sans carte graphique (WSL, Docker), le dessin des pages se bloque au hasard sans cela.
                "--use-gl=disabled",
            ],
        )
        contexte.set_default_timeout(5000)
        yield contexte
        contexte.close()


class Navigateur:
    """Chromium avec la vraie extension."""

    def __init__(self, contexte):
        self.contexte = contexte
        self.extension = (
            contexte.service_workers[0]
            if contexte.service_workers
            else contexte.wait_for_event("serviceworker")
        )

    def connecter(self, entetes):
        jeton = entetes["Authorization"].removeprefix("Bearer ")
        self.extension.evaluate("jeton => chrome.storage.local.set({ jeton })", jeton)

    def ouvrir(self, corps, langue="en"):
        """Affiche une page web fictive contenant `corps`."""
        attribut = f' lang="{langue}"' if langue else ""
        html = f"<!doctype html><html{attribut}><title>Article</title><body>{corps}</body></html>"
        page = self.contexte.new_page()
        page.route(
            "http://article.test/**",
            lambda route: route.fulfill(body=html, content_type="text/html; charset=utf-8"),
        )
        page.goto("http://article.test/")
        return page


@pytest.fixture
def navigateur(_chromium, claude, db):
    n = Navigateur(_chromium)
    n.extension.evaluate("chrome.storage.local.clear()")
    yield n
    for page in _chromium.pages[1:]:
        page.close()

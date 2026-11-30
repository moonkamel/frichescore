"""Mot de passe oublié, invitation, lien envoyé par l'administrateur, règles de mot de passe."""
import os
import re
import tempfile

os.environ.setdefault("FRICHESCORE_DB", os.path.join(tempfile.mkdtemp(), "p.db"))

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import auth, courriel, db, tenant  # noqa: E402
from app.main import app  # noqa: E402

PW = "Velo-Rouge-Solide-2026"
NOUVEAU = "Trois-Friches-Lens-2027"


@pytest.fixture
def env(monkeypatch):
    monkeypatch.setenv("FRICHESCORE_AUTH", "1")
    monkeypatch.setenv("FRICHESCORE_COOKIE_SECURE", "0")
    monkeypatch.setenv("FRICHESCORE_SMTP_HOTE", "memoire")
    monkeypatch.setenv("FRICHESCORE_URL", "https://app.exemple.fr")
    auth._ECHECS.clear()
    courriel.ENVOYES.clear()
    with TestClient(app):
        pass
    if not db.org_get("org-p"):
        db.org_create("org-p", "Organisme P")
    db.org_update("org-p", actif=1)
    for email, role in (("user@p.fr", "analyste"), ("admin@p.fr", "admin")):
        u = db.user_by_email(email)
        if u:
            db.user_update(u["id"], mdp=tenant.hash_password(PW), actif=1)
        else:
            db.user_create(email, None, "org-p", role, tenant.hash_password(PW))
    with db.conn() as c:
        c.execute("DELETE FROM jetons")
    yield
    with db.conn() as c:
        c.execute("DELETE FROM sessions")
        c.execute("DELETE FROM utilisateurs WHERE email LIKE 'nouveau%'")


def _lien(msg) -> str:
    txt = msg.get_body(("plain",)).get_content()
    return re.search(r"https://app\.exemple\.fr/(?:reinitialiser|bienvenue)#jeton=[\w-]+", txt).group(0)


def _jeton(lien: str) -> str:
    return lien.split("#jeton=", 1)[1]


def login(email, pw=PW):
    c = TestClient(app)
    r = c.post("/api/auth/connexion", json={"email": email, "mot_de_passe": pw})
    return c, r


def test_mot_de_passe_oublie_parcours_complet(env):
    ancien, _ = login("user@p.fr")
    c = TestClient(app)
    r = c.post("/api/auth/mot-de-passe-oublie", json={"email": "USER@p.fr "})
    assert r.status_code == 200 and "Si un compte actif" in r.json()["message"]
    assert len(courriel.ENVOYES) == 1
    msg = courriel.ENVOYES[0]
    assert msg["To"] == "user@p.fr" and "Réinitialisation" in msg["Subject"]
    lien = _lien(msg)
    assert lien.startswith("https://app.exemple.fr/reinitialiser#jeton=")  # jeton dans le fragment, jamais envoyé au serveur
    tok = _jeton(lien)
    info = c.post("/api/auth/jeton", json={"jeton": tok}).json()
    assert info["email"] == "user@p.fr" and info["type"] == "reinitialisation"
    # règles appliquées, jeton non consommé par un essai refusé
    assert c.post("/api/auth/reinitialiser", json={"jeton": tok, "mot_de_passe": "court"}).status_code == 422
    r = c.post("/api/auth/reinitialiser", json={"jeton": tok, "mot_de_passe": NOUVEAU})
    assert r.status_code == 200 and r.json()["utilisateur"]["email"] == "user@p.fr"
    assert c.get("/api/auth/moi").status_code == 200  # connecté directement
    assert ancien.get("/api/auth/moi").status_code == 401  # les autres sessions sont fermées
    assert "modifié" in courriel.ENVOYES[-1]["Subject"]  # confirmation envoyée
    # usage unique
    assert c.post("/api/auth/reinitialiser", json={"jeton": tok, "mot_de_passe": NOUVEAU + "x"}).status_code == 410
    assert login("user@p.fr", PW)[1].status_code == 401
    assert login("user@p.fr", NOUVEAU)[1].status_code == 200


def test_reponse_identique_pour_une_adresse_inconnue(env):
    c = TestClient(app)
    a = c.post("/api/auth/mot-de-passe-oublie", json={"email": "inconnu@p.fr"})
    b = c.post("/api/auth/mot-de-passe-oublie", json={"email": "user@p.fr"})
    assert a.status_code == b.status_code == 200 and a.json() == b.json()
    assert [m["To"] for m in courriel.ENVOYES] == ["user@p.fr"]


def test_compte_desactive_ou_organisme_suspendu_ne_recoit_rien(env):
    c = TestClient(app)
    db.org_update("org-p", actif=0)
    c.post("/api/auth/mot-de-passe-oublie", json={"email": "user@p.fr"})
    db.org_update("org-p", actif=1)
    u = db.user_by_email("user@p.fr")
    db.user_update(u["id"], actif=0)
    c.post("/api/auth/mot-de-passe-oublie", json={"email": "user@p.fr"})
    assert courriel.ENVOYES == []


def test_limites_de_frequence(env):
    c = TestClient(app)
    for _ in range(3):
        c.post("/api/auth/mot-de-passe-oublie", json={"email": "user@p.fr"})
    r = c.post("/api/auth/mot-de-passe-oublie", json={"email": "user@p.fr"})
    assert r.status_code == 200  # silencieux : ne révèle rien
    assert len(courriel.ENVOYES) == 3  # au plus 3 courriels par heure et par adresse
    c.post("/api/auth/mot-de-passe-oublie", json={"email": "x@p.fr"})
    assert c.post("/api/auth/mot-de-passe-oublie", json={"email": "y@p.fr"}).status_code == 429  # 5 demandes / IP


def test_nouveau_lien_annule_le_precedent_et_expiration(env):
    c = TestClient(app)
    c.post("/api/auth/mot-de-passe-oublie", json={"email": "user@p.fr"})
    c.post("/api/auth/mot-de-passe-oublie", json={"email": "user@p.fr"})
    t1, t2 = (_jeton(_lien(m)) for m in courriel.ENVOYES)
    assert c.post("/api/auth/jeton", json={"jeton": t1}).status_code == 410
    assert c.post("/api/auth/jeton", json={"jeton": t2}).status_code == 200
    with db.conn() as cx:
        cx.execute("UPDATE jetons SET expire_le = '2000-01-01T00:00:00'")
    assert c.post("/api/auth/jeton", json={"jeton": t2}).status_code == 410
    assert c.post("/api/auth/jeton", json={"jeton": "n'importe-quoi"}).status_code == 410


def test_invitation_par_l_administrateur(env):
    adm, _ = login("admin@p.fr")
    r = adm.post("/api/comptes", json={"email": "nouveau@p.fr", "nom": "Claire", "role": "analyste"}).json()
    assert r["invitation"]["envoye"] is True and r["invitation"]["lien"] is None
    msg = courriel.ENVOYES[-1]
    assert msg["To"] == "nouveau@p.fr" and "/bienvenue#jeton=" in _lien(msg)
    # tant que l'invitation n'est pas acceptée, aucun mot de passe ne permet d'entrer
    assert login("nouveau@p.fr", PW)[1].status_code == 401
    c = TestClient(app)
    tok = _jeton(_lien(msg))
    assert c.post("/api/auth/jeton", json={"jeton": tok}).json()["type"] == "invitation"
    assert c.post("/api/auth/reinitialiser", json={"jeton": tok, "mot_de_passe": NOUVEAU}).status_code == 200
    assert login("nouveau@p.fr", NOUVEAU)[1].status_code == 200


def test_lien_envoye_par_l_administrateur_sans_smtp(env, monkeypatch):
    monkeypatch.delenv("FRICHESCORE_SMTP_HOTE")
    adm, _ = login("admin@p.fr")
    uid = db.user_by_email("user@p.fr")["id"]
    r = adm.post(f"/api/comptes/{uid}/lien").json()
    assert r["envoye"] is False and r["lien"].startswith("https://app.exemple.fr/")
    assert courriel.ENVOYES == []
    # un analyste ne peut pas en demander, et un administrateur ne voit pas les comptes d'un autre organisme
    ana, _ = login("user@p.fr")
    assert ana.post(f"/api/comptes/{uid}/lien").status_code == 403
    if not db.org_get("org-q"):
        db.org_create("org-q", "Q")
    if not db.user_by_email("adminq@q.fr"):
        db.user_create("adminq@q.fr", None, "org-q", "admin", tenant.hash_password(PW))
    autre, _ = login("adminq@q.fr")
    assert autre.post(f"/api/comptes/{uid}/lien").status_code == 404


def test_lien_jamais_fabrique_a_partir_de_l_en_tete_host(env, monkeypatch):
    monkeypatch.delenv("FRICHESCORE_URL")
    monkeypatch.delenv("FRICHESCORE_SITE_URL", raising=False)
    c = TestClient(app)
    c.post("/api/auth/mot-de-passe-oublie", json={"email": "user@p.fr"}, headers={"Host": "pirate.example"})
    assert courriel.ENVOYES == []  # sans adresse publique configurée, aucun courriel avec un lien n'est envoyé


def test_regles_de_mot_de_passe():
    assert tenant.password_problem("Motdepasse-2026-Solide")  # trop courant
    assert tenant.password_problem("Aaaaaaaaaaa1")  # trop répétitif
    assert tenant.password_problem("Claire.Dupont-2026", "claire.dupont@epf.fr")  # reprend l'adresse
    assert tenant.password_problem("A1" + "b" * 130)  # trop long
    assert tenant.password_problem(NOUVEAU) is None


def test_pages_de_lien_non_indexees(env):
    c = TestClient(app)
    for p in ("/reinitialiser", "/bienvenue"):
        r = c.get(p)
        assert r.status_code == 200 and r.headers["x-robots-tag"] == "noindex"
        assert r.headers["referrer-policy"] == "no-referrer"
    assert "Disallow: /reinitialiser" in c.get("/robots.txt").text

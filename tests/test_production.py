"""Exigences de mise en ligne : en-têtes de sécurité, erreurs non divulguées, santé, origine, taille des requêtes."""
import os
import tempfile

os.environ.setdefault("FRICHESCORE_DB", os.path.join(tempfile.mkdtemp(), "prod.db"))

from fastapi.testclient import TestClient  # noqa: E402

from app import main  # noqa: E402
from app.main import app  # noqa: E402


def test_entetes_de_securite_partout(monkeypatch):
    monkeypatch.setenv("FRICHESCORE_AUTH", "1")
    monkeypatch.setenv("FRICHESCORE_COOKIE_SECURE", "1")
    with TestClient(app) as c:
        for path in ("/", "/app", "/api/scores"):
            r = c.get(path) if path != "/api/scores" else c.post(path, json={})
            h = r.headers
            assert h["x-content-type-options"] == "nosniff" and h["x-frame-options"] == "DENY"
            assert "frame-ancestors 'none'" in h["content-security-policy"] and "strict-transport-security" in h
        assert c.post("/api/scores", json={}).status_code == 401  # 401 avec en-têtes de sécurité (vérifié ci-dessus)
        assert c.post("/api/scores", json={}).headers["cache-control"] == "no-store"


def test_sante_ouverte(monkeypatch):
    monkeypatch.setenv("FRICHESCORE_AUTH", "1")
    with TestClient(app) as c:
        r = c.get("/api/sante").json()
        assert r["ok"] and r["mode"] == "en_ligne"


def test_erreur_sans_detail_en_ligne(monkeypatch):
    @app.get("/api/_test_boom")
    def boom():
        raise RuntimeError("secret interne")
    from app import auth
    monkeypatch.setattr(auth, "OUVERT", auth.OUVERT | {("GET", "/api/_test_boom")})
    with TestClient(app, raise_server_exceptions=False) as c:
        assert "secret interne" in c.get("/api/_test_boom").json()["detail"]  # local : détail utile
        monkeypatch.setenv("FRICHESCORE_AUTH", "1")
        d = c.get("/api/_test_boom").json()["detail"]
        assert "secret" not in d and "référence" in d


def test_origine_et_taille(monkeypatch):
    monkeypatch.setenv("FRICHESCORE_AUTH", "1")
    with TestClient(app) as c:
        r = c.post("/api/auth/connexion", json={"email": "x@y.fr", "mot_de_passe": "x"}, headers={"Origin": "https://pirate.example"})
        assert r.status_code == 403
        r = c.post("/api/contact", content=b"x", headers={"Content-Length": str(main.MAX_BODY + 1), "Content-Type": "application/json"})
        assert r.status_code == 413


def test_sauvegarde_et_rotation(monkeypatch, tmp_path):
    import sqlite3
    from app import db, sauvegarde
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "base.db")
    db.init()
    monkeypatch.setenv("FRICHESCORE_SAUVEGARDES", "2")
    import time
    for i in range(3):
        p = sauvegarde.sauvegarder()
        time.sleep(1.05)
    files = sauvegarde.liste()
    assert len(files) == 2
    con = sqlite3.connect(sauvegarde.dossier() / files[0]["fichier"])
    assert con.execute("SELECT count(*) FROM sqlite_master WHERE name='friches'").fetchone()[0] == 1

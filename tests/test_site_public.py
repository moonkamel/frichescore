"""Page de présentation publique, référencement et demandes de démonstration."""
import os
import tempfile

os.environ.setdefault("FRICHESCORE_DB", os.path.join(tempfile.mkdtemp(), "p.db"))

from fastapi.testclient import TestClient  # noqa: E402

from app import db, main  # noqa: E402
from app.main import app  # noqa: E402


def test_local_vs_en_ligne(monkeypatch):
    with TestClient(app) as c:
        assert 'id="tabs"' in c.get("/").text  # local : l'application
        p = c.get("/presentation")
        assert p.status_code == 200 and "<h1" in p.text and "{{SITE_URL}}" not in p.text
        monkeypatch.setenv("FRICHESCORE_AUTH", "1")
        monkeypatch.setenv("FRICHESCORE_SITE_URL", "https://exemple.test")
        home = c.get("/").text
        assert "Sachez quelle friche" in home and 'rel="canonical" href="https://exemple.test/"' in home
        assert 'id="tabs"' in c.get("/app").text  # l'application, accessible sans session (écran de connexion)
        assert c.get("/site/assets/ecran-classement.webp").status_code == 200
        assert "Sitemap: https://exemple.test/sitemap.xml" in c.get("/robots.txt").text
        assert "<loc>https://exemple.test/</loc>" in c.get("/sitemap.xml").text
        assert c.get("/mentions-legales").status_code == 200


def test_formulaire_de_demo(monkeypatch):
    monkeypatch.setenv("FRICHESCORE_AUTH", "1")
    main._CONTACTS.clear()
    with TestClient(app) as c:
        ok = {"nom": "Camille", "email": "c@epf.fr", "organisme": "EPF", "profil": "Aménageur", "territoire": "59"}
        assert c.post("/api/contact", json=ok).status_code == 200  # ouvert sans connexion
        assert db.demande_list()[0]["email"] == "c@epf.fr"
        assert c.post("/api/contact", json={**ok, "email": "pas-une-adresse"}).status_code == 422
        n = len(db.demande_list())
        assert c.post("/api/contact", json={**ok, "site_web": "spam"}).status_code == 200 and len(db.demande_list()) == n
        for _ in range(5):
            c.post("/api/contact", json=ok)
        assert c.post("/api/contact", json=ok).status_code == 429
        assert c.get("/api/demandes").status_code == 401  # réservé à la plateforme


def test_guides():
    with TestClient(app) as c:
        idx = c.get("/guides")
        assert idx.status_code == 200 and "basias-basol-casias-sis" in idx.text
        for slug in ("basias-basol-casias-sis", "loi-zan-friches", "friche-industrielle", "cartofriches", "fonds-friches-fonds-vert"):
            r = c.get(f"/guides/{slug}")
            assert r.status_code == 200 and "<h1>" in r.text and '"@type": "FAQPage"' in r.text and "{{SITE_URL}}" not in r.text
            assert f"/guides/{slug}</loc>" in c.get("/sitemap.xml").text
        assert c.get("/guides/inexistant").status_code == 404
        assert c.get("/site/guides/guides.css").status_code == 200


def test_images_non_deformees():
    # les images portent width/height (pas de décalage au chargement) : la hauteur doit suivre la largeur
    html = (main.SITE / "index.html").read_text(encoding="utf-8")
    assert "img{max-width:100%;height:auto" in html


def test_vitrine_base_commune_seulement(monkeypatch):
    from app import service
    from app.scoring.record import Provenance
    service._VITRINE.update(t=0, data=None)
    with TestClient(app) as c:
        base = next(r for r in db.load_sites({"type": "departement", "values": ["59"]}).values())
        P = Provenance("Cartofriches", "2026-01-01", "eleve")
        for i in range(20):
            rec = base.copy(); rec.values.pop("_origine", None)
            rec.set("id", f"vit-{i}", P); rec.set("departement", "59", P); rec.set("lat", 50.6 + i * 0.01, P); rec.set("lon", 3.0 + i * 0.01, P)
            db.upsert_friche(rec, "cartofriches")
        prive = base.copy(); prive.values.pop("_origine", None); prive.set("id", "vit-prive", P); prive.set("departement", "59", P)
        prive.set("lat", 49.123, P); prive.set("lon", 2.456, P)
        db.upsert_friche(prive, "csv-client")  # friche d'un client : jamais dans la vitrine publique
        monkeypatch.setenv("FRICHESCORE_VITRINE", "59")
        monkeypatch.setenv("FRICHESCORE_AUTH", "1")
        v = c.get("/api/vitrine").json()  # accessible sans connexion
        assert v["reel"] and v["n"] >= 20 and "Nord" in v["territoire"]
        assert all(set(f) >= {"lon", "lat", "score"} for f in v["friches"])
        assert (49.123, 2.456) not in {(f["lat"], f["lon"]) for f in v["friches"]}
    db.delete_origin("cartofriches"); db.delete_origin("csv-client"); service._VITRINE.update(t=0, data=None)

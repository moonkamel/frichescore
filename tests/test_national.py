"""Couverture nationale : inventaire Cartofriches complet, rotation des sources sous budget de temps, garde-fous."""
import os
import tempfile
import time

os.environ.setdefault("FRICHESCORE_DB", os.path.join(tempfile.mkdtemp(), "n.db"))

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import db, maj, service  # noqa: E402
from app.ingest import connectors as K  # noqa: E402
from app.ingest import national  # noqa: E402
from app.main import app  # noqa: E402
from app.scoring import engine  # noqa: E402
from app.scoring.record import Provenance  # noqa: E402

ENTETE = "site_id;site_nom;comm_insee;comm_nom;site_surface;site_type;source_nom;x;y\n"


def _csv(tmp_path, lignes):
    p = tmp_path / "cartofriches.csv"
    p.write_text(ENTETE + "".join(lignes), encoding="utf-8")
    return p


@pytest.fixture
def base(monkeypatch):
    with TestClient(app):
        pass
    with db.conn() as c:
        c.execute("DELETE FROM friches WHERE origine = 'cartofriches'")
        c.execute("DELETE FROM maj_suivi")
    monkeypatch.setattr(national, "MIN_LIGNES", 1)
    yield
    with db.conn() as c:
        c.execute("DELETE FROM friches WHERE origine = 'cartofriches'")
        c.execute("DELETE FROM maj_suivi")


def test_projection_lambert93():
    lat, lon = national.lambert93_vers_wgs84(652469.02, 6862035.26)  # Notre-Dame de Paris
    assert abs(lat - 48.8566) < 1e-4 and abs(lon - 2.3522) < 1e-4
    assert national.position({"latitude": "-21.11", "longitude": "55.53"}) == (-21.11, 55.53)  # outre-mer accepté
    lat, lon = national.position({"geompoint": "POINT(3.0586 50.6329)"})
    assert (round(lat, 4), round(lon, 4)) == (50.6329, 3.0586)
    assert national.position({"x": "abc", "y": ""}) is None


def test_import_national_fusion_sans_perte(base, tmp_path, monkeypatch):
    # friche déjà connue et enrichie par Géorisques, et friche qui a disparu de l'inventaire
    p0 = _csv(tmp_path, ["1;Ancien nom;59350;Lille;5000;industrielle;BASIAS;704000;7059000\n",
                         "9;Disparue;59350;Lille;3000;industrielle;BASIAS;704100;7059100\n"])
    monkeypatch.setattr(national, "fichier", lambda refresh=False: (p0, {"titre": "export", "date": "2026-07-23"}))
    national.importer()
    db.update_friche_values("CF-1", {"basol": (True, Provenance("Géorisques — BASOL", "2026-11-30", "eleve"))})
    p1 = _csv(tmp_path, ["1;Usine Dupont;59350;Lille;5200;industrielle;BASIAS;704000;7059000\n",
                         "2;Nouvelle friche;97411;Saint-Denis;8000;commerciale;Observatoire;;\n"])
    monkeypatch.setattr(national, "fichier", lambda refresh=False: (p1, {"titre": "export", "date": "2026-10-01"}))
    rep = national.importer()
    assert rep["importees"] == 2 and rep["mises_a_jour"] == 1 and rep["nouvelles_ids"] == ["CF-2"]
    assert rep["millesime"] == "2026-10-01" and rep["nb_absentes"] == 1 and rep["absentes_de_cartofriches"][0]["id"] == "CF-9"
    assert rep["sans_position"] == 1
    f = db.friches_records(["CF-1"])["CF-1"]
    assert f.get("nom") == "Usine Dupont" and f.get("surface_m2") == 5200  # valeurs de l'inventaire rafraîchies
    assert f.get("basol") is True  # enrichissement Géorisques conservé
    assert abs(f.get("lat") - 50.628) < 0.01 and abs(f.get("lon") - 3.056) < 0.01  # Lambert 93 converti
    assert "CF-9" in db.friches_records(None, origine="cartofriches")  # signalée, jamais supprimée


def test_fichier_tronque_ne_touche_pas_la_base(base, tmp_path, monkeypatch):
    p = _csv(tmp_path, ["1;Seule;59350;Lille;5000;industrielle;BASIAS;704000;7059000\n"])
    monkeypatch.setattr(national, "fichier", lambda refresh=False: (p, {}))
    monkeypatch.setattr(national, "MIN_LIGNES", 1000)
    with pytest.raises(K.ConnectorError):
        national.importer()
    assert db.friches_records(None, origine="cartofriches") == {}


def test_rotation_sous_budget_et_reprise(base, tmp_path, monkeypatch):
    lignes = [f"{i};Friche {i};59350;Lille;5000;industrielle;BASIAS;{704000 + i};7059000\n" for i in range(1, 8)]
    p = _csv(tmp_path, lignes)
    monkeypatch.setattr(national, "fichier", lambda refresh=False: (p, {"date": "2026-10-01"}))
    vus = {"georisques": [], "sites": [], "communes": [], "dvf": []}
    monkeypatch.setattr(maj, "_lot_georisques", lambda ids: vus["georisques"].extend(ids) or [])
    monkeypatch.setattr(maj, "_lot_dvf", lambda cs: vus["dvf"].extend(cs) or [])
    monkeypatch.setattr(service, "enrich_sites", lambda ids, *a, **k: vus["sites"].extend(ids) or {"erreurs": []})
    monkeypatch.setattr(service, "enrich_communes", lambda cs, *a, **k: vus["communes"].extend(cs) or {"erreurs": []})
    monkeypatch.setattr(maj, "LOTS", {"georisques": 3, "sites": 3, "dvf": 3, "communes": 3})
    # budget épuisé d'entrée : rien n'est traité, tout est reporté (« en rotation », pas une erreur)
    res = maj._maj_nationale(maj.reglages(), None, time.time() - 1)
    assert vus["georisques"] == [] and res["rotation"]["georisques"]["restants"] == 7 and res["budget_atteint"]
    et = {e["cle"]: e for e in maj._etapes(res)}
    assert et["georisques"]["etat"] == "en_cours" and "en attente" in et["georisques"]["detail"]
    assert "7 friches dans l'inventaire national" in et["cartofriches"]["detail"]
    # budget suffisant : tout est traité, par lots, et mémorisé
    res = maj._maj_nationale(maj.reglages(), None, time.time() + 60)
    assert sorted(vus["georisques"]) == sorted(f"CF-{i}" for i in range(1, 8))
    assert res["rotation"]["georisques"] == {"traites": 7, "restants": 0, "total": 7, "frequence_jours": 7}
    assert "59350" in vus["dvf"] and "59350" in vus["communes"]
    # nuit suivante : rien n'est dû avant la fin du cycle
    for k in vus:
        vus[k].clear()
    res = maj._maj_nationale(maj.reglages(), None, time.time() + 60)
    assert vus["georisques"] == [] and res["rotation"]["georisques"]["traites"] == 0
    # une friche jamais traitée passe avant les plus anciennes
    with db.conn() as c:
        c.execute("UPDATE maj_suivi SET fait_le = '2020-01-01T00:00:00' WHERE cle = 'georisques:CF-3'")
        c.execute("DELETE FROM maj_suivi WHERE cle = 'georisques:CF-5'")
    assert maj._a_faire("georisques", [f"CF-{i}" for i in range(1, 8)], maj.maintenant()) == ["CF-5", "CF-3"]


def test_couverture_nationale_par_defaut_et_reglable():
    assert maj.reglages()["couverture"] == "nationale"
    r = maj.enregistrer({"couverture": "suivie"})
    assert r["couverture"] == "suivie"
    with pytest.raises(ValueError):
        maj.enregistrer({"couverture": "monde"})
    maj.enregistrer({"couverture": "nationale"})


def test_perimetre_trop_large(monkeypatch):
    monkeypatch.setattr(service, "PERIMETRE_MAX", 10)
    with TestClient(app) as c:
        r = c.post("/api/scores", json={"type": "tout"})
        assert r.status_code == 422 and r.json()["perimetre_trop_large"] is True
        assert "choisissez" in r.json()["detail"]
        sid = next(iter(db.friche_origins()))
        assert c.post("/api/scores", json={"type": "ids", "values": [sid]}).status_code == 200
        assert c.get("/api/meta").json()["perimetre_max"] == 10


def test_cache_d_evaluation_borne(monkeypatch):
    monkeypatch.setattr(engine, "_CACHE_MAX", 5)
    engine._CACHE.clear()
    for rec in list(db.load_sites({"type": "tout"}).values())[:12]:
        engine.evaluate_site(rec)
    assert len(engine._CACHE) <= 5

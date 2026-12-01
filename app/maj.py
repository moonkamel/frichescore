"""Mise à jour automatique (nocturne) et packs de données par département.

Deux façons de tenir la base à jour sans faire attendre les utilisateurs :
- mode « apis » : chaque nuit, le serveur réinterroge lui-même les API publiques (Cartofriches, Géorisques, DVF,
  indicateurs communaux et de site) pour les communes déjà suivies et les départements choisis ;
- mode « pack » : chaque nuit, il télécharge les packs départementaux publiés par un serveur FricheScore central
  (qui, lui, tourne en mode « apis » avec la publication des packs activée) et les importe en quelques secondes.

Un pack contient les friches réelles d'un ou plusieurs départements et les indicateurs des communes concernées.
Il ne contient jamais les données propres à un utilisateur : saisies terrain, portfolio, documents, notes IA.

Ligne de commande (serveur central, tâche planifiée du système) :
    python -m app.maj --departements 59 62 --publier
"""
from __future__ import annotations

import gzip
import json
import os
import re
import threading
import time
from datetime import datetime
from pathlib import Path

from . import db, tenant
from .jobs import running, start_job
from .scoring.record import Record

LIBELLE = "Mise à jour"
DEP_RE = re.compile(r"^(\d{2}|2A|2B|97\d)$")
PACK_FORMAT = "frichescore-pack"
PACK_VERSION = 1
MAX_PACK_BYTES = 300 * 1024 * 1024

HEURE = os.environ.get("FRICHESCORE_MAJ_HEURE", "02:00")  # heure de la mise à jour quotidienne (fuseau FRICHESCORE_FUSEAU)
# Couverture nationale : l'inventaire complet est relu chaque nuit, puis chaque source est rafraîchie à son rythme
# (au plus vite pour les nouvelles friches), dans un budget de temps ; ce qui reste est repris la nuit suivante.
FREQUENCE_JOURS = {"georisques": 7, "transports": 30, "ensoleillement": 90, "urbanisme": 30, "risques": 30,
                   "dvf": 30, "communes": 30}
for _k in FREQUENCE_JOURS:
    FREQUENCE_JOURS[_k] = int(os.environ.get(f"FRICHESCORE_FREQ_{_k.upper()}", FREQUENCE_JOURS[_k]))
DUREE_MAX_H = float(os.environ.get("FRICHESCORE_MAJ_DUREE_MAX", "5"))
# taille d'un lot entre deux vérifications du budget (et entre deux enregistrements de la progression)
LOTS = {"georisques": 60, "transports": 40, "ensoleillement": 200, "urbanisme": 40, "risques": 40, "dvf": 25,
        "communes": 60}
DEFAUT = {"actif": True, "heure": HEURE, "couverture": "nationale", "mode": "apis", "departements": [], "rafraichir_fichiers": True,
          "pack_url": "", "publier_packs": False, "signaux_bodacc": True}


# ------------------------------------------------------------------ réglages
def _tz():
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(os.environ.get("FRICHESCORE_FUSEAU", "Europe/Paris"))
    except Exception:  # noqa: BLE001 — base des fuseaux absente : heure locale du serveur
        return None


def maintenant() -> datetime:
    tz = _tz()
    return datetime.now(tz) if tz else datetime.now()


def norm_dep(d: str) -> str:
    d = str(d).strip().upper()
    return d.zfill(2) if d.isdigit() and len(d) == 1 else d


def reglages() -> dict:
    # la mise à jour quotidienne n'est pas désactivable : les données sont à jour à l'ouverture de l'outil
    return {**DEFAUT, **(db.setting_get("maj_auto") or {}), "actif": True, "heure": HEURE}


def enregistrer(data: dict) -> dict:
    r = reglages()
    erreurs = []
    if "actif" in data:
        r["actif"] = bool(data["actif"])
    if "heure" in data:
        if re.match(r"^([01]\d|2[0-3]):[0-5]\d$", str(data["heure"])):
            r["heure"] = data["heure"]
        else:
            erreurs.append("heure attendue au format HH:MM (ex. 03:00)")
    if "mode" in data:
        if data["mode"] in ("apis", "pack"):
            r["mode"] = data["mode"]
        else:
            erreurs.append("mode attendu : apis ou pack")
    if "departements" in data:
        deps = [norm_dep(x) for x in (data["departements"] or []) if str(x).strip()]
        bad = [x for x in deps if not DEP_RE.match(x)]
        if bad:
            erreurs.append(f"codes de département invalides : {', '.join(bad)}")
        else:
            r["departements"] = sorted(set(deps))
    if "pack_url" in data:
        u = str(data["pack_url"] or "").strip().rstrip("/")
        if u and not u.startswith(("http://", "https://")):
            erreurs.append("l'adresse du serveur de packs doit commencer par http:// ou https://")
        else:
            r["pack_url"] = u
    if "couverture" in data:
        if data["couverture"] in ("nationale", "suivie"):
            r["couverture"] = data["couverture"]
        else:
            erreurs.append("couverture attendue : nationale ou suivie")
    for k in ("rafraichir_fichiers", "publier_packs", "signaux_bodacc"):
        if k in data:
            r[k] = bool(data[k])
    if r["mode"] == "pack" and r["actif"] and not (r["pack_url"] and r["departements"]):
        erreurs.append("en mode pack, indiquez l'adresse du serveur et au moins un département")
    if erreurs:
        raise ValueError(" ; ".join(erreurs))
    db.setting_set("maj_auto", r)
    return r


def prochaine_execution(r: dict, now: datetime | None = None) -> str | None:
    if not r.get("actif"):
        return None
    from datetime import timedelta
    now = now or maintenant()
    h, m = map(int, r["heure"].split(":"))
    t = now.replace(hour=h, minute=m, second=0, microsecond=0)
    if t <= now or db.setting_get("maj_derniere_auto") == now.date().isoformat():
        t += timedelta(days=1)
    return t.isoformat(timespec="minutes")


def etat() -> dict:
    r = reglages()
    job = running(LIBELLE)
    return {"reglages": r, "prochaine": prochaine_execution(r), "en_cours": job["id"] if job else None,
            "journal": db.maj_list(), "packs_publies": packs_publies(), "fuseau": str(_tz() or "heure du serveur")}


# ------------------------------------------------------------------ étapes et fraîcheur
ETAPES = [  # (clé, libellé, mots qui rattachent un message d'erreur à l'étape)
    ("cartofriches", "Inventaire des friches (Cartofriches)", ("cartofriches", "département", "pack")),
    ("georisques", "Pollution des sols (Géorisques : BASOL, CASIAS, SIS, ICPE)", ("basol", "basias", "casias", "icpe", "sis",
                                                                                   "géorisques —", "georisques —")),
    ("dvf", "Prix et transactions (DVF)", ("dvf",)),
    ("communes", "Indicateurs communaux (INSEE, LOVAC, SITADEL, zonage, ENAF)",
     ("commune", "lovac", "sitadel", "zonage", "enaf", "api géo", "insee", "bpe", "data.gouv")),
    ("transports", "Gares et transports collectifs (SNCF, OpenStreetMap)", ("transports", "gare", "sncf", "overpass", "openstreetmap")),
    ("ensoleillement", "Ensoleillement (PVGIS)", ("pvgis", "ensoleillement")),
    ("urbanisme", "Urbanisme, espaces protégés, milieux humides (PLU, INPN)", ("urbanisme", "nature", "milieux humides",
                                                                            "zone humide", "gpu", "plu")),
    ("risques", "Risques naturels (Géorisques)", ("risques", "gaspar")),
    ("bodacc", "Signaux BODACC (entreprises propriétaires)", ("bodacc",)),
]


ORDRE_CLASSEMENT = ("risques", "transports", "ensoleillement", "urbanisme", "bodacc", "dvf", "georisques", "communes",
                    "cartofriches")


def _etapes(res: dict) -> list[dict]:
    erreurs = list(res.get("erreurs") or [])
    par = {k: [] for k, _, _ in ETAPES}
    autres = []
    mots_de = {k: mots for k, _, mots in ETAPES}
    for e in erreurs:
        low = e.lower()
        for k in ORDRE_CLASSEMENT:  # du plus spécifique au plus général (« risques de la commune » : risques)
            if k in mots_de and any(re.search(r"(?<!\w)" + re.escape(m), low) for m in mots_de[k]):
                par[k].append(e)
                break
        else:
            autres.append(e)
    out = []
    for k, lbl, _ in ETAPES:
        if k == "bodacc" and "bodacc" not in res:
            continue
        err = par[k]
        detail = ""
        rot = (res.get("rotation") or {}).get(k)
        if k == "cartofriches" and res.get("mode") == "national":
            detail = (f"{res.get('importees', 0):,} friches dans l'inventaire national".replace(",", " ")
                      + (f" (millésime {res['millesime']})" if res.get("millesime") else "")
                      + (f", {res['nb_nouvelles_inventaire']} nouvelle(s)" if res.get("nb_nouvelles_inventaire") else ""))
        elif k == "cartofriches":
            detail = (f"{res.get('communes_interrogees', res.get('communes', 0))} commune(s) interrogée(s), "
                      f"{res.get('importees', 0)} friche(s) à jour") if res.get("mode") != "pack" else \
                f"{len(res.get('packs') or {})} pack(s) importé(s)"
        elif rot:
            unite = "commune(s)" if k in ("communes", "dvf") else "friche(s)"
            detail = (f"{rot['traites']:,} {unite} rafraîchie(s) cette nuit".replace(",", " ")
                      + (f", {rot['restants']:,} en attente (reprise la nuit prochaine)".replace(",", " ") if rot["restants"]
                         else f", tout est à jour (cycle de {rot['frequence_jours']} jours)"))
        elif k == "bodacc":
            b = res["bodacc"]
            detail = f"{b.get('sirens', 0)} SIREN suivis, {b.get('nouveaux', 0)} nouvelle(s) annonce(s)"
        etat = "partiel" if err else "ok"
        if rot and rot["restants"] and not err:
            etat = "en_cours"  # rotation inachevée : ce n'est pas une erreur, la suite est planifiée
        out.append({"cle": k, "libelle": lbl, "etat": etat, "detail": detail,
                    "erreurs": err[:8], "nb_erreurs": len(err)})
    if autres:
        out.append({"cle": "autres", "libelle": "Autres messages", "etat": "partiel", "detail": "", "erreurs": autres[:8],
                    "nb_erreurs": len(autres)})
    return out


SOURCES = [  # (mot dans le libellé de provenance, famille affichée, rafraîchie chaque nuit)
    ("démo", "Données de démonstration", False), ("terrain", "Saisies terrain", False),
    ("hypothèse", "Hypothèses de contre-expertise", False), ("cartofriches", "Cartofriches (Cerema)", True),
    ("géorisques", "Géorisques", True), ("georisques", "Géorisques", True), ("dvf", "DVF (valeurs foncières)", True),
    ("lovac", "LOVAC (vacance)", True), ("sitadel", "SITADEL (permis)", True), ("zonage", "Zonage ABC", True),
    ("enaf", "Consommation d'espaces (Cerema)", True), ("consommation", "Consommation d'espaces (Cerema)", True),
    ("api géo", "API Géo (population, mairie)", True), ("bpe", "Équipements (BPE INSEE)", True),
    ("équipements", "Équipements (BPE INSEE)", True), ("gpu", "PLU (Géoportail de l'urbanisme)", True),
    ("urbanisme", "PLU (Géoportail de l'urbanisme)", True), ("sncf", "Gares (SNCF)", True),
    ("openstreetmap", "Transports (OpenStreetMap)", True), ("overpass", "Transports (OpenStreetMap)", True),
    ("pvgis", "Ensoleillement (PVGIS)", True), ("zones humides", "Zones humides", True),
    ("calcul", "Calculs dérivés", True), ("ia", "Extraction de documents (IA)", False),
]


def _famille(source: str) -> tuple[str, bool]:
    low = (source or "").lower()
    for mot, lbl, nuit in SOURCES:
        if mot in low:
            return lbl, nuit
    if low.startswith("import") or "csv" in low:
        return f"Import : {source.split(':', 1)[-1].strip() or 'CSV'}", False
    return (source or "Source non précisée")[:60], False


_FRAICHEUR_CACHE: dict = {}


def _age_heures(iso: str | None, now: datetime) -> float:
    if not iso:
        return float("inf")
    try:
        t = datetime.fromisoformat(iso)
    except ValueError:
        return float("inf")
    if t.tzinfo is None and now.tzinfo is not None:
        t = t.replace(tzinfo=now.tzinfo)
    elif t.tzinfo is not None and now.tzinfo is None:
        t = t.replace(tzinfo=None)
    return (now - t).total_seconds() / 3600


def fraicheur() -> dict:
    """Un seul endroit pour savoir si les données sont à jour : dernière mise à jour quotidienne (statut de chaque
    étape), prochaine exécution, dernière sauvegarde et date des données de chaque source du périmètre."""
    from . import sauvegarde
    r = reglages()
    job = running(LIBELLE)
    journal = db.maj_list(10)
    derniere = next((j for j in journal if j["fin"]), None)
    reussie = next((j for j in journal if j["fin"] and j["etat"] in ("termine", "termine_avec_erreurs")), None)
    cle = (tenant.org(), derniere["id"] if derniere else None, len(db.friche_origins()))
    sources = _FRAICHEUR_CACHE.get(cle)
    if sources is None:
        fam: dict[str, dict] = {}
        for rec in db.load_sites({"type": "tout"}).values():
            for k, p in rec.prov.items():
                if k.startswith("_"):
                    continue
                lbl, nuit = _famille(p.source)
                f = fam.setdefault(lbl, {"source": lbl, "valeurs": 0, "date_donnees": None, "quotidienne": nuit})
                f["valeurs"] += 1
                if p.date and (f["date_donnees"] is None or str(p.date) > f["date_donnees"]):
                    f["date_donnees"] = str(p.date)[:10]
        sources = sorted(fam.values(), key=lambda x: (not x["quotidienne"], -x["valeurs"]))
        _FRAICHEUR_CACHE.clear()
        _FRAICHEUR_CACHE[cle] = sources
    res = (derniere or {}).get("resume") or {}
    now = maintenant()
    statut = "jamais"
    if job:
        statut = "en_cours"
    elif derniere:
        statut = {"termine": "a_jour", "termine_avec_erreurs": "partiel"}.get(derniere["etat"], "echec")
        if _age_heures(reussie["fin"] if reussie else None, now) > 30:
            statut = "en_retard"  # aucune mise à jour réussie depuis plus d'une journée
    sauv = sauvegarde.liste()
    return {"statut": statut, "heure": HEURE, "fuseau": str(_tz() or "heure du serveur"),
            "prochaine": prochaine_execution(r), "en_cours": bool(job),
            "derniere": {"debut": derniere["debut"], "fin": derniere["fin"], "etat": derniere["etat"],
                         "declencheur": derniere["declencheur"], "duree_s": res.get("duree_s"),
                         "etapes": res.get("etapes") or _etapes(res),
                         "nb_nouvelles": res.get("nb_nouvelles", 0), "nb_scores_modifies": res.get("nb_scores_modifies", 0),
                         "signaux_nouveaux": res.get("signaux_nouveaux", 0)} if derniere else None,
            "derniere_reussie": reussie["fin"] if reussie else None,
            "sauvegarde": sauv[0] if sauv else None,
            "sources": sources[:16]}


# ------------------------------------------------------------------ instantané des scores
def _instantane() -> dict[str, dict]:
    from . import tenant
    with tenant.PARAMS.use(tenant.org()):
        return _instantane_()


def _instantane_() -> dict[str, dict]:
    from .service import _w
    from .scoring.stress import base_ranking
    sites = {k: v for k, v in db.load_sites({"type": "tout"}).items() if not str(v.get("_origine") or "").startswith("demo")}
    ranked = base_ranking(sites, None, _w(None, True), True)
    out = {sid: {"nom": sites[sid].get("nom"), "commune": sites[sid].get("commune"), "global": None} for sid in sites}
    for sid, x in ranked.items():
        out[sid].update(**{"global": round(x["g"]["global"], 1), "usage": x["usage"]})
    return out


def _ecarts(avant: dict, apres: dict, seuil: float = 2.0) -> dict:
    nouvelles = [{"id": k, "nom": v["nom"], "commune": v["commune"], "global": v["global"]} for k, v in apres.items() if k not in avant]
    modif = []
    for k, v in apres.items():
        a = avant.get(k)
        if a and a["global"] is not None and v["global"] is not None and abs(v["global"] - a["global"]) >= seuil:
            modif.append({"id": k, "nom": v["nom"], "commune": v["commune"], "avant": a["global"], "apres": v["global"],
                          "ecart": round(v["global"] - a["global"], 1)})
        elif a and (a["global"] is None) != (v["global"] is None):
            modif.append({"id": k, "nom": v["nom"], "commune": v["commune"], "avant": a["global"], "apres": v["global"],
                          "ecart": None})
    modif.sort(key=lambda x: -abs(x["ecart"] or 100))
    return {"nouvelles": nouvelles[:50], "nb_nouvelles": len(nouvelles), "scores_modifies": modif[:50],
            "nb_scores_modifies": len(modif)}


# ------------------------------------------------------------------ exécution
def executer(progress=None, declencheur: str = "manuel", reglages_: dict | None = None) -> dict:
    """Met la base à jour selon les réglages ; consigne le résultat dans le journal."""
    r = reglages_ or reglages()
    mid = db.maj_start(declencheur)
    t0 = time.time()
    try:
        from . import signaux as SG
        avant = _instantane()
        valeurs_avant = SG.valeurs(db.load_sites({"type": "tout"}))
        if r["mode"] == "pack":
            res = _maj_packs(r, progress)
        elif r.get("couverture", "nationale") == "nationale":
            res = _maj_nationale(r, progress, t0 + DUREE_MAX_H * 3600)
        else:
            res = _maj_apis(r, progress)
        sites_apres = db.load_sites({"type": "tout"})
        nouveaux = SG.enregistrer(SG.changements(valeurs_avant, SG.valeurs(sites_apres)))
        nouveaux += SG.absentes(res.get("absentes_de_cartofriches") or [])
        if r.get("signaux_bodacc", True):
            b = SG.scan_bodacc(sites_apres, progress)
            nouveaux += b["nouveaux"]
            res["bodacc"] = {k: b[k] for k in ("sirens", "annonces", "nouveaux")}
            res["erreurs"] = res.get("erreurs", []) + b["erreurs"]
            if tenant.org() is None:  # mise à jour nocturne : SIREN propriétaires saisis par chaque organisme
                for o in db.org_list():
                    if not o["actif"]:
                        continue
                    with tenant.as_org(o["id"]):
                        bp = SG.scan_bodacc(db.load_sites({"type": "tout"}), None, saisies_seulement=True)
                    nouveaux += bp["nouveaux"]
                    res["bodacc"]["sirens"] += bp["sirens"]
        res["signaux_nouveaux"] = nouveaux
        if r.get("publier_packs") and r["mode"] == "apis":
            if progress:
                progress("Publication des packs", 0, 1)
            res["packs_publies"] = publier_packs()
        res.update(_ecarts(avant, _instantane()))
        res["duree_s"] = round(time.time() - t0)
        res["etapes"] = _etapes(res)
        res["erreurs"] = res.get("erreurs", [])[:40]
        etat_ = "termine_avec_erreurs" if res["erreurs"] else "termine"
        db.maj_end(mid, etat_, res)
        return res
    except Exception as e:  # noqa: BLE001
        db.maj_end(mid, "erreur", {"erreurs": [f"{type(e).__name__} : {e}"], "duree_s": round(time.time() - t0)})
        raise


def _maj_apis(r: dict, progress) -> dict:
    from . import service
    from .ingest import territoire
    erreurs: list[str] = []
    codes = set(_communes_cartofriches())
    for dep in r["departements"]:
        if progress:
            progress(f"Liste des communes du département {dep}", 0, 1)
        try:
            codes |= set(territoire.communes_du_departement(dep))
        except Exception as e:  # noqa: BLE001
            erreurs.append(f"département {dep} : liste des communes indisponible ({getattr(e, 'message', e)})")
    autres = [sid for sid, o in db.friche_origins().items() if not o.startswith("demo") and o != "cartofriches"]
    if not codes and not autres:
        return {"mode": "apis", "communes": 0, "importees": 0, "erreurs": erreurs,
                "message": "Rien à mettre à jour : aucune friche réelle ni département suivi."}
    avant = {sid: (rec.get("code_insee"), rec.get("nom")) for sid, rec in db.load_sites({"type": "tout"}).items()
             if rec.get("_origine") == "cartofriches"}
    rep = service.ingest_cartofriches(sorted(codes), True, True, progress, True, True, max_codes=None,
                                      refresh=bool(r.get("rafraichir_fichiers")))
    # friches Cartofriches qui n'apparaissent plus dans une commune interrogée avec succès (signalées, pas supprimées)
    ok = set(rep.get("communes_interrogees", []))
    vues = set(rep.get("ids_importes", []))
    absentes = [{"id": sid, "nom": nom} for sid, (ci, nom) in sorted(avant.items()) if ci in ok and sid not in vues]
    if autres:  # friches importées par CSV : indicateurs de site et communaux rafraîchis
        rs = service.enrich_sites(autres, True, progress)
        erreurs += rs.get("erreurs", [])
        sites_autres = db.load_sites({"type": "ids", "values": autres})
        oc = sorted({x.get("code_insee") for x in sites_autres.values()} - {None} - codes)
        if oc:
            rc = service.enrich_communes(oc, progress, bool(r.get("rafraichir_fichiers")))
            erreurs += rc.get("erreurs", [])
    return {"mode": "apis", "communes": len(codes), "communes_interrogees": len(ok), "importees": rep["importees"],
            "absentes_de_cartofriches": absentes[:50], "nb_absentes": len(absentes),
            "erreurs": erreurs + rep["erreurs"]}


# ------------------------------------------------------------------ couverture nationale
def _a_faire(source: str, items: list[str], now_: datetime) -> list[str]:
    """Éléments à rafraîchir : jamais traités d'abord (nouvelles friches), puis du plus ancien au plus récent."""
    fait = db.suivi_get(source)
    lim = FREQUENCE_JOURS[source] * 86400
    jamais, vieux = [], []
    for x in items:
        d = fait.get(x)
        if d is None:
            jamais.append(x)
        else:
            try:
                age = (now_.replace(tzinfo=None) - datetime.fromisoformat(d)).total_seconds()
            except ValueError:
                age = lim + 1
            if age >= lim:
                vieux.append((d, x))
    return jamais + [x for _, x in sorted(vieux)]


def _lot_georisques(ids: list[str]) -> tuple[list[str], list[str]]:
    """Retourne (messages, friches rafraîchies) : une friche en échec n'est pas marquée, elle sera retentée."""
    from concurrent.futures import ThreadPoolExecutor
    from .ingest import connectors as K
    erreurs = []
    recs = db.friches_records(ids)

    def un(sid):
        rec = recs[sid]
        avant = {k: (rec.values.get(k), rec.prov[k].to_dict() if k in rec.prov else None) for k in rec.values}
        _, errs = K.enrich_georisques(rec)
        maj = {k: (rec.values[k], rec.prov[k]) for k in rec.prov
               if k in rec.values and avant.get(k) != (rec.values[k], rec.prov[k].to_dict())}
        if maj:
            db.update_friche_values(sid, maj)
        return [e if "orisques" in e else f"Géorisques — {e}" for e in errs]

    faits = []
    with ThreadPoolExecutor(max_workers=6) as ex:
        for sid, errs in zip(recs, ex.map(un, list(recs))):
            erreurs += [f"{sid} : {e}" for e in errs]
            if not errs:
                faits.append(sid)
    return erreurs, faits


def _lot_dvf(codes: list[str]) -> list[str]:
    from .ingest import connectors as K
    y, erreurs = datetime.now().year, []
    for code in codes:
        ind, errs = K.fetch_dvf(code, [y - 4, y - 3, y - 2, y - 1])
        erreurs += [f"{code} : DVF — {e}" for e in errs if "404" not in e or str(y - 1) not in e]
        if ind:
            existing = db.get_commune(code)
            rec = K.dvf_commune_record(code, ind)
            db.upsert_commune(code, existing.merged_with(rec) if existing else rec)
    return erreurs


def _maj_nationale(r: dict, progress, echeance: float) -> dict:
    """Toute la France : inventaire Cartofriches complet, puis rafraîchissement tournant de toutes les sources."""
    from . import service
    from .ingest import national
    res: dict = {"mode": "national", "erreurs": [], "rotation": {}}
    try:
        res.update({k: v for k, v in national.importer(progress).items()
                    if k != "erreurs"})
        res["nb_nouvelles_inventaire"] = len(res.pop("nouvelles_ids", []))
    except Exception as e:  # noqa: BLE001 — l'inventaire en cache et la rotation continuent
        res["erreurs"].append(f"Cartofriches — inventaire national indisponible ({getattr(e, 'message', None) or type(e).__name__}) : "
                              "les friches déjà connues restent à jour, nouvel essai la nuit prochaine")
    now_ = maintenant()
    communes_cf = _communes_cartofriches()
    origines = db.friche_origins()
    cf_ids = [sid for sid, o in origines.items() if o == "cartofriches"]
    reelles = [sid for sid, o in origines.items() if not str(o).startswith("demo")]
    codes = sorted(set(db.real_friche_communes()) | set(communes_cf))
    from .ingest.site import Disjoncteur
    disj = Disjoncteur()  # un service public en panne est mis de côté pour la nuit, pas attendu à chaque friche

    def partie(nom):
        def fn(ids):
            rep = service.enrich_sites(ids, True, None, [nom], disj)
            rate = set(rep.get("echecs_ids") or [])
            return rep.get("erreurs", []), [x for x in ids if x not in rate]
        return fn

    def tout_fait(fn):
        def g(items):
            return fn(items) or [], items
        return g

    def communes_fn(cs):
        return service.enrich_communes(cs, None, bool(r.get("rafraichir_fichiers"))).get("erreurs", []), cs

    sources = {
        "georisques": (cf_ids, _lot_georisques),
        "transports": (reelles, partie("transports")),
        "ensoleillement": (reelles, partie("ensoleillement")),
        "urbanisme": (reelles, partie("urbanisme")),
        "risques": (reelles, partie("risques")),
        "communes": (codes, communes_fn),
        "dvf": (codes, tout_fait(_lot_dvf)),
    }
    etat = {src: {"faits": 0, "vus": 0, "todo": _a_faire(src, items, now_), "total": len(items), "erreurs": []}
            for src, (items, _fn) in sources.items()}
    verrou = threading.Lock()

    def avancement():
        if progress:
            with verrou:
                fait = sum(e["vus"] for e in etat.values())
                total = sum(len(e["todo"]) for e in etat.values())
                txt = " · ".join(f"{k} {e['vus']}/{len(e['todo'])}" for k, e in etat.items() if e["todo"])
            progress(f"Rotation : {txt or 'tout est à jour'}", fait, total)

    def tourner(src):
        """Chaque source avance dans son propre fil : une source lente (serveur public saturé) ne bloque pas les autres."""
        fn, e = sources[src][1], etat[src]
        for k in range(0, len(e["todo"]), LOTS[src]):
            if time.time() >= echeance:
                break
            lot = e["todo"][k: k + LOTS[src]]
            try:
                errs, faits = fn(lot)
            except Exception as ex:  # noqa: BLE001 — un lot en échec n'arrête pas la source
                errs, faits = [f"{src} — lot en échec ({type(ex).__name__})"], []
            db.suivi_set(src, list(faits))  # progression enregistrée lot par lot : un arrêt ne fait rien perdre
            with verrou:
                e["vus"] += len(lot)
                e["faits"] += len(faits)
                place = 20 - len(e["erreurs"])  # au plus 20 messages par source dans le journal
                if place > 0:
                    e["erreurs"] += errs[:place]
            avancement()

    avancement()
    fils = [threading.Thread(target=tourner, args=(src,), name=f"maj-{src}", daemon=True) for src in sources]
    for f in fils:
        f.start()
    for f in fils:
        f.join(max(1.0, echeance - time.time() + 600))  # marge : le lot en cours se termine proprement
    for src, e in etat.items():
        res["erreurs"] += e["erreurs"]
        res["rotation"][src] = {"traites": e["faits"], "restants": max(0, len(e["todo"]) - e["faits"]), "total": e["total"],
                                "frequence_jours": FREQUENCE_JOURS[src]}
    res["services_reportes"] = sorted(disj.coupes)
    res["budget_atteint"] = time.time() >= echeance and any(v["restants"] for v in res["rotation"].values())
    res["communes"] = len(codes)
    return res


def _communes_cartofriches() -> list[str]:
    """Communes portant au moins une friche Cartofriches (même si elles portent aussi des friches CSV)."""
    with db.conn() as c:
        return [row[0] for row in c.execute(
            "SELECT DISTINCT code_insee FROM friches WHERE origine = 'cartofriches' AND code_insee IS NOT NULL")]


def _maj_packs(r: dict, progress) -> dict:
    from .ingest import connectors as K
    erreurs, bilan = [], {}
    deps = r["departements"]
    with K._client(300) as c:
        for i, dep in enumerate(deps):
            if progress:
                progress(f"Pack du département {dep}", i, len(deps))
            url = f"{r['pack_url']}/api/packs/{dep}.json.gz"
            try:
                resp = c.get(url)
                if resp.status_code != 200:
                    raise RuntimeError(f"HTTP {resp.status_code}")
                if len(resp.content) > MAX_PACK_BYTES:
                    raise RuntimeError("pack trop volumineux")
                bilan[dep] = importer_pack(resp.content)
            except Exception as e:  # noqa: BLE001
                erreurs.append(f"département {dep} : pack indisponible à {url} ({type(e).__name__} : {e})")
    return {"mode": "pack", "departements": deps, "packs": bilan,
            "importees": sum(b["friches_nouvelles"] + b["friches_mises_a_jour"] for b in bilan.values()), "erreurs": erreurs}


# ------------------------------------------------------------------ packs
def packs_dir() -> Path:
    d = db.DB_PATH.parent / "packs"
    d.mkdir(parents=True, exist_ok=True)
    return d


def construire_pack(departements: list[str]) -> bytes:
    deps = sorted({norm_dep(d) for d in departements})
    bad = [d for d in deps if not DEP_RE.match(d)]
    if bad or not deps:
        raise ValueError(f"codes de département invalides : {', '.join(bad) or 'aucun'}")
    friches = db.friches_rows(deps)
    codes = sorted({f["data"].get("values", {}).get("code_insee") for f in friches} - {None})
    journal = [j for j in db.maj_list(5) if j["fin"]]
    payload = {"format": PACK_FORMAT, "version": PACK_VERSION, "cree_le": db.now(), "departements": deps,
               "derniere_mise_a_jour": journal[0]["fin"] if journal else None,
               "contenu": "friches réelles et indicateurs communaux ; aucune donnée utilisateur",
               "friches": friches, "communes": db.communes_rows(codes)}
    return gzip.compress(json.dumps(payload, ensure_ascii=False).encode("utf-8"), compresslevel=6)


def lire_pack(raw: bytes) -> dict:
    if raw[:2] == b"\x1f\x8b":
        d = gzip.GzipFile(fileobj=__import__("io").BytesIO(raw))
        raw = d.read(MAX_PACK_BYTES + 1)
        if len(raw) > MAX_PACK_BYTES:
            raise ValueError("pack trop volumineux une fois décompressé")
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        raise ValueError(f"fichier illisible : ce n'est pas un pack FricheScore ({type(e).__name__})") from e
    if not isinstance(data, dict) or data.get("format") != PACK_FORMAT:
        raise ValueError("ce fichier n'est pas un pack FricheScore")
    if int(data.get("version") or 0) > PACK_VERSION:
        raise ValueError(f"pack de version {data.get('version')} : mettez FricheScore à jour pour le lire")
    return data


def importer_pack(raw: bytes, dry_run: bool = False) -> dict:
    """Importe un pack. Les friches d'une autre origine portant le même identifiant (ex. votre CSV) ne sont pas
    écrasées ; les indicateurs communaux du pack remplacent les valeurs existantes, indicateur par indicateur."""
    data = lire_pack(raw)
    origins = db.friche_origins()
    rep = {"departements": data.get("departements"), "cree_le": data.get("cree_le"),
           "derniere_mise_a_jour": data.get("derniere_mise_a_jour"), "friches_nouvelles": 0, "friches_mises_a_jour": 0,
           "friches_ignorees": [], "communes": 0, "simulation": dry_run}
    friches = []
    for f in data.get("friches") or []:
        if not isinstance(f, dict) or not f.get("id") or not isinstance(f.get("data"), dict):
            continue
        origine = str(f.get("origine") or "pack")
        if origine.startswith("demo"):
            continue
        ex = origins.get(f["id"])
        if ex and ex != origine:
            rep["friches_ignorees"].append(f"{f['id']} : existe déjà avec l'origine « {ex} »")
            continue
        rep["friches_mises_a_jour" if ex else "friches_nouvelles"] += 1
        friches.append((Record.from_dict(f["data"]), origine))
    communes = [(c["code"], Record.from_dict(c["data"])) for c in data.get("communes") or []
                if isinstance(c, dict) and c.get("code") and isinstance(c.get("data"), dict)]
    rep["communes"] = len(communes)
    rep["friches_ignorees"] = rep["friches_ignorees"][:30]
    if not dry_run:
        for rec, origine in friches:
            db.upsert_friche(rec, origine, org=None)  # un pack alimente la base commune
        for code, rec in communes:
            base = db.get_commune(code)
            db.upsert_commune(code, base.merged_with(rec) if base else rec)
    return rep


def publier_packs() -> list[dict]:
    """Écrit un pack par département présent dans la base (friches réelles) dans le dossier des packs."""
    with db.conn() as c:
        deps = [r[0] for r in c.execute("SELECT DISTINCT departement FROM friches WHERE origine NOT LIKE 'demo%' "
                                        "AND departement IS NOT NULL")]
    out = []
    for dep in sorted(d for d in deps if DEP_RE.match(str(d))):
        raw = construire_pack([dep])
        tmp = packs_dir() / f".{dep}.json.gz.tmp"
        tmp.write_bytes(raw)
        tmp.replace(packs_dir() / f"{dep}.json.gz")
        out.append({"departement": dep, "octets": len(raw)})
    return out


def packs_publies() -> list[dict]:
    d = db.DB_PATH.parent / "packs"
    if not d.exists():
        return []
    return [{"departement": p.name.split(".")[0], "octets": p.stat().st_size,
             "date": datetime.fromtimestamp(p.stat().st_mtime).isoformat(timespec="minutes")}
            for p in sorted(d.glob("*.json.gz")) if not p.name.startswith(".")]


# ------------------------------------------------------------------ planificateur
def doit_lancer(r: dict, now: datetime, derniere: str | None) -> bool:
    if not r.get("actif"):
        return False
    h, m = map(int, r["heure"].split(":"))
    return (now.hour, now.minute) >= (h, m) and derniere != now.date().isoformat()


def lancer(declencheur: str = "manuel") -> dict:
    job = running(LIBELLE)
    if job:
        return job
    r = reglages()
    lib = {"nuit": "quotidienne", "rattrapage": "quotidienne (rattrapage)"}.get(declencheur, "manuelle")
    return start_job(lambda p: executer(p, declencheur, r), f"{LIBELLE} {lib}")


_started = False


def prechauffer() -> int:
    """Calcule à l'avance le classement de chaque organisme : la première ouverture de l'application est instantanée."""
    from . import service, tenant
    orgs = [r["id"] for r in db.org_list()] if tenant.auth_enabled() else [tenant.LOCAL]
    n = 0
    for o in orgs:
        try:
            with tenant.as_org(o), tenant.PARAMS.use(o):
                n += service.scores({"type": "tout"})["n"]
        except Exception:  # noqa: BLE001
            pass
    return n


def demarrer_planificateur(intervalle: float = 30.0) -> bool:
    global _started
    if _started or os.environ.get("FRICHESCORE_PLANIFICATEUR", "1") == "0":
        return False
    _started = True

    def boucle():
        chaud = None
        while True:
            try:
                now = maintenant()
                if chaud != now.date():  # une fois par jour (la date entre dans la clé du cache d'évaluation)
                    chaud = now.date()
                    prechauffer()
                # sauvegarde quotidienne de la base (à partir de 2 h), indépendante de la mise à jour
                from . import sauvegarde
                if sauvegarde.garder() and now.hour >= 2 and db.setting_get("sauvegarde_derniere") != now.date().isoformat():
                    db.setting_set("sauvegarde_derniere", now.date().isoformat())
                    sauvegarde.sauvegarder()
                if doit_lancer(reglages(), now, db.setting_get("maj_derniere_auto")) and not running(LIBELLE):
                    # après l'heure prévue sans exécution ce jour-là (serveur arrêté à 2 h) : rattrapage immédiat
                    h, m = map(int, HEURE.split(":"))
                    retard = (now.hour * 60 + now.minute) - (h * 60 + m) > 30
                    db.setting_set("maj_derniere_auto", now.date().isoformat())
                    lancer("rattrapage" if retard else "nuit")
            except Exception:  # noqa: BLE001 — le planificateur ne doit jamais s'arrêter
                pass
            time.sleep(intervalle)

    threading.Thread(target=boucle, daemon=True, name="planificateur-maj").start()
    return True


# ------------------------------------------------------------------ ligne de commande
def _cli(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="Mise à jour FricheScore depuis les API publiques, et publication des packs.")
    ap.add_argument("--departements", nargs="*", default=None, help="départements à couvrir entièrement (ex. 59 62)")
    ap.add_argument("--publier", action="store_true", help="écrire un pack par département dans le dossier des packs")
    ap.add_argument("--sortie", help="écrire aussi un pack unique des départements donnés dans ce fichier")
    a = ap.parse_args(argv)
    db.init()
    r = reglages()
    r = {**r, "mode": "apis", "publier_packs": a.publier}
    if a.departements is not None:
        r["departements"] = sorted({norm_dep(d) for d in a.departements})

    def prog(etape, fait, total):
        print(f"\r{etape} {fait}/{total}".ljust(90), end="", flush=True)
    res = executer(prog, "ligne de commande", r)
    print()
    print(json.dumps({k: v for k, v in res.items() if k not in ("nouvelles", "scores_modifies")}, ensure_ascii=False, indent=1))
    if a.sortie:
        Path(a.sortie).write_bytes(construire_pack(r["departements"] or [p["departement"] for p in packs_publies()]))
        print(f"Pack écrit : {a.sortie}")


if __name__ == "__main__":
    _cli()

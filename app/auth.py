"""Connexion, sessions, rôles et gestion des comptes (mode en ligne, FRICHESCORE_AUTH=1)."""
from __future__ import annotations

import os
import re
import secrets
import time
from datetime import datetime, timedelta

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel

from . import db, tenant

COOKIE = "fs_session"
SESSION_HEURES = int(os.environ.get("FRICHESCORE_SESSION_HEURES", "12"))
OUVERT = {("POST", "/api/auth/connexion"), ("GET", "/api/auth/moi"), ("POST", "/api/auth/deconnexion"),
          ("POST", "/api/contact"), ("GET", "/api/sante"), ("POST", "/api/auth/mot-de-passe-oublie"),
          ("POST", "/api/auth/jeton"), ("POST", "/api/auth/reinitialiser")}
DUREE_JETON = {"reinitialisation": timedelta(hours=1), "invitation": timedelta(hours=72)}

# Rôle minimal par route (méthode, motif). Tout le reste : lecteur.
_R = [
    ("admin_plateforme", "PUT", r"/api/maj"), ("admin_plateforme", "POST", r"/api/maj/lancer"),
    ("admin_plateforme", "GET", r"/api/maj"), ("admin_plateforme", "*", r"/api/packs.*"),
    ("admin_plateforme", "POST", r"/api/demo/reset"), ("admin_plateforme", "*", r"/api/organismes.*"),
    ("admin_plateforme", "GET", r"/api/demandes"),
    ("admin", "PUT", r"/api/parametres"), ("admin", "POST", r"/api/parametres/(reset|import)"),
    ("admin", "PUT", r"/api/calendrier"), ("admin", "POST", r"/api/calendrier/reset"), ("admin", "*", r"/api/comptes.*"),
    ("analyste", "PUT", r"/api/portfolio/.+"), ("analyste", "DELETE", r"/api/portfolio/.+"),
    ("analyste", "*", r"/api/sites/[^/]+/terrain.*"), ("analyste", "POST", r"/api/sites/[^/]+/documents.*"),
    ("analyste", "POST", r"/api/import/csv"), ("analyste", "POST", r"/api/ingest/cartofriches"),
    ("analyste", "POST", r"/api/enrichir/sites"), ("analyste", "POST", r"/api/communes/enrichir"),
    ("analyste", "POST", r"/api/ia/(question|jumeau)"), ("analyste", "POST", r"/api/sites/[^/]+/note"),
    ("analyste", "DELETE", r"/api/donnees/.+"), ("analyste", "POST", r"/api/signaux/rechercher"),
    ("analyste", "POST", r"/api/connecteurs/test"),
]
RULES = [(role, meth, re.compile(pat + "$")) for role, meth, pat in _R]


def required_role(method: str, path: str) -> str:
    for role, meth, rx in RULES:
        if (meth == "*" or meth == method) and rx.match(path):
            return role
    return "lecteur"


def allowed(role: str, method: str, path: str) -> bool:
    return tenant.ROLES.get(role, -1) >= tenant.ROLES[required_role(method, path)]


# ---------------------------------------------------------------- limitation des tentatives
_ECHECS: dict[str, list[float]] = {}
MAX_ECHECS, FENETRE_S = 5, 900


def _bloque(cle: str) -> bool:
    t = time.time()
    _ECHECS[cle] = [x for x in _ECHECS.get(cle, []) if t - x < FENETRE_S]
    return len(_ECHECS[cle]) >= MAX_ECHECS


def _echec(cle: str) -> None:
    _ECHECS.setdefault(cle, []).append(time.time())


# ---------------------------------------------------------------- session courante
def user_from_request(request: Request) -> dict | None:
    tok = request.cookies.get(COOKIE)
    if not tok:
        return None
    return db.session_user(tenant.token_hash(tok))


def public_user(u: dict) -> dict:
    org = db.org_get(u["organisme_id"]) if u.get("organisme_id") else None
    return {"id": u["id"], "email": u["email"], "nom": u.get("nom"), "role": u["role"],
            "role_libelle": tenant.ROLE_LBL.get(u["role"], u["role"]), "organisme": org and {"id": org["id"], "nom": org["nom"]}}


router = APIRouter()


class LoginReq(BaseModel):
    email: str
    mot_de_passe: str


@router.post("/api/auth/connexion")
def connexion(r: LoginReq, request: Request, response: Response):
    if not tenant.auth_enabled():
        raise HTTPException(400, "connexion inutile en mode local")
    ip = request.client.host if request.client else "?"
    cle = f"{r.email.strip().lower()}|{ip}"
    cle_compte = f"compte|{r.email.strip().lower()}"  # limite par compte : l'adresse IP peut être falsifiée derrière un proxy
    if _bloque(cle) or len([x for x in _ECHECS.get(cle_compte, []) if time.time() - x < FENETRE_S]) >= MAX_ECHECS * 4:
        raise HTTPException(429, "trop de tentatives : réessayez dans 15 minutes")
    u = db.user_by_email(r.email)
    if not u or not u["actif"] or not tenant.check_password(r.mot_de_passe, u["mdp"]):
        _echec(cle)
        _echec(cle_compte)
        raise HTTPException(401, "adresse ou mot de passe incorrect")
    if u.get("organisme_id"):
        o = db.org_get(u["organisme_id"])
        if not o or not o["actif"]:
            raise HTTPException(403, "l'accès de votre organisme est suspendu")
    _ECHECS.pop(cle, None)
    _ECHECS.pop(cle_compte, None)
    _ouvrir_session(u["id"], response)
    return {"utilisateur": public_user(u)}


def _ouvrir_session(uid: int, response: Response) -> None:
    tok = secrets.token_urlsafe(32)
    exp = datetime.now() + timedelta(hours=SESSION_HEURES)
    db.session_create(tenant.token_hash(tok), uid, exp.isoformat(timespec="seconds"))
    response.set_cookie(COOKIE, tok, max_age=SESSION_HEURES * 3600, httponly=True, samesite="lax",
                        secure=os.environ.get("FRICHESCORE_COOKIE_SECURE", "1") == "1", path="/")


# ---------------------------------------------------------------- mot de passe oublié, invitation
def creer_lien(uid: int, typ: str) -> str | None:
    """Fabrique un lien à usage unique. Le jeton est dans le fragment (#) de l'adresse : le navigateur ne l'envoie
    jamais au serveur, il n'apparaît donc ni dans les journaux d'accès ni dans l'en-tête Referer."""
    from . import courriel
    tok = secrets.token_urlsafe(32)
    db.jeton_create(tenant.token_hash(tok), uid, typ, (datetime.now() + DUREE_JETON[typ]).isoformat(timespec="seconds"))
    base = courriel.url_publique()
    chemin = "/bienvenue" if typ == "invitation" else "/reinitialiser"
    return f"{base or ''}{chemin}#jeton={tok}"


def envoyer_lien(u: dict, typ: str, par: dict | None = None) -> dict:
    """Crée le lien et l'envoie par courriel. Sans serveur d'envoi, le lien est rendu à l'administrateur qui l'a
    demandé (jamais à une personne non authentifiée)."""
    from . import courriel
    lien = creer_lien(u["id"], typ)
    org = db.org_get(u["organisme_id"]) if u.get("organisme_id") else None
    if typ == "invitation":
        qui = (par or {}).get("nom") or (par or {}).get("email") or "Votre administrateur"
        ok = courriel.envoyer(
            u["email"], "Votre accès à FricheScore",
            "Votre compte FricheScore est prêt",
            [f"{qui} vous a ouvert un accès à FricheScore{' pour ' + org['nom'] if org else ''}.",
             "Choisissez votre mot de passe pour activer votre compte. Ce lien est valable 72 heures et ne sert qu'une fois."],
            ("Choisir mon mot de passe", lien),
            "Vous n'attendiez pas ce message ? Ignorez-le : aucun compte ne sera activé sans votre action.")
    else:
        ok = courriel.envoyer(
            u["email"], "Réinitialisation de votre mot de passe FricheScore",
            "Réinitialiser votre mot de passe",
            ["Une demande de réinitialisation du mot de passe de votre compte FricheScore a été faite.",
             "Ce lien est valable 1 heure et ne sert qu'une fois. Une fois le nouveau mot de passe choisi, toutes vos "
             "sessions ouvertes seront fermées."],
            ("Choisir un nouveau mot de passe", lien),
            "Vous n'êtes pas à l'origine de cette demande ? Ignorez ce message : votre mot de passe reste inchangé.")
    return {"envoye": ok, "lien": None if ok else lien,
            "expire_dans": "72 heures" if typ == "invitation" else "1 heure"}


class OublieReq(BaseModel):
    email: str


MSG_OUBLIE = ("Si un compte actif correspond à cette adresse, un lien de réinitialisation vient d'y être envoyé. "
              "Il est valable 1 heure. Pensez à vérifier vos courriers indésirables.")


@router.post("/api/auth/mot-de-passe-oublie")
def mot_de_passe_oublie(r: OublieReq, request: Request):
    """Réponse identique que le compte existe ou non : impossible de s'en servir pour vérifier une adresse."""
    if not tenant.auth_enabled():
        raise HTTPException(400, "aucun compte en mode local")
    ip = request.client.host if request.client else "?"
    if _bloque(f"oubli-ip|{ip}"):
        raise HTTPException(429, "trop de demandes : réessayez dans 15 minutes")
    _echec(f"oubli-ip|{ip}")
    email = r.email.strip().lower()
    cle = f"oubli|{email}"
    recents = [x for x in _ECHECS.get(cle, []) if time.time() - x < 3600]
    if len(recents) >= 3:  # au plus 3 courriels par heure et par adresse ; silencieux pour ne rien révéler
        return {"ok": True, "message": MSG_OUBLIE}
    _ECHECS[cle] = recents + [time.time()]
    u = db.user_by_email(email) if EMAIL_RE.match(email) else None
    if u and u["actif"]:
        org = db.org_get(u["organisme_id"]) if u.get("organisme_id") else None
        if not u.get("organisme_id") or (org and org["actif"]):
            envoyer_lien(u, "reinitialisation")
    return {"ok": True, "message": MSG_OUBLIE}


class JetonReq(BaseModel):
    jeton: str


def _jeton(tok: str) -> dict:
    j = db.jeton_get(tenant.token_hash(tok or ""))
    if not j:
        raise HTTPException(410, "ce lien n'est plus valable : il a expiré, a déjà servi ou a été remplacé par un plus "
                                 "récent. Demandez-en un nouveau.")
    return j


@router.post("/api/auth/jeton")
def jeton_infos(r: JetonReq):
    """Avant d'afficher le formulaire : le lien est-il encore valable, et pour quelle adresse ?"""
    j = _jeton(r.jeton)
    return {"type": j["type"], "email": j["email"], "nom": j["nom"], "expire_le": j["expire_le"]}


class ReinitReq(BaseModel):
    jeton: str
    mot_de_passe: str


@router.post("/api/auth/reinitialiser")
def reinitialiser(r: ReinitReq, request: Request, response: Response):
    if not tenant.auth_enabled():
        raise HTTPException(400, "aucun compte en mode local")
    ip = request.client.host if request.client else "?"
    if _bloque(f"jeton|{ip}"):
        raise HTTPException(429, "trop de tentatives : réessayez dans 15 minutes")
    th = tenant.token_hash(r.jeton or "")
    j = db.jeton_get(th)
    if not j:
        _echec(f"jeton|{ip}")
        _jeton(r.jeton)
    pb = tenant.password_problem(r.mot_de_passe, j["email"])
    if pb:
        raise HTTPException(422, pb)
    if not db.jeton_consommer(th):
        raise HTTPException(410, "ce lien vient d'être utilisé : connectez-vous avec votre nouveau mot de passe.")
    db.user_update(j["uid"], mdp=tenant.hash_password(r.mot_de_passe))  # ferme toutes les sessions ouvertes
    _ECHECS.pop(f"compte|{j['email'].lower()}", None)
    from . import courriel
    if j["type"] == "reinitialisation":
        courriel.envoyer(j["email"], "Votre mot de passe FricheScore a été modifié", "Mot de passe modifié",
                         ["Le mot de passe de votre compte FricheScore vient d'être modifié, et toutes vos sessions "
                          "ouvertes ont été fermées.",
                          "Si vous n'êtes pas à l'origine de ce changement, prévenez immédiatement l'administrateur de "
                          "votre organisme, puis utilisez « Mot de passe oublié » pour reprendre la main."])
    _ouvrir_session(j["uid"], response)  # connexion directe : l'utilisateur vient de prouver qu'il détient la boîte
    return {"ok": True, "utilisateur": public_user(db.user_get(j["uid"]))}


@router.post("/api/auth/deconnexion")
def deconnexion(request: Request, response: Response):
    tok = request.cookies.get(COOKIE)
    if tok:
        db.session_delete(tenant.token_hash(tok))
    response.delete_cookie(COOKIE, path="/")
    return {"ok": True}


@router.get("/api/auth/moi")
def moi(request: Request):
    if not tenant.auth_enabled():
        return {"mode": "local", "utilisateur": None}
    u = user_from_request(request)
    if not u:
        raise HTTPException(401, "connexion requise")
    return {"mode": "en_ligne", "utilisateur": public_user(u)}


class MdpReq(BaseModel):
    actuel: str
    nouveau: str


@router.post("/api/auth/mot-de-passe")
def changer_mdp(r: MdpReq):
    u = tenant.user()
    if not u:
        raise HTTPException(400, "aucun compte en mode local")
    full = db.user_get(u["id"])
    if not tenant.check_password(r.actuel, full["mdp"]):
        raise HTTPException(403, "mot de passe actuel incorrect")
    pb = tenant.password_problem(r.nouveau, full["email"])
    if pb:
        raise HTTPException(422, pb)
    db.user_update(u["id"], mdp=tenant.hash_password(r.nouveau))  # ferme aussi les sessions ouvertes
    from . import courriel
    courriel.envoyer(full["email"], "Votre mot de passe FricheScore a été modifié", "Mot de passe modifié",
                     ["Le mot de passe de votre compte FricheScore vient d'être modifié depuis votre espace.",
                      "Si vous n'êtes pas à l'origine de ce changement, prévenez immédiatement l'administrateur de "
                      "votre organisme, puis utilisez « Mot de passe oublié »."])
    return {"ok": True, "message": "Mot de passe modifié : reconnectez-vous."}


# ---------------------------------------------------------------- comptes
class CompteReq(BaseModel):
    email: str
    nom: str | None = None
    role: str = "analyste"
    mot_de_passe: str | None = None  # facultatif : sans mot de passe, une invitation est envoyée (recommandé)
    organisme_id: str | None = None  # administrateur de la plateforme seulement


class ComptePatch(BaseModel):
    nom: str | None = None
    role: str | None = None
    actif: bool | None = None
    mot_de_passe: str | None = None


def _scope_org(requested: str | None) -> str:
    u = tenant.user()
    if u and u["role"] == "admin_plateforme":
        if not requested:
            raise HTTPException(422, "organisme à préciser")
        if not db.org_get(requested):
            raise HTTPException(404, "organisme inconnu")
        return requested
    return tenant.org()


def _check_role(role: str) -> None:
    u = tenant.user()
    if role not in tenant.ROLES:
        raise HTTPException(422, "rôle inconnu (lecteur, analyste, admin)")
    if role == "admin_plateforme" and not (u and u["role"] == "admin_plateforme"):
        raise HTTPException(403, "rôle réservé à la plateforme")


@router.get("/api/comptes")
def comptes(organisme_id: str | None = None):
    u = tenant.user()
    if u and u["role"] == "admin_plateforme" and not organisme_id:
        return {"comptes": db.user_list(), "roles": tenant.ROLE_LBL}
    return {"comptes": db.user_list(_scope_org(organisme_id)), "roles": tenant.ROLE_LBL}


EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@router.post("/api/comptes")
def compte_creer(r: CompteReq):
    org = _scope_org(r.organisme_id)
    _check_role(r.role)
    if not EMAIL_RE.match(r.email.strip()):
        raise HTTPException(422, "adresse électronique invalide")
    if db.user_by_email(r.email):
        raise HTTPException(409, "un compte existe déjà avec cette adresse")
    if r.mot_de_passe:
        pb = tenant.password_problem(r.mot_de_passe, r.email)
        if pb:
            raise HTTPException(422, pb)
        mdp = tenant.hash_password(r.mot_de_passe)
    else:  # mot de passe inutilisable tant que l'invitation n'est pas acceptée
        mdp = tenant.hash_password(secrets.token_urlsafe(48))
    uid = db.user_create(r.email.strip(), r.nom, None if r.role == "admin_plateforme" else org, r.role, mdp)
    out = {"id": uid, "comptes": db.user_list(org)}
    if not r.mot_de_passe:
        out["invitation"] = envoyer_lien(db.user_get(uid), "invitation", tenant.user())
    return out


@router.post("/api/comptes/{uid}/lien")
def compte_lien(uid: int):
    """L'administrateur envoie un lien de réinitialisation (ou renvoie une invitation jamais acceptée)."""
    cible = db.user_get(uid)
    u = tenant.user()
    plateforme = bool(u and u["role"] == "admin_plateforme")
    if not cible or (not plateforme and cible["organisme_id"] != tenant.org()):
        raise HTTPException(404, "compte inconnu")
    if not cible["actif"]:
        raise HTTPException(422, "compte désactivé : réactivez-le d'abord")
    return envoyer_lien(cible, "invitation" if not cible.get("derniere_connexion") else "reinitialisation", u)


@router.patch("/api/comptes/{uid}")
def compte_modifier(uid: int, r: ComptePatch):
    cible = db.user_get(uid)
    u = tenant.user()
    plateforme = bool(u and u["role"] == "admin_plateforme")
    if not cible or (not plateforme and cible["organisme_id"] != tenant.org()):
        raise HTTPException(404, "compte inconnu")
    f: dict = {}
    if r.nom is not None:
        f["nom"] = r.nom
    if r.role is not None:
        _check_role(r.role)
        f["role"] = r.role
    if r.actif is not None:
        f["actif"] = int(r.actif)
    if r.mot_de_passe:
        pb = tenant.password_problem(r.mot_de_passe, cible["email"])
        if pb:
            raise HTTPException(422, pb)
        f["mdp"] = tenant.hash_password(r.mot_de_passe)
    if u and uid == u["id"] and (f.get("actif") == 0 or ("role" in f and f["role"] != u["role"])):
        raise HTTPException(422, "vous ne pouvez ni désactiver votre propre compte ni changer votre rôle")
    db.user_update(uid, **f)
    return {"comptes": db.user_list(cible["organisme_id"]) if cible["organisme_id"] else db.user_list()}


# ---------------------------------------------------------------- organismes (plateforme)
class OrgReq(BaseModel):
    id: str
    nom: str
    quota_ia: int | None = None


class OrgPatch(BaseModel):
    nom: str | None = None
    actif: bool | None = None
    quota_ia: int | None = None


@router.get("/api/organismes")
def organismes():
    return {"organismes": db.org_list()}


@router.post("/api/organismes")
def organisme_creer(r: OrgReq):
    oid = r.id.strip().lower()
    if not re.match(r"^[a-z0-9][a-z0-9-]{1,39}$", oid) or oid == tenant.LOCAL:
        raise HTTPException(422, "identifiant : 2 à 40 caractères, minuscules, chiffres et tirets (ex. epf-hdf)")
    if db.org_get(oid):
        raise HTTPException(409, "identifiant déjà utilisé")
    db.org_create(oid, r.nom.strip(), r.quota_ia)
    return {"organismes": db.org_list()}


@router.patch("/api/organismes/{oid}")
def organisme_modifier(oid: str, r: OrgPatch):
    if not db.org_get(oid):
        raise HTTPException(404, "organisme inconnu")
    f = {k: (int(v) if isinstance(v, bool) else v) for k, v in r.model_dump().items() if v is not None}
    db.org_update(oid, **f)
    return {"organismes": db.org_list()}


# ---------------------------------------------------------------- premier administrateur (ligne de commande)
def _cli(argv=None):
    import argparse
    import getpass
    ap = argparse.ArgumentParser(description="Comptes FricheScore")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("creer-admin", help="crée un administrateur de la plateforme")
    a.add_argument("--email", required=True)
    a.add_argument("--nom")
    o = sub.add_parser("creer-organisme", help="crée un organisme client et son premier administrateur")
    o.add_argument("--id", required=True)
    o.add_argument("--nom", required=True)
    o.add_argument("--admin-email", required=True)
    args = ap.parse_args(argv)
    db.init()

    def ask():
        pw = os.environ.get("FRICHESCORE_MDP_INITIAL") or getpass.getpass("Mot de passe (12 caractères minimum) : ")
        pb = tenant.password_problem(pw)
        if pb:
            raise SystemExit(pb)
        return pw
    if args.cmd == "creer-admin":
        if db.user_by_email(args.email):
            raise SystemExit("un compte existe déjà avec cette adresse")
        db.user_create(args.email, args.nom, None, "admin_plateforme", tenant.hash_password(ask()))
        print(f"Administrateur de la plateforme créé : {args.email}")
    else:
        if not db.org_get(args.id):
            db.org_create(args.id, args.nom)
        db.user_create(args.admin_email, None, args.id, "admin", tenant.hash_password(ask()))
        print(f"Organisme « {args.nom} » ({args.id}) et administrateur {args.admin_email} créés")


if __name__ == "__main__":
    _cli()

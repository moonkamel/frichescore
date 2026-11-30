"""Envoi des courriels transactionnels (réinitialisation de mot de passe, invitation, confirmation).

Configuration (variables d'environnement, le mot de passe dans le fichier .env, jamais dans Git) :
    FRICHESCORE_URL                 adresse publique de l'application, ex. https://app.frichescore.fr
                                    (obligatoire pour fabriquer les liens : jamais déduite de la requête, pour qu'un
                                    en-tête Host falsifié ne puisse pas détourner un lien de réinitialisation)
    FRICHESCORE_SMTP_HOTE           serveur SMTP (ex. smtp.mailjet.com, ssl0.ovh.net, smtp-relay.brevo.com)
    FRICHESCORE_SMTP_PORT           587 (STARTTLS, défaut) ou 465 (TLS direct)
    FRICHESCORE_SMTP_UTILISATEUR
    FRICHESCORE_SMTP_MOT_DE_PASSE
    FRICHESCORE_EXPEDITEUR          ex. « FricheScore <ne-pas-repondre@frichescore.fr> »

Sans serveur SMTP, aucun courriel ne part : l'administrateur obtient alors le lien à transmettre lui-même.
FRICHESCORE_SMTP_HOTE=memoire garde les messages en mémoire (tests).
"""
from __future__ import annotations

import logging
import os
import smtplib
import ssl
import threading
from email.message import EmailMessage
from email.utils import formataddr, make_msgid, parseaddr

log = logging.getLogger("frichescore.courriel")
ENVOYES: list[EmailMessage] = []  # mode « memoire »


def url_publique() -> str | None:
    u = (os.environ.get("FRICHESCORE_URL") or os.environ.get("FRICHESCORE_SITE_URL") or "").strip().rstrip("/")
    return u if u.startswith(("https://", "http://")) else None


def configure() -> bool:
    return bool(os.environ.get("FRICHESCORE_SMTP_HOTE", "").strip()) and url_publique() is not None


def _expediteur() -> str:
    v = os.environ.get("FRICHESCORE_EXPEDITEUR", "").strip()
    if v:
        return v
    host = (url_publique() or "https://frichescore.local").split("//", 1)[1].split("/")[0].split(":")[0]
    return formataddr(("FricheScore", f"ne-pas-repondre@{host}"))


def _gabarit(titre: str, paragraphes: list[str], bouton: tuple[str, str] | None, pied: str) -> tuple[str, str]:
    """Version texte et version HTML sobre (compatible avec les messageries d'entreprise, sans image distante)."""
    from html import escape
    texte = "\n\n".join([titre, *paragraphes] + ([f"{bouton[0]} : {bouton[1]}"] if bouton else []) + ["—", pied])
    btn = (f'<p style="margin:24px 0"><a href="{escape(bouton[1])}" style="background:#1F6F5C;color:#ffffff;'
           f'padding:12px 20px;border-radius:8px;text-decoration:none;font-weight:600;display:inline-block">'
           f'{escape(bouton[0])}</a></p><p style="font-size:12px;color:#5b6670">Si le bouton ne fonctionne pas, copiez '
           f'cette adresse dans votre navigateur :<br><span style="word-break:break-all">{escape(bouton[1])}</span></p>'
           if bouton else "")
    html = (f'<!doctype html><html lang="fr"><body style="margin:0;background:#f3f5f1;font-family:Arial,Helvetica,sans-serif;'
            f'color:#08141A"><div style="max-width:560px;margin:0 auto;padding:32px 20px"><div style="background:#ffffff;'
            f'border-radius:12px;padding:28px 28px 20px"><p style="font-weight:700;font-size:18px;margin:0 0 18px;'
            f'color:#1F6F5C">FricheScore</p><h1 style="font-size:20px;margin:0 0 14px">{escape(titre)}</h1>'
            + "".join(f'<p style="line-height:1.5;margin:0 0 12px">{escape(p)}</p>' for p in paragraphes)
            + btn + f'</div><p style="font-size:12px;color:#5b6670;line-height:1.5;padding:14px 8px">{escape(pied)}</p>'
            f'</div></body></html>')
    return texte, html


def envoyer(destinataire: str, sujet: str, titre: str, paragraphes: list[str], bouton: tuple[str, str] | None = None,
            pied: str = "Message automatique : merci de ne pas y répondre.", attendre: bool = False) -> bool:
    """Envoie en arrière-plan (la réponse HTTP ne doit pas dépendre du serveur SMTP, ni révéler par sa durée qu'un
    compte existe). Retourne False si l'envoi n'est pas configuré."""
    if not configure():
        return False
    msg = EmailMessage()
    msg["From"] = _expediteur()
    msg["To"] = destinataire
    msg["Subject"] = sujet
    msg["Message-ID"] = make_msgid(domain=parseaddr(msg["From"])[1].split("@")[-1] or None)
    msg["Auto-Submitted"] = "auto-generated"
    texte, html = _gabarit(titre, paragraphes, bouton, pied)
    msg.set_content(texte)
    msg.add_alternative(html, subtype="html")
    if os.environ.get("FRICHESCORE_SMTP_HOTE") == "memoire":
        ENVOYES.append(msg)
        return True
    t = threading.Thread(target=_smtp, args=(msg,), daemon=True, name="courriel")
    t.start()
    if attendre:
        t.join(30)
    return True


def _smtp(msg: EmailMessage) -> None:
    hote = os.environ["FRICHESCORE_SMTP_HOTE"]
    port = int(os.environ.get("FRICHESCORE_SMTP_PORT", "587"))
    user = os.environ.get("FRICHESCORE_SMTP_UTILISATEUR", "")
    pw = os.environ.get("FRICHESCORE_SMTP_MOT_DE_PASSE", "")
    ctx = ssl.create_default_context()
    try:
        if port == 465:
            s = smtplib.SMTP_SSL(hote, port, context=ctx, timeout=20)
        else:
            s = smtplib.SMTP(hote, port, timeout=20)
            s.starttls(context=ctx)
        with s:
            if user:
                s.login(user, pw)
            s.send_message(msg)
    except Exception as e:  # noqa: BLE001 — journalisé sans le contenu (le lien est un secret)
        log.error("échec d'envoi du courriel « %s » : %s", msg["Subject"], type(e).__name__)

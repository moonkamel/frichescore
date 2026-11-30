"""Sauvegardes de la base SQLite : copie cohérente à chaud (API de sauvegarde SQLite), rotation des N dernières.

Automatique chaque jour (planificateur), ou à la main :
    docker compose exec frichescore python -m app.sauvegarde
Les copies sont dans le volume, dossier « sauvegardes » à côté de la base. Pour une vraie résilience, recopier ce dossier
hors du serveur (stockage objet, autre machine).
"""
from __future__ import annotations

import os
import sqlite3
from datetime import datetime
from pathlib import Path

from . import db


def dossier() -> Path:
    d = db.DB_PATH.parent / "sauvegardes"
    d.mkdir(parents=True, exist_ok=True)
    return d


def garder() -> int:
    try:
        return max(0, int(os.environ.get("FRICHESCORE_SAUVEGARDES", "14")))
    except ValueError:
        return 14


def sauvegarder() -> Path:
    dest = dossier() / f"frichescore-{datetime.now().strftime('%Y%m%d-%H%M%S')}.db"
    src = sqlite3.connect(db.DB_PATH)
    try:
        out = sqlite3.connect(dest)
        with out:
            src.backup(out)
        out.close()
    finally:
        src.close()
    anciennes = sorted(dossier().glob("frichescore-*.db"))
    for p in anciennes[:-garder() or None] if garder() else []:
        p.unlink(missing_ok=True)
    return dest


def liste() -> list[dict]:
    return [{"fichier": p.name, "octets": p.stat().st_size} for p in sorted(dossier().glob("frichescore-*.db"), reverse=True)]


if __name__ == "__main__":
    print(sauvegarder())

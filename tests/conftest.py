"""Réglages communs aux tests : pas de planificateur ni de tâche réseau déclenchée en arrière-plan."""
import os

os.environ.setdefault("FRICHESCORE_PLANIFICATEUR", "0")
os.environ.setdefault("FRICHESCORE_ENRICHIR_IMPORT", "0")

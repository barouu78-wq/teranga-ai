"""Demandes de partenariat envoyées par le formulaire de /offres-partenaires.

Avec Redis, les demandes sont partagées entre les workers et gardées environ un
an ; sans Redis, elles restent en mémoire (perdues au redémarrage). Seules les
200 dernières sont conservées. Redis lui-même est gratuit et sans sauvegarde :
une copie part par e-mail quand il est réglé (services/courriel.py).
"""

from __future__ import annotations

import datetime as _dt
import json
import os
import threading
from collections import deque

from . import courriel

_KEY = "teranga:partner-requests"
_KEEP = 200
_KEEP_SECONDS = 400 * 24 * 3600

KINDS = {
    "hotel": "Hôtel, maison d'hôtes, campement",
    "restaurant": "Restaurant, bar",
    "guide": "Guide, piroguier, excursions",
    "transport": "Taxi, VTC, location de voiture",
    "agence": "Agence de voyage",
    "autre": "Autre activité",
}



def not_saved_message() -> str:
    """Ce que lit le visiteur quand son envoi n'a pas pu être gardé."""
    email = os.getenv("CONTACT_EMAIL", "").strip()
    return "L'enregistrement est en panne. " + (f"Écrivez-nous à {email}." if email else "Réessayez dans un moment.")


_LABELS = {"kind_label": "Type", "name": "Nom", "city": "Ville", "contact": "Contact", "message": "Message",
           "where": "Depuis", "at": "Reçu le"}


class PartnerRequests:
    def __init__(self, redis_client=None, logger=None, key: str = _KEY, subject: str = "demande de partenariat"):
        self.redis = redis_client
        self.subject = subject
        self.key = key  # liste Redis : les avis des utilisateurs (routes/avis.py) ont la leur
        self.logger = logger
        self._memory: deque = deque(maxlen=_KEEP)
        self._lock = threading.Lock()

    @staticmethod
    def _expired(item: dict, now: _dt.datetime) -> bool:
        """Vrai si la demande a plus d'un an : la durée annoncée dans la politique de confidentialité."""
        try:
            created = _dt.datetime.strptime(str(item.get("at", "")), "%Y-%m-%d %H:%M UTC").replace(tzinfo=_dt.timezone.utc)
        except ValueError:
            return False
        return (now - created).total_seconds() > _KEEP_SECONDS

    def add(self, entry: dict, now: _dt.datetime | None = None) -> bool:
        """Garde la demande. Faux si Redis est en panne et qu'aucun e-mail n'est parti : elle peut être perdue."""
        now = now or _dt.datetime.now(_dt.timezone.utc)
        item = {**entry, "at": now.strftime("%Y-%m-%d %H:%M UTC")}
        raw = json.dumps(item, ensure_ascii=False)
        emailed = courriel.send("Teranga AI · " + self.subject,
                                "\n".join(f"{label} : {item[field]}" for field, label in _LABELS.items() if item.get(field)))
        if self.redis is not None:
            try:
                pipe = self.redis.pipeline(transaction=False)
                pipe.lpush(self.key, raw)
                pipe.ltrim(self.key, 0, _KEEP - 1)
                pipe.expire(self.key, _KEEP_SECONDS)
                pipe.execute()
                # L'expiration de la liste se repousse à chaque ajout : on retire donc aussi les demandes trop anciennes.
                for _ in range(_KEEP):
                    tail = self.redis.lrange(self.key, -1, -1) or []
                    try:
                        oldest = json.loads(tail[0]) if tail else None
                    except (TypeError, ValueError):
                        oldest = None
                    if not oldest or not self._expired(oldest, now):
                        break
                    self.redis.rpop(self.key)
                return True
            except Exception:
                if self.logger is not None:
                    self.logger.warning("partner-requests redis indisponible, demande gardée en mémoire")
        with self._lock:
            self._memory.appendleft(item)
            while self._memory and self._expired(self._memory[-1], now):
                self._memory.pop()
        return emailed or self.redis is None

    def recent(self, limit: int = 50) -> list[dict]:
        items: list[dict] = []
        if self.redis is not None:
            try:
                for raw in self.redis.lrange(self.key, 0, limit - 1) or []:
                    try:
                        items.append(json.loads(raw))
                    except (TypeError, ValueError):
                        continue
            except Exception:
                if self.logger is not None:
                    self.logger.warning("partner-requests redis indisponible en lecture")
        with self._lock:
            items.extend(self._memory)
        now = _dt.datetime.now(_dt.timezone.utc)
        items = [item for item in items if not self._expired(item, now)]
        items.sort(key=lambda item: str(item.get("at", "")), reverse=True)
        return items[:limit]

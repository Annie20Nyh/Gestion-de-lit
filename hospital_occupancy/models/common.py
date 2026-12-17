"""Utilitaires partagés par les modèles de chaque table MySQL."""

from datetime import datetime


class BusinessRuleError(ValueError):
    """Erreur levée lorsqu'une opération viole une règle métier."""


class TableModel:
    """Fournit aux modèles de table les accès SQL de lecture communs."""

    def __init__(self, database):
        """Associe le modèle à la configuration de connexion MySQL."""
        self.database = database

    @staticmethod
    def one(connection, query, values=()):
        """Exécute une requête paramétrée et retourne sa première ligne."""
        cursor = connection.cursor(dictionary=True)
        cursor.execute(query, values)
        result = cursor.fetchone()
        cursor.close()
        return result

    @staticmethod
    def all(connection, query, values=()):
        """Exécute une requête paramétrée et retourne toutes ses lignes."""
        cursor = connection.cursor(dictionary=True)
        cursor.execute(query, values)
        results = cursor.fetchall()
        cursor.close()
        return results


def occupancy_rate(occupied, operational):
    """Calcule le taux d'occupation ou retourne None si aucun lit n'est opérationnel."""
    if operational <= 0:
        return None
    return round(100 * occupied / operational, 2)


def overlap_hours(start, end, period_start, period_end):
    """Calcule les heures communes à deux intervalles datetime."""
    left = max(start, period_start)
    right = min(end, period_end)
    return max(0.0, (right - left).total_seconds() / 3600)


def parse_datetime(value):
    """Accepte un datetime ou une chaîne ISO et retourne un datetime."""
    if isinstance(value, datetime):
        return value
    try:
        return datetime.fromisoformat(value)
    except (TypeError, ValueError) as exc:
        raise BusinessRuleError("La date doit respecter le format ISO AAAA-MM-JJ HH:MM:SS.") from exc

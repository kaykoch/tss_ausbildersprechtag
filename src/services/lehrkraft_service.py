# ------------------------------------------------------------------------------
# Überprüft durch  Claude Haiku
# ==============================================================================
from __future__ import annotations

import logging
from secrets import token_urlsafe
from typing import Literal

from flask import abort, make_response
from markupsafe import Markup
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from src.extensions import state
from src.forms import LehrkraftForm
from src.models import Lehrkraft


logger = logging.getLogger(__name__)

TOKEN_LENGTH = 12


def delete_lehrkraft(lehrkraft_token: str) -> tuple[Markup, Literal["success", "danger"]]:
    """Löscht eine Lehrkraft und alle verbundenen Buchungen.

    Args:
        lehrkraft_token: Token des zu löschenden Lehrkraft-Objekts.

    Returns:
        Tuple (Markup-Nachricht, Kategorie).
        - "success": Lehrkraft erfolgreich gelöscht
        - "danger": Fehler beim Löschen der Lehrkraft

    Note:
        Löscht auch alle verbundenen Buchungen (Cascade-Delete).
    """
    message, category, lehrkraft = get_lehrkraft_by_token(lehrkraft_token)
    if category != "success":
        abort(make_response("message", 400))

    name = f"{lehrkraft.lehrkraft_vorname} {lehrkraft.lehrkraft_nachname}"
    try:
        state.db.session.delete(lehrkraft)
        state.db.session.commit()

    except SQLAlchemyError as e:
        state.db.session.rollback()
        logger.error("Fehler beim Löschen der Lehrkraft %s: %s", name, e)
        return ("Fehler beim Löschen der Lehrkraft.", "danger")
    else:
        logger.info("Lehrkraft gelöscht: %s", name)
        return (f"Lehrkraft: {name} wurde erfolgreich gelöscht.", "success")


def get_lehrkraft_by_token(
    lehrkraft_token: str | None,
) -> tuple[str, Literal["success", "warning", "danger"], Lehrkraft | None]:
    """Lädt eine Lehrkraft anhand ihres Tokens.

    Args:
        lehrkraft_token: Token der gesuchten Lehrkraft oder None.

    Returns:
        Tuple (message, category, Lehrkraft oder None).
        - "success": Lehrkraft gefunden
        - "warning": Keine Lehrkraft mit diesem Token gefunden
        - "danger": Kein Token angegeben oder Fehler beim Laden

    Raises:
        Keine. Fehler werden geloggt und als Tuple zurückgegeben.
    """
    # Validierung vor dem try-Block. "not" fängt auch leere Strings ab.
    if not lehrkraft_token:
        logger.warning("Kein Lehrkraft-Token übergeben.")
        return ("Ungültige Anfrage: Kein Lehrkraft-Token angegeben.", "danger", None)

    stmt = state.db.select(Lehrkraft).where(Lehrkraft.lehrkraft_token == lehrkraft_token)

    try:
        lehrkraft = state.db.session.execute(stmt).scalar_one_or_none()

    except SQLAlchemyError as e:
        state.db.session.rollback()
        logger.error("DB-Fehler beim Laden der Lehrkraft über Token: %s", e)
        return ("Fehler beim Laden der Lehrkraft.", "danger", None)

    except Exception as e:
        state.db.session.rollback()
        logger.exception("Unerwarteter Fehler beim Laden der Lehrkraft über Token: %s", e)
        return ("Unerwarteter Fehler beim Laden der Lehrkraft.", "danger", None)

    else:
        if lehrkraft is None:
            logger.warning("Keine Lehrkraft mit dem übergebenen Token gefunden.")
            return ("Die Lehrkraft wurde nicht gefunden.", "warning", None)

        logger.info("Lehrkraft %s über Token geladen.", lehrkraft.lehrkraft_id)
        return ("", "success", lehrkraft)


def get_lehrkraft_by_id(
    lehrkraft_id: int | None,
) -> tuple[str, Literal["success", "warning", "danger"], Lehrkraft | None]:
    """Lädt eine Lehrkraft anhand ihrer ID.

    Args:
        lehrkraft_id: ID der gesuchten Lehrkraft.

    Returns:
        Tuple (message, category, Lehrkraft oder None).
        - "success": Lehrkraft erfolgreich geladen
        - "warning": Keine Lehrkraft mit dieser ID gefunden
        - "danger": Ungültige Eingabe oder Fehler beim Laden

    Raises:
        Keine. Fehler werden geloggt und als Tuple zurückgegeben.
    """
    # Validierung vor dem try-Block
    if lehrkraft_id is None:
        logger.error("Keine Lehrkraft-ID übergeben.")
        return ("Ungültige Anfrage: Keine Lehrkraft-ID angegeben.", "danger", None)

    stmt = state.db.select(Lehrkraft).where(Lehrkraft.lehrkraft_id == lehrkraft_id)

    try:
        lehrkraft = state.db.session.execute(stmt).scalar_one_or_none()

    except SQLAlchemyError as e:
        state.db.session.rollback()
        logger.error("DB-Fehler beim Laden der Lehrkraft mit ID '%s': %s", lehrkraft_id, e)
        return ("Fehler beim Laden der Lehrkraft.", "danger", None)

    except Exception as e:
        state.db.session.rollback()
        logger.exception("Unerwarteter Fehler beim Laden der Lehrkraft mit ID '%s': %s", lehrkraft_id, e)
        return ("Unerwarteter Fehler beim Laden der Lehrkraft.", "danger", None)

    else:
        if lehrkraft is None:
            logger.warning("Keine Lehrkraft mit ID '%s' gefunden.", lehrkraft_id)
            return ("Die Lehrkraft wurde nicht gefunden.", "warning", None)

        logger.info("Lehrkraft %s geladen.", lehrkraft_id)
        return ("", "success", lehrkraft)


def create_lehrkraft(form: LehrkraftForm) -> tuple[Markup, Literal["success", "danger"], Lehrkraft]:
    """Erstellt einen neuen Lehrkraft aufgrund der Form und liefert den Lehrkraft zurück.

    Args:
        form: Flask Form mit Lehrkraft-Daten.

    Returns:
        Tuple (Markup-Nachricht, Kategorie, Lehrkraft).
        - "success": Lehrkraft erfolgreich erstellt
        - "danger": Fehler beim Erstellen der Lehrkraft

    Raises:
        Exception: Bei Datenbankfehlern.
    """
    lehrkraft = Lehrkraft()
    form.populate_obj(lehrkraft)

    # ✅ Neues Token generieren (überschreibt leeres Feld)
    lehrkraft.lehrkraft_token = token_urlsafe(TOKEN_LENGTH)

    try:
        state.db.session.add(lehrkraft)
        state.db.session.commit()

    except IntegrityError as e:  # ← Spezifisch zuerst!
        state.db.session.rollback()
        logger.error("Unique Constraint verletzt: %s", e)
        return ("Fehler beim Erstellen der Lehrkraft", "danger", None)
    except SQLAlchemyError as e:
        state.db.session.rollback()
        logger.error("Fehler beim Erstellen der Lehrkraft: %s", e)
        return ("Fehler beim Erstellen der Lehrkraft", "danger", None)

    else:
        logger.info("Lehrkraft %s erstellt.", lehrkraft.lehrkraft_id)
        return (f"{lehrkraft.full_name} wurde erfolgreich eingefügt", "success", lehrkraft)


def update_lehrkraft(form: LehrkraftForm, lehrkraft: Lehrkraft) -> tuple[Markup, Literal["success", "danger"]]:
    """Aktualisiert einen Lehrkraft aufgrund der Daten in Form.

    Args:
        form: Flask Form mit neuen Daten.
        lehrkraft: Lehrkraft, der aktualisiert wird.

    Returns:
        Tuple (Markup-Nachricht, Kategorie).
        - "success": Lehrkraft erfolgreich geändert
        - "danger": Fehler beim Ändern der Lehrkraft

    Raises:
        Exception: Bei Datenbankfehlern.
    """
    try:
        form.populate_obj(lehrkraft)
        state.db.session.commit()

    except Exception as e:
        state.db.session.rollback()
        logger.error("Fehler beim Update der Lehrkraft: %s", e)
        return (f"Fehler beim Update des Lehrkraft: {lehrkraft.full_name}", "danger")
    else:
        logger.info("Lehrkraft %s aktualisiert.", lehrkraft.full_name)
        return (f"Lehrkraft: {lehrkraft.full_name} wurde erfolgreich aktualisiert", "success")


def get_lehrkraft_liste() -> tuple[str, Literal["success", "warning", "danger"], list[Lehrkraft]]:
    """Lädt alle Lehrkräfte aus der DB, sortiert nach Nachname und Vorname.

    Returns:
        Tuple (message, category, list[Lehrkraft]).
        - "success": Lehrkräfte erfolgreich geladen
        - "warning": Keine Lehrkräfte in der Datenbank vorhanden
        - "danger": Fehler beim Laden, Liste ist leer

    Raises:
        Keine. Fehler werden geloggt und als Tuple zurückgegeben.
    """
    # Statement vor dem try-Block aufbauen, nur die Ausführung kann fehlschlagen
    stmt = state.db.select(Lehrkraft).order_by(
        Lehrkraft.lehrkraft_nachname,
        Lehrkraft.lehrkraft_vorname,
    )

    try:
        liste_lehrkraft = state.db.session.execute(stmt).scalars().all()

    except SQLAlchemyError as e:
        state.db.session.rollback()
        logger.error("DB-Fehler beim Laden der Lehrkräfteliste: %s", e)
        return ("Fehler beim Laden der Lehrkräfte.", "danger", [])

    except Exception as e:
        state.db.session.rollback()
        logger.exception("Unerwarteter Fehler beim Laden der Lehrkräfteliste: %s", e)
        return ("Unerwarteter Fehler beim Laden der Lehrkräfte.", "danger", [])

    else:
        if not liste_lehrkraft:
            logger.warning("Keine Lehrkräfte in der Datenbank gefunden.")
            return ("Keine Lehrkräfte vorhanden.", "warning", [])

        logger.info("%d Lehrkräfte geladen.", len(liste_lehrkraft))
        return ("", "success", liste_lehrkraft)

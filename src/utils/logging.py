import logging
from typing import Literal

from src.extensions import state
from src.forms import ConfigForm

# Import an deinen Modulpfad anpassen
from src.services.config_service import load_config


logger = logging.getLogger(__name__)

_LOG_FORMAT = "%(asctime)s - [%(module)s.py -> %(funcName)s():%(lineno)d] - %(levelname)s - %(message)s"

_LOG_LEVELS: dict[str, int] = {
    "DEBUG": logging.DEBUG,
    "INFO": logging.INFO,
    "WARNING": logging.WARNING,
    "ERROR": logging.ERROR,
    "CRITICAL": logging.CRITICAL,
}


def _quiet_external_loggers() -> None:
    """Setzt die Level der Flask- und Werkzeug-Logger auf einen ruhigen Wert.

    Returns:
        None
    """
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    logging.getLogger("flask").setLevel(logging.WARNING)


def setup_logging() -> None:
    """Konfiguriert das Logging für die Applikation beim Start.

    Returns:
        None
    """
    logging.basicConfig(
        filename=state.logfile,
        format=_LOG_FORMAT,
        encoding="utf-8",
        level=logging.WARNING,
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    _quiet_external_loggers()


def _set_logging_level(level_name: str) -> tuple[str, Literal["success", "danger"]]:
    """Ändert das Logging-Level zur Laufzeit.

    Args:
        level_name: Level-Name ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL").

    Returns:
        Tuple (message, category).
        - "success": Level geändert
        - "danger": Ungültiges Level oder Fehler beim Ändern

    Raises:
        Keine. Fehler werden geloggt und als Tuple zurückgegeben.
    """
    level_upper = level_name.upper()
    level = _LOG_LEVELS.get(level_upper)

    if level is None:
        logger.warning("Ungültiges Log-Level angegeben: %s", level_name)
        return (f"Ungültiges Log-Level: {level_name}", "danger")

    try:
        logging.getLogger().setLevel(level)

        # list() verhindert Fehler, falls während der Schleife neue Logger entstehen
        for logger_name in list(logging.root.manager.loggerDict):
            logging.getLogger(logger_name).setLevel(level)

        _quiet_external_loggers()

    except Exception as e:
        logger.exception("Fehler beim Ändern des Logging-Levels: %s", e)
        return ("Fehler beim Ändern des Logging-Levels.", "danger")

    else:
        logger.info("Logging-Level geändert auf: %s", level_upper)
        return (f"Logging-Level auf {level_upper} gesetzt.", "success")


def load_logging_level() -> tuple[str, Literal["success", "warning", "danger"]]:
    """Lädt das Logging-Level aus der DB und setzt es.

    Returns:
        Tuple (message, category).
        - "success": Level aus der Konfiguration gesetzt
        - "warning": Keine Konfiguration oder kein Log-Level hinterlegt
        - "danger": Fehler beim Laden oder Setzen des Levels

    Raises:
        Keine. Fehler werden geloggt und als Tuple zurückgegeben.
    """
    message, category, config = load_config()
    if category != "success":
        return (message, category)

    if not config.log_level:
        logger.warning("Kein Log-Level in der Konfiguration hinterlegt.")
        return ("Kein Log-Level hinterlegt.", "warning")

    return _set_logging_level(config.log_level)


def apply_logging_level_change(form: ConfigForm) -> tuple[str, Literal["success", "warning", "danger"]]:
    """Wendet das im Formular gewählte Logging-Level sofort an.

    Args:
        form: ConfigForm mit log_level-Feld.

    Returns:
        Tuple (message, category).
        - "success": Level geändert
        - "warning": Kein Level im Formular gewählt
        - "danger": Ungültiges Level oder Fehler beim Ändern

    Raises:
        Keine. Fehler werden geloggt und als Tuple zurückgegeben.
    """
    level_name = form.log_level.data
    if not level_name:
        logger.warning("Kein Log-Level im Formular gewählt, keine Änderung.")
        return ("Kein Log-Level ausgewählt.", "warning")

    return _set_logging_level(level_name)

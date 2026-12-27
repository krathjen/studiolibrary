"""Session-local translations. Never install a translator on Maya's QApplication."""
import logging
import os

from studiovendor import six
from studiovendor.Qt import QtCore
from studiolibrary import config
from studiolibrary import _messages


logger = logging.getLogger(__name__)
_ALIASES = {
    "zh": "zh_CN",
    "zh_cn": "zh_CN",
    "zh_hans": "zh_CN",
    "zh_hans_cn": "zh_CN",
    "zh_sg": "zh_CN",
}
CHOICES = ("auto", "en", "zh_CN")
_language = None
_messagesById = {}
_checked = {}


def preference():
    """User preference takes precedence over the studio configuration."""
    from studiolibrary.widgets import settings
    value = settings.get("interfaceLanguage", config.get("language", "en"))
    if value in CHOICES:
        return value
    if isinstance(value, six.string_types):
        return _ALIASES.get(value.lower().replace("-", "_"), "en")
    return "en"


def setPreference(value):
    """Store the next session's language without changing any live widgets."""
    from studiolibrary.widgets import settings
    if value not in CHOICES:
        raise ValueError("Unsupported language")
    settings.set("interfaceLanguage", value)


def language():
    """Resolve once on first use. Reload Studio Library to change languages."""
    global _language, _messagesById
    if _language is None:
        value = preference()
        if value == "auto":
            value = QtCore.QLocale.system().name()
        _language = _ALIASES.get(value.lower().replace("-", "_"), "en")
        if _language != "en":
            path = os.path.join(os.path.dirname(__file__), "locales", _language + ".json")
            try:
                _messagesById = _messages.readCatalog(path)
            except (IOError, ValueError) as error:
                logger.warning("Cannot load %s: %s", path, error)
                _messagesById = {}
    return _language


def _render(key, source, values):
    if key in _messagesById:
        if key not in _checked:
            try:
                _messages.validate(source, _messagesById[key])
                _checked[key] = _messagesById[key]
            except ValueError as error:
                logger.warning("Invalid translation for %s: %s", key, error)
                _checked[key] = None
        source = _checked[key] or source
    return six.text_type(source).format(**values)


def tr(id, english, **fields):
    """Resolve an invariant ID and interpolate user data exactly once."""
    language()
    return _render(id, english, fields)


def trn(id, count, singular, plural, **fields):
    """Use a local plural form but choose the English fallback independently."""
    locale = language()
    form = "one" if locale == "en" and count == 1 else "other"
    fields["count"] = count
    return _render(id + "." + form, singular if count == 1 else plural, fields)

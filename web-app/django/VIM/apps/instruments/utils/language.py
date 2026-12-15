import logging
from typing import Optional

from django.conf import settings

from VIM.apps.instruments.models import Language

logger = logging.getLogger(__name__)


def get_language(en_label: Optional[str]) -> Optional[Language]:
    """Return the Language with this English label, or None if there is none."""
    if not en_label:
        return None
    # en_label is not unique, so avoid .get() (MultipleObjectsReturned).
    return Language.objects.filter(en_label=en_label).first()


def get_language_or_default(en_label: Optional[str]) -> Language:
    """
    Return the Language with this English label, falling back to
    settings.DEFAULT_LANGUAGE when the label is empty or unknown
    (e.g. a truncated ?language= value from a crawler).
    """
    language = get_language(en_label)
    if language is not None:
        return language
    if en_label:
        logger.warning(
            "Unknown language %r, falling back to %s",
            en_label,
            settings.DEFAULT_LANGUAGE,
        )
    return Language.objects.get(en_label=settings.DEFAULT_LANGUAGE)

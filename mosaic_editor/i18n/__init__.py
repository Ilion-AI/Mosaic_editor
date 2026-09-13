# -*- coding: utf-8 -*-
"""i18n package: dictionary-based translations (ТЗ 1.5)."""
from .translations import (LANGUAGES, LANGUAGE_NAMES, instance, language,
                           set_language, tr)

__all__ = ["LANGUAGES", "LANGUAGE_NAMES", "tr", "set_language",
           "language", "instance"]

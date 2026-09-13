# -*- coding: utf-8 -*-
"""Lightweight dictionary-based i18n system (ТЗ 1.5).

Translations live in ``i18n/en.json`` and ``i18n/ru.json``.  ``tr("key")``
returns the translated string for the active language and falls back to
English, then to the key itself.  The module emits a Qt signal so the UI can
retranslate itself on the fly (Settings -> Language).
"""
import json
import os

from PyQt6.QtCore import QObject, pyqtSignal

from .. import config

LANGUAGES = ("en", "ru")
LANGUAGE_NAMES = {"en": "English", "ru": "Русский"}

_FALLBACK = "en"


class _I18n(QObject):
    """Global translation manager."""
    language_changed = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self._lang = _FALLBACK
        self._dicts = {}
        for lang in LANGUAGES:
            self._dicts[lang] = self._load(lang)

    @staticmethod
    def _load(lang):
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            lang + ".json")
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            return {}

    @property
    def language(self):
        return self._lang

    def set_language(self, lang):
        if lang not in LANGUAGES or lang == self._lang:
            return
        self._lang = lang
        self.language_changed.emit(lang)

    def tr(self, key, **kwargs):
        text = self._dicts.get(self._lang, {}).get(key)
        if text is None:
            text = self._dicts.get(_FALLBACK, {}).get(key, key)
        if kwargs:
            try:
                text = text.format(**kwargs)
            except (KeyError, IndexError, ValueError):
                pass
        return text


_instance = _I18n()


def tr(key, **kwargs):
    """Translate *key* using the active language."""
    return _instance.tr(key, **kwargs)


def set_language(lang):
    _instance.set_language(lang)


def language():
    return _instance.language


def instance():
    return _instance

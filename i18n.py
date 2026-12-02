"""Tiny translation layer for the ticket bot.

Every string lives in locales.json. Adding a language = adding one block there
and one label in locales.json -> meta.labels. No code change needed.
"""

import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
LOCALES_FILE = BASE_DIR / "locales.json"

with LOCALES_FILE.open(encoding="utf-8") as fp:
    _DATA = json.load(fp)

LANGUAGES: dict[str, dict[str, str]] = _DATA["languages"]
LABELS: dict[str, str] = _DATA["meta"]["labels"]
DEFAULT_LANG: str = _DATA["meta"].get("default", "en")

# Codes Discord sends in interaction.locale / guild.preferred_locale
_ALIASES = {
    "en-us": "en", "en-gb": "en", "en-au": "en",
    "th-th": "th",
    "zh-cn": "zh-CN", "zh-hans": "zh-CN", "zh-sg": "zh-CN",
    "zh-tw": "zh-TW", "zh-hant": "zh-TW", "zh-hk": "zh-TW",
    "pt-br": "pt", "pt-pt": "pt",
    "es-es": "es", "es-419": "es", "es-la": "es",
    "fr-fr": "fr", "de-de": "de", "it-it": "it", "nl-nl": "nl",
    "pl-pl": "pl", "ru-ru": "ru", "uk-ua": "uk", "tr-tr": "tr",
    "ar-sa": "ar", "sv-se": "sv", "ja-jp": "ja", "ko-kr": "ko",
    "vi-vn": "vi", "id-id": "id", "ms-my": "ms", "fil-ph": "fil",
    "tl": "fil", "tl-ph": "fil", "hi-in": "hi", "km-kh": "km",
}


def resolve_lang(code: str | None) -> str:
    """Map any language code/country code to one of our supported codes."""
    if not code:
        return DEFAULT_LANG
    raw = code.strip().replace("_", "-")
    if raw in LANGUAGES:
        return raw
    low = raw.lower()
    if low in _ALIASES:
        return _ALIASES[low]
    if low.split("-")[0] in LANGUAGES:
        return low.split("-")[0]
    return DEFAULT_LANG


SUPPORTED_TOKENS = {c.lower() for c in LANGUAGES} | set(_ALIASES)


def is_supported(code: str) -> bool:
    """True if the code is one we translate (code, alias or country variant)."""
    return bool(code) and code.strip().replace("_", "-").lower() in SUPPORTED_TOKENS


def label(code: str) -> str:
    return LABELS.get(code, code)


def choices() -> list[tuple[str, str]]:
    """(code, label) pairs, English first then alphabetical by label."""
    codes = sorted(LANGUAGES, key=lambda c: (c != DEFAULT_LANG, LABELS.get(c, c).lower()))
    return [(c, LABELS.get(c, c)) for c in codes]


class Translator:
    """t("panel_title") -> localized string, with {placeholders}."""

    def __init__(self, lang: str):
        self.lang = resolve_lang(lang)
        self.strings = LANGUAGES[self.lang]

    def __call__(self, key: str, **kwargs) -> str:
        text = self.strings.get(key) or LANGUAGES[DEFAULT_LANG].get(key, key)
        if kwargs:
            try:
                text = text.format(**kwargs)
            except (KeyError, IndexError):
                pass
        return text


def t(lang: str, key: str, **kwargs) -> str:
    return Translator(lang)(key, **kwargs)

"""Language catalog with pinned Top 15 common languages and BCP-47 tags."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class LanguageEntry:
    name: str
    native_name: str
    bcp47: str
    pinned: bool = False


PINNED_LANGUAGES: tuple[LanguageEntry, ...] = (
    LanguageEntry("English", "English", "en-US", pinned=True),
    LanguageEntry("Spanish", "Español", "es-ES", pinned=True),
    LanguageEntry("Hindi", "हिन्दी", "hi-IN", pinned=True),
    LanguageEntry("Mandarin Chinese", "中文 (简体)", "zh-CN", pinned=True),
    LanguageEntry("Arabic", "العربية", "ar-SA", pinned=True),
    LanguageEntry("Tagalog", "Tagalog / Filipino", "tl-PH", pinned=True),
    LanguageEntry("Vietnamese", "Tiếng Việt", "vi-VN", pinned=True),
    LanguageEntry("French", "Français", "fr-FR", pinned=True),
    LanguageEntry("Portuguese", "Português", "pt-BR", pinned=True),
    LanguageEntry("Russian", "Русский", "ru-RU", pinned=True),
    LanguageEntry("Korean", "한국어", "ko-KR", pinned=True),
    LanguageEntry("Japanese", "日本語", "ja-JP", pinned=True),
    LanguageEntry("Urdu", "اردو", "ur-PK", pinned=True),
    LanguageEntry("Bengali", "বাংলা", "bn-BD", pinned=True),
    LanguageEntry("Punjabi", "ਪੰਜਾਬੀ", "pa-IN", pinned=True),
)

OTHER_LANGUAGES: tuple[LanguageEntry, ...] = (
    LanguageEntry("Amharic", "አማርኛ", "am-ET"),
    LanguageEntry("Bulgarian", "Български", "bg-BG"),
    LanguageEntry("Burmese", "မြန်မာ", "my-MM"),
    LanguageEntry("Cantonese", "粵語 (繁體)", "zh-HK"),
    LanguageEntry("Catalan", "Català", "ca-ES"),
    LanguageEntry("Croatian", "Hrvatski", "hr-HR"),
    LanguageEntry("Czech", "Čeština", "cs-CZ"),
    LanguageEntry("Danish", "Dansk", "da-DK"),
    LanguageEntry("Dutch", "Nederlands", "nl-NL"),
    LanguageEntry("Farsi / Persian", "فارسی", "fa-IR"),
    LanguageEntry("Finnish", "Suomi", "fi-FI"),
    LanguageEntry("German", "Deutsch", "de-DE"),
    LanguageEntry("Greek", "Ελληνικά", "el-GR"),
    LanguageEntry("Gujarati", "ગુજરાતી", "gu-IN"),
    LanguageEntry("Haitian Creole", "Kreyòl ayisyen", "ht-HT"),
    LanguageEntry("Hebrew", "עברית", "he-IL"),
    LanguageEntry("Hungarian", "Magyar", "hu-HU"),
    LanguageEntry("Indonesian", "Bahasa Indonesia", "id-ID"),
    LanguageEntry("Italian", "Italiano", "it-IT"),
    LanguageEntry("Kannada", "ಕನ್ನಡ", "kn-IN"),
    LanguageEntry("Khmer", "ខ្មែរ", "km-KH"),
    LanguageEntry("Malay", "Bahasa Melayu", "ms-MY"),
    LanguageEntry("Malayalam", "മലയാളം", "ml-IN"),
    LanguageEntry("Marathi", "मराठी", "mr-IN"),
    LanguageEntry("Nepali", "नेपाली", "ne-NP"),
    LanguageEntry("Norwegian", "Norsk", "nb-NO"),
    LanguageEntry("Polish", "Polski", "pl-PL"),
    LanguageEntry("Romanian", "Română", "ro-RO"),
    LanguageEntry("Serbian", "Српски", "sr-RS"),
    LanguageEntry("Sinhala", "සිංහල", "si-LK"),
    LanguageEntry("Slovak", "Slovenčina", "sk-SK"),
    LanguageEntry("Somali", "Soomaali", "so-SO"),
    LanguageEntry("Swahili", "Kiswahili", "sw-KE"),
    LanguageEntry("Swedish", "Svenska", "sv-SE"),
    LanguageEntry("Tamil", "தமிழ்", "ta-IN"),
    LanguageEntry("Telugu", "తెలుగు", "te-IN"),
    LanguageEntry("Thai", "ไทย", "th-TH"),
    LanguageEntry("Turkish", "Türkçe", "tr-TR"),
    LanguageEntry("Ukrainian", "Українська", "uk-UA"),
)

ALL_LANGUAGES: tuple[LanguageEntry, ...] = PINNED_LANGUAGES + OTHER_LANGUAGES
LANGUAGE_BY_NAME: dict[str, LanguageEntry] = {entry.name: entry for entry in ALL_LANGUAGES}


def get_language_entry(name: str) -> LanguageEntry | None:
    """Case-insensitive lookup for a language entry by English name."""
    if name in LANGUAGE_BY_NAME:
        return LANGUAGE_BY_NAME[name]
    lowered = name.strip().lower()
    for entry in ALL_LANGUAGES:
        if entry.name.lower() == lowered:
            return entry
    return None


def filter_languages(query: str) -> list[LanguageEntry]:
    """Filter languages matching English name, native name, or BCP-47 tag."""
    q = query.strip().lower()
    if not q:
        return list(ALL_LANGUAGES)
    return [
        entry
        for entry in ALL_LANGUAGES
        if q in entry.name.lower()
        or q in entry.native_name.lower()
        or q in entry.bcp47.lower()
    ]

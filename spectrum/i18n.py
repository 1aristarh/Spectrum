"""Small two-language dictionary (English / Bulgarian). The language is kept in a cookie."""
from flask import request

LANGS = ("en", "bg")

STR = {
    "home": ("Home", "Начало"), "phones": ("Phones", "Телефони"), "compare": ("Compare", "Сравнение"),
    "sources": ("Sources", "Източници"), "donate": ("Donate", "Дарения"), "admin": ("Admin", "Админ"),
    "signin": ("Sign in", "Вход"), "signup": ("Create account", "Регистрация"), "signout": ("Sign out", "Изход"),
    "search": ("Search", "Търсене"), "search_ph": ("Search phones, pages and people", "Търси телефони, страници и хора"),
    "theme": ("Theme", "Тема"),
    "hero_h": ("Every phone. One place.", "Всеки телефон. На едно място."),
    "hero_p": ("Specs, repairability and camera and display scores from public sources, merged and updated every day. No ads.",
               "Спецификации, ремонтопригодност и оценки за камера и дисплей от публични източници, обновявани всеки ден. Без реклами."),
    "browse": ("Browse phones", "Разгледай телефоните"), "news": ("From the team", "От екипа"),
    "latest": ("Latest phones", "Най-нови телефони"), "repairable": ("Most repairable", "Най-ремонтопригодни"),
    "all": ("See all", "Виж всички"), "search_phones": ("Search phones", "Търси телефон"), "all_brands": ("All brands", "Всички марки"),
    "newest": ("Newest", "Най-нови"), "repair": ("Repairability", "Ремонтопригодност"), "camera": ("Camera", "Камера"),
    "name": ("Name", "Име"), "loading": ("Loading more", "Зареждане"), "no_match": ("No phones match.", "Няма съвпадения."),
    "specs": ("Specs", "Спецификации"), "reviews": ("Reviews", "Ревюта"), "display": ("Display", "Дисплей"),
    "selfie": ("Selfie", "Селфи камера"), "our_score": ("Our score", "Нашата оценка"),
    "view360": ("View 360° on PhoneArena", "360° изглед в PhoneArena"), "save": ("Save", "Запази"), "saved": ("Saved", "Запазен"),
    "write_review": ("Write a review", "Напиши ревю"), "to_compare": ("to compare", "за сравнение"), "clear": ("Clear", "Изчисти"),
    "pick_two": ("Pick 2 or 3 phones with the + button in the catalog.", "Избери 2 или 3 телефона с бутона + в каталога."),
    "back": ("All phones", "Всички телефони"), "pages": ("Pages", "Страници"), "people": ("People", "Хора"),
    "suggestions": ("Suggestions", "Предложения"), "see_all_results": ("See all results in the catalog", "Виж всички резултати в каталога"),
    "no_results": ("No results", "Няма резултати"),
    "sources_intro": ("Spectrum merges public information and always links back. Data refreshes daily. If a source has no score for a phone, we show nothing for it.",
                      "Spectrum обединява публична информация и винаги посочва източника. Данните се обновяват всеки ден. Ако източник няма оценка за телефон, не показваме нищо."),
    "support": ("Support Spectrum", "Подкрепи Spectrum"),
    "support_p": ("Spectrum is free and has no ads. Donations pay for hosting and keep the data updated every day.",
                  "Spectrum е безплатен и без реклами. Даренията плащат хостинга и поддържат данните обновени."),
    "scan": ("Scan with Revolut", "Сканирай с Revolut"),
    "footer": ("Spectrum · no ads · data from GSMArena, DXOMARK, iFixit and Wikidata", "Spectrum · без реклами · данни от GSMArena, DXOMARK, iFixit и Wikidata"),
}


def get_lang():
    lang = request.cookies.get("lang", "en")
    return lang if lang in LANGS else "en"


def t(key):
    pair = STR.get(key)
    if pair is None:
        return key
    return pair[LANGS.index(get_lang())]

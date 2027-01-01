"""Słownik typowych symboli sennych.

Znaczenia to krótkie, tradycyjne skojarzenia — punkt wyjścia do własnych notatek,
nie wykładnia snu. Aliasy obejmują częste odmiany, więc „wody” trafia w symbol „woda”.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

_FOLD = str.maketrans("ąęćłńóśźż", "aeclnoszz")


def fold(value: str) -> str:
    return value.casefold().translate(_FOLD)


@dataclass(frozen=True)
class Entry:
    name: str
    meaning: str
    aliases: tuple[str, ...] = ()


ENTRIES: tuple[Entry, ...] = (
    Entry("woda", "emocje, nieświadomość, nurt który niesie", ("wody", "wodzie", "wodą", "wodę", "wód")),
    Entry("morze", "głębia uczuć, bezkres, coś większego od ciebie", ("morza", "morzu", "morzem", "ocean", "oceanu", "oceanem", "oceanie")),
    Entry("rzeka", "upływ czasu, kierunek życia", ("rzeki", "rzece", "rzekę", "rzeką")),
    Entry("jezioro", "spokojne albo stojące emocje", ("jeziora", "jeziorze", "jeziorem")),
    Entry("deszcz", "oczyszczenie, smutek, ulga", ("deszczu", "deszczem", "ulewa", "ulewy", "ulewie")),
    Entry("powódź", "emocje, które wymknęły się spod kontroli", ("powodzi", "powodzią")),
    Entry("ogień", "pasja, gniew, przemiana", ("ognia", "ogniu", "ogniem", "płomień", "płomienia", "płomienie", "płomieni", "pożar", "pożaru", "pożarem")),
    Entry("dom", "ja, poczucie bezpieczeństwa, własne życie", ("domu", "domem", "domy", "domów")),
    Entry("drzwi", "przejście, szansa, granica", ("drzwiami", "drzwiom")),
    Entry("okno", "perspektywa, tęsknota, kontakt ze światem", ("okna", "oknie", "oknem", "okien")),
    Entry("lustro", "obraz siebie, konfrontacja", ("lustra", "lustrze", "lustrem", "luster", "zwierciadło", "zwierciadła", "zwierciadle")),
    Entry("klucz", "rozwiązanie, dostęp, tajemnica", ("klucza", "kluczu", "kluczem", "klucze", "kluczy")),
    Entry("schody", "przejście między stanami, awans albo lęk przed zmianą", ("schodach", "schodami", "schodów")),
    Entry("piwnica", "to, co ukryte, stare lęki", ("piwnicy", "piwnicę", "piwnicą")),
    Entry("strych", "wspomnienia odłożone na później", ("strychu", "strychem")),
    Entry("latanie", "wolność, uniesienie, ucieczka od ciężaru", ("latam", "latałem", "latałam", "leciałem", "leciałam", "fruwałem", "fruwałam", "fruwam", "unosiłem", "unosiłam")),
    Entry("spadanie", "utrata kontroli, lęk, zawód", ("spadałem", "spadałam", "spadłem", "spadłam", "spadamy")),
    Entry("pościg", "presja, unikanie, coś dopomina się uwagi", ("gonił", "goniła", "gonili", "uciekałem", "uciekałam", "ścigany", "ścigana", "pogoń", "pogoni")),
    Entry("zęby", "lęk o siłę, wizerunek, utratę kontroli", ("zębów", "zębom", "zębami", "zęba", "zębie", "zębem")),
    Entry("śmierć", "koniec etapu, przemiana — rzadko dosłowna przepowiednia", ("śmierci", "umarły", "umarła", "umarli", "trup", "trupa", "zwłoki")),
    Entry("pogrzeb", "pożegnanie, domknięcie", ("pogrzebu", "pogrzebem", "cmentarz", "cmentarza", "cmentarzu", "grób", "grobu", "grobem")),
    Entry("dziecko", "początek, bezbronność, dawne ja", ("dziecka", "dziecku", "dzieckiem", "niemowlę", "niemowlęcia", "niemowlęciem")),
    Entry("matka", "opieka, źródło, relacja z matką", ("matki", "matkę", "matką", "mama", "mamy", "mamę", "mamą", "mamie")),
    Entry("ojciec", "autorytet, oparcie, relacja z ojcem", ("ojca", "ojcu", "ojcem", "tata", "taty", "tatę", "tatą", "tacie")),
    Entry("wąż", "instynkt, lęk, uzdrowienie albo zagrożenie", ("węża", "wężu", "wężem", "węże", "węży", "żmija", "żmii")),
    Entry("pająk", "uwikłanie, cierpliwość, sieć spraw", ("pająka", "pająku", "pająkiem", "pająki", "pająków")),
    Entry("pies", "lojalność, instynkt, przyjaźń", ("psa", "psu", "psem", "psy", "psów")),
    Entry("kot", "niezależność, intuicja, czułość na dystans", ("kota", "kotu", "kotem", "koty", "kotów")),
    Entry("ptak", "wiadomość, wolność, dusza w ruchu", ("ptaka", "ptaku", "ptakiem", "ptaki", "ptaków")),
    Entry("koń", "napęd, siła, popęd", ("konia", "koniu", "koniem", "konie", "koni")),
    Entry("ryba", "treść z głębi, coś wymyka się spod powierzchni", ("ryby", "rybę", "rybą", "rybie")),
    Entry("motyl", "przemiana, lekkość po trudnym etapie", ("motyla", "motylem", "motyle", "motyli")),
    Entry("sowa", "czujność, wiedza, nocne widzenie", ("sowy", "sowę", "sową", "sowie")),
    Entry("las", "nieznane, zagubienie albo schronienie", ("lasu", "lesie", "lasem", "lasy", "lasów")),
    Entry("drzewo", "korzenie, wzrost, ród", ("drzewa", "drzewie", "drzewem")),
    Entry("góra", "cel, wysiłek, szerszy widok", ("góry", "górze", "górą", "szczyt", "szczytu")),
    Entry("jaskinia", "wnętrze, ukryte miejsce, powrót do źródła", ("jaskini", "jaskinię", "jaskinią")),
    Entry("droga", "kierunek, wybór, etap podróży", ("drodze", "drogę", "drogą", "ścieżka", "ścieżki", "ścieżce", "ścieżkę")),
    Entry("most", "połączenie dwóch światów, przejście", ("mostu", "moście", "mostem", "mosty")),
    Entry("pociąg", "zbiorowy los, termin, coś co odjeżdża", ("pociągu", "pociągiem", "pociągi")),
    Entry("samochód", "własne sterowanie życiem", ("samochodu", "samochodzie", "samochodem", "auto", "auta", "autem", "aucie")),
    Entry("samolot", "szybka zmiana, dystans, ambicja", ("samolotu", "samolocie", "samolotem")),
    Entry("szkoła", "ocena, dawne role, niedokończona lekcja", ("szkoły", "szkole", "szkołę", "szkołą")),
    Entry("egzamin", "sprawdzian, lęk przed oceną", ("egzaminu", "egzaminie", "egzaminem", "sprawdzian", "sprawdzianu")),
    Entry("nagość", "odsłonięcie, wstyd, autentyczność", ("nagi", "naga", "nago", "nadzy", "rozebrany", "rozebrana")),
    Entry("labirynt", "zagadka bez prostego wyjścia", ("labiryntu", "labiryncie", "labiryntem")),
    Entry("księżyc", "noc, intuicja, cykle", ("księżyca", "księżycu", "księżycem")),
    Entry("słońce", "jasność, energia, świadomość", ("słońca", "słońcu", "słońcem")),
    Entry("gwiazda", "droga, nadzieja, punkt orientacyjny", ("gwiazdy", "gwieździe", "gwiazdę", "gwiazdą")),
    Entry("krew", "żywotność, więź, rana", ("krwi", "krwią")),
    Entry("śnieg", "cisza, zawieszenie, chłód emocji", ("śniegu", "śniegiem", "śnieżyca")),
    Entry("burza", "konflikt, katharsis, nagła zmiana", ("burzy", "burzę", "burzą", "piorun", "pioruna", "błyskawica", "błyskawicy")),
    Entry("ciemność", "niewiadoma, lęk, teren przed rozpoznaniem", ("ciemności", "ciemnością", "mrok", "mroku", "mrokiem")),
    Entry("światło", "zrozumienie, ulga, prowadzenie", ("światła", "świetle", "światłem")),
    Entry("cień", "odrzucana część siebie", ("cienia", "cieniu", "cieniem", "cienie", "cieni")),
    Entry("anioł", "opieka, wiadomość, łagodność", ("anioła", "aniele", "aniołem", "anioły")),
    Entry("diabeł", "pokuszenie, tłumiony impuls, strach", ("diabła", "diable", "diabłem", "demon", "demona", "demonem")),
    Entry("nieznajomy", "nieznana część siebie albo nowa osoba", ("nieznajoma", "nieznajomego", "nieznajomą", "obcy", "obca", "obcego")),
    Entry("tłum", "presja społeczna, anonimowość", ("tłumu", "tłumie", "tłumem")),
    Entry("telefon", "wiadomość, którą trudno odebrać albo przekazać", ("telefonu", "telefonie", "telefonem")),
    Entry("zegar", "czas, termin, spóźniony niepokój", ("zegara", "zegarze", "zegarem")),
    Entry("pieniądze", "wartość, bezpieczeństwo, wymiana", ("pieniędzy", "pieniędzmi", "pieniądz", "gotówka", "gotówki")),
    Entry("książka", "wiedza, zapisana historia, wskazówka", ("książki", "książce", "książkę", "książką")),
    Entry("wyspa", "odosobnienie, azyl", ("wyspy", "wyspie", "wyspę", "wyspą")),
    Entry("statek", "wspólna podróż przez emocje", ("statku", "statkiem", "okręt", "okrętu", "okrętem")),
    Entry("tonięcie", "przytłoczenie, brak oddechu", ("tonąłem", "tonęłam", "utonąłem", "utonęłam", "topiel")),
    Entry("uwięzienie", "brak wyjścia, zobowiązanie, bezradność", ("uwięziony", "uwięziona", "więzienie", "więzieniu", "nie mogłem wyjść", "nie mogłam wyjść")),
    Entry("włosy", "siła, tożsamość, coś co odrasta", ("włosów", "włosom", "włosami")),
    Entry("ręce", "sprawczość, kontakt, trzymanie", ("ręka", "ręki", "rękę", "ręką", "dłoń", "dłoni", "dłonią", "dłonie")),
    Entry("oczy", "widzenie, bycie widzianym, świadomość", ("oko", "oka", "oku", "okiem")),
    Entry("serce", "uczucie, centrum, odwaga", ("serca", "sercu", "sercem")),
    Entry("ciąża", "coś dojrzewa, zanim będzie gotowe", ("ciąży", "ciążą", "ciężarna", "ciężarną")),
    Entry("ślub", "związek, zobowiązanie, połączenie", ("ślubu", "ślubie", "ślubem", "wesele", "wesela", "weselu")),
    Entry("spóźnienie", "presja terminu, poczucie że coś ucieka", ("spóźniłem", "spóźniłam", "spóźniony", "spóźniona")),
    Entry("zagubienie", "brak kierunku, szukanie drogi", ("zgubiłem", "zgubiłam", "zgubiony", "zgubiona", "błądziłem", "błądziłam", "zabłądziłem", "zabłądziłam")),
)

_BY_NAME: dict[str, Entry] = {}
_BY_ALIAS: dict[str, str] = {}


def _build() -> None:
    for entry in ENTRIES:
        _BY_NAME[fold(entry.name)] = entry
        for alias in (entry.name, *entry.aliases):
            key = fold(alias)
            previous = _BY_ALIAS.get(key)
            if previous and previous != entry.name:
                raise RuntimeError(f"Alias {alias!r} należy równocześnie do {previous!r} i {entry.name!r}")
            _BY_ALIAS[key] = entry.name


_build()


def get(name: str) -> Entry | None:
    return _BY_NAME.get(fold(name))


def canonical(name: str) -> str:
    collapsed = " ".join(name.split())
    return _BY_ALIAS.get(fold(collapsed), collapsed)


def aliases_for(name: str) -> list[str]:
    entry = get(name)
    raw = (entry.name, *entry.aliases) if entry else (name.strip(),)
    result: list[str] = []
    seen: set[str] = set()
    for item in raw:
        key = fold(item)
        if not item or key in seen:
            continue
        seen.add(key)
        result.append(item)
    return result


def match_terms(
    text: str,
    extra: dict[str, tuple[str, ...]] | None = None,
    skip: set[str] | None = None,
) -> list[str]:
    """Zwraca kanoniczne nazwy symboli znalezione w tekście, od lewej nie — w kolejności słownika trafień."""
    if not text or not text.strip():
        return []
    skipped = {fold(name) for name in (skip or set())}
    lexicon_names = {fold(entry.name) for entry in ENTRIES}
    terms: list[tuple[str, str]] = []
    used_alias: set[str] = set()
    for entry in ENTRIES:
        if fold(entry.name) in skipped:
            continue
        for alias in (entry.name, *entry.aliases):
            terms.append((alias, entry.name))
            used_alias.add(fold(alias))
    for name, aliases in (extra or {}).items():
        if fold(name) in skipped or fold(name) in lexicon_names:
            continue
        for alias in aliases:
            if fold(alias) in used_alias:
                continue
            terms.append((alias, name))
            used_alias.add(fold(alias))
    terms.sort(key=lambda item: len(item[0]), reverse=True)

    occupied: list[tuple[int, int]] = []
    found: list[str] = []
    seen: set[str] = set()
    for alias, name in terms:
        alias = alias.strip()
        if len(alias) < 2:
            continue
        pattern = re.compile(rf"(?<!\w){re.escape(alias)}(?!\w)", re.IGNORECASE)
        for match in pattern.finditer(text):
            span = match.span()
            if any(span[0] < end and span[1] > start for start, end in occupied):
                continue
            occupied.append(span)
            key = fold(name)
            if key not in seen:
                seen.add(key)
                found.append(name)
    return found

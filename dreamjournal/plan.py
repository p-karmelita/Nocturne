"""Plan jednej nocy pod świadomy sen.

Wejściem jest godzina gaszenia światła i wybrane techniki. Godzina próby
wychodzi z rytmu snu, nie z osobnego pola. Opisy są skrótem praktyki.
"""

from __future__ import annotations

from Nocturne.dreamjournal.techniques import BY_ID, CATALOG, normalize

DAY = 24 * 60
ATTEMPT_AFTER = 6 * 60
MORNING_AFTER = 8 * 60
NAP_WAKE_AFTER = 7 * 60 + 30
QUIET_BEFORE_NAP = 45
NAP_LENGTH = 60
EVENING_LEAD = 20
CUE_AFTER = 25
CAT_SHIFT = 90

MILD_LINE = "następnym razem, gdy będę śnić, przypomnę sobie, że śnię"

# Budzik w drugiej połowie nocy, także bez osobno zaznaczonego WBTB.
ALARM_IDS = frozenset({
    "mild", "vild", "ssild", "fild", "dcim", "prog", "fac", "wild",
    "liczenie", "kotwica", "canwild", "wbtb",
})
# Wstanie z łóżka. SAT zostaje w pościeli, dopóki nie ma którejś z tych technik.
GET_UP_IDS = frozenset({
    "wbtb", "mild", "vild", "ssild", "prog", "fac", "wild", "liczenie",
})
LEAD_ORDER = (
    "prog", "fac", "wild", "ssild", "mild", "vild", "sat", "liczenie", "kotwica", "mantra",
)
STILL_LEADS = frozenset({"sat", "kotwica", "mantra"})
_ORDER = [item.id for item in CATALOG]


def compose(time: str, technique_ids: list[str] | None) -> dict:
    bedtime = _parse_time(time)
    chosen = normalize(technique_ids)
    if not chosen:
        raise ValueError("Wybierz co najmniej jedną technikę.")
    selected = set(chosen)
    alarm = _has_alarm(selected)
    getting_up = bool(selected & GET_UP_IDS)
    nap_primary = "drzemka" in selected and not alarm
    attempt = bedtime + ATTEMPT_AFTER if alarm else None
    awake = _awake_minutes(selected) if getting_up else 0
    returned = attempt + awake if attempt is not None and getting_up else None
    if nap_primary:
        morning = bedtime + NAP_WAKE_AFTER
    else:
        morning = bedtime + MORNING_AFTER
    nap_start = morning + QUIET_BEFORE_NAP if nap_primary else None
    steps = _steps(bedtime, selected, alarm, getting_up, attempt, awake, returned, morning, nap_start)
    lead_ids = _summary_leads(selected, getting_up, nap_primary)
    return {
        "bedtime": _fmt(bedtime),
        "attempt": _fmt(attempt) if attempt is not None else "",
        "morning": _fmt(morning),
        "awake_minutes": awake,
        "summary": _summary(
            bedtime, attempt, morning, awake, selected, nap_primary, lead_ids, nap_start,
        ),
        "steps": steps,
    }


def _parse_time(value: str) -> int:
    text = str(value or "").strip()
    if len(text) != 5 or text[2] != ":":
        raise ValueError("Godzina ma mieć postać HH:MM.")
    hour, minute = text[:2], text[3:]
    if not hour.isdigit() or not minute.isdigit():
        raise ValueError("Godzina ma mieć postać HH:MM.")
    parsed_hour, parsed_minute = int(hour), int(minute)
    if parsed_hour > 23 or parsed_minute > 59:
        raise ValueError("Godzina ma mieć postać HH:MM.")
    return parsed_hour * 60 + parsed_minute


def _fmt(minutes: int) -> str:
    minutes %= DAY
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def _codes(selected: set[str]) -> list[str]:
    return [BY_ID[item_id].code for item_id in _ORDER if item_id in selected]


def _step(clock: int | None, title: str, text: str, codes: set[str]) -> dict:
    return {
        "clock": "" if clock is None else _fmt(clock),
        "title": title,
        "text": " ".join(part for part in text.split() if part),
        "codes": _codes(codes),
    }


def _join(parts: list[str]) -> str:
    return " ".join(part.strip() for part in parts if part and part.strip())


def _has_alarm(selected: set[str]) -> bool:
    return bool(selected & ALARM_IDS)


def _awake_minutes(selected: set[str]) -> int:
    if "prog" in selected and not (selected & {"mild", "vild", "ssild"}):
        return 10
    if "ssild" in selected and "mild" not in selected:
        return 10
    return 20


def _summary(
    bedtime: int,
    attempt: int | None,
    morning: int,
    awake: int,
    selected: set[str],
    nap_primary: bool,
    lead_ids: set[str],
    nap_start: int | None,
) -> str:
    bed = _fmt(bedtime)
    wake = _fmt(morning)
    if nap_primary and nap_start is not None:
        named = f" W drzemce zostaje {_lead_phrase(lead_ids)}." if lead_ids else ""
        return (
            f"Gasną światła o {bed}. Tej nocy nie ma budzika w środku snu. "
            f"Rano wstajesz o {wake}, przez {QUIET_BEFORE_NAP} minut zostajesz w ciszy "
            f"i o {_fmt(nap_start)} kładziesz się na drzemkę.{named}"
        )
    if attempt is None:
        extra = ""
        if "deild" in selected or "void" in selected or "lancuch" in selected:
            extra = " Każde przebudzenie wprost ze snu jest próbą powrotu, bez budzika o wyznaczonej godzinie."
        elif selected <= {"dild", "dziennik", "testy", "ada", "tholey", "milam", "inkubacja", "sugestia", "mantra", "cat", "sygnaly"}:
            if "dild" in selected:
                extra = " DILD nie jest rytuałem na poduszkę. To nazwa świadomości, która zapala się w środku sceny."
        return f"Gasną światła o {bed}.{extra} Pobudka o {wake}."
    att = _fmt(attempt)
    if awake:
        return (
            f"Gasną światła o {bed}. Próba o {att}, po sześciu godzinach, "
            "na końcu okna czterech i pół do sześciu godzin. "
            f"Wstajesz na {awake} minut i wracasz o {_fmt(attempt + awake)}. "
            f"W łóżku zostaje {_lead_phrase(lead_ids)}. Pobudka o {wake}."
        )
    return (
        f"Gasną światła o {bed}. O {att} cichy alarm, przy którym nie wstajesz i nie sięgasz po telefon. "
        f"W łóżku zostaje {_lead_phrase(lead_ids)}. Pobudka o {wake}."
    )


def _lead_phrase(lead_ids: set[str]) -> str:
    names = _codes(lead_ids)
    if not names:
        return "sam zamiar rozpoznania snu"
    if len(names) == 1:
        return names[0]
    return f"{', '.join(names[:-1])} i {names[-1]}"


def _summary_leads(selected: set[str], getting_up: bool, nap_primary: bool) -> set[str]:
    pool = set(selected)
    if nap_primary or getting_up:
        acted = _lead(pool)
    else:
        if "dcim" in pool:
            return {"dcim"} | _backup_ids(pool, {"dcim"})
        acted = _lead(pool & STILL_LEADS)
        if acted is None and "canwild" in pool:
            return {"canwild"} | ({"fild"} if "fild" in pool else set())
        if acted is None and "fild" in pool:
            return {"fild"}
    if acted is None:
        return set()
    _title, _text, absorbed = acted
    return absorbed


def _steps(
    bedtime: int,
    selected: set[str],
    alarm: bool,
    getting_up: bool,
    attempt: int | None,
    awake: int,
    returned: int | None,
    morning: int,
    nap_start: int | None,
) -> list[dict]:
    steps: list[dict] = []
    if "cat" in selected:
        steps.append(_cat_step(bedtime, alarm, nap_start is not None))
    for item_id, title, text in _day_pieces(bedtime, selected):
        clock = bedtime - 60 if item_id == "testy" else None
        steps.append(_step(clock, title, text, {item_id}))
    evening = _evening(bedtime, selected, alarm)
    if evening is not None:
        steps.append(evening)
    steps.append(_lights_out(bedtime, selected, alarm, nap_start is not None))
    spontaneous = _spontaneous(selected, alarm, getting_up)
    if spontaneous is not None:
        steps.append(spontaneous)
    if attempt is not None and getting_up:
        steps.append(_get_up(attempt, awake, selected))
        steps.append(_return(returned, selected))
    elif attempt is not None:
        steps.append(_still(attempt, selected))
    cue_at = _cue_clock(bedtime, returned, attempt, nap_start)
    if "sygnaly" in selected and cue_at is not None:
        steps.append(_cue(cue_at))
    if nap_start is not None:
        steps.extend(_nap(morning, nap_start, selected))
    else:
        steps.append(_morning(morning, selected))
    if "drzemka" in selected and alarm:
        steps.append(_spare_nap())
    return steps


def _cat_step(bedtime: int, alarm: bool, nap: bool) -> dict:
    usual = bedtime + MORNING_AFTER
    earlier = usual - CAT_SHIFT
    text = (
        f"CAT to tydzień, nie jedna noc. Zwykła pobudka o {_fmt(usual)}, "
        f"wcześniejsza o {_fmt(earlier)}, czyli {CAT_SHIFT} minut wcześniej. "
        "Przez siedem dni wstawaj o wcześniejszej godzinie i nie oczekuj świadomych snów: przesuwa się zegar. "
        "Od ósmego dnia naprzemiennie zwykły poranek i wcześniejszy. "
        "Wcześniejszy ranek jest na zapis snu, nie na drzemkę do południa. "
        "Także w dni późniejszej pobudki zasypiaj z zamiarem, że rano sprawdzisz, czy śnisz."
    )
    if alarm:
        text += (
            f" Tej nocy zostaw budzik poranka o {_fmt(usual)}. "
            f"Przesunięcie o {CAT_SHIFT} minut należy do innych dni."
        )
    elif nap:
        text += " Tej nocy rano jest drzemka, więc nie skracaj pobudki o 90 minut tego samego ranka."
    else:
        text += " Tej nocy wybierz jedną z tych dwóch godzin według dnia protokołu."
    return _step(None, "Dwa poranki", text, {"cat"})


def _day_pieces(bedtime: int, selected: set[str]) -> list[tuple[str, str, str]]:
    pieces: list[tuple[str, str, str]] = []
    if "ada" in selected:
        pieces.append((
            "ada",
            "Świadomość w dzień",
            "Kilka razy dziennie zatrzymaj się na pół minuty. Nazwij trzy rzeczy, które widzisz, "
            "jedną, którą słyszysz, i kontakt ciała z krzesłem albo podłogą. "
            "Zapytaj, czy to składa się w zwykłą jawę. We śnie ciąg zdarzeń często nie ma początku.",
        ))
    if "tholey" in selected:
        pieces.append((
            "tholey",
            "Pytanie w dzień",
            "Przy zwykłych czynnościach sprawdzaj niespójności: jak tu trafiłeś, czy twarze są stałe, czy miejsce ma sens. "
            "To ma być prawdziwe pytanie, nie hasło.",
        ))
    if "milam" in selected:
        pieces.append((
            "milam",
            "Nietrwałość w dzień",
            "Kilka razy zauważ, że obraz, dźwięk i myśl trwają tylko chwilę. "
            "To samo nastawienie ma być przy zasypianiu gotowością, nie ćwiczeniem na siłę.",
        ))
    if "sygnaly" in selected:
        pieces.append((
            "sygnaly",
            "Umowa na sygnał",
            "Umów się, co oznacza sygnał. Na przykład błysk albo krótki dźwięk to moment testu rzeczywistości. "
            "Bez tej umowy znak w śnie nic nie znaczy. Sam sygnał przyjdzie później, w REM, nie przy gaszeniu światła.",
        ))
    if "testy" in selected:
        pieces.append((
            "testy",
            "Ostatni test",
            "W ciągu dnia rób kilka prawdziwych sprawdzeń: przy czymś dziwnym, przy progu, lustrze albo znaku z dziennika. "
            "Pytaj „czy ja śnię?” poważnie. Zatkaj nos i spróbuj wdechu, policz palce albo przeczytaj tekst drugi raz. "
            f"Ostatni taki test zrób o {_fmt(bedtime - 60)}, około godziny przed snem. "
            "Po teście rozglądaj się jeszcze sekundę, jakby odpowiedź mogła być inna.",
        ))
    return pieces


def _evening(bedtime: int, selected: set[str], alarm: bool) -> dict | None:
    parts: list[str] = []
    codes: set[str] = set()
    if "dziennik" in selected:
        codes.add("dziennik")
        parts.append(
            "Połóż notes przy łóżku. Możesz dopisać znak snu, ale rano najpierw łapiesz obraz, zanim sięgniesz po kartkę."
        )
        if "deild" in selected or "void" in selected or "lancuch" in selected:
            parts.append("Gdy ockniesz się w nocy prosto ze snu, nie sięgaj po notes. Światło i ruch zamykają powrót.")
    if "tholey" in selected:
        codes.add("tholey")
        parts.append("Przypomnij jeden dzienny moment pytania i powiedz, że następny raz zapytasz już we śnie.")
    if "inkubacja" in selected:
        codes.add("inkubacja")
        parts.append(
            "Jednym zdaniem nazwij, co ma się pojawić, i przez minutę zobacz pierwszy kadr. "
            "Dołóż intencję, że gdy scena wróci, rozpoznasz sen."
        )
    if "vild" in selected or "sat" in selected:
        codes.update({"vild", "sat"} & selected)
        parts.append(
            "Ułóż jedną scenę na kilka sekund, z momentem, w którym wiesz, że śnisz. "
            "Patrzysz z własnych oczu, bez dokładania nowych wątków."
        )
    if "mild" in selected:
        codes.add("mild")
        parts.append(
            "Wybierz znak snu i zdanie, które powtórzysz później: "
            f"„{MILD_LINE}”. Teraz tylko je przygotuj."
        )
        if alarm:
            parts.append("Pełne powtórzenie zostaw na powrót do łóżka, nie na samo gaszenie światła.")
    if not parts:
        return None
    return _step(bedtime - EVENING_LEAD, "Przed snem", _join(parts), codes)


def _lights_out(bedtime: int, selected: set[str], alarm: bool, nap: bool) -> dict:
    parts: list[str] = []
    codes: set[str] = set()
    later = alarm or nap
    if "sugestia" in selected:
        codes.add("sugestia")
        parts.append(
            "W łóżku przyjmij, że świadomy sen jest zwykłą możliwością tej nocy. "
            "Poczuj to jak coś postanowionego, przestań formułować zdania i zasypiaj."
        )
    if "mantra" in selected:
        codes.add("mantra")
        if later or "sat" in selected:
            parts.append(
                "Jedno krótkie zdanie na jeden oddech i zaraz je puść. "
                "Dłuższa mantra przy gaszeniu światła tylko odwleka sen. Właściwa próba jest później."
            )
        else:
            parts.append(
                "Wybierz zdanie, które mieści się w jednym oddechu, na przykład „to jest sen”. "
                "Powtarzaj je spokojnie, aż słowa same cichną. "
                "Jeśli słychać je jeszcze, gdy pojawiają się obrazy, zostań przy nim."
            )
    if "dcim" in selected:
        codes.add("dcim")
        parts.append("Zasypiając ustaw intencję, że przy następnym przebudzeniu, zanim się poruszysz, spróbujesz DCIM.")
    if "deild" in selected or "void" in selected or "lancuch" in selected:
        codes.update({"deild", "void", "lancuch"} & selected)
        parts.append("Przebudzenie w nocy jest drzwiami, nie końcem. Oczy zostają zamknięte, pozycja ta sama.")
    if "sat" in selected and not alarm:
        codes.add("sat")
        parts.append(
            "Połóż się i pozwól ciału zmięknąć. Zostań senny, ale jeszcze zdolny wybrać obraz. "
            "Wejdź w przygotowaną scenę z własnych oczu i powtarzaj ten sam krótki kadr. "
            "Gdy uwaga odpływa, wróć bez poprawiania. Zaśnij wewnątrz sceny, bez kończenia jej na siłę."
        )
    if "wild" in selected or "prog" in selected or "fac" in selected:
        parts.append("Nie prowadź długiego wejścia z jawy przy gaszeniu światła. Ta próba lubi drugą połowę nocy i wieczorem zwykle tylko odwleka zaśnięcie.")
    if nap and "wild" not in selected and "prog" not in selected and "fac" not in selected:
        parts.append("Zasypiasz zwyczajnie. Długie czuwanie na początku nocy zwykle tylko odwleka sen. Próba jest w porannej drzemce.")
    elif alarm and not parts:
        parts.append("Gasną światła. Zasypiasz o zwykłej godzinie, bez dokładania drugiej techniki na siłę.")
    elif not parts:
        parts.append("Gasną światła o tej godzinie. Reszta nocy może iść zwyczajnie, ze zwykłą intencją, że sen da się rozpoznać.")
    elif alarm:
        parts.append("Potem zasypiasz o zwykłej godzinie.")
    if alarm:
        when = _fmt(bedtime + ATTEMPT_AFTER)
        if "canwild" in selected or not (selected & GET_UP_IDS):
            parts.append(
                f"Zanim zaśniesz, ustaw dźwięk na {when}, który milknie sam. "
                "Jeśli musisz go uciszyć ręką, próba przy tym budziku przestaje być wejściem bez ruchu."
            )
        else:
            parts.append(f"Zanim zaśniesz, ustaw budzik na {when}.")
    return _step(bedtime, "Gasną światła", _join(parts), codes)


def _spontaneous(selected: set[str], alarm: bool, getting_up: bool) -> dict | None:
    ids = [item_id for item_id in ("dcim", "fild", "deild", "void", "lancuch") if item_id in selected]
    if not ids:
        return None
    parts: list[str] = []
    if alarm:
        parts.append("To jest próba, jeśli ockniesz się ze snu jeszcze przed budzikiem.")
    else:
        parts.append("Tej nocy budzik w środku snu nie dzwoni. Próbą jest przebudzenie wprost ze snu.")
    if "dcim" in selected:
        parts.append(_dcim_text())
        if getting_up:
            parts.append("Po planowanym wstaniu DCIM już nie wraca, bo ciało zdążyło się ruszyć.")
    if "fild" in selected:
        parts.append(_fild_text())
        if getting_up:
            parts.append("Po planowanym wstaniu FILD już nie jest główną próbą.")
    if "void" in selected:
        parts.append(
            "Przy VOID nie zmieniaj pozycji i nie sięgaj po dziennik. Oczy zostaw zamknięte. "
            "Trzymaj ostatnią scenę snu, z którego właśnie wypadłeś, aż zrobi się wyraźna i sama cię wciągnie. "
            "Nie oglądaj wzorów pod powiekami i nie buduj nowej sceny. "
            "W środku daj jej chwilę się ułożyć. Palec ruszasz dopiero we śnie: prawdziwy ruch w łóżku rozbija wejście."
        )
    if "deild" in selected and "void" not in selected:
        parts.append(
            "Przy DEILD nie zmieniaj pozycji i nie sięgaj po dziennik. Oczy zostaw zamknięte. "
            "Trzymaj ostatni obraz albo ruch ze snu, jakby scena tylko na chwilę przygasła. "
            "Gdy wraca przestrzeń, sprawdź, czy to sen, i dopiero wtedy działaj."
        )
    elif "deild" in selected:
        parts.append(
            "Gdy scena nie wraca przez to trzymanie, zostajesz przy DEILD: sen ma wrócić sam, a ty sprawdzasz go, zanim ruszysz."
        )
    if "void" in selected or "deild" in selected:
        fallback = [label for label, item_id in (("FILD", "fild"), ("liczenie", "liczenie"), ("MILD", "mild")) if item_id in selected]
        if fallback:
            listed = " albo ".join(fallback)
            parts.append(f"Gdy obraz zgaśnie, nie wstajesz. Zostajesz przy {listed}.")
        else:
            parts.append("Gdy obraz zgaśnie, nie wstajesz. Zasypiasz dalej.")
        if alarm:
            parts.append("To nie kasuje budzika. Jeśli znów zaśniesz, próba o wyznaczonej godzinie zostaje.")
    if "lancuch" in selected:
        parts.append(
            "Po wyraźnym śnie zapamiętaj jedno zdanie o kolejnym i zostań nieruchomo. "
            "Wracasz tak samo jak przy DEILD. Powtarzasz, dopóki senność trzyma. "
            "Rano zapisz sny osobno albo jednym wpisem z wyraźną przerwą."
        )
    return _step(None, "Przebudzenie ze snu", _join(parts), set(ids))


def _dcim_text() -> str:
    return (
        "Najpierw DCIM, najwyżej przez minutę. Nie otwieraj oczu i nie napinaj mięśni. "
        "Bez ruchu wyobraź sobie, że wstajesz, przetaczasz się, unoszisz albo już stoisz obok łóżka. "
        "Jeśli obraz nie złapał, dwa albo trzy chwyty: wyobrażony ruch dłoni, obraz pod powiekami, nasłuch, poczucie wibracji. "
        "Potem jeszcze raz spróbuj wstać bez mięśni. Gdy nic nie przychodzi, przestań."
    )


def _fild_text() -> str:
    return (
        "FILD tylko wtedy, gdy wciąż leżysz bez ruchu i senność jest ciężka. Nie zmieniaj pozycji i nie otwieraj oczu. "
        "Wskazujący i środkowy palec naprzemiennie dociśnij odrobinę do prześcieradła. Ruch ma być prawie wyobrażony. "
        "Po kilkunastu–kilkudziesięciu sekundach zatkaj nos. Jeśli powietrze przechodzi, jesteś już we śnie. "
        "Gdy musisz uciszyć dźwięk ręką, to już nie jest FILD."
    )


def _get_up(attempt: int, awake: int, selected: set[str]) -> dict:
    parts = [_alarm_voice(selected, getting_up=True)]
    if "canwild" in selected:
        parts.append(f"Gdy scena nie wraca, zostań na jawie {awake} minut.")
    else:
        parts.append(f"Wstań naprawdę, na {awake} minut.")
    parts.append("Światło przygaszone. Bez jasnego ekranu i bez jedzenia, które budzi.")
    if awake == 10 and "ssild" in selected:
        parts.append("Krótko, żeby senność została na cykle.")
    if "prog" in selected and awake == 10:
        parts.append("Po powrocie połóż się na wznak.")
    if "mild" in selected or "dziennik" in selected:
        parts.append("Przeczytaj sen albo sam znak snu, nie cały poranek.")
    if "fild" in selected:
        parts.append("FILD pomiń po tym wstaniu. Po ruchu ciała to już nie ta technika.")
    if "wbtb" in selected:
        parts.append("Tej pobudki nie rób co noc, jeśli następny dzień wymaga cię wyspanego.")
    parts.append(f"Do łóżka wracasz o {_fmt(attempt + awake)}.")
    codes = (selected & GET_UP_IDS) | ({"canwild"} if "canwild" in selected else set())
    return _step(attempt, "Pobudka", _join(parts), codes)


def _alarm_voice(selected: set[str], getting_up: bool) -> str:
    if "canwild" in selected:
        if getting_up:
            return (
                "Budzik ma ucichnąć sam, około sześciu godzin po zaśnięciu. "
                "Przez pierwszą minutę nie otwieraj oczu i zostań przy ostatnim obrazie albo przy oddechu. "
                "Wstajesz tylko wtedy, gdy scena nie wraca."
            )
        return (
            "Dźwięk urywa się sam, około sześciu godzin po zaśnięciu. "
            "Rozpoznaj go i nie otwieraj oczu. Nie sięgaj po telefon."
        )
    if "fild" in selected and not getting_up:
        return (
            "Alarm o tej godzinie nie może wymagać sięgania. "
            "Jeśli musisz uciszyć go ręką, to już nie jest FILD."
        )
    return (
        "Budzik o tej godzinie, po sześciu godzinach snu, "
        "na końcu okna czterech i pół do sześciu godzin."
    )


def _return(clock: int | None, selected: set[str]) -> dict:
    acted = _lead(selected)
    if acted is None:
        return _step(
            clock,
            "Powrót do snu",
            "Wróć do łóżka i zaśnij. Tej nocy nie ma drugiej techniki na poduszkę. "
            "Wystarczy zamiar, że sen zostanie rozpoznany.",
            {"wbtb"} if "wbtb" in selected else set(),
        )
    title, text, absorbed = acted
    fallback = _fallback_sentence(selected, absorbed, getting_up=True)
    return _step(clock, title, _join([text, fallback]), absorbed)


def _still(attempt: int, selected: set[str]) -> dict:
    parts = [_alarm_voice(selected, getting_up=False)]
    codes: set[str] = set()
    if "canwild" in selected:
        codes.add("canwild")
    if "dcim" in selected:
        parts.append(
            "Jeśli wcześniej tej nocy jeszcze nie próbowałeś, powtórz DCIM: najwyżej minuta, "
            "bez otwierania oczu i bez napinania mięśni."
        )
        codes.add("dcim")
        backup = _one_backup(selected, {"dcim"})
        if backup is not None:
            parts.append(
                f"Gdy minuta nic nie da, nie wstawaj. Jedna zapasowa: {_code_name(backup)}. Potem zaśnij."
            )
            codes.add(backup)
        title = "DCIM bez ruchu"
    else:
        acted = _lead(selected & STILL_LEADS)
        if acted is not None:
            title, text, absorbed = acted
            parts.append(text)
            codes |= absorbed
            parts.append(_fallback_sentence(selected, absorbed, getting_up=False))
            codes |= _fallback_codes(selected, absorbed)
        elif "canwild" in selected:
            title = "Obraz po alarmie"
            parts.append("Zostań przy ostatnim obrazie snu albo przy oddechu, aż scena wróci. Oczy zamknięte.")
            if "fild" in selected:
                parts.append(
                    "Gdy obrazu nie ma, a pozycja jest ta sama, zostaje FILD: dwa palce ledwo do prześcieradła. "
                    "Sięganie po telefon zamyka tę próbę."
                )
                codes.add("fild")
        elif "fild" in selected:
            title = "Palce"
            parts.append(
                "Jeśli wcześniej nie weszło, powtórz FILD: nie zmieniaj pozycji, nie otwieraj oczu, "
                "dwa palce ledwo do prześcieradła. Ręka przy telefonie zamyka tę próbę."
            )
            codes.add("fild")
        else:
            title = "Próba"
            parts.append("Zostań w łóżku i zaśnij z zamiarem rozpoznania snu.")
    return _step(attempt, title, _join(parts), codes)


def _lead(selected: set[str]) -> tuple[str, str, set[str]] | None:
    lead = next((item_id for item_id in LEAD_ORDER if item_id in selected), None)
    if lead is None:
        return None
    absorbed = {lead}
    if lead == "prog":
        text = (
            "Jedna technika po powrocie. Leżysz na wznak. "
            "Obrazy pod powiekami oglądaj jak ekran: nie steruj nimi i nie wchodź wcześniej. "
            "Gdy z wzorów robi się scena, jesteś na progu. Wibracji nie przerywaj. "
            "Możesz ją w wyobraźni rozprowadzić falą od głowy do stóp i z powrotem. "
            "Gdy opadnie albo dojdzie do szczytu, unoś się, przetocz się, usiądź albo złap linę tylko w wyobraźni, bez ruchu mięśni. "
            "Uwaga na palec albo oddech budzi ciało."
        )
        if "wild" in selected:
            absorbed.add("wild")
            text += " WILD jest w tym samym przejściu: nie chwytaj pierwszego obrazu. Oddzielenie przy szczycie wibracji jest próbą PRÓG."
        if "fac" in selected:
            absorbed.add("fac")
            text += " FAC jest biernym wlotem w ten sam obraz, bez sterowania. Oddzielenie zostaje próbą PRÓG."
        return "Próg", text, absorbed
    if lead == "fac":
        text = (
            "Jedna technika. Po zapisie snu połóż się i ustaw zamiar, że wejdziesz świadomie. "
            "Obrazy pod powiekami niech narastają warstwa po warstwie. Nie wchodź w nie i nie odpychaj ich. "
            "Uważność ma być lekka: nie gaśnij w nich nieświadomie. "
            "Gdy scena gęstnieje i pojawia się lekkie pociągnięcie do przodu, wpuść się w nią, jak w falę. "
            "W środku sprawdź, czy to sen, zanim ruszysz się w śnie."
        )
        if "wild" in selected:
            absorbed.add("wild")
            text += " To jest wejście WILD bez luki. Oddzielenie przy wibracji zostaw dla PRÓG."
        return "Wejście FAC", text, absorbed
    if lead == "wild":
        return "Wejście z jawy", (
            "Jedna technika. Leż wygodnie i pozwól ciału zasnąć: ciężkość, drżenie, szum, obrazy pod powiekami. "
            "Nie chwytaj pierwszego obrazu i nie analizuj go. Patrz, aż da się w nim być. "
            "Gdy pojawi się scena, sprawdź ją, zanim ruszysz się w śnie. "
            "Wibracje i głosy przy progu są fizjologią zaśnięcia."
        ), absorbed
    if lead == "ssild":
        text = (
            "Leż nieruchomo. Cztery szybkie cykle: wzrok, słuch i ciało, po dwie–trzy sekundy na zmysł. "
            "Potem cztery do sześciu wolnych cykli, około dwudziestu sekund na każdy. "
            "Nie szukaj obrazów na siłę. Po cyklach puść uwagę i zaśnij."
        )
        if "mild" in selected:
            absorbed.add("mild")
            text += (
                " Na końcu jedno zdanie MILD, jako ostatnia myśl: "
                f"„{MILD_LINE}”. Zaśnij w ciągu kilku minut od tego zdania."
            )
        return "Cykle zmysłów", text, absorbed
    if lead == "mild":
        text = (
            "Wróć do snu, z którego wstałeś, albo do znaku przygotowanego wcześniej. "
            "Zobacz, że zauważasz ten znak i rozpoznajesz sen. "
            f"Powtarzaj: „{MILD_LINE}”. Gdy zdanie jest żywe, przestań i zaśnij w ciągu kilku minut."
        )
        if "vild" in selected or "sat" in selected:
            absorbed.update({"vild", "sat"} & selected)
            text += (
                " Scena jest tym samym kadrem: zdanie pada w środku krótkiej sceny, z własnych oczu, bez nowych wątków. "
                "Gdy obraz sam się zmienia, nie poprawiaj go."
            )
        return "Zdanie MILD", text, absorbed
    if lead == "vild":
        text = (
            "Puszczaj tę samą krótką scenę, w której już wiesz, że śnisz. Bez nowych wątków, z własnych oczu. "
            "Gdy obraz sam zaczyna się zmieniać, nie poprawiaj go."
        )
        if "sat" in selected:
            absorbed.add("sat")
            text += " Zostań na progu: ciało ciężkie, uwaga jeszcze przy kadrze, zaśnięcie wewnątrz sceny."
        return "Scena", text, absorbed
    if lead == "sat":
        return "Próg sceny", (
            "Zostań senny, ale jeszcze zdolny wybrać obraz. Wejdź w jedną krótką scenę z własnych oczu. "
            "Powtarzaj ten sam kadr. Gdy uwaga odpływa, wróć bez poprawiania i zaśnij wewnątrz sceny."
        ), absorbed
    if lead == "liczenie":
        return "Liczenie", (
            "Licz w środku: „jeden, śnię, dwa, śnię…”, mniej więcej raz na oddech. "
            "Gdy zgubisz liczbę albo między liczbami staną obrazy, nie zaczynaj od zera. "
            "Wejdź w to, co się pojawiło, i sprawdź, czy to sen. Liczenie ma być nudne i równe."
        ), absorbed
    if lead == "kotwica":
        return "Kotwica", (
            "Jedno słabe wrażenie: oddech, styk z łóżkiem albo bicie serca. Nie opisuj go słowami. "
            "Gdy zmieni charakter, urośnie albo stanie się sceną, zrób test rzeczywistości."
        ), absorbed
    return "Mantra", (
        "Jedno zdanie na jeden oddech, aż słowa same cichną. "
        "Jeśli słychać je jeszcze przy obrazach, zostań przy nim. To już próg snu, nie kolejne powtórzenie na siłę."
    ), absorbed


def _fallback_ids(selected: set[str], absorbed: set[str], getting_up: bool) -> list[str]:
    extras = [item_id for item_id in LEAD_ORDER if item_id in selected and item_id not in absorbed]
    if "mantra" in extras:
        extras.remove("mantra")
    if not getting_up and "fild" in selected and "fild" not in absorbed:
        extras.append("fild")
    return extras


def _fallback_codes(selected: set[str], absorbed: set[str]) -> set[str]:
    return set(_fallback_ids(selected, absorbed, getting_up=False))


def _fallback_sentence(selected: set[str], absorbed: set[str], getting_up: bool) -> str:
    extras = _fallback_ids(selected, absorbed, getting_up)
    if not extras:
        return ""
    names = " albo ".join(_code_name(item_id) for item_id in extras)
    return f"Gdy ta próba nie złapie, nie zaczynaj drugiej sesji. Zostaje jedna zapasowa: {names}. Potem zaśnij."


def _one_backup(selected: set[str], skip: set[str]) -> str | None:
    for item_id in ("sat", "kotwica", "mantra", "fild"):
        if item_id in selected and item_id not in skip:
            return item_id
    return None


def _backup_ids(selected: set[str], skip: set[str]) -> set[str]:
    found = _one_backup(selected, skip)
    return set() if found is None else {found}


def _code_name(item_id: str) -> str:
    return BY_ID[item_id].code


def _cue_clock(
    bedtime: int,
    returned: int | None,
    attempt: int | None,
    nap_start: int | None,
) -> int | None:
    if returned is not None:
        return returned + CUE_AFTER
    if attempt is not None:
        return attempt + CUE_AFTER
    if nap_start is not None:
        return nap_start + CUE_AFTER
    return bedtime + ATTEMPT_AFTER + CUE_AFTER


def _cue(clock: int) -> dict:
    return _step(
        clock,
        "Sygnał",
        "Sygnał ma być rzadki i łagodny: światło, dźwięk albo wibracja w późniejszym śnie, nie przy gaszeniu światła. "
        "Rano zapisz, czy znak wszedł do snu i czy został rozpoznany.",
        {"sygnaly"},
    )


def _nap(morning: int, nap_start: int, selected: set[str]) -> list[dict]:
    end = nap_start + NAP_LENGTH
    wake = _step(
        morning,
        "Pobudka przed drzemką",
        "Wstań o tej godzinie. Nie odrabiaj nocy długim leżeniem. "
        f"Przez {QUIET_BEFORE_NAP} minut zajmij się czymś cichym, bez jasnego ekranu. "
        f"Drzemka zaczyna się o {_fmt(nap_start)}.",
        {"drzemka"},
    )
    acted = _lead(selected)
    if acted is None:
        body = (
            f"Połóż się na około {NAP_LENGTH} minut, w oknie od 20 do 90. "
            "Jedna intencja: gdy pojawi się scena, sprawdzisz, czy to sen. "
            f"Ustaw łagodny koniec o {_fmt(end)}, jeśli dzień nie może się rozjechać."
        )
        codes = {"drzemka"}
        title = "Drzemka"
    else:
        title, text, absorbed = acted
        fallback = _fallback_sentence(selected, absorbed, getting_up=False)
        body = _join([
            f"Drzemka trwa około {NAP_LENGTH} minut, w oknie od 20 do 90. Łagodny koniec o {_fmt(end)}.",
            text,
            fallback,
        ])
        codes = {"drzemka"} | absorbed
    sleep = _step(nap_start, title if acted else "Drzemka", body, codes)
    journal = _morning(end, selected)
    journal["title"] = "Zapis po drzemce"
    return [wake, sleep, journal]


def _morning(clock: int, selected: set[str]) -> dict:
    parts = [
        "Zostań chwilę bez ruchu i złap pierwszy obraz.",
        "Zapisz sen w czasie teraźniejszym, także urywek i nastrój.",
        "Podkreśl znak snu: rzecz, która w jawie byłaby niemożliwa, a we śnie przeszła bez pytania.",
    ]
    codes: set[str] = set()
    if "dziennik" in selected:
        codes.add("dziennik")
    if "dild" in selected:
        codes.add("dild")
        parts.append(
            "Jeśli świadomość zapaliła się w środku sceny, dopisz DILD obok metody. "
            "Wejście bez luki to WILD, a powrót do snu, z którego właśnie wypadłeś, to DEILD. "
            "Gdy wróciłeś, trzymając ostatnią scenę aż cię wciągnęła, dopisz VOID."
        )
    else:
        parts.append("Jeśli świadomość przyszła w środku sceny, dopisz to przy metodzie.")
    if "tholey" in selected:
        codes.add("tholey")
        parts.append("Zapisz, czy pytanie „czy to sen?” w ogóle się pojawiło, także bez pełnej świadomości.")
    if "inkubacja" in selected:
        codes.add("inkubacja")
        parts.append("Porównaj sen z jednym zdaniem, które wybrałeś wieczorem.")
    if "sygnaly" in selected:
        codes.add("sygnaly")
        parts.append("Zapisz, czy sygnał wszedł do snu i czy został rozpoznany.")
    return _step(clock, "Zapis rano", _join(parts), codes)


def _spare_nap() -> dict:
    return _step(
        None,
        "Innego ranka",
        "Porannej drzemki nie dokładaj tej samej nocy. Próba jest już w drugiej połowie snu. "
        "Zostaw drzemkę na inny ranek: po zwykłej pobudce od 30 do 90 minut ciszy, potem 20–90 minut z jedną techniką.",
        {"drzemka"},
    )

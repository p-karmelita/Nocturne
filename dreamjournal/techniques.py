"""Katalog technik świadomego śnienia.

Opisy są skrótem praktyki, nie instrukcją medyczną. Skuteczność zależy od snu,
przypomnienia snów i tego, czy technikę da się powtórzyć bez walki z sennością.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Technique:
    id: str
    code: str
    name: str
    group: str
    summary: str
    how: str
    note: str


GROUPS = (
    ("podstawy", "Podstawy"),
    ("pamiec", "Pamięć i intencja"),
    ("cialo", "Zmysły i ciało"),
    ("wejscie", "Wejście z jawy"),
    ("powrot", "Powrót do snu"),
    ("rytm", "Rytm snu"),
    ("poczatek", "Jak zaczął się sen"),
)


CATALOG = (
    Technique(
        id="dziennik",
        code="DZIENNIK",
        name="Dziennik snów",
        group="podstawy",
        summary="Zapis snu zaraz po przebudzeniu. Bez przypomnienia prawie żadna technika nie ma o co się oprzeć.",
        how=(
            "1. Leż jeszcze chwilę i łap pierwszy obraz, zanim się poruszysz.\n"
            "2. Zapisz sen w czasie teraźniejszym, także urywki i nastrój.\n"
            "3. Na końcu podkreśl znak snu: rzecz, która w jawie byłaby niemożliwa, a we śnie przeszła bez pytania."
        ),
        note="Sam dziennik rzadko daje świadomy sen. Daje materiał dla MILD, testów rzeczywistości i DILD.",
    ),
    Technique(
        id="testy",
        code="RT",
        name="Testy rzeczywistości",
        group="podstawy",
        summary="Krótka, poważna próba w ciągu dnia. Nawyk ma wrócić we śnie, gdzie wynik się sypie i pojawia się świadomość.",
        how=(
            "1. Pytaj „czy ja śnię?” przy czymś dziwnym, przy progu, lustrze albo gdy wraca znak z dziennika. Kilka razy dziennie wystarcza, jeśli pytanie jest prawdziwe.\n"
            "2. Zatkaj nos i spróbuj wdechu. We śnie powietrze często przechodzi.\n"
            "3. Policz palce albo przeczytaj tekst, odwróć wzrok i przeczytaj drugi raz. We śnie liczba i litery zwykle się zmieniają.\n"
            "4. Po teście, także na jawie, rozglądaj się jeszcze sekundę, jakby odpowiedź mogła być inna."
        ),
        note="Pusty gest bez pytania nie przenosi się do snu. Testy budują DILD. Najlepiej idą w parze z dziennikiem.",
    ),
    Technique(
        id="ada",
        code="ADA",
        name="Świadomość przez cały dzień",
        group="podstawy",
        summary="All Day Awareness: co jakiś czas naprawdę zauważasz, gdzie jesteś, co czujesz i skąd się tu wziąłeś.",
        how=(
            "1. Kilka razy dziennie zatrzymaj się na pół minuty.\n"
            "2. Nazwij trzy rzeczy, które widzisz, jedną, którą słyszysz, i kontakt ciała z krzesłem albo podłogą.\n"
            "3. Zapytaj, czy to składa się w zwykłą jawę. We śnie ciąg zdarzeń często nie ma początku."
        ),
        note="To trening uwagi, nie rytuał na poduszkę. Zmęczenie i pośpiech łatwo zamieniają go w hasło bez patrzenia.",
    ),
    Technique(
        id="tholey",
        code="THOLEY",
        name="Refleksja krytyczna",
        group="podstawy",
        summary="Paul Tholey łączył pytanie „czy to sen?” w ciągu dnia z wieczorną intencją, że to samo pytanie padnie w nocy.",
        how=(
            "1. W dzień, przy zwykłych czynnościach, sprawdzaj niespójności: jak tu trafiłem, czy twarze są stałe, czy miejsce ma sens.\n"
            "2. Wieczorem przypomnij sobie jeden taki moment i powiedz, że następny raz zapytasz już we śnie.\n"
            "3. Rano zapisz, czy pytanie w ogóle się pojawiło, także bez pełnej świadomości."
        ),
        note="Z tej szkoły wyrosły późniejsze testy rzeczywistości. Tholey ostrzegał, żeby nie mylić refleksji z samą autosugestią.",
    ),
    Technique(
        id="mild",
        code="MILD",
        name="Mnemonic Induction of Lucid Dreams",
        group="pamiec",
        summary="Stephen LaBerge. Przed snem ćwiczysz pamięć prospektywną: przyszłe przypomnienie sobie, że śnisz.",
        how=(
            "1. Najlepiej po WBTB. Przypomnij sen, z którego właśnie wstałeś, albo świeży sen z dziennika.\n"
            "2. Wybierz w nim znak snu.\n"
            "3. Wyobraź sobie, że wracasz do tej sceny, zauważasz znak i rozpoznajesz: to sen.\n"
            "4. Powtarzaj jedno zdanie i miej je na myśli, na przykład: „następnym razem, gdy będę śnić, przypomnę sobie, że śnię”.\n"
            "5. Przestań, gdy zdanie jest żywe, i pozwól sobie zasnąć. W badaniach lepiej działało zaśnięcie w ciągu kilku minut od próby."
        ),
        note="W badaniach Aspy’ego (2017, 2020) MILD po przebudzeniu w nocy było jedną z najlepiej opisanych metod. Często daje DILD, nie wejście prosto z jawy.",
    ),
    Technique(
        id="vild",
        code="VILD",
        name="Visually Incubated Lucid Dream",
        group="pamiec",
        summary="Krótka scena, w której już jesteś świadomy, odtwarzana w kółko aż do zaśnięcia. Wariant wizualny bliski MILD.",
        how=(
            "1. Za dnia ułóż scenę na kilkanaście sekund, z jednym momentem rozpoznania snu.\n"
            "2. Po WBTB wróć do łóżka i puszczaj tę samą scenę bez dokładania nowych wątków.\n"
            "3. Gdy obraz sam zaczyna się zmieniać, nie poprawiaj go. To często próg snu."
        ),
        note="Dla osób, które łatwo widzą obrazy. Komu wizualizacja nie idzie, lepiej zostać przy zdaniu z MILD.",
    ),
    Technique(
        id="sat",
        code="SAT",
        name="State Akin to Sleep",
        group="pamiec",
        summary="Stan zbliżony do snu. Neville Goddard tak nazywał próg zaśnięcia: ciało już ciężkie, a uwaga jeszcze daje się kierować. Krótką scenę przeżywa się od środka, w kółko, aż zaśnie się w niej.",
        how=(
            "1. Zanim zamkniesz oczy, ułóż jedną scenę na kilka sekund. Gdy celem jest świadomy sen, niech będzie to moment rozpoznania: patrzysz i wiesz, że śnisz.\n"
            "2. Połóż się i pozwól ciału zmięknąć. Zostań na progu — senny, ale jeszcze w stanie wybrać obraz. Najłatwiej wieczorem albo po WBTB.\n"
            "3. Wejdź w scenę z własnych oczu. Nie oglądaj siebie z boku.\n"
            "4. Powtarzaj ten sam krótki kadr spokojnie. Gdy uwaga odpływa, wróć do niego bez poprawiania.\n"
            "5. Zaśnij wewnątrz sceny. Nie kończ jej i nie zaczynaj od nowa na siłę."
        ),
        note="SAT to skrót od „state akin to sleep”. Neville używał tego stanu do wyobrażenia, że coś już się wydarzyło, nie do badań nad świadomym snem. Do lucidności nadaje się wtedy, gdy w scenie jest rozpoznanie snu. Jest bliskie VILD: tu ważniejszy jest sam próg zaśnięcia. Nie ma prób klinicznych porównywalnych z MILD albo SSILD.",
    ),
    Technique(
        id="inkubacja",
        code="INKUBACJA",
        name="Inkubacja snu",
        group="pamiec",
        summary="Przed snem wybierasz treść: miejsce, osobę albo pytanie. Sama nie daje świadomości, ale ustawia scenę, w której łatwiej ją rozpoznać.",
        how=(
            "1. Jednym zdaniem nazwij, co ma się pojawić.\n"
            "2. Przez minutę zobacz pierwszy kadr tej sceny.\n"
            "3. Dołóż intencję, że gdy scena wróci, rozpoznasz sen. Rano sprawdź w dzienniku, co naprawdę przyszło."
        ),
        note="Badania nad inkubacją pokazują, że treść snu da się przesunąć. Świadomość jest osobnym krokiem.",
    ),
    Technique(
        id="sugestia",
        code="SUGESTIA",
        name="Autosugestia",
        group="pamiec",
        summary="Ciche założenie, że sen zostanie rozpoznany. Bez pętli zdania i bez wysiłku, który budzi.",
        how=(
            "1. Już w łóżku przypomnij sobie, że świadomy sen jest zwykłą możliwością tej nocy.\n"
            "2. Poczuj to jak coś postanowionego, nie jak rozkaz.\n"
            "3. Przestań formułować zdania i zasypiaj."
        ),
        note="Prostsze niż MILD i zwykle słabsze. Ma sens, gdy powtarzanie mantry tylko rozbudza.",
    ),
    Technique(
        id="mantra",
        code="MANTRA",
        name="Mantra",
        group="pamiec",
        summary="Jedno krótkie zdanie powtarzane jako ostatnia treść przed snem. Może być kotwicą uwagi albo samym zamiarem.",
        how=(
            "1. Wybierz zdanie, które mieści się w jednym oddechu, na przykład „to jest sen” albo „jestem świadomy”.\n"
            "2. Powtarzaj je spokojnie, aż słowa same cichną.\n"
            "3. Jeśli zdanie słychać jeszcze, gdy pojawiają się obrazy, zostań przy nim. To już próg WILD."
        ),
        note="Puste klepanie bez znaczenia niewiele wnosi. Zdanie ma być tym, co naprawdę chcesz sobie przypomnieć.",
    ),
    Technique(
        id="ssild",
        code="SSILD",
        name="Senses Initiated Lucid Dream",
        group="cialo",
        summary="Po przebudzeniu w nocy kilka razy przenosisz uwagę: ciemność pod powiekami, dźwięki, czucie ciała. Potem zwyczajnie zasypiasz.",
        how=(
            "1. Zrób WBTB. Wróć do łóżka i leż nieruchomo.\n"
            "2. Cztery szybkie cykle, po dwie–trzy sekundy na wzrok, słuch i ciało.\n"
            "3. Potem cztery do sześciu wolnych cykli, około dwudziestu sekund na każdy zmysł.\n"
            "4. Nie szukaj obrazów na siłę. Po cyklach puść uwagę i zaśnij.\n"
            "5. Świadomość często przychodzi dopiero w kolejnym śnie, jako DILD, albo przez nagły obraz przy samym zaśnięciu."
        ),
        note="Ułożył to około 2011 roku Cosmic Iron. W badaniu z 2020 roku SSILD po WBTB wypadło podobnie do MILD.",
    ),
    Technique(
        id="fild",
        code="FILD",
        name="Finger Induced Lucid Dream",
        group="cialo",
        summary="Po krótkim przebudzeniu dwa palce robią ledwo wyczuwalny ruch, jak dwa klawisze. Reszta ciała śpi.",
        how=(
            "1. Złap naturalne przebudzenie albo WBTB, kiedy senność jest ciężka.\n"
            "2. Nie otwieraj oczu i nie zmieniaj pozycji.\n"
            "3. Wskazujący i środkowy palec naprzemiennie odrobinę dociśnij do prześcieradła. Ruch ma być prawie wyobrażony.\n"
            "4. Po kilkunastu–kilkudziesięciu sekundach zatkaj nos. Jeśli powietrze przechodzi, jesteś już we śnie."
        ),
        note="Za duży ruch budzi ciało. To wąska technika na próg snu, nie ćwiczenie na początek wieczoru.",
    ),
    Technique(
        id="liczenie",
        code="LICZENIE",
        name="Liczenie do snu",
        group="cialo",
        summary="Cichy licznik trzyma resztkę uwagi, gdy ciało zasypia. Odmiana WILD dla osób, którym obrazy uciekają.",
        how=(
            "1. Po WBTB albo przy porannej drzemce leż nieruchomo.\n"
            "2. Licz w środku: „jeden, śnię, dwa, śnię…”, mniej więcej raz na oddech.\n"
            "3. Gdy gubisz liczbę albo między liczbami stają obrazy, nie zaczynaj od zera. Wejdź w to, co się pojawiło, i sprawdź, czy to sen."
        ),
        note="Liczenie ma być nudne i równe. Wysiłek, żeby nie zasnąć, wybudza.",
    ),
    Technique(
        id="kotwica",
        code="KOTWICA",
        name="Kotwica czuciowa",
        group="cialo",
        summary="Jedno słabe wrażenie — oddech, punkt styku z łóżkiem, bicie serca — zostaje nitką uwagi przez zaśnięcie.",
        how=(
            "1. Wybierz jedno wrażenie i wracaj do niego, gdy uwaga odpływa.\n"
            "2. Nie opisuj go słowami. Tylko czuj.\n"
            "3. Gdy wrażenie zmieni charakter, urośnie albo stanie się sceną, zrób test rzeczywistości."
        ),
        note="Przydatne, kiedy patrzenie w hipnagogię budzi albo kiedy SSILD jest zbyt rozbudowane.",
    ),
    Technique(
        id="wild",
        code="WILD",
        name="Wake-Initiated Lucid Dream",
        group="wejscie",
        summary="Uwaga nie gaśnie między jawą a snem. Scena narasta, a ty wchodzisz w nią już świadomy.",
        how=(
            "1. Najłatwiej po WBTB albo w porannej drzemce, gdy ciało jest senne, a umysł jeszcze cichy.\n"
            "2. Leż wygodnie i pozwól ciału zasnąć: ciężkość, drżenie, szum, obrazy pod powiekami.\n"
            "3. Nie chwytaj pierwszego obrazu i nie analizuj go. Patrz, aż da się w nim być.\n"
            "4. Gdy pojawi się scena, sprawdź ją testem, zanim ruszysz się w śnie."
        ),
        note="LaBerge odróżniał WILD od DILD: tutaj nie ma luki w świadomości. Przy progu bywa paraliż senny, wibracje i głosy. To fizjologia zaśnięcia, nie znak, że trzeba wstawać. Technika trudniejsza niż MILD i SSILD. Jeśli przy wibracji próbowałeś unieść się, przetoczyć albo wstać bez ruchu mięśni, zaznacz też PRÓG. Bierne wpuszczenie w falę obrazu, bez tej próby, zaznacz jako FAC.",
    ),
    Technique(
        id="fac",
        code="FAC",
        name="Falling Asleep Consciously",
        group="wejscie",
        summary="Charlie Morley. Po kilku godzinach snu wracasz w obrazy pod powiekami i wpuszczasz się w sen, zanim uwaga zgaśnie. Wejście ma być proste, bez sterowania obrazem.",
        how=(
            "1. Po co najmniej czterech i pół godzinach snu obudź się, zapisz sny i ustaw zamiar, że wejdziesz świadomie. Zamknij oczy i daj się ponieść z powrotem.\n"
            "2. Gdy pod powiekami ruszą obrazy, patrz lekko i płyń przez nie. Niech dokładają się warstwa po warstwie. Uważność ma być delikatna: nie gaśnij w nich nieświadomie.\n"
            "3. Nie wchodź w obraz i nie odpychaj go. Ani sterowanie, ani walka.\n"
            "4. Gdy z wzorów robi się scena i czujesz lekkie pociągnięcie do przodu, wpuść się w nią. Morley porównuje to do wejścia w falę.\n"
            "5. W środku sprawdź, czy to sen, zanim ruszysz się w śnie. Jeśli uwaga zgasła i świadomość zapaliła się później, to już nie jest FAC."
        ),
        note=(
            "Skrót FAC i ten porządek pochodzą od Charliego Morleya (Lucid Dreaming Made Easy). "
            "Łączy WILD z uważnością medytacyjną i nazywa to hypnagogic drop-in: przejść hipnagogię i wejść w REM bez zgaśnięcia. "
            "Im prostsze wejście, tym lepiej. Uczy też innych wersji tego samego. "
            "LaBerge użył angielskiego zwrotu „falling asleep consciously” jako tytułu rozdziału o całej rodzinie WILD: obrazy, liczenie, oddech, ciało. "
            "Tutaj FAC oznacza bierne wpuszczenie w falę, nie każdą próbę zaśnięcia przytomnie. "
            "Samą obserwację progu zostaw jako WILD, a próbę oddzielenia przy wibracji jako PRÓG. "
            "Nie ma osobnych badań klinicznych dla FAC. To wariant WILD, trudniejszy niż MILD i SSILD. "
            "W dzień tę samą uwagę da się ćwiczyć krócej: leż na wznak przez około dwadzieścia minut, skanuj ciało i oglądaj obrazy bez wyboru. Gdy odpływasz, wróć do oddechu i dźwięków pokoju. To nie jest nocna próba."
        ),
    ),
    Technique(
        id="prog",
        code="PRÓG",
        name="Świadome przejście progu",
        group="wejscie",
        summary="Zostajesz przytomny, gdy ciało zasypia. Scena pod powiekami albo wibracje prowadzą w sen od samego początku, a czasem w wrażenie, że jesteś poza ciałem.",
        how=(
            "1. Po WBTB wstań na około 10 minut i wróć do łóżka. Połóż się wygodnie, najlepiej na wznak, tak żeby ciało mogło zwiotczeć, a uwaga jeszcze nie zgasła.\n"
            "2. Zamknij oczy. Obrazy pod powiekami oglądaj jak ekran: wzory, barwy, urywki scen. Nie steruj nimi, nie wchodź w nie wcześniej i nie spinaj się, gdy stają się wyraźne.\n"
            "3. Gdy z wzorów zrobi się scena, krajobraz albo pokój, jesteś na progu. Bywa, że narasta powoli, bywa, że wskakuje od razu. Chwilę wcześniej patrzyłeś, a teraz jesteś w środku.\n"
            "4. Często przychodzi wibracja: brzęczenie, mrowienie, szum albo huk w ciele. To znak przejścia. Pozwól jej przejść. Możesz ją w wyobraźni rozprowadzić falą od głowy do stóp i z powrotem.\n"
            "5. Gdy wibracja opadnie albo dojdzie do szczytu, albo jesteś już w scenie, albo da się oddzielić bez ruchu mięśni. Unoś się, jakbyś był lżejszy. Przetocz się na bok tylko w wyobraźni. Intencją usiądź i wstań. Albo złap wyobrażoną linę nad sobą i podciągnij się w górę.\n"
            "6. W scenie, która słucha twojej woli, jesteś w świadomym śnie. W miejscu, które wydaje się niezależne, patrz na szczegóły, dotykaj powierzchni i mów. Jeśli wibracja zgasła bez oddzielenia, wyrazisty sen też jest tym ćwiczeniem."
        ),
        note=(
            "Zaznacz PRÓG, gdy trzymałeś uwagę przez zaśnięcie i albo wszedłeś w scenę bez luki, albo próbowałeś oddzielenia przy wibracji. "
            "Samą obserwację progu bez tej próby zostaw jako WILD. "
            "Paraliż senny bywa właśnie tutaj: ciało jest nieruchome, bo tak działa sen, i mija samo. "
            "Uwaga na jeden palec, palec u stopy albo na oddech budzi ciało. "
            "Każde takie doświadczenie kończy się przebudzeniem w łóżku. "
            "Umiejętność zbiera się tygodniami. Jedna pusta noc nic nie mówi o twojej zdolności."
        ),
    ),
    Technique(
        id="dcim",
        code="DCIM",
        name="Algorytm DCIM",
        group="wejscie",
        summary="Dissociation and Cycling in the Indirect Method. Po przebudzeniu najpierw próba łagodnego „wyjścia” ze ciała snu, potem krótkie cykle wrażeń na granicy jawy.",
        how=(
            "1. Zasypiając, ustaw intencję, że przy następnym przebudzeniu spróbujesz DCIM. Najlepiej razem z WBTB.\n"
            "2. Gdy się ockniesz i prawie się nie poruszyłeś, nie otwieraj oczu. Bez napinania mięśni wyobraź sobie, że wstajesz, przetaczasz się, unoszisz albo już stoisz obok łóżka.\n"
            "3. Jeśli obraz nie złapał albo ciało zdążyło się ruszyć, przez kilka sekund na zmianę: wyobrażony ruch dłoni, obraz pod powiekami, nasłuch, poczucie wibracji. Dwa albo trzy takie chwyty.\n"
            "4. Powtórz cykl najwyżej przez minutę, potem jeszcze raz spróbuj „wstać” bez mięśni.\n"
            "5. Gdy nic nie przychodzi, przestań i zaśnij z zamiarem rozpoznania snu, jak w MILD."
        ),
        note="Algorytm opisał Michael Raduga (International Journal of Dream Research, 2021) jako uporządkowanie metody pośredniej. Wysokie wyniki pochodzą głównie z jego własnych prób na osobach już ćwiczących. Niezależnych powtórzeń jest mało. Zaznacz DCIM, gdy szedłeś tym porządkiem, a nie samym WILD albo samym DEILD.",
    ),
    Technique(
        id="canwild",
        code="CANWILD",
        name="Custom Alarm Noise Wake-Initiated Lucid Dream",
        group="wejscie",
        summary="Cichy alarm w drugiej połowie nocy sam milknie. Ma obudzić uwagę i zostawić ciało w bezruchu, żeby wejść jak w DEILD albo WILD.",
        how=(
            "1. Ustaw dźwięk, który urywa się sam, bez sięgania po telefon. Godzina: około pięciu–sześciu godzin po zaśnięciu.\n"
            "2. Gdy dźwięk przyjdzie, rozpoznaj go i nie otwieraj oczu.\n"
            "3. Zostań przy ostatnim obrazie snu albo przy oddechu, aż scena wróci."
        ),
        note="Pomysł z forów (Dream Views, użytkownik CrazyInSane). Trudność jest praktyczna: większość budzików prowokuje ruch ręki. Jasny ekran łatwo wybija ze snu.",
    ),
    Technique(
        id="deild",
        code="DEILD",
        name="Dream-Exit Initiated Lucid Dream",
        group="powrot",
        summary="Budzisz się ze snu i wracasz do niego, zanim ciało na dobre wstanie. Świadomość łapiesz na progu, nie w środku późniejszej fabuły.",
        how=(
            "1. W momencie ocknięcia się nie zmieniaj pozycji i nie sięgaj po dziennik. Oczy zostaw zamknięte.\n"
            "2. Trzymaj ostatni obraz albo ruch ze snu, jakby scena tylko na chwilę przygasła.\n"
            "3. Gdy wraca przestrzeń, sprawdź, czy to sen, i dopiero wtedy działaj.\n"
            "4. Jeśli obraz zgasł, przejdź do FILD, liczenia albo MILD zamiast wstawać."
        ),
        note=(
            "Działa tylko przy przebudzeniu wprost ze snu. Po porannej kawie i świetle to już nie jest DEILD. "
            "Gdy celowo trzymałeś ostatnią scenę, aż cię wciągnęła, zaznacz VOID."
        ),
    ),
    Technique(
        id="void",
        code="VOID",
        name="Void",
        group="powrot",
        summary="Metoda DEILD. Po przebudzeniu ze snu trzymasz jego ostatnią scenę, aż zrobi się wyraźna i sama cię wciągnie. Nie oglądasz hipnagogii i nie zaczynasz nowego snu.",
        how=(
            "1. W chwili ocknięcia od razu wiedz, że leżysz w łóżku. Nie otwieraj oczu i nie zmieniaj pozycji.\n"
            "2. Złap ostatnią scenę snu, który właśnie się urwał. Trzymaj ją, nie nowy obraz i nie wzory pod powiekami.\n"
            "3. Zostań przy tej scenie, aż zgęstnieje i sama cię wciągnie. Nie wchodź w nią na siłę.\n"
            "4. W środku daj scenie chwilę się ułożyć. Test rzeczywistości jest dowolny.\n"
            "5. Palec ruszasz dopiero, gdy czujesz, że jesteś już w śnie. Prawdziwy ruch palca w łóżku rozbija wejście.\n"
            "6. Potem kontynuujesz ten sam sen. Jeśli scena zgasła i pojawiła się hipnagogia albo wibracja, to już nie jest VOID."
        ),
        note=(
            "Nazwa z poradnika DEILD na Świadomy Sen Wiki: powrót a'la Void, czyli wizualizacja ostatniej sceny, obok powrotu a'la WILD. "
            "To metoda powrotu, nie osobna rodzina. Zaznacz VOID, gdy wróciłeś, trzymając właśnie tę scenę, aż cię wciągnęła. "
            "Sam bezruch, gdy sen wrócił bez tej wizualizacji, zostaw jako DEILD. "
            "Bez snu, z którego właśnie wypadłeś, to WILD. Dwa celowo połączone sny to ŁAŃCUCH. "
            "Opisy, że wejście jest szybsze niż WILD i prawie bez utraty uwagi, pochodzą z forum. Nie ma tu badania klinicznego."
        ),
    ),
    Technique(
        id="lancuch",
        code="ŁAŃCUCH",
        name="Łańcuch snów",
        group="powrot",
        summary="Kilka snów pod rząd. Po jednym świadomym albo bardzo wyraźnym śnie budzisz się tylko tyle, żeby wejść w następny.",
        how=(
            "1. Ustal wcześniej, że przebudzenie w nocy jest drzwiami, nie końcem.\n"
            "2. Po pierwszym śnie zapamiętaj jedno zdanie, czego chcesz w kolejnym, i zostań nieruchomo.\n"
            "3. Wejdź z powrotem jak w DEILD. Po kolejnym przebudzeniu możesz powtórzyć, dopóki senność trzyma."
        ),
        note="DEILD to jedno wejście. Łańcuch zaznacz, gdy celowo połączyłeś co najmniej dwa sny. Rano zapisz je osobno albo jednym wpisem z wyraźną przerwą.",
    ),
    Technique(
        id="wbtb",
        code="WBTB",
        name="Wake Back to Bed",
        group="rytm",
        summary="Pobudka w drugiej połowie nocy, krótka jawa i powrót do snu. Samo w sobie prawie nic nie indukuje. Podnosi szansę każdej innej techniki, bo REM jest wtedy najdłuższy.",
        how=(
            "1. Zaśnij o zwykłej godzinie. Alarm ustaw na około 4,5–6 godzin później.\n"
            "2. Wstań naprawdę, na 10–40 minut. Światło przygaszone. Przeczytaj sen z dziennika albo opis techniki, bez jasnego ekranu i bez jedzenia, które budzi.\n"
            "3. Wróć do łóżka i od razu zrób jedną technikę: MILD, SSILD, WILD, FAC, PRÓG albo VILD.\n"
            "4. Nie powtarzaj tego co noc, jeśli następny dzień wymaga cię wyspanego."
        ),
        note="W badaniach MILD i SSILD prawie zawsze szły po takiej pobudce. Zaznacz WBTB razem z techniką, którą robiłeś po powrocie do łóżka.",
    ),
    Technique(
        id="cat",
        code="CAT",
        name="Cycle Adjustment Technique",
        group="rytm",
        summary="Daniel Love. Przesuwasz porę pobudki o około 90 minut, żeby nad ranem umysł był czujniejszy jeszcze w trakcie REM.",
        how=(
            "1. Przez tydzień wstawaj codziennie około 90 minut wcześniej niż zwykle. W tym tygodniu nie oczekuj świadomych snów. Przesuwa się zegar.\n"
            "2. Od ósmego dnia naprzemiennie: jednego ranka zwykła godzina, następnego wcześniejsza.\n"
            "3. Także w dni późniejszej pobudki zasypiaj z zamiarem, że rano sprawdzisz, czy śnisz.\n"
            "4. Wcześniejsze ranki wykorzystaj na zapis snu, nie na odrabianie nieprzespanej nocy drzemką do południa."
        ),
        note="Wymaga stałego rytmu. Przy zmianowym śnie i ciągłym długu sennym CAT tylko go pogłębia.",
    ),
    Technique(
        id="drzemka",
        code="DRZEMKA",
        name="Poranna drzemka",
        group="rytm",
        summary="Po całej nocy jesteś na jawie przez pół godziny do półtorej, a potem kładziesz się jeszcze na krótko. REM przychodzi szybciej niż wieczorem.",
        how=(
            "1. Wstań o zwykłej godzinie i zajmij się czymś cichym.\n"
            "2. Po 30–90 minutach wróć do łóżka z jedną techniką, najczęściej WILD, MILD albo liczeniem.\n"
            "3. Daj sobie 20–90 minut. Ustaw łagodny koniec drzemki, jeśli dzień nie może się rozjechać."
        ),
        note="Dla wielu osób łagodniejsza niż pobudka o trzeciej. Wieczorem, na samym początku nocy, ta sama próba WILD zwykle tylko opóźnia zaśnięcie.",
    ),
    Technique(
        id="sygnaly",
        code="SYGNAŁY",
        name="Sygnały z zewnątrz",
        group="rytm",
        summary="Światło, dźwięk albo wibracja w REM wchodzą do snu jako znak, który wcześniej nauczyłeś się rozpoznawać.",
        how=(
            "1. W dzień umów się ze sobą, co oznacza sygnał. Na przykład błysk to moment testu rzeczywistości.\n"
            "2. W nocy sygnał ma być rzadki i łagodny, wycelowany w późniejszy sen, nie w zaśnięcie.\n"
            "3. Rano zapisz, czy znak wszedł do snu i czy został rozpoznany. Sam błysk bez umowy nic nie znaczy."
        ),
        note="Laboratoria, od prac LaBerge’a, wywoływały część świadomych snów takimi wskazówkami. Maska i aplikacja nie zastępują dziennika ani intencji. Zaznacz SYGNAŁY tylko wtedy, gdy zewnętrzny znak naprawdę doszedł do snu.",
    ),
    Technique(
        id="milam",
        code="MILAM",
        name="Joga snu",
        group="podstawy",
        summary="Tybetańska praktyka rozpoznawania snu. W dzień ćwiczy się poczucie, że zjawiska są nietrwałe, w nocy to samo pytanie przenosi się do snu.",
        how=(
            "1. W ciągu dnia kilka razy zauważ, że obraz, dźwięk i myśl trwają tylko chwilę.\n"
            "2. Zasypiając, niech ostatnim nastawieniem będzie gotowość rozpoznać sen, gdy się pojawi.\n"
            "3. Jeśli świadomość przyjdzie, najpierw uspokój sen, zamiast od razu zmieniać scenerię."
        ),
        note="To tradycja, nie skrót z forum. Ten opis jest tylko mapą, żeby dało się oznaczyć sen. Nie zastępuje nauki u osoby, która tę praktykę prowadzi.",
    ),
    Technique(
        id="dild",
        code="DILD",
        name="Dream-Initiated Lucid Dream",
        group="poczatek",
        summary="Sen już trwa i dopiero w nim orientujesz się, że śnisz. To najczęstszy początek świadomego snu, nie osobny rytuał na poduszkę.",
        how=(
            "1. Zaznacz DILD, gdy świadomość zapaliła się w środku sceny: przez absurd, znak snu, test albo nagłą myśl „to nie trzyma się kupy”.\n"
            "2. Nie zaznaczaj DILD, jeśli wszedłeś w sen bez luki w uwadze. To jest WILD.\n"
            "3. Nie zaznaczaj DILD, jeśli złapałeś świadomość w chwili powrotu do snu, z którego właśnie wypadłeś. To jest DEILD, a gdy trzymałeś ostatnią scenę aż cię wciągnęła, VOID."
        ),
        note="MILD, testy, ADA, Tholey i SSILD najczęściej kończą się właśnie DILD. Możesz zaznaczyć i metodę, i DILD: metoda mówi, co robiłeś, DILD mówi, jak sen się zaczął.",
    ),
)


BY_ID = {item.id: item for item in CATALOG}
BY_CODE = {item.code.casefold(): item for item in CATALOG}


def normalize(ids: list[str] | None) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for raw in ids or []:
        text = str(raw).strip()
        if not text:
            continue
        item = BY_ID.get(text.casefold()) or BY_CODE.get(text.casefold())
        if item is None:
            visible = text[:40]
            raise ValueError(f"Nieznana technika „{visible}”.")
        if item.id not in seen:
            seen.add(item.id)
            result.append(item.id)
    return result


def public(item: Technique) -> dict:
    return {
        "id": item.id,
        "code": item.code,
        "name": item.name,
        "group": item.group,
        "summary": item.summary,
        "how": item.how,
        "note": item.note,
    }


def public_many(ids: list[str]) -> list[dict]:
    rank = {item.id: index for index, item in enumerate(CATALOG)}
    cleaned = [item_id for item_id in ids if item_id in BY_ID]
    cleaned.sort(key=lambda item_id: rank[item_id])
    return [public(BY_ID[item_id]) for item_id in cleaned]


def catalog_payload() -> dict:
    return {
        "groups": [{"id": group_id, "label": label} for group_id, label in GROUPS],
        "techniques": [public(item) for item in CATALOG],
    }

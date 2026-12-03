# stda_gazatik

Szoftverfejlesztés és tervezés – laborgyakorlat: kvízjáték TDD-vel.
A feladat leírása: [QUIZ_PROJECT.md](QUIZ_PROJECT.md).

## Oktatói utasítás (aláírás feltétele)

> Tisztelt Hallgatók!
>
> Ahogy azt a Szofverfejlesztés és tervezés tárgy teljesítésével kapcsolatban november 17-én a fórumon is jeleztem, az aláírás feltétele, hogy mindenki megossza velem egy GitHub-on a laborgyakorlat legalább első két fázisának megoldását, a pytest-futások naplóival együtt.
>
> Mivel az aláírást csak ezen a héten tudom megadni, kérem, hogy a repository linkjét legkésőbb holnap délig küldjék el nekem.

## A megoldás állapota

| Fázis | Mappa | Állapot | pytest-naplók |
| --- | --- | --- | --- |
| Stage 1 – alap kvíz | [stage_one/](stage_one/) | kész, 40 teszt zöld | [stage_one/logs/](stage_one/logs/) |
| Stage 2 – kérdések JSON-fájlból, súlyozott pontszám | [stage_two/](stage_two/) | kész, 40 teszt (+54 subtest) zöld | [stage_two/logs/](stage_two/logs/) |
| Stage 3 – körök, keverés, időmérés, adaptív súlyok | [stage_three/](stage_three/) | kész, 67 teszt (+43 subtest) zöld | [stage_three/logs/](stage_three/logs/) |

A naplók sorszámozva, időrendben követik a red–green–refactor ciklust
(`*_red_*` = a teszt a várt okból bukik, `*_green_*` = az implementáció után átmegy,
`*_refactor_*` = refaktor utáni futás, `*_final_*` = záró futás).

### Stage 1

- [stage_one/quiz.py](stage_one/quiz.py): kérdések, válasz-normalizálás (`normalize_answer`),
  kérdés-validálás (`is_valid_question`), pontszámítás, a játékmenet (`play_quiz`).
- [stage_one/tests/test_quiz.py](stage_one/tests/test_quiz.py): kérdésadatok, helyes/hibás/üres/érvénytelen
  válaszok, kis-nagybetű és szóköz normalizálás, pontszám, teljes kérdésfolyam (mockolt I/O).

### Stage 2

- [stage_two/question_loader.py](stage_two/question_loader.py): JSON betöltés és validálás; hiba esetén
  `QuestionFileError` érthető üzenettel (olvashatatlan fájl, hibás JSON, kevesebb mint 5 kérdés,
  hiányzó mező, nem 4 opció, nem A–D címkék, érvénytelen `correct_answer`, nem támogatott `difficulty`).
  Hibás kérdést nem hagy ki csendben és nem helyettesít alapértékkel.
- [stage_two/quiz.py](stage_two/quiz.py): súlyozás (easy = 1, medium = 2, hard = 3), súlyozott pontszám,
  százalék (kerekítés a legközelebbi egészre, .5 felfelé), játékmenet és `main`.
  Alapértelmezett kérdésfájl: [quiz_questions.json](quiz_questions.json) (64 kérdés), más fájl argumentumként adható meg.
- Tesztek: [test_question_loader.py](stage_two/tests/test_question_loader.py) (ideiglenes fájlokkal),
  [test_quiz.py](stage_two/tests/test_quiz.py), [test_game.py](stage_two/tests/test_game.py).
  A tesztek `unittest.TestCase` alapúak, így `pytest`-tel és `python -m unittest -v`-vel is futnak.

### Stage 3

- [stage_three/question_loader.py](stage_three/question_loader.py): a Stage 2 betöltő változatlanul (a tesztjeivel együtt).
- [stage_three/quiz.py](stage_three/quiz.py): a kérdéseket a betöltött listabeli indexük azonosítja.
  - `shuffled_round`: minden kör elején megkeveri a kérdéskészletet;
  - `ask_question`: méri a válaszidőt a kérdés és a lehetőségek kiírásától a válasz beküldéséig;
  - `average_response_time`, `fast_correct_answers`: a kör átlagideje (minden válasszal), illetve
    a helyes és az átlagnál *szigorúan* gyorsabb válaszok;
  - `next_pool`: a gyors, helyes kérdéseket (a leggyorsabbal kezdve) csak addig hagyja ki, amíg legalább
    5 kérdés marad; a kihagyott kérdések nem térnek vissza;
  - `first_round_weights`, `next_weights`: első körben a nehézségi súly, utána +1, ha az előző körben
    rossz volt a válasz vagy legalább 10 másodpercig tartott (mindkettő esetén is csak +1);
  - `play_round`, `summarize_round`: a kör eredménye az adott kör súlyaival (helyes válaszok száma,
    súlyozott pontszám, százalék, átlagidő);
  - `ask_play_again`, `play_game`, `main`: újrajátszás (y/n), fájlból indított játék.
- Tesztek: [tests/](stage_three/tests/). Az időmérés valódi várakozás nélkül, cserélhető órával (`clock`)
  tesztelt, a keverés cserélhető `shuffle` függvénnyel.

## Futtatás

Linux/macOS (a sablon szkriptjeivel), az adott stage mappájában:

```bash
./setup_venv.sh
./run_tests.sh
./run_quiz.sh
```

Windows (PowerShell), az adott stage mappájában:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pytest -v tests
.venv\Scripts\python quiz.py                    # Stage 2 és 3: opcionálisan: quiz.py <kérdésfájl.json>
```

"""Stage 3 quiz: multiple shuffled rounds, response timing and adaptive weights.

Questions are identified by their index in the list loaded from the question
file, so the question pool and the per-question weights are plain integers.
"""

import random
import sys
import time
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import NamedTuple

from question_loader import LABELS, Question, QuestionFileError, load_questions

InputFn = Callable[[str], str]
OutputFn = Callable[[str], None]
Clock = Callable[[], float]
Shuffle = Callable[[list], None]

DIFFICULTY_WEIGHTS = {"easy": 1, "medium": 2, "hard": 3}
MIN_POOL_SIZE = 5
SLOW_ANSWER_SECONDS = 10
DEFAULT_QUESTION_FILE = Path(__file__).resolve().parent.parent / "quiz_questions.json"
YES_REPLIES = ("y", "yes")
NO_REPLIES = ("n", "no")


class AnswerRecord(NamedTuple):
    """The outcome of one question in a round."""

    index: int
    correct: bool
    elapsed: float
    weight: int


class RoundResult(NamedTuple):
    """The answers and scores of one completed round."""

    records: tuple[AnswerRecord, ...]
    correct: int
    total: int
    earned: int
    maximum: int
    percentage: int
    average_time: float


def shuffled_round(pool: Sequence[int], shuffle: Shuffle = random.shuffle) -> list[int]:
    """Return the pool's questions in a new, shuffled order for one round."""
    order = list(pool)
    shuffle(order)
    return order


def normalize_answer(answer: str) -> str | None:
    """Return the A-D label for a player's answer, or None if it is invalid."""
    label = answer.strip().upper()
    return label if label in LABELS else None


def format_question(number: int, question: Question) -> list[str]:
    """Return the lines that present one question and its four choices."""
    lines = [f"\nQuestion {number}: {question['question']}"]
    lines.extend(f"{label}) {question['options'][label]}" for label in LABELS)
    return lines


def format_feedback(correct: bool, question: Question, elapsed: float) -> str:
    """Return the feedback shown after the player has answered a question."""
    timing = f"({elapsed:.1f} seconds)"
    if correct:
        return f"Correct! {timing}"
    label = question["correct_answer"]
    return f"Not quite. The correct answer is {label}) {question['options'][label]}. {timing}"


def ask_question(
    index: int,
    number: int,
    question: Question,
    weight: int,
    input_fn: InputFn,
    output_fn: OutputFn,
    clock: Clock,
) -> AnswerRecord:
    """Show a question, time the player's single answer and give feedback."""
    for line in format_question(number, question):
        output_fn(line)
    started = clock()
    answer = input_fn("Your answer: ")
    elapsed = clock() - started
    correct = normalize_answer(answer) == question["correct_answer"]
    output_fn(format_feedback(correct, question, elapsed))
    return AnswerRecord(index=index, correct=correct, elapsed=elapsed, weight=weight)


def average_response_time(records: Sequence[AnswerRecord]) -> float:
    """Return the mean elapsed time of every answer in a round."""
    if not records:
        return 0.0
    return sum(record.elapsed for record in records) / len(records)


def fast_correct_answers(records: Sequence[AnswerRecord]) -> list[int]:
    """Return the questions answered correctly in less than the round's average time.

    The result is ordered fastest first.
    """
    average = average_response_time(records)
    fast = [record for record in records if record.correct and record.elapsed < average]
    return [record.index for record in sorted(fast, key=lambda record: record.elapsed)]


def next_pool(pool: Sequence[int], records: Sequence[AnswerRecord]) -> list[int]:
    """Return the question pool for the next round.

    Questions answered correctly and faster than the round's average are
    retired, fastest first, but only while at least MIN_POOL_SIZE questions
    remain in the pool.
    """
    remaining = list(pool)
    for index in fast_correct_answers(records):
        if len(remaining) - 1 < MIN_POOL_SIZE:
            break
        remaining.remove(index)
    return remaining


def difficulty_weight(question: Question) -> int:
    return DIFFICULTY_WEIGHTS[question["difficulty"]]


def first_round_weights(questions: Sequence[Question], pool: Sequence[int]) -> dict[int, int]:
    """Return the Stage 2 difficulty weights for every question in the pool."""
    return {index: difficulty_weight(questions[index]) for index in pool}


def next_weights(
    questions: Sequence[Question], records: Sequence[AnswerRecord]
) -> dict[int, int]:
    """Return next-round weights from the previous round's results.

    A missed question or one that took at least SLOW_ANSWER_SECONDS gets its
    difficulty weight plus one (only once, even if both apply); any other
    question gets its normal difficulty weight.
    """
    weights = {}
    for record in records:
        needs_practice = not record.correct or record.elapsed >= SLOW_ANSWER_SECONDS
        weights[record.index] = difficulty_weight(questions[record.index]) + int(needs_practice)
    return weights


def calculate_percentage(earned: int, maximum: int) -> int:
    """Return earned / maximum * 100 rounded to the nearest whole number (halves up)."""
    if maximum == 0:
        return 0
    return (earned * 200 + maximum) // (maximum * 2)


def summarize_round(records: Sequence[AnswerRecord]) -> RoundResult:
    """Return the correct count and weighted scores using the round's weights."""
    earned = sum(record.weight for record in records if record.correct)
    maximum = sum(record.weight for record in records)
    return RoundResult(
        records=tuple(records),
        correct=sum(record.correct for record in records),
        total=len(records),
        earned=earned,
        maximum=maximum,
        percentage=calculate_percentage(earned, maximum),
        average_time=average_response_time(records),
    )


def play_round(
    questions: Sequence[Question],
    pool: Sequence[int],
    weights: dict[int, int],
    round_number: int,
    input_fn: InputFn,
    output_fn: OutputFn,
    clock: Clock,
    shuffle: Shuffle = random.shuffle,
) -> RoundResult:
    """Ask every question in the pool once, in shuffled order, and show the results."""
    order = shuffled_round(pool, shuffle)
    output_fn(f"\n=== Round {round_number}: {len(order)} questions ===")
    records = [
        ask_question(index, number, questions[index], weights[index], input_fn, output_fn, clock)
        for number, index in enumerate(order, start=1)
    ]
    result = summarize_round(records)
    output_fn(f"\nRound {round_number} results:")
    output_fn(f"You answered {result.correct} out of {result.total} questions correctly.")
    output_fn(f"Weighted score: {result.earned} out of {result.maximum} ({result.percentage}%).")
    output_fn(f"Average response time: {result.average_time:.1f} seconds.")
    return result


def ask_play_again(input_fn: InputFn, output_fn: OutputFn) -> bool:
    """Ask until the player answers yes or no; return True for yes."""
    while True:
        reply = input_fn("Play again? (y/n): ").strip().lower()
        if reply in YES_REPLIES:
            return True
        if reply in NO_REPLIES:
            return False
        output_fn("Please answer y or n.")


def play_game(
    questions: Sequence[Question],
    input_fn: InputFn | None = None,
    output_fn: OutputFn | None = None,
    clock: Clock = time.monotonic,
    shuffle: Shuffle = random.shuffle,
) -> list[RoundResult]:
    """Play rounds until the player declines, adapting the pool and weights."""
    input_fn = input_fn or input
    output_fn = output_fn or print

    output_fn("Welcome to the quiz!")
    pool = list(range(len(questions)))
    weights = first_round_weights(questions, pool)
    rounds = []
    while True:
        result = play_round(
            questions, pool, weights, len(rounds) + 1, input_fn, output_fn, clock, shuffle
        )
        rounds.append(result)
        if not ask_play_again(input_fn, output_fn):
            break
        new_pool = next_pool(pool, result.records)
        left_out = len(pool) - len(new_pool)
        if left_out:
            noun = "question" if left_out == 1 else "questions"
            output_fn(f"{left_out} {noun} will be left out of the next round.")
        pool = new_pool
        weights = next_weights(questions, result.records)

    output_fn(f"Thanks for playing! Rounds played: {len(rounds)}.")
    return rounds


def main(
    argv: Sequence[str] | None = None,
    input_fn: InputFn | None = None,
    output_fn: OutputFn | None = None,
    clock: Clock = time.monotonic,
    shuffle: Shuffle = random.shuffle,
) -> int:
    """Load the question file (first argument, if given) and play the game."""
    argv = sys.argv[1:] if argv is None else argv
    path = Path(argv[0]) if argv else DEFAULT_QUESTION_FILE
    try:
        questions = load_questions(path)
    except QuestionFileError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    play_game(questions, input_fn, output_fn, clock, shuffle)
    return 0


if __name__ == "__main__":
    sys.exit(main())

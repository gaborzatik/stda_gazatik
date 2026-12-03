"""Stage 2 multiple-choice quiz with questions loaded from a JSON file."""

import sys
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import NamedTuple

from question_loader import LABELS, Question, QuestionFileError, load_questions

DIFFICULTY_WEIGHTS = {"easy": 1, "medium": 2, "hard": 3}
DEFAULT_QUESTION_FILE = Path(__file__).resolve().parent.parent / "quiz_questions.json"

InputFn = Callable[[str], str]
OutputFn = Callable[[str], None]


class QuizResult(NamedTuple):
    correct: int
    total: int
    earned: int
    maximum: int
    percentage: int


def normalize_answer(answer: str) -> str | None:
    """Return the A-D label for a player's answer, or None if it is invalid."""
    label = answer.strip().upper()
    return label if label in LABELS else None


def is_correct_answer(answer: str, question: Question) -> bool:
    """Return whether the answer selects the question's correct_answer label."""
    return normalize_answer(answer) == question["correct_answer"]


def format_question(number: int, question: Question) -> list[str]:
    """Return the lines that present one question and its four choices."""
    lines = [f"\nQuestion {number}: {question['question']}"]
    lines.extend(f"{label}) {question['options'][label]}" for label in LABELS)
    return lines


def question_weight(question: Question) -> int:
    return DIFFICULTY_WEIGHTS[question["difficulty"]]


def calculate_weighted_score(
    questions: Sequence[Question], results: Sequence[bool]
) -> tuple[int, int]:
    """Return the earned and maximum weighted scores for answered questions."""
    if len(questions) != len(results):
        raise ValueError("there must be exactly one result for each question")
    earned = sum(question_weight(q) for q, correct in zip(questions, results) if correct)
    maximum = sum(question_weight(q) for q in questions)
    return earned, maximum


def calculate_percentage(earned: int, maximum: int) -> int:
    """Return earned / maximum * 100 rounded to the nearest whole number (halves up)."""
    if maximum == 0:
        return 0
    return (earned * 200 + maximum) // (maximum * 2)


def format_feedback(correct: bool, question: Question) -> str:
    """Return the feedback shown after the player has answered a question."""
    if correct:
        return "Correct!"
    label = question["correct_answer"]
    return f"Not quite. The correct answer is {label}) {question['options'][label]}."


def play_quiz(
    questions: Sequence[Question],
    input_fn: InputFn | None = None,
    output_fn: OutputFn | None = None,
) -> QuizResult:
    """Ask every question once, give feedback and display the final scores."""
    input_fn = input_fn or input
    output_fn = output_fn or print

    output_fn("Welcome to the quiz!")
    results = []
    for number, question in enumerate(questions, start=1):
        for line in format_question(number, question):
            output_fn(line)
        correct = is_correct_answer(input_fn("Your answer: "), question)
        results.append(correct)
        output_fn(format_feedback(correct, question))

    earned, maximum = calculate_weighted_score(questions, results)
    result = QuizResult(
        correct=sum(results),
        total=len(results),
        earned=earned,
        maximum=maximum,
        percentage=calculate_percentage(earned, maximum),
    )
    output_fn(f"\nYou answered {result.correct} out of {result.total} questions correctly.")
    output_fn(f"Weighted score: {result.earned} out of {result.maximum} ({result.percentage}%).")
    return result


def main(
    argv: Sequence[str] | None = None,
    input_fn: InputFn | None = None,
    output_fn: OutputFn | None = None,
) -> int:
    """Load the question file (first argument, if given) and play the quiz."""
    argv = sys.argv[1:] if argv is None else argv
    path = Path(argv[0]) if argv else DEFAULT_QUESTION_FILE
    try:
        questions = load_questions(path)
    except QuestionFileError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    play_quiz(questions, input_fn=input_fn, output_fn=output_fn)
    return 0


if __name__ == "__main__":
    sys.exit(main())

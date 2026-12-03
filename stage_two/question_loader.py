"""Load and validate multiple-choice quiz questions from a JSON file."""

import json
from pathlib import Path
from typing import Any, TypedDict

LABELS = ("A", "B", "C", "D")
DIFFICULTIES = ("easy", "medium", "hard")
MIN_QUESTIONS = 5
REQUIRED_FIELDS = ("question", "options", "correct_answer", "difficulty")


class Question(TypedDict):
    question: str
    options: dict[str, str]
    correct_answer: str
    difficulty: str


class QuestionFileError(Exception):
    """Raised when the question file cannot be read or contains invalid data."""


def load_questions(path: str | Path) -> list[Question]:
    """Read, validate and return the quiz questions stored in a JSON file."""
    path = Path(path)
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise QuestionFileError(f"Cannot read question file '{path}': {error}") from error

    try:
        data = json.loads(text)
    except json.JSONDecodeError as error:
        raise QuestionFileError(
            f"Question file '{path}' is not valid JSON: {error.msg} "
            f"(line {error.lineno}, column {error.colno})"
        ) from error

    try:
        return parse_quiz(data)
    except QuestionFileError as error:
        raise QuestionFileError(f"Invalid question file '{path}': {error}") from error


def parse_quiz(data: Any) -> list[Question]:
    """Validate decoded quiz data and return its questions."""
    if not isinstance(data, dict) or "questions" not in data:
        raise QuestionFileError("the file must contain an object with a 'questions' list")
    items = data["questions"]
    if not isinstance(items, list):
        raise QuestionFileError("'questions' must be a list")
    if len(items) < MIN_QUESTIONS:
        raise QuestionFileError(
            f"the quiz must have at least {MIN_QUESTIONS} questions, found {len(items)}"
        )
    return [parse_question(item, number) for number, item in enumerate(items, start=1)]


def parse_question(item: Any, number: int) -> Question:
    """Validate one decoded question; number is its 1-based position in the file."""

    def fail(reason: str) -> QuestionFileError:
        return QuestionFileError(f"Question {number}: {reason}")

    if not isinstance(item, dict):
        raise fail("each question must be an object")
    for field in REQUIRED_FIELDS:
        if field not in item:
            raise fail(f"missing '{field}'")

    text = item["question"]
    if not is_non_blank_text(text):
        raise fail("'question' must be non-empty text")

    options = item["options"]
    if not isinstance(options, dict):
        raise fail("'options' must be an object mapping labels to choices")
    if len(options) != len(LABELS):
        raise fail(f"must have exactly four options, found {len(options)}")
    if set(options) != set(LABELS):
        raise fail(f"options must be labeled A, B, C and D, found {', '.join(options)}")
    for label in LABELS:
        if not is_non_blank_text(options[label]):
            raise fail(f"option {label} must be non-empty text")

    correct_answer = item["correct_answer"]
    if correct_answer not in LABELS:
        raise fail(f"'correct_answer' must be one of {', '.join(LABELS)}, found {correct_answer!r}")

    difficulty = item["difficulty"]
    if difficulty not in DIFFICULTIES:
        raise fail(f"'difficulty' must be one of {', '.join(DIFFICULTIES)}, found {difficulty!r}")

    return {
        "question": text,
        "options": {label: options[label] for label in LABELS},
        "correct_answer": correct_answer,
        "difficulty": difficulty,
    }


def is_non_blank_text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())

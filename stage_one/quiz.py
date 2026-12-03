"""A simple multiple-choice quiz for Stage 1."""

from collections.abc import Callable, Iterable, Sequence
from typing import TypedDict


class Question(TypedDict):
    question: str
    options: dict[str, str]
    correct_answer: str


VALID_LABELS = ("A", "B", "C", "D")

QUESTIONS: tuple[Question, ...] = (
    {
        "question": "Which Python keyword defines a function?",
        "options": {
            "A": "func",
            "B": "def",
            "C": "function",
            "D": "define",
        },
        "correct_answer": "B",
    },
    {
        "question": "Which data type stores key-value pairs in Python?",
        "options": {
            "A": "list",
            "B": "tuple",
            "C": "dictionary",
            "D": "string",
        },
        "correct_answer": "C",
    },
    {
        "question": "Which operator checks whether two values are equal?",
        "options": {
            "A": "=",
            "B": "!=",
            "C": "is",
            "D": "==",
        },
        "correct_answer": "D",
    },
    {
        "question": "Which list method adds an item to the end of a list?",
        "options": {
            "A": "append()",
            "B": "add()",
            "C": "push()",
            "D": "insert_end()",
        },
        "correct_answer": "A",
    },
    {
        "question": "What does len('quiz') return?",
        "options": {
            "A": "3",
            "B": "4",
            "C": "5",
            "D": "An error",
        },
        "correct_answer": "B",
    },
)


def normalize_answer(answer: str) -> str | None:
    """Return the A-D label for a player's answer, or None if it is invalid."""
    label = answer.strip().upper()
    return label if label in VALID_LABELS else None


def is_valid_question(question: Question) -> bool:
    """Return whether a question has text, four A-D choices and a valid answer."""
    options = question["options"]
    return (
        bool(question["question"].strip())
        and tuple(options) == VALID_LABELS
        and all(choice.strip() for choice in options.values())
        and question["correct_answer"] in VALID_LABELS
    )


def is_correct_answer(answer: str, correct_answer: str) -> bool:
    """Return whether an A-D answer matches, ignoring case and outer spaces."""
    return normalize_answer(answer) == correct_answer


def calculate_score(results: Iterable[bool]) -> tuple[int, int]:
    """Return the number of correct answers and the number of questions."""
    results = tuple(results)
    return sum(results), len(results)


def format_question(number: int, question: Question) -> list[str]:
    """Return the lines that present one question and its four choices."""
    lines = [f"\nQuestion {number}: {question['question']}"]
    lines.extend(f"{label}) {choice}" for label, choice in question["options"].items())
    return lines


def format_feedback(correct: bool, question: Question) -> str:
    """Return the feedback shown after the player has answered a question."""
    if correct:
        return "Correct!"
    correct_label = question["correct_answer"]
    correct_choice = question["options"][correct_label]
    return f"Not quite. The correct answer is {correct_label}) {correct_choice}."


def play_quiz(
    questions: Sequence[Question] = QUESTIONS,
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], None] = print,
) -> tuple[int, int]:
    """Run one quiz round and return the correct and total question counts."""
    output_fn("Welcome to the quiz!")
    results = []

    for number, question in enumerate(questions, start=1):
        for line in format_question(number, question):
            output_fn(line)
        correct = is_correct_answer(input_fn("Your answer: "), question["correct_answer"])
        results.append(correct)
        output_fn(format_feedback(correct, question))

    score, total = calculate_score(results)
    output_fn(f"\nYou scored {score} out of {total}.")
    return score, total


if __name__ == "__main__":
    play_quiz()

"""Shared test data and fakes for Stage 3 tests."""

from unittest.mock import Mock


def make_question(number=1, correct_answer="A", difficulty="easy"):
    return {
        "question": f"Question number {number}?",
        "options": {"A": "one", "B": "two", "C": "three", "D": "four"},
        "correct_answer": correct_answer,
        "difficulty": difficulty,
    }


def make_questions(count, difficulty="easy"):
    """Questions whose correct answer is always A."""
    return [make_question(number, "A", difficulty) for number in range(1, count + 1)]


def fake_clock(*times):
    """A clock that returns the given times, one per call."""
    return Mock(side_effect=list(times))


def answer_times(*durations):
    """Clock readings for consecutive questions taking the given number of seconds."""
    times = []
    now = 100.0
    for duration in durations:
        times.extend([now, now + duration])
        now += duration + 1
    return fake_clock(*times)


def no_shuffle(items):
    """A shuffle that keeps the original order, for predictable tests."""


def reverse_shuffle(items):
    items.reverse()

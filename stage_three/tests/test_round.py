import random
import unittest
from unittest.mock import Mock

from quiz import AnswerRecord, ask_question, shuffled_round
from tests.helpers import fake_clock, make_question, reverse_shuffle


class QuestionOrderTest(unittest.TestCase):
    def test_round_contains_every_available_question_once_in_shuffled_order(self):
        pool = [0, 1, 2, 3, 4, 5]

        order = shuffled_round(pool, shuffle=reverse_shuffle)

        self.assertEqual(order, [5, 4, 3, 2, 1, 0])

    def test_shuffling_a_round_does_not_change_the_pool(self):
        pool = [0, 1, 2, 3, 4]

        shuffled_round(pool, shuffle=reverse_shuffle)

        self.assertEqual(pool, [0, 1, 2, 3, 4])

    def test_random_shuffle_is_a_permutation_of_the_pool(self):
        pool = list(range(20))
        rng = random.Random(1234)

        orders = [shuffled_round(pool, shuffle=rng.shuffle) for _ in range(5)]

        for order in orders:
            self.assertEqual(sorted(order), pool)
        self.assertTrue(any(order != pool for order in orders))
        self.assertGreater(len({tuple(order) for order in orders}), 1)

    def test_default_shuffle_is_random(self):
        pool = list(range(30))

        orders = {tuple(shuffled_round(pool)) for _ in range(5)}

        self.assertGreater(len(orders), 1)
        for order in orders:
            self.assertEqual(sorted(order), pool)


class ResponseTimingTest(unittest.TestCase):
    def ask(self, answer, clock, question=None):
        question = question or make_question(correct_answer="B")
        output = []
        events = []

        def input_fn(prompt):
            events.append("input")
            return answer

        def clock_fn():
            events.append("clock")
            return clock()

        def output_fn(line):
            events.append("output")
            output.append(line)

        record = ask_question(7, 3, question, 2, input_fn, output_fn, clock_fn)
        return record, output, events

    def test_records_elapsed_seconds_for_a_correct_answer(self):
        record, _, _ = self.ask(" b ", fake_clock(10.0, 13.5))

        self.assertEqual(record, AnswerRecord(index=7, correct=True, elapsed=3.5, weight=2))

    def test_records_elapsed_time_for_incorrect_and_invalid_selections(self):
        for answer in ("A", "", "E"):
            with self.subTest(answer=answer):
                record, _, _ = self.ask(answer, fake_clock(5.0, 17.25))

                self.assertFalse(record.correct)
                self.assertEqual(record.elapsed, 12.25)

    def test_timer_starts_after_the_choices_are_shown_and_stops_after_the_answer(self):
        _, output, events = self.ask("B", fake_clock(0.0, 1.0))

        first_clock = events.index("clock")
        self.assertEqual(events[:first_clock], ["output"] * 5)
        self.assertEqual(events[first_clock:first_clock + 3], ["clock", "input", "clock"])
        self.assertEqual(output[0].strip(), "Question 3: Question number 1?")
        self.assertEqual(output[1:5], ["A) one", "B) two", "C) three", "D) four"])

    def test_gives_feedback_after_the_answer(self):
        _, output, _ = self.ask("c", fake_clock(0.0, 2.0))

        self.assertEqual(output[-1], "Not quite. The correct answer is B) two. (2.0 seconds)")

    def test_question_is_asked_only_once(self):
        input_fn = Mock(return_value="")

        ask_question(0, 1, make_question(), 1, input_fn, Mock(), fake_clock(0.0, 1.0))

        input_fn.assert_called_once()


if __name__ == "__main__":
    unittest.main()

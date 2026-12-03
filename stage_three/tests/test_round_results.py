import unittest
from unittest.mock import Mock

from quiz import AnswerRecord, RoundResult, calculate_percentage, play_round, summarize_round
from tests.helpers import answer_times, make_questions, no_shuffle, reverse_shuffle


class PercentageTest(unittest.TestCase):
    def test_percentage_is_rounded_to_the_nearest_whole_number(self):
        for earned, maximum, expected in [(7, 10, 70), (1, 3, 33), (2, 3, 67), (1, 8, 13), (0, 0, 0)]:
            with self.subTest(earned=earned, maximum=maximum):
                self.assertEqual(calculate_percentage(earned, maximum), expected)


class SummarizeRoundTest(unittest.TestCase):
    def test_scores_use_the_weights_of_the_round(self):
        records = [
            AnswerRecord(0, True, 1.0, 2),
            AnswerRecord(1, False, 3.0, 4),
            AnswerRecord(2, True, 5.0, 3),
            AnswerRecord(3, True, 11.0, 1),
            AnswerRecord(4, False, 5.0, 2),
        ]

        result = summarize_round(records)

        self.assertEqual(result.correct, 3)
        self.assertEqual(result.total, 5)
        self.assertEqual(result.earned, 6)
        self.assertEqual(result.maximum, 12)
        self.assertEqual(result.percentage, 50)
        self.assertEqual(result.average_time, 5.0)
        self.assertEqual(result.records, tuple(records))


class PlayRoundTest(unittest.TestCase):
    def setUp(self):
        self.questions = make_questions(6)  # correct answer is always A

    def play(self, answers, durations, weights=None, pool=None, shuffle=no_shuffle):
        pool = pool if pool is not None else list(range(len(self.questions)))
        weights = weights or {index: 1 for index in pool}
        input_fn = Mock(side_effect=answers)
        output = []
        result = play_round(
            self.questions,
            pool,
            weights,
            round_number=2,
            input_fn=input_fn,
            output_fn=output.append,
            clock=answer_times(*durations),
            shuffle=shuffle,
        )
        return result, input_fn, output

    def test_asks_each_pool_question_once_in_shuffled_order(self):
        _, input_fn, output = self.play(["a"] * 6, [1] * 6, shuffle=reverse_shuffle)

        self.assertEqual(input_fn.call_count, 6)
        questions = [line.strip() for line in output if line.strip().startswith("Question ")]
        self.assertEqual(
            questions,
            [f"Question {n}: Question number {7 - n}?" for n in range(1, 7)],
        )

    def test_only_questions_in_the_pool_are_asked(self):
        result, input_fn, _ = self.play(["a"] * 5, [1] * 5, pool=[5, 1, 2, 3, 4])

        self.assertEqual(input_fn.call_count, 5)
        self.assertEqual([record.index for record in result.records], [5, 1, 2, 3, 4])

    def test_records_time_correctness_and_weight_of_each_question(self):
        weights = {0: 1, 1: 2, 2: 3, 3: 4, 4: 1, 5: 2}

        result, _, _ = self.play(["a", "b", "", "A", "x", " a "], [2, 3, 4, 12, 1, 8], weights)

        self.assertEqual(
            list(result.records),
            [
                AnswerRecord(0, True, 2.0, 1),
                AnswerRecord(1, False, 3.0, 2),
                AnswerRecord(2, False, 4.0, 3),
                AnswerRecord(3, True, 12.0, 4),
                AnswerRecord(4, False, 1.0, 1),
                AnswerRecord(5, True, 8.0, 2),
            ],
        )
        self.assertEqual((result.correct, result.total), (3, 6))
        self.assertEqual((result.earned, result.maximum, result.percentage), (7, 13, 54))
        self.assertEqual(result.average_time, 5.0)

    def test_displays_the_round_results(self):
        weights = {0: 1, 1: 2, 2: 3, 3: 4, 4: 1, 5: 2}

        _, _, output = self.play(["a", "b", "", "A", "x", " a "], [2, 3, 4, 12, 1, 8], weights)

        self.assertEqual(output[0].strip(), "=== Round 2: 6 questions ===")
        self.assertEqual(
            [line.strip() for line in output[-4:]],
            [
                "Round 2 results:",
                "You answered 3 out of 6 questions correctly.",
                "Weighted score: 7 out of 13 (54%).",
                "Average response time: 5.0 seconds.",
            ],
        )

    def test_round_result_type(self):
        result, _, _ = self.play(["a"] * 6, [1] * 6)

        self.assertIsInstance(result, RoundResult)


if __name__ == "__main__":
    unittest.main()

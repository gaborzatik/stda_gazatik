import unittest

from quiz import (
    DIFFICULTY_WEIGHTS,
    MIN_POOL_SIZE,
    SLOW_ANSWER_SECONDS,
    AnswerRecord,
    average_response_time,
    first_round_weights,
    fast_correct_answers,
    next_pool,
    next_weights,
)
from tests.helpers import make_question


def record(index, correct, elapsed, weight=1):
    return AnswerRecord(index=index, correct=correct, elapsed=elapsed, weight=weight)


class AverageAndFastAnswersTest(unittest.TestCase):
    def test_average_includes_correct_incorrect_and_invalid_answers(self):
        records = [record(0, True, 2.0), record(1, False, 4.0), record(2, False, 9.0)]

        self.assertEqual(average_response_time(records), 5.0)

    def test_average_of_an_empty_round_is_zero(self):
        self.assertEqual(average_response_time([]), 0.0)

    def test_only_correct_answers_strictly_faster_than_average_are_fast(self):
        records = [
            record(0, True, 1.0),   # correct and fast -> eligible
            record(1, False, 1.0),  # fast but incorrect
            record(2, True, 4.0),   # correct, exactly the average
            record(3, True, 10.0),  # correct but slow
        ]
        # average = 16 / 4 = 4.0

        self.assertEqual(fast_correct_answers(records), [0])

    def test_answer_equal_to_the_average_is_not_faster_than_average(self):
        records = [record(0, True, 3.0), record(1, True, 3.0), record(2, True, 3.0)]

        self.assertEqual(fast_correct_answers(records), [])

    def test_fast_answers_are_listed_fastest_first(self):
        records = [
            record(4, True, 2.0),
            record(7, True, 0.5),
            record(1, True, 1.0),
            record(2, False, 20.0),
        ]

        self.assertEqual(fast_correct_answers(records), [7, 1, 4])


class QuestionPoolTest(unittest.TestCase):
    def test_minimum_pool_size_is_five(self):
        self.assertEqual(MIN_POOL_SIZE, 5)

    def test_eligible_questions_are_left_out_when_at_least_five_others_remain(self):
        pool = list(range(8))
        # questions 0 and 1 are fast and correct; the rest are slow
        records = [record(0, True, 1.0), record(1, True, 2.0)] + [
            record(index, True, 10.0) for index in range(2, 8)
        ]

        self.assertEqual(next_pool(pool, records), [2, 3, 4, 5, 6, 7])

    def test_removal_that_leaves_exactly_five_questions_is_allowed(self):
        pool = list(range(6))
        records = [record(0, True, 1.0)] + [record(index, False, 5.0) for index in range(1, 6)]

        self.assertEqual(next_pool(pool, records), [1, 2, 3, 4, 5])

    def test_only_as_many_questions_are_removed_as_keep_five_in_the_pool(self):
        pool = list(range(7))
        # four fast correct answers, but only two can be removed (7 - 2 = 5)
        records = [
            record(3, True, 0.5),
            record(5, True, 1.0),
            record(0, True, 1.5),
            record(6, True, 2.0),
            record(1, False, 9.0),
            record(2, False, 9.0),
            record(4, False, 9.0),
        ]

        self.assertEqual(next_pool(pool, records), [0, 1, 2, 4, 6])

    def test_pool_of_five_keeps_every_question(self):
        pool = list(range(5))
        records = [record(0, True, 1.0), record(1, True, 1.0)] + [
            record(index, False, 8.0) for index in range(2, 5)
        ]

        self.assertEqual(next_pool(pool, records), pool)

    def test_questions_without_fast_correct_answers_stay(self):
        pool = list(range(6))
        records = [record(index, False, 1.0) for index in pool]

        self.assertEqual(next_pool(pool, records), pool)

    def test_next_pool_does_not_modify_the_current_pool(self):
        pool = list(range(6))
        records = [record(0, True, 1.0)] + [record(index, True, 5.0) for index in range(1, 6)]

        next_pool(pool, records)

        self.assertEqual(pool, list(range(6)))

    def test_retired_questions_do_not_return_in_later_rounds(self):
        pool = list(range(7))
        first = [record(0, True, 1.0)] + [record(index, True, 5.0) for index in range(1, 7)]
        second_pool = next_pool(pool, first)
        second = [record(1, True, 1.0)] + [record(index, False, 5.0) for index in range(2, 7)]

        self.assertEqual(next_pool(second_pool, second), [2, 3, 4, 5, 6])


class DynamicWeightsTest(unittest.TestCase):
    def setUp(self):
        self.questions = [
            make_question(1, difficulty="easy"),
            make_question(2, difficulty="medium"),
            make_question(3, difficulty="hard"),
        ]

    def test_constants(self):
        self.assertEqual(DIFFICULTY_WEIGHTS, {"easy": 1, "medium": 2, "hard": 3})
        self.assertEqual(SLOW_ANSWER_SECONDS, 10)

    def test_first_round_uses_the_difficulty_weights(self):
        self.assertEqual(first_round_weights(self.questions, [0, 1, 2]), {0: 1, 1: 2, 2: 3})

    def test_correct_answer_under_ten_seconds_keeps_the_difficulty_weight(self):
        records = [record(0, True, 9.99), record(1, True, 0.5), record(2, True, 3.0)]

        self.assertEqual(next_weights(self.questions, records), {0: 1, 1: 2, 2: 3})

    def test_missed_question_weight_increases_by_one(self):
        records = [record(0, False, 1.0), record(1, False, 2.0), record(2, False, 3.0)]

        self.assertEqual(next_weights(self.questions, records), {0: 2, 1: 3, 2: 4})

    def test_answer_taking_at_least_ten_seconds_increases_the_weight_by_one(self):
        records = [record(0, True, 10.0), record(1, True, 25.0), record(2, True, 9.5)]

        self.assertEqual(next_weights(self.questions, records), {0: 2, 1: 3, 2: 3})

    def test_missed_and_slow_answer_increases_the_weight_only_once(self):
        records = [record(2, False, 30.0)]

        self.assertEqual(next_weights(self.questions, records), {2: 4})

    def test_weight_depends_only_on_the_previous_round(self):
        # an increased weight from an earlier round is not carried forward
        records = [record(1, True, 2.0, weight=3)]

        self.assertEqual(next_weights(self.questions, records), {1: 2})


if __name__ == "__main__":
    unittest.main()

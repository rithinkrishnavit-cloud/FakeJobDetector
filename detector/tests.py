from django.test import TestCase

from detector.ml.predict import predict_job


class PredictJobValidationTests(TestCase):
    def test_empty_input(self):
        result, risk, reasons, details = predict_job("   ")
        self.assertEqual(result, "Invalid Input")
        self.assertEqual(risk, 0)
        self.assertTrue(reasons)
        self.assertEqual(details, {})

    def test_short_input(self):
        result, risk, reasons, details = predict_job("Too short text")
        self.assertEqual(result, "Invalid Input")
        self.assertGreaterEqual(risk, 90)
        self.assertTrue(reasons)
        self.assertEqual(details, {})

    def test_random_input(self):
        result, risk, reasons, details = predict_job("$$$ 1234 $$$ !!!")
        self.assertEqual(result, "Invalid Input")
        self.assertGreaterEqual(risk, 90)
        self.assertTrue(reasons)
        self.assertEqual(details, {})

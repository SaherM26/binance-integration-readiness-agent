import unittest

from agent import detect_problem_type, generate_response, run_benchmark


class BinanceIntegrationReadinessAgentTests(unittest.TestCase):
    def test_detects_signed_endpoint(self):
        prompt = "Debug Binance -1022 invalid signature on a signed account endpoint"
        self.assertEqual(detect_problem_type(prompt), "signed_endpoint")

    def test_detects_order_execution(self):
        prompt = "Create a safe market buy order workflow"
        self.assertEqual(detect_problem_type(prompt), "order_execution")

    def test_response_includes_security_checks(self):
        response = generate_response("Implement account balance with API key and secret")
        self.assertTrue(response.security_checks)
        self.assertTrue(any("environment" in item.lower() for item in response.security_checks))
        self.assertTrue(any(finding.category == "security" for finding in response.findings))

    def test_benchmark_scores_full_marks(self):
        benchmark = run_benchmark()
        self.assertTrue(all(case["passed"] for case in benchmark["cases"]))
        self.assertEqual(benchmark["score"]["total"], 10000)


if __name__ == "__main__":
    unittest.main()

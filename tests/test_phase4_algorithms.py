import unittest
from unittest.mock import patch

from expensetracker.algorithm_tools import (
    BinaryTree,
    calculate_savings_goal,
    find_expense_combination,
    greedy_budget_allocation,
    tree_traversals,
    maximum_savings,
)
from expensetracker.app import app, bill_queue, ledger
from expensetracker.stack import ActionStack, evaluate_expression, evaluate_postfix


class SavingsPlannerTests(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True)
        self.client = app.test_client()
        with self.client.session_transaction() as session:
            session["authenticated"] = True

    def post_api(self, endpoint, payload):
        return self.client.post(endpoint, json=payload)

    def test_spending_reset_page_and_navigation_render(self):
        response = self.client.get("/spending-reset")
        self.assertEqual(response.status_code, 200)
        page = response.get_data(as_text=True)
        self.assertIn("<title>Spending Reset | Expense Tracker</title>", page)
        self.assertIn("Monthly spending overview", page)
        self.assertIn("Planned monthly budget", page)
        self.assertIn("Actual monthly expenses", page)
        self.assertIn("Category-wise spending analysis", page)
        self.assertIn("Future spending reduction recommendations", page)
        self.assertIn("Matching recorded expense combinations", page)
        self.assertIn("fetch('/api/spending-reset/plan'", page)
        self.assertIn("#071126", page)
        self.assertIn("#22d3a6", page)
        self.assertNotIn("Monthly savings goal", page)
        self.assertNotIn("Choose saving opportunities", page)
        self.assertNotIn("Algorithm Tools", page)
        self.assertEqual(self.client.get("/algorithms").status_code, 404)

        legacy = self.client.get("/savings-planner")
        self.assertEqual(legacy.status_code, 302)
        self.assertEqual(legacy.headers["Location"], "/spending-reset")

        dashboard = self.client.get("/")
        self.assertEqual(dashboard.status_code, 200)
        dashboard_html = dashboard.get_data(as_text=True)
        self.assertIn('href="/spending-reset"', dashboard_html)
        self.assertIn("Spending Reset", dashboard_html)
        self.assertNotIn("Savings Planner", dashboard_html)
        self.assertNotIn("DSA Operations", dashboard_html)

    def test_spending_reset_plan_uses_actual_monthly_expenses(self):
        response = self.post_api("/api/spending-reset/plan", {
            "month": "2026-09",
            "planned_budget": 30000,
            "recovery_target": 2000,
            "essential_categories": ["Food", "Housing", "Transport", "Health"],
        })

        self.assertEqual(response.status_code, 200)
        result = response.get_json()
        self.assertEqual(result["actual_expenses"], 31149)
        self.assertEqual(result["remaining"], -1149)
        self.assertEqual(result["recommended_recovery"], 1574.85)
        self.assertIsNone(result["matching_expenses"])

        match_response = self.post_api("/api/spending-reset/plan", {
            "month": "2026-09",
            "planned_budget": 30000,
            "recovery_target": 499,
            "essential_categories": ["Food", "Housing", "Transport", "Health"],
        })
        self.assertEqual(match_response.status_code, 200)
        matching = match_response.get_json()["matching_expenses"]
        self.assertEqual(matching["matched_amount"], 499)
        self.assertEqual(matching["transactions"][0]["description"], "Streaming")

        invalid = self.post_api("/api/spending-reset/plan", {
            "month": "September 2026",
            "planned_budget": 30000,
            "recovery_target": 1000,
            "essential_categories": [],
        })
        self.assertEqual(invalid.status_code, 400)

    def test_dashboard_and_transaction_ledger_remain_available(self):
        entries = self.client.get("/api/entries")
        self.assertEqual(entries.status_code, 200)
        records = entries.get_json()["entries"]
        self.assertTrue(any(record["type"] == "income" for record in records))
        self.assertTrue(any(record["type"] == "expense" for record in records))

    def test_savings_goal_calculates_allocation_and_progress(self):
        result = calculate_savings_goal(1000, 300)

        self.assertEqual(result["target_savings"], 300)
        self.assertEqual(result["allocated_toward_goal"], 300)
        self.assertEqual(result["category_budget"], 700)
        self.assertEqual(result["progress_percent"], 100)

        over_budget_goal = calculate_savings_goal(800, 1200)
        self.assertEqual(over_budget_goal["allocated_toward_goal"], 800)
        self.assertEqual(over_budget_goal["category_budget"], 0)
        self.assertEqual(over_budget_goal["progress_percent"], 66.67)

    def test_savings_goal_rejects_negative_boolean_and_non_finite_amounts(self):
        for budget, goal in [(-1, 100), (100, -1), (True, 10), (100, float("inf"))]:
            with self.subTest(budget=budget, goal=goal):
                with self.assertRaises(ValueError):
                    calculate_savings_goal(budget, goal)

    def test_savings_goal_api_returns_structured_summary_and_validates_inputs(self):
        response = self.post_api("/api/savings-planner/goal", {
            "monthly_budget": 1000,
            "monthly_goal": 250,
        })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {
            "monthly_budget": 1000.0,
            "target_savings": 250.0,
            "allocated_toward_goal": 250.0,
            "category_budget": 750.0,
            "remaining_budget": 750.0,
            "progress_percent": 100.0,
        })

        invalid = self.post_api("/api/savings-planner/goal", {
            "monthly_budget": -1,
            "monthly_goal": 250,
        })
        self.assertEqual(invalid.status_code, 400)
        self.assertIn("cannot be negative", invalid.get_json()["error"])

    def test_greedy_prioritizes_categories_without_exceeding_budget(self):
        result = greedy_budget_allocation({
            "Entertainment": {"limit": 700, "priority": "optional"},
            "Food": {"limit": 600, "priority": "essential"},
        }, 1000)

        self.assertEqual(result["allocation"], {
            "Food": 600.0,
            "Entertainment": 400.0,
        })
        self.assertEqual(result["total_allocated"], 1000.0)
        self.assertEqual(result["remaining_budget"], 0.0)

    def test_greedy_preserves_unallocated_budget(self):
        result = greedy_budget_allocation({
            "Food": {"limit": 100, "priority": "essential"},
            "Travel": {"limit": 150, "priority": "optional"},
        }, 500)

        self.assertEqual(result["total_allocated"], 250.0)
        self.assertEqual(result["remaining_budget"], 250.0)

    def test_greedy_rejects_empty_negative_and_malformed_inputs(self):
        with self.assertRaisesRegex(ValueError, "required"):
            greedy_budget_allocation({}, 100)
        with self.assertRaisesRegex(ValueError, "cannot be negative"):
            greedy_budget_allocation({"Food": 100}, -1)
        with self.assertRaisesRegex(ValueError, "greater than zero"):
            greedy_budget_allocation({"Food": 0}, 100)

    def test_knapsack_selects_best_single_use_combination(self):
        result = maximum_savings([
            {"name": "A", "cost": 400, "benefit": 450},
            {"name": "B", "cost": 600, "benefit": 900},
            {"name": "C", "cost": 500, "benefit": 600},
        ], 1000)

        self.assertEqual(result["maximum_benefit"], 1350.0)
        self.assertEqual(result["total_cost"], 1000.0)
        self.assertEqual(result["unused_budget"], 0.0)
        self.assertEqual([item["name"] for item in result["selected"]], ["A", "B"])

    def test_knapsack_does_not_select_same_opportunity_twice(self):
        result = maximum_savings([
            {"name": "Small", "cost": 500, "benefit": 700},
        ], 1000)

        self.assertEqual(len(result["selected"]), 1)
        self.assertEqual(result["total_benefit"], 700.0)

    def test_knapsack_handles_zero_budget(self):
        result = maximum_savings([
            {"name": "Small", "cost": 1, "benefit": 5},
        ], 0)

        self.assertEqual(result["selected"], [])
        self.assertEqual(result["total_cost"], 0)
        self.assertEqual(result["total_benefit"], 0)
        self.assertEqual(result["unused_budget"], 0)

    def test_knapsack_rejects_empty_negative_and_malformed_inputs(self):
        with self.assertRaisesRegex(ValueError, "required"):
            maximum_savings([], 100)
        with self.assertRaisesRegex(ValueError, "cannot be negative"):
            maximum_savings([("A", 10, 20)], -1)
        with self.assertRaisesRegex(ValueError, "greater than zero"):
            maximum_savings([("A", 0, 20)], 100)
        with self.assertRaisesRegex(ValueError, "cannot be negative"):
            maximum_savings([("A", 10, -20)], 100)

    def test_expense_match_uses_only_positive_expenses_once(self):
        result = find_expense_combination([
            {"id": 1, "description": "Income", "type": "income", "amount": 100},
            {"id": 2, "description": "Unspecified type", "amount": 100},
            {"id": 3, "description": "Zero", "type": "expense", "amount": 0},
            {"id": 4, "description": "Negative", "type": "expense", "amount": -5},
            {"id": 5, "description": "A", "type": "expense", "amount": 30},
            {"id": 6, "description": "B", "type": "expense", "amount": 70},
        ], 100)

        self.assertIsNotNone(result)
        self.assertEqual(result["matched_amount"], 100.0)
        self.assertEqual({item["id"] for item in result["transactions"]}, {5, 6})

    def test_expense_match_searches_beyond_first_twenty_transactions(self):
        records = [
            {"id": index, "description": f"Expense {index}", "type": "expense", "amount": 1}
            for index in range(1, 22)
        ]
        result = find_expense_combination(records, 21)

        self.assertIsNotNone(result)
        self.assertEqual(len(result["transactions"]), 21)
        self.assertEqual(result["matched_amount"], 21.0)

    def test_expense_match_reports_no_match_and_rejects_invalid_targets(self):
        self.assertIsNone(find_expense_combination([
            {"id": 1, "description": "A", "type": "expense", "amount": 30},
        ], 31))
        with self.assertRaisesRegex(ValueError, "greater than zero"):
            find_expense_combination([], 0)
        with self.assertRaisesRegex(ValueError, "greater than zero"):
            find_expense_combination([], -1)

    def test_expense_match_api_returns_clear_no_match_result(self):
        response = self.post_api(
            "/api/savings-planner/expense-combination",
            {"target": 123456},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {
            "combination": None,
            "found": False,
        })

    def test_allocation_api_returns_prioritized_totals(self):
        response = self.post_api("/api/savings-planner/allocation", {
            "budget": 1000,
            "categories": [
                {"category": "Fun", "requested": 700, "priority": "optional"},
                {"category": "Rent", "requested": 800, "priority": "essential"},
            ],
        })

        self.assertEqual(response.status_code, 200)
        body = response.get_json()
        self.assertEqual(
            [item["category"] for item in body["allocations"]],
            ["Rent", "Fun"],
        )
        self.assertEqual(body["total_allocated"], 1000.0)
        self.assertLessEqual(body["total_allocated"], 1000.0)
        self.assertEqual(body["remaining_budget"], 0.0)

    def test_opportunities_api_returns_best_fit_within_capacity(self):
        response = self.post_api("/api/savings-planner/opportunities", {
            "budget": 1000,
            "opportunities": [
                {"name": "A", "cost": 400, "benefit": 450},
                {"name": "B", "cost": 600, "benefit": 900},
                {"name": "C", "cost": 500, "benefit": 600},
            ],
        })

        self.assertEqual(response.status_code, 200)
        body = response.get_json()
        self.assertEqual(body["total_benefit"], 1350.0)
        self.assertEqual(body["total_cost"], 1000.0)
        self.assertEqual(body["unused_budget"], 0.0)
        self.assertEqual([item["name"] for item in body["selected"]], ["A", "B"])

    def test_expense_match_api_uses_the_real_ledger(self):
        response = self.post_api(
            "/api/savings-planner/expense-combination",
            {"target": 499},
        )

        self.assertEqual(response.status_code, 200)
        body = response.get_json()
        self.assertTrue(body["found"])
        self.assertEqual(body["combination"]["matched_amount"], 499.0)
        self.assertEqual(body["combination"]["transactions"][0]["description"], "Streaming")

    def test_expense_match_api_does_not_match_income(self):
        response = self.post_api(
            "/api/savings-planner/expense-combination",
            {"target": 18500},
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.get_json()["found"])
        self.assertIsNone(response.get_json()["combination"])

    def test_savings_planner_apis_reject_bad_json_and_invalid_amounts(self):
        invalid_json = self.client.post(
            "/api/savings-planner/allocation",
            data="not-json",
            content_type="application/json",
        )
        self.assertEqual(invalid_json.status_code, 400)
        self.assertIn("JSON request object", invalid_json.get_json()["error"])

        missing_categories = self.post_api(
            "/api/savings-planner/allocation",
            {"budget": 100},
        )
        self.assertEqual(missing_categories.status_code, 400)

        boolean_budget = self.post_api("/api/savings-planner/opportunities", {
            "budget": True,
            "opportunities": [{"name": "Fund", "cost": 10, "benefit": 20}],
        })
        self.assertEqual(boolean_budget.status_code, 400)
        self.assertIn("number", boolean_budget.get_json()["error"])

        negative_target = self.post_api(
            "/api/savings-planner/expense-combination",
            {"target": -1},
        )
        self.assertEqual(negative_target.status_code, 400)

    def test_savings_planner_apis_require_authentication(self):
        client = app.test_client()
        response = client.post(
            "/api/savings-planner/expense-combination",
            json={"target": 499},
        )

        self.assertEqual(response.status_code, 401)


class ApplicationWorkflowTests(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True)
        self.client = app.test_client()
        with self.client.session_transaction() as session:
            session["authenticated"] = True

    def test_dashboard_algorithm_searches_use_the_live_ledger(self):
        dashboard = self.client.get("/").get_data(as_text=True)
        self.assertIn("Transaction Search", dashboard)
        self.assertIn("Search by Description", dashboard)
        self.assertIn("Search by Transaction ID", dashboard)
        self.assertIn("fetch('/api/algorithms/run'", dashboard)

        linear = self.client.post("/api/algorithms/run", json={
            "algorithm": "linear_search",
            "keyword": "grocer",
        })
        self.assertEqual(linear.status_code, 200)
        self.assertTrue(any(
            item["description"] == "Groceries"
            for item in linear.get_json()["result"]
        ))

        no_description_match = self.client.post("/api/algorithms/run", json={
            "algorithm": "linear_search",
            "keyword": "no such transaction description",
        })
        self.assertEqual(no_description_match.status_code, 200)
        self.assertEqual(no_description_match.get_json()["result"], [])

        category_only_match = self.client.post("/api/algorithms/run", json={
            "algorithm": "linear_search",
            "keyword": "Food",
        })
        self.assertEqual(category_only_match.status_code, 200)
        self.assertEqual(category_only_match.get_json()["result"], [])

        existing_id = ledger.to_list()[0]["id"]
        binary = self.client.post("/api/algorithms/run", json={
            "algorithm": "binary_search",
            "id": existing_id,
        })
        self.assertEqual(binary.status_code, 200)
        self.assertEqual(binary.get_json()["result"]["id"], existing_id)
        self.assertEqual(
            set(binary.get_json()["result"]),
            {"id", "description", "category", "type", "amount", "date"},
        )

        missing_id = self.client.post("/api/algorithms/run", json={
            "algorithm": "binary_search",
            "id": 99999999,
        })
        self.assertEqual(missing_id.status_code, 200)
        self.assertIsNone(missing_id.get_json()["result"])

        inserted_id = 990301
        ledger.insert(
            inserted_id, "Search ledger add delete", "Testing",
            "expense", 42, "2026-09-10",
        )
        try:
            added_search = self.client.post("/api/algorithms/run", json={
                "algorithm": "linear_search",
                "keyword": "ledger add delete",
            })
            self.assertEqual(added_search.get_json()["result"][0]["id"], inserted_id)

            added_id_search = self.client.post("/api/algorithms/run", json={
                "algorithm": "binary_search",
                "id": inserted_id,
            })
            self.assertEqual(added_id_search.get_json()["result"]["id"], inserted_id)
        finally:
            self.assertTrue(ledger.delete(inserted_id))

        deleted_search = self.client.post("/api/algorithms/run", json={
            "algorithm": "linear_search",
            "keyword": "Search ledger add delete",
        })
        self.assertEqual(deleted_search.get_json()["result"], [])
        deleted_id_search = self.client.post("/api/algorithms/run", json={
            "algorithm": "binary_search",
            "id": inserted_id,
        })
        self.assertIsNone(deleted_id_search.get_json()["result"])

        for payload in (
            {"algorithm": "linear_search", "keyword": ""},
            {"algorithm": "binary_search", "id": ""},
            {"algorithm": "binary_search", "id": "not-a-number"},
            {"algorithm": "binary_search", "id": 1.5},
            {"algorithm": "unknown"},
        ):
            with self.subTest(payload=payload):
                response = self.client.post("/api/algorithms/run", json=payload)
                self.assertEqual(response.status_code, 400)
                self.assertIsInstance(response.get_json()["error"], str)

    def test_delete_then_undo_restores_the_transaction(self):
        ledger.insert(990201, "Undo delete workflow", "Testing", "expense", 25, "2026-09-10")
        try:
            deleted = self.client.post("/api/delete-entry", json={"id": 990201})
            self.assertEqual(deleted.status_code, 200)
            self.assertEqual(deleted.get_json()["status"], "success")

            undone = self.client.post("/api/undo")
            self.assertEqual(undone.status_code, 200)
            restored = ledger.find(990201)
            self.assertIsNotNone(restored)
            self.assertEqual(restored.description, "Undo delete workflow")
        finally:
            ledger.delete(990201)

    def test_add_entry_rejects_zero_amount_and_invalid_date(self):
        zero = self.client.post("/api/add-entry", json={
            "description": "Invalid zero",
            "category": "Testing",
            "type": "expense",
            "amount": 0,
            "date": "2026-09-10",
        })
        self.assertEqual(zero.status_code, 400)

        invalid_date = self.client.post("/api/add-entry", json={
            "description": "Invalid date",
            "category": "Testing",
            "type": "expense",
            "amount": 10,
            "date": "not-a-date",
        })
        self.assertEqual(invalid_date.status_code, 400)

    def test_linked_list_add_delete_traverse_and_undo_work(self):
        added = self.client.post("/api/add-entry", json={
            "description": "Workflow test",
            "category": "Testing",
            "type": "expense",
            "amount": 12.5,
            "date": "2026-09-10",
        })
        self.assertEqual(added.status_code, 200)
        item_id = added.get_json()["id"]
        entries = self.client.get("/api/entries").get_json()["entries"]
        self.assertTrue(any(entry["id"] == item_id for entry in entries))

        undone = self.client.post("/api/undo")
        self.assertEqual(undone.status_code, 200)
        self.assertFalse(any(
            entry["id"] == item_id
            for entry in self.client.get("/api/entries").get_json()["entries"]
        ))

        ledger.insert(990001, "Delete workflow test", "Testing", "expense", 5, "2026-09-10")
        deleted = self.client.post("/api/delete-entry", json={"id": 990001})
        self.assertEqual(deleted.get_json()["status"], "success")
        self.assertFalse(any(
            entry["id"] == 990001
            for entry in self.client.get("/api/entries").get_json()["entries"]
        ))

    def test_linked_stack_expression_and_undo_primitives(self):
        stack = ActionStack()
        self.assertIsNone(stack.peek())
        self.assertIsNone(stack.pop())
        stack.push("first")
        stack.push("second")
        self.assertEqual(stack.peek(), "second")
        self.assertEqual(stack.pop(), "second")
        self.assertEqual(stack.pop(), "first")

        self.assertEqual(evaluate_expression("500 + 200 * 2"), 900)
        self.assertEqual(evaluate_expression("(500 + 200) * 2"), 1400)
        self.assertEqual(evaluate_postfix("500 200 2 * +"), 900)

        response = self.client.post("/api/evaluate-expression", json={
            "expression": "500 + 200 * 2",
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["result"], 900)
        for expression in ("500 +", "1 / 0", "2 * (3 + 4"):
            with self.subTest(expression=expression):
                invalid = self.client.post("/api/evaluate-expression", json={
                    "expression": expression,
                })
                self.assertEqual(invalid.status_code, 400)

    def test_pending_bills_enqueue_process_fifo_and_handle_empty_queue(self):
        while bill_queue.dequeue() is not None:
            pass
        empty = self.client.get("/api/pending-bills").get_json()
        self.assertEqual(empty["bills"], [])
        self.assertIsNone(empty["next_bill"])

        bills = [
            {"description": "Power", "category": "Utilities", "amount": 120, "due_date": "2026-10-01"},
            {"description": "Water", "category": "Utilities", "amount": 80, "due_date": "2026-10-03"},
        ]
        for bill in bills:
            added = self.client.post("/api/pending-bills", json=bill)
            self.assertEqual(added.status_code, 201)
        self.assertEqual(
            self.client.get("/api/pending-bills").get_json()["next_bill"]["description"],
            "Power",
        )

        invalid = self.client.post("/api/pending-bills", json={
            **bills[0],
            "due_date": "not-a-date",
        })
        self.assertEqual(invalid.status_code, 400)

        first = self.client.post("/api/pending-bills/process-next").get_json()
        self.assertEqual(first["processed"]["description"], "Power")
        self.assertEqual(first["next_bill"]["description"], "Water")
        second = self.client.post("/api/pending-bills/process-next").get_json()
        self.assertEqual(second["processed"]["description"], "Water")
        self.assertIsNone(second["next_bill"])
        self.assertIsNone(
            self.client.post("/api/pending-bills/process-next").get_json()["processed"]
        )

    def test_binary_tree_insertion_and_report_traversals(self):
        tree = BinaryTree()
        for value in (1, 2, 3):
            tree.insert(value)
        self.assertEqual(tree.traversals(), {
            "preorder": [1, 2, 3],
            "inorder": [2, 1, 3],
            "postorder": [2, 3, 1],
        })
        self.assertEqual(
            tree_traversals([]),
            {"preorder": [], "inorder": [], "postorder": []},
        )

        response = self.client.get("/api/reports/data")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(
            set(data["record_orders"]),
            {"preorder", "inorder", "postorder"},
        )
        self.assertEqual(len(data["record_orders"]["inorder"]), len(data["entries"]))
        page = self.client.get("/graph").get_data(as_text=True)
        self.assertIn("fetch('/api/reports/data')", page)

    def test_amount_bst_search_duplicate_results_and_transaction_search_sort(self):
        inserted_ids = (990101, 990102)
        try:
            for item_id in inserted_ids:
                ledger.insert(
                    item_id, f"Duplicate amount {item_id}", "Testing",
                    "expense", 499, "2026-09-12",
                )

            amount_search = self.client.post("/api/transactions/search", json={
                "mode": "amount",
                "amount": 499,
            })
            self.assertEqual(amount_search.status_code, 200)
            matches = amount_search.get_json()["results"]
            self.assertEqual(len(matches), 3)
            self.assertEqual({item["amount"] for item in matches}, {499.0})
        finally:
            for item_id in inserted_ids:
                ledger.delete(item_id)

        text_search = self.client.post("/api/transactions/search", json={
            "mode": "text",
            "query": "food",
        })
        self.assertEqual(text_search.status_code, 200)
        self.assertTrue(any(
            item["description"] == "Groceries"
            for item in text_search.get_json()["results"]
        ))

        record_id = self.client.get("/api/entries").get_json()["entries"][0]["id"]
        id_search = self.client.post("/api/transactions/search", json={
            "mode": "id",
            "id": record_id,
        })
        self.assertEqual(id_search.get_json()["results"][0]["id"], record_id)
        self.assertEqual(self.client.post("/api/transactions/search", json={
            "mode": "id",
            "id": "not-an-id",
        }).status_code, 400)

        amounts = [
            record["amount"]
            for record in self.client.post("/api/transactions/sort", json={
                "direction": "ascending",
            }).get_json()["results"]
        ]
        self.assertEqual(amounts, sorted(amounts))
        descending = self.client.post("/api/transactions/sort", json={
            "direction": "descending",
        }).get_json()["results"]
        self.assertEqual(
            [record["amount"] for record in descending],
            sorted(amounts, reverse=True),
        )

    def test_category_relationship_exploration_uses_recorded_categories(self):
        response = self.client.post("/api/categories/related", json={
            "category": "Food",
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn("Entertainment", response.get_json()["related_categories"])

        missing = self.client.post("/api/categories/related", json={
            "category": "Unrecorded",
        })
        self.assertEqual(missing.status_code, 404)
        dashboard = self.client.get("/").get_data(as_text=True)
        self.assertIn("fetch('/api/categories/related'", dashboard)

    def test_existing_pages_and_login_remain_available(self):
        for path in ("/", "/calculator", "/graph", "/emi", "/spending-reset"):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)

        unauthenticated = app.test_client()
        self.assertEqual(unauthenticated.get("/").status_code, 302)
        login_page = unauthenticated.get("/login").get_data(as_text=True)
        self.assertNotIn("user123", login_page)

        with patch("expensetracker.app.LOGIN_USERNAME", ""), patch(
            "expensetracker.app.LOGIN_PASSWORD", ""
        ):
            disabled_login = unauthenticated.post("/login", data={
                "username": "test-user",
                "password": "test-password",
            })
        self.assertEqual(disabled_login.status_code, 200)
        self.assertEqual(unauthenticated.get("/").status_code, 302)

        with patch("expensetracker.app.LOGIN_USERNAME", "test-user"), patch(
            "expensetracker.app.LOGIN_PASSWORD", "test-password"
        ):
            login = unauthenticated.post("/login", data={
                "username": "test-user",
                "password": "test-password",
            })
        self.assertEqual(login.status_code, 302)
        self.assertEqual(unauthenticated.get("/").status_code, 200)


if __name__ == "__main__":
    unittest.main()

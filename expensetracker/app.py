
import hmac
import math
import os
import secrets
from datetime import date

from flask import (
    Flask,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

try:
    from .linked_list import BudgetLinkedList
    from .stack import ActionStack, evaluate_expression, evaluate_postfix
    from .queue import BillQueue
    from .algorithm_tools import (
        BinarySearchTree,
        calculate_savings_goal,
        binary_search_by_id,
        build_category_graph,
        find_expense_combination,
        greedy_budget_allocation,
        insertion_sort_by_amount,
        linear_search,
        maximum_savings,
        tree_traversals,
    )
except ImportError:  # pragma: no cover - supports running app.py directly
    from linked_list import BudgetLinkedList
    from stack import ActionStack, evaluate_expression, evaluate_postfix
    from queue import BillQueue
    from algorithm_tools import (
        BinarySearchTree,
        calculate_savings_goal,
        binary_search_by_id,
        build_category_graph,
        find_expense_combination,
        greedy_budget_allocation,
        insertion_sort_by_amount,
        linear_search,
        maximum_savings,
        tree_traversals,
    )

# ==========================================
# FLASK CONFIGURATION
# ==========================================

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(32)

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
)

LOGIN_USERNAME = os.environ.get("EXPENSE_TRACKER_USERNAME", "")
LOGIN_PASSWORD = os.environ.get("EXPENSE_TRACKER_PASSWORD", "")

# ==========================================
# DATA STRUCTURES AND INITIAL DATA
# ==========================================

ledger = BudgetLinkedList()
undo_stack = ActionStack()
bill_queue = BillQueue()
entry_id_counter = 100

initial_records = [
    ("Groceries", "Food", "expense", 3200.00, "2026-09-05"),
    ("Streaming", "Entertainment", "expense", 499.00, "2026-09-04"),
    ("Freelance", "Income", "income", 18500.00, "2026-09-03"),
    ("Metro Pass", "Transport", "expense", 950.00, "2026-09-02"),
    ("Salary", "Income", "income", 65000.00, "2026-09-01"),
    ("Rent", "Housing", "expense", 15000.00, "2026-09-01"),
    ("Gym", "Health", "expense", 1500.00, "2026-09-01"),
    ("Savings Deposit", "Savings", "expense", 10000.00, "2026-09-01"),
]

for desc, cat, itype, amt, dt in reversed(initial_records):
    entry_id_counter += 1
    ledger.insert(entry_id_counter, desc, cat, itype, amt, dt)

# ==========================================
# LOGIN PROTECTION
# ==========================================

@app.before_request
def require_login():
    if request.endpoint in {"login", "static"}:
        return None

    if not session.get("authenticated"):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Authentication required"}), 401

        return redirect(url_for("login"))

    return None


# ==========================================
# AUTHENTICATION ROUTES
# ==========================================

@app.route("/login", methods=["GET", "POST"])
def login():
    error = None

    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")

        if (
            LOGIN_USERNAME
            and LOGIN_PASSWORD
            and hmac.compare_digest(username, LOGIN_USERNAME)
            and hmac.compare_digest(password, LOGIN_PASSWORD)
        ):
            session.clear()
            session["authenticated"] = True
            return redirect(url_for("home"))

        error = "The username or password is incorrect."

    return render_template("login.html", error=error)


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("login"))


# ==========================================
# PAGE ROUTES
# Define each page route only once.
# ==========================================

@app.route("/")
def home():
    return render_template("index.html")


@app.route("/calculator")
def calculator():
    return render_template("calculator.html")


@app.route("/graph")
def graph():
    return render_template("graph.html")


@app.route("/emi")
def emi():
    return render_template("emi.html")


@app.route("/savings-planner")
def savings_planner_page():
    return redirect(url_for("spending_reset_page"))


@app.route("/spending-reset")
def spending_reset_page():
    return render_template("spending_reset.html")


def _parse_amount(value, field_name, allow_zero=False):
    if isinstance(value, bool):
        raise ValueError(f"{field_name} must be a number.")
    try:
        amount = float(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"{field_name} must be a number.") from error
    if not math.isfinite(amount):
        raise ValueError(f"{field_name} must be a finite number.")
    if amount < 0 or (amount == 0 and not allow_zero):
        qualifier = "cannot be negative" if allow_zero else "must be greater than zero"
        raise ValueError(f"{field_name} {qualifier}.")
    return round(amount, 2)


# ==========================================
# TRANSACTION API ROUTES
# ==========================================

@app.route("/api/entries", methods=["GET"])
def get_entries():
    return jsonify({"entries": ledger.to_list()})


@app.route("/api/reports/data", methods=["GET"])
def report_data_api():
    records = ledger.to_list()
    return jsonify({
        "entries": records,
        "record_orders": tree_traversals(records),
    })


@app.route("/api/categories/related", methods=["POST"])
def related_categories_api():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "A JSON request object is required."}), 400
    category = data.get("category")
    if not isinstance(category, str) or not category.strip():
        return jsonify({"error": "Choose a category to explore."}), 400

    expenses = [
        record for record in ledger.to_list()
        if record["type"] == "expense"
    ]
    category_graph = build_category_graph(expenses)
    category = category.strip()
    if category not in category_graph.adjacency:
        return jsonify({"error": "No recorded expenses were found for that category."}), 404

    traversal = category_graph.bfs(category)
    return jsonify({
        "category": category,
        "related_categories": traversal[1:],
    })


@app.route("/api/pending-bills", methods=["GET", "POST"])
def pending_bills_api():
    if request.method == "GET":
        bills = bill_queue.to_list()
        return jsonify({
            "bills": bills,
            "next_bill": bills[0] if bills else None,
        })

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "A JSON request object is required."}), 400
    description = data.get("description")
    category = data.get("category")
    due_date = data.get("due_date")
    if not isinstance(description, str) or not description.strip():
        return jsonify({"error": "Bill description is required."}), 400
    if not isinstance(category, str) or not category.strip():
        return jsonify({"error": "Bill category is required."}), 400
    if not isinstance(due_date, str):
        return jsonify({"error": "Bill due date is required."}), 400
    try:
        date.fromisoformat(due_date)
    except ValueError:
        return jsonify({"error": "Enter a valid bill due date."}), 400
    try:
        amount = _parse_amount(data.get("amount"), "Bill amount")
    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    bill_queue.enqueue(description.strip(), category.strip(), amount, due_date)
    bills = bill_queue.to_list()
    return jsonify({
        "bill": bills[-1],
        "bills": bills,
        "next_bill": bills[0],
    }), 201


@app.route("/api/pending-bills/process-next", methods=["POST"])
def process_next_pending_bill_api():
    processed = bill_queue.dequeue()
    bills = bill_queue.to_list()
    return jsonify({
        "processed": None if processed is None else {
            "description": processed.description,
            "category": processed.category,
            "amount": processed.amount,
            "due_date": processed.due_date,
        },
        "bills": bills,
        "next_bill": bills[0] if bills else None,
        "message": "No pending bills." if processed is None else "Next bill processed.",
    })


@app.route("/api/add-entry", methods=["POST"])
def add_entry():
    global entry_id_counter

    data = request.get_json(silent=True) or {}

    try:
        description = str(data["description"]).strip()
        category = str(data["category"]).strip()
        entry_type = str(data["type"]).strip().lower()
        amount = _parse_amount(data["amount"], "Amount")
        date_str = data.get("date") or str(date.today())

        if not description or not category:
            return jsonify({"error": "Description and category are required."}), 400

        if entry_type not in {"income", "expense"}:
            return jsonify({"error": "Type must be income or expense."}), 400
        try:
            date.fromisoformat(date_str)
        except (TypeError, ValueError):
            return jsonify({"error": "Enter a valid transaction date."}), 400

        entry_id_counter += 1

        node = ledger.insert(
            entry_id_counter,
            description,
            category,
            entry_type,
            amount,
            date_str,
        )

        undo_stack.push(node)

        return jsonify({"status": "success", "id": node.id})

    except (KeyError, TypeError, ValueError) as error:
        return jsonify({"error": str(error) or "Invalid transaction data."}), 400


@app.route("/api/delete-entry", methods=["POST"])
def delete_entry():
    data = request.get_json(silent=True) or {}

    try:
        item_id = int(data.get("id", 0))
    except (TypeError, ValueError):
        return jsonify({"error": "A valid transaction ID is required."}), 400

    deleted_node = ledger.find(item_id)
    success = ledger.delete(item_id)
    if success:
        undo_stack.push(("delete", deleted_node))

    return jsonify({
        "status": "success" if success else "not_found"
    })


@app.route("/api/undo", methods=["POST"])
def undo_entry():
    action = undo_stack.pop()

    if action is not None:
        if isinstance(action, tuple) and len(action) == 2:
            operation, node = action
            if operation == "delete":
                ledger.restore(node)
                return jsonify({
                    "status": "success",
                    "message": f"Restored: {node.description}",
                })

        ledger.delete(action.id)
        return jsonify({
            "status": "success",
            "message": f"Undid: {action.description}",
        })

    return jsonify({
        "status": "error",
        "message": "Nothing to undo",
    }), 400


# ==========================================
# POSTFIX CALCULATOR API
# ==========================================

@app.route("/api/evaluate-postfix", methods=["POST"])
def evaluate_postfix_api():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "A JSON request object is required."}), 400
    try:
        return jsonify({"result": evaluate_postfix(data.get("expression"))})
    except ValueError as error:
        return jsonify({"error": str(error)}), 400


@app.route("/api/evaluate-expression", methods=["POST"])
def evaluate_expression_api():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "A JSON request object is required."}), 400
    try:
        return jsonify({"result": evaluate_expression(data.get("expression"))})
    except ValueError as error:
        return jsonify({"error": str(error)}), 400


@app.route("/api/algorithms/run", methods=["POST"])
def run_algorithm_api():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "A JSON request object is required."}), 400

    algorithm = data.get("algorithm")
    records = ledger.to_list()

    if algorithm == "linear_search":
        keyword = data.get("keyword")
        if not isinstance(keyword, str) or not keyword.strip():
            return jsonify({"error": "Enter a description to search."}), 400
        try:
            matches = linear_search(records, keyword)
            normalized_keyword = keyword.strip().lower()
            result = [
                record for record in matches
                if normalized_keyword in str(record.get("description", "")).lower()
            ]
        except Exception:
            app.logger.exception("Transaction description search failed")
            return jsonify({"error": "Transaction search could not be completed."}), 500
        return jsonify({"result": result})

    if algorithm == "binary_search":
        raw_id = data.get("id")
        if isinstance(raw_id, bool):
            return jsonify({"error": "Enter a valid transaction ID."}), 400
        try:
            if isinstance(raw_id, str):
                if not raw_id.strip():
                    raise ValueError
                transaction_id = int(raw_id.strip())
            elif isinstance(raw_id, int):
                transaction_id = raw_id
            elif (
                isinstance(raw_id, float)
                and math.isfinite(raw_id)
                and raw_id.is_integer()
            ):
                transaction_id = int(raw_id)
            else:
                raise ValueError
        except (TypeError, ValueError):
            return jsonify({"error": "Enter a valid whole transaction ID."}), 400
        try:
            result = binary_search_by_id(records, transaction_id)
        except Exception:
            app.logger.exception("Transaction ID search failed")
            return jsonify({"error": "Transaction search could not be completed."}), 500
        return jsonify({"result": result})

    return jsonify({"error": "Choose a supported transaction search."}), 400


@app.route("/api/transactions/search", methods=["POST"])
def search_transactions_api():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "A JSON request object is required."}), 400

    mode = data.get("mode")
    records = ledger.to_list()
    try:
        if mode == "text":
            query = data.get("query")
            if not isinstance(query, str) or not query.strip():
                raise ValueError("Enter a description or category to search.")
            results = linear_search(records, query)
        elif mode == "id":
            raw_id = data.get("id")
            if isinstance(raw_id, bool):
                raise ValueError("Enter a valid transaction ID.")
            transaction_id = int(raw_id)
            if isinstance(raw_id, float) and not raw_id.is_integer():
                raise ValueError("Enter a whole transaction ID.")
            match = binary_search_by_id(records, transaction_id)
            results = [match] if match else []
        elif mode == "amount":
            amount = _parse_amount(
                data.get("amount"), "Expense amount", allow_zero=True
            )
            tree = BinarySearchTree()
            for record in records:
                if record["type"] == "expense":
                    tree.insert(round(float(record["amount"]), 2), record)
            match = tree.search(amount)
            results = match.records if match else []
        else:
            raise ValueError("Choose a description, transaction ID, or expense amount.")
    except (TypeError, ValueError) as error:
        return jsonify({"error": str(error) or "Enter a valid search value."}), 400

    return jsonify({"results": results, "count": len(results), "mode": mode})


@app.route("/api/transactions/sort", methods=["POST"])
def sort_transactions_api():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "A JSON request object is required."}), 400
    direction = data.get("direction", "ascending")
    if direction not in {"ascending", "descending"}:
        return jsonify({"error": "Choose ascending or descending order."}), 400

    results = insertion_sort_by_amount(ledger.to_list())
    if direction == "descending":
        results.reverse()
    return jsonify({"results": results, "direction": direction})


@app.route("/api/spending-reset/plan", methods=["POST"])
def spending_reset_plan_api():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "A JSON request object is required."}), 400

    month = data.get("month")
    if not isinstance(month, str) or len(month) != 7:
        return jsonify({"error": "Choose a month in YYYY-MM format."}), 400
    try:
        date.fromisoformat(f"{month}-01")
        planned_budget = _parse_amount(
            data.get("planned_budget"), "Planned monthly budget", allow_zero=True
        )
        recovery_target = _parse_amount(data.get("recovery_target"), "Recovery target")
    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    essential_categories = data.get("essential_categories", [])
    if not isinstance(essential_categories, list) or not all(
        isinstance(category, str) for category in essential_categories
    ):
        return jsonify({"error": "Choose valid essential categories."}), 400
    essential_categories = {category.strip() for category in essential_categories}

    monthly_expenses = [
        record for record in ledger.to_list()
        if record["type"] == "expense" and str(record["date"]).startswith(month)
    ]
    category_totals = {}
    for record in monthly_expenses:
        category = record["category"]
        category_totals[category] = category_totals.get(category, 0) + float(record["amount"])
    category_totals = {
        category: round(amount, 2)
        for category, amount in category_totals.items()
    }

    if category_totals:
        limits = {
            category: {
                "limit": amount,
                "priority": "essential" if category in essential_categories else "optional",
            }
            for category, amount in category_totals.items()
        }
        allocation = greedy_budget_allocation(limits, planned_budget)
    else:
        allocation = {
            "allocations": [],
            "total_allocated": 0.0,
            "remaining_budget": planned_budget,
        }

    reduction_options = []
    reduction_percent = 15
    for category, amount in category_totals.items():
        if category in essential_categories:
            continue
        reduction = round(amount * reduction_percent / 100, 2)
        if reduction > 0:
            reduction_options.append({
                "name": category,
                "cost": reduction,
                "benefit": reduction,
            })

    savings = (
        maximum_savings(reduction_options, recovery_target)
        if reduction_options else {
            "selected": [],
            "total_benefit": 0.0,
        }
    )
    matching_expenses = find_expense_combination(
        monthly_expenses, recovery_target
    )
    actual_expenses = round(sum(category_totals.values()), 2)
    recommendations = [
        {
            "category": item["name"],
            "reduction_percent": reduction_percent,
            "future_spending": round(
                category_totals[item["name"]] - item["benefit"], 2
            ),
            "recovery": item["benefit"],
        }
        for item in savings["selected"]
    ]

    return jsonify({
        "month": month,
        "planned_budget": planned_budget,
        "actual_expenses": actual_expenses,
        "remaining": round(planned_budget - actual_expenses, 2),
        "categories": [
            {
                "category": item["category"],
                "priority": item["priority"],
                "actual": category_totals[item["category"]],
                "allocated": item["allocated"],
                "difference": round(
                    item["allocated"] - category_totals[item["category"]], 2
                ),
            }
            for item in allocation["allocations"]
        ],
        "recommendations": recommendations,
        "recommended_recovery": round(savings["total_benefit"], 2),
        "recovery_target": recovery_target,
        "matching_expenses": matching_expenses,
    })


# ==========================================
# SAVINGS PLANNER API
# ==========================================

@app.route("/api/savings-planner/goal", methods=["POST"])
def savings_planner_goal_api():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "A JSON request object is required."}), 400

    try:
        if "monthly_budget" not in data:
            raise ValueError("Available monthly budget is required.")
        if "monthly_goal" not in data:
            raise ValueError("Monthly savings goal is required.")
        result = calculate_savings_goal(
            data["monthly_budget"],
            data["monthly_goal"],
        )
        return jsonify(result)
    except (TypeError, ValueError) as error:
        return jsonify({"error": str(error)}), 400
    except Exception:
        app.logger.exception("Savings planner goal calculation failed")
        return jsonify({"error": "Savings goal could not be calculated."}), 500


def _parse_greedy_categories(raw_categories):
    if not isinstance(raw_categories, list) or not raw_categories:
        raise ValueError("At least one budget category is required.")

    limits = {}
    for index, category in enumerate(raw_categories):
        if not isinstance(category, dict):
            raise ValueError(f"Category {index + 1} is malformed.")

        name_value = category.get("category")
        if not isinstance(name_value, str) or not name_value.strip():
            raise ValueError(f"Category {index + 1} needs a name.")
        name = name_value.strip()
        if name in limits:
            raise ValueError(f"Category {name} is listed more than once.")

        limits[name] = {
            "limit": category.get("requested"),
            "priority": category.get("priority"),
        }
    return limits


def _parse_savings_opportunities(raw_opportunities):
    if not isinstance(raw_opportunities, list) or not raw_opportunities:
        raise ValueError("At least one savings opportunity is required.")

    opportunities = []
    for index, opportunity in enumerate(raw_opportunities):
        if not isinstance(opportunity, dict):
            raise ValueError(f"Opportunity {index + 1} is malformed.")

        name_value = opportunity.get("name")
        if not isinstance(name_value, str) or not name_value.strip():
            raise ValueError(f"Opportunity {index + 1} needs a name.")
        name = name_value.strip()

        opportunities.append({
            "name": name,
            "cost": opportunity.get("cost"),
            "benefit": opportunity.get("benefit"),
        })
    return opportunities


@app.route("/api/savings-planner/allocation", methods=["POST"])
def savings_planner_allocation_api():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "A JSON request object is required."}), 400

    try:
        if "budget" not in data:
            raise ValueError("Available budget is required.")
        categories = _parse_greedy_categories(data.get("categories"))
        result = greedy_budget_allocation(categories, data["budget"])
        return jsonify(result)
    except (TypeError, ValueError) as error:
        return jsonify({"error": str(error)}), 400
    except Exception:
        app.logger.exception("Savings planner category allocation failed")
        return jsonify({"error": "Category allocation could not be completed."}), 500


@app.route("/api/savings-planner/opportunities", methods=["POST"])
def savings_planner_opportunities_api():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "A JSON request object is required."}), 400

    try:
        if "budget" not in data:
            raise ValueError("Available budget is required.")
        opportunities = _parse_savings_opportunities(data.get("opportunities"))
        result = maximum_savings(opportunities, data["budget"])
        return jsonify(result)
    except (TypeError, ValueError) as error:
        return jsonify({"error": str(error)}), 400
    except Exception:
        app.logger.exception("Savings planner opportunity selection failed")
        return jsonify({"error": "Opportunity selection could not be completed."}), 500


@app.route("/api/savings-planner/expense-combination", methods=["POST"])
def savings_planner_expense_combination_api():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "A JSON request object is required."}), 400

    try:
        if "target" not in data:
            raise ValueError("Target amount is required.")
        combination = find_expense_combination(ledger.to_list(), data["target"])
        return jsonify({
            "combination": combination,
            "found": combination is not None,
        })
    except (TypeError, ValueError) as error:
        return jsonify({"error": str(error)}), 400
    except Exception:
        app.logger.exception("Savings planner expense match failed")
        return jsonify({"error": "Expense matching could not be completed."}), 500


# ==========================================
# START LOCAL DEVELOPMENT SERVER
# ==========================================

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)

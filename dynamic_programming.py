
# dynamic_programming.py

from expensetracker.algorithm_tools import maximum_savings


if __name__ == "__main__":
    opportunities = [
        {"name": "Emergency fund", "cost": 500, "benefit": 800},
        {"name": "Holiday", "cost": 1200, "benefit": 1700},
        {"name": "Course", "cost": 800, "benefit": 1500},
    ]

    result = maximum_savings(opportunities, 2000)

    print("Selected opportunities:")
    for item in result["selected"]:
        print(f"{item['name']}: cost={item['cost']}, benefit={item['benefit']}")
    print("Total cost:", result["total_cost"])
    print("Maximum benefit:", result["maximum_benefit"])
    print("Unused budget:", result["unused_budget"])

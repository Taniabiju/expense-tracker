
# graph_traversal.py

from collections import deque


class Graph:
    def __init__(self):
        self.adjacency_list = {}

    def add_edge(self, category1, category2):
        self.adjacency_list.setdefault(category1, [])
        self.adjacency_list.setdefault(category2, [])

        if category2 not in self.adjacency_list[category1]:
            self.adjacency_list[category1].append(category2)

        if category1 not in self.adjacency_list[category2]:
            self.adjacency_list[category2].append(category1)

    def bfs(self, start):
        if start not in self.adjacency_list:
            return []

        visited = {start}
        queue = deque([start])
        traversal_order = []

        while queue:
            category = queue.popleft()
            traversal_order.append(category)

            for neighbor in self.adjacency_list[category]:
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append(neighbor)

        return traversal_order


if __name__ == "__main__":
    graph = Graph()

    graph.add_edge("Expenses", "Food")
    graph.add_edge("Expenses", "Bills")
    graph.add_edge("Food", "Groceries")
    graph.add_edge("Bills", "Electricity")

    print("BFS traversal:")
    print(graph.bfs("Expenses"))


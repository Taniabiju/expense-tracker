
# binary_search_tree.py

class Node:
    def __init__(self, amount):
        self.amount = amount
        self.left = None
        self.right = None


class BinarySearchTree:
    def __init__(self):
        self.root = None

    def insert(self, amount):
        if self.root is None:
            self.root = Node(amount)
        else:
            self._insert(self.root, amount)

    def _insert(self, current, amount):
        if amount < current.amount:
            if current.left is None:
                current.left = Node(amount)
            else:
                self._insert(current.left, amount)

        elif amount > current.amount:
            if current.right is None:
                current.right = Node(amount)
            else:
                self._insert(current.right, amount)

    def search(self, amount):
        current = self.root

        while current is not None:
            if current.amount == amount:
                return True
            elif amount < current.amount:
                current = current.left
            else:
                current = current.right

        return False

    def inorder(self, current=None):
        if current is None:
            current = self.root

        if current is not None:
            if current.left is not None:
                self.inorder(current.left)

            print(current.amount, end=" ")

            if current.right is not None:
                self.inorder(current.right)


if __name__ == "__main__":
    bst = BinarySearchTree()

    for amount in [1200, 800, 1500, 250, 700]:
        bst.insert(amount)

    print("Sorted transaction amounts:")
    bst.inorder()

    print("\nSearch for 800:", bst.search(800))
    print("Search for 999:", bst.search(999))

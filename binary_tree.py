
# binary_tree.py

class TreeNode:
    def __init__(self, value):
        self.value = value
        self.left = None
        self.right = None


def inorder(root):
    if root is not None:
        inorder(root.left)
        print(root.value, end=" ")
        inorder(root.right)


def preorder(root):
    if root is not None:
        print(root.value, end=" ")
        preorder(root.left)
        preorder(root.right)


def postorder(root):
    if root is not None:
        postorder(root.left)
        postorder(root.right)
        print(root.value, end=" ")


if __name__ == "__main__":
    # Example budget category hierarchy
    root = TreeNode("Expenses")
    root.left = TreeNode("Needs")
    root.right = TreeNode("Wants")
    root.left.left = TreeNode("Food")
    root.left.right = TreeNode("Bills")

    print("Inorder:")
    inorder(root)

    print("\nPreorder:")
    preorder(root)

    print("\nPostorder:")
    postorder(root)

import math
import re


class StackNode:
    def __init__(self, node_ref):
        self.node_ref = node_ref
        self.next = None


class ActionStack:
    """LIFO stack for undo actions."""

    def __init__(self):
        self.top = None

    def push(self, node_ref):
        new_node = StackNode(node_ref)
        new_node.next = self.top
        self.top = new_node

    def peek(self):
        if self.top is None:
            return None
        return self.top.node_ref

    def pop(self):
        if not self.top:
            return None
        popped = self.top.node_ref
        self.top = self.top.next
        return popped


_TOKEN_PATTERN = re.compile(r"\s*(?:(\d+(?:\.\d*)?|\.\d+)|([()+*/-]))")
_PRECEDENCE = {"+": 1, "-": 1, "*": 2, "/": 2, "u+": 3, "u-": 3}


def _infix_to_postfix(expression):
    if not isinstance(expression, str) or not expression.strip():
        raise ValueError("Enter a mathematical expression.")

    tokens = []
    position = 0
    while position < len(expression):
        if not expression[position:].strip():
            break
        match = _TOKEN_PATTERN.match(expression, position)
        if match is None:
            raise ValueError("The expression contains an invalid token.")
        tokens.append(match.group(1) or match.group(2))
        position = match.end()

    if not tokens:
        raise ValueError("Enter a mathematical expression.")

    operators = ActionStack()
    postfix = []
    expects_operand = True

    for token in tokens:
        if token not in _PRECEDENCE and token not in {"(", ")"}:
            if not expects_operand:
                raise ValueError("The expression is malformed.")
            postfix.append(token)
            expects_operand = False
        elif token == "(":
            if not expects_operand:
                raise ValueError("The expression is malformed.")
            operators.push(token)
            expects_operand = True
        elif token == ")":
            if expects_operand:
                raise ValueError("The expression is malformed.")
            while operators.peek() is not None and operators.peek() != "(":
                postfix.append(operators.pop())
            if operators.peek() != "(":
                raise ValueError("The expression has unmatched parentheses.")
            operators.pop()
            if operators.peek() in {"u+", "u-"}:
                postfix.append(operators.pop())
            expects_operand = False
        else:
            if expects_operand:
                if token not in {"+", "-"}:
                    raise ValueError("The expression is malformed.")
                operator = f"u{token}"
                while (
                    operators.peek() in _PRECEDENCE
                    and _PRECEDENCE[operators.peek()] > _PRECEDENCE[operator]
                ):
                    postfix.append(operators.pop())
                operators.push(operator)
                continue

            operator = token
            while (
                operators.peek() in _PRECEDENCE
                and _PRECEDENCE[operators.peek()] >= _PRECEDENCE[operator]
            ):
                postfix.append(operators.pop())
            operators.push(operator)
            expects_operand = True

    if expects_operand:
        raise ValueError("The expression is malformed.")

    while operators.peek() is not None:
        operator = operators.pop()
        if operator == "(":
            raise ValueError("The expression has unmatched parentheses.")
        postfix.append(operator)
    return postfix


def evaluate_postfix(expression):
    """Evaluate a whitespace-delimited postfix expression using ActionStack."""
    if not isinstance(expression, str) or not expression.strip():
        raise ValueError("Enter a postfix expression.")

    operators = {"+", "-", "*", "/"}
    values = ActionStack()
    for token in expression.split():
        if token in operators or token in {"u+", "u-"}:
            if token in {"u+", "u-"}:
                operand = values.pop()
                if operand is None:
                    raise ValueError("Invalid postfix syntax.")
                result = operand if token == "u+" else -operand
            else:
                right = values.pop()
                left = values.pop()
                if left is None or right is None:
                    raise ValueError("Invalid postfix syntax.")
                if token == "+":
                    result = left + right
                elif token == "-":
                    result = left - right
                elif token == "*":
                    result = left * right
                else:
                    if right == 0:
                        raise ValueError("Division by zero.")
                    result = left / right
            if not math.isfinite(result):
                raise ValueError("The expression result must be finite.")
            values.push(result)
            continue

        try:
            value = float(token)
        except ValueError as error:
            raise ValueError("Invalid expression.") from error
        if not math.isfinite(value):
            raise ValueError("Expression numbers must be finite.")
        values.push(value)

    result = values.pop()
    if result is None or values.peek() is not None:
        raise ValueError("Invalid postfix syntax.")
    return result


def evaluate_expression(expression):
    """Evaluate an infix arithmetic expression via linked-stack postfix."""
    return evaluate_postfix(" ".join(_infix_to_postfix(expression)))
"""
Safe arithmetic expression evaluator using AST parsing.
No eval() - prevents code injection attacks.
"""
import ast
import operator
from typing import Union


class CalculatorError(Exception):
    """Base exception for calculator errors."""
    pass


class MalformedExpressionError(CalculatorError):
    """Raised when expression is malformed."""
    pass


class DivisionByZeroError(CalculatorError):
    """Raised when division by zero is attempted."""
    pass


class UnsupportedOperationError(CalculatorError):
    """Raised when unsupported operation is used."""
    pass


class SafeCalculator:
    """
    Safe arithmetic calculator using AST parsing.
    Supports: +, -, *, /, ** (power), unary -
    """

    # Allowed operations mapping
    OPERATORS = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.Pow: operator.pow,
        ast.USub: operator.neg,  # Unary minus
    }

    def evaluate(self, expression: str) -> float:
        """
        Safely evaluate arithmetic expression.

        Args:
            expression: String containing arithmetic expression

        Returns:
            float: Result of evaluation

        Raises:
            MalformedExpressionError: If expression is invalid
            DivisionByZeroError: If division by zero is attempted
            UnsupportedOperationError: If unsupported operation is used
        """
        try:
            # Parse expression into AST
            tree = ast.parse(expression, mode='eval')
            return self._eval_node(tree.body)
        except SyntaxError as e:
            raise MalformedExpressionError(f"Invalid syntax: {e}")
        except ZeroDivisionError:
            raise DivisionByZeroError("Division by zero")
        except Exception as e:
            if isinstance(e, CalculatorError):
                raise
            raise MalformedExpressionError(f"Evaluation error: {e}")

    def _eval_node(self, node: ast.AST) -> float:
        """
        Recursively evaluate AST node.

        Args:
            node: AST node to evaluate

        Returns:
            float: Result of node evaluation
        """
        if isinstance(node, ast.Constant):
            # Python 3.8+ uses ast.Constant for numbers
            if isinstance(node.value, (int, float)):
                return float(node.value)
            raise UnsupportedOperationError(f"Unsupported constant type: {type(node.value)}")

        elif isinstance(node, ast.Num):
            # Older Python versions use ast.Num
            return float(node.n)

        elif isinstance(node, ast.BinOp):
            # Binary operation: left op right
            left = self._eval_node(node.left)
            right = self._eval_node(node.right)

            op_type = type(node.op)
            if op_type not in self.OPERATORS:
                raise UnsupportedOperationError(f"Unsupported operator: {op_type.__name__}")

            op_func = self.OPERATORS[op_type]

            # Check for division by zero
            if op_type == ast.Div and right == 0:
                raise DivisionByZeroError("Division by zero")

            return op_func(left, right)

        elif isinstance(node, ast.UnaryOp):
            # Unary operation: op operand
            operand = self._eval_node(node.operand)

            op_type = type(node.op)
            if op_type not in self.OPERATORS:
                raise UnsupportedOperationError(f"Unsupported unary operator: {op_type.__name__}")

            op_func = self.OPERATORS[op_type]
            return op_func(operand)

        else:
            raise UnsupportedOperationError(f"Unsupported AST node: {type(node).__name__}")


# Singleton instance
calculator = SafeCalculator()

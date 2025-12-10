"""
Unit tests for safe calculator module.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../service'))

import pytest
from calculator import (
    SafeCalculator,
    MalformedExpressionError,
    DivisionByZeroError,
    UnsupportedOperationError
)


class TestSafeCalculator:
    """Test suite for SafeCalculator."""

    def setup_method(self):
        """Setup test calculator instance."""
        self.calc = SafeCalculator()

    # Normal cases
    def test_simple_addition(self):
        """Test simple addition."""
        assert self.calc.evaluate("10 + 20") == 30.0

    def test_simple_subtraction(self):
        """Test simple subtraction."""
        assert self.calc.evaluate("50 - 30") == 20.0

    def test_simple_multiplication(self):
        """Test simple multiplication."""
        assert self.calc.evaluate("5 * 6") == 30.0

    def test_simple_division(self):
        """Test simple division."""
        assert self.calc.evaluate("100 / 4") == 25.0

    def test_operator_precedence(self):
        """Test operator precedence (multiplication before addition)."""
        result = self.calc.evaluate("10 + 20 * 3")
        assert result == 70.0  # Not 90

    def test_complex_expression(self):
        """Test complex expression with multiple operations."""
        result = self.calc.evaluate("38 - 83 - 52 + 30 - 24 - 89 / 66 + 18 / 7 * 77")
        # Manually calculated: 38 - 83 - 52 + 30 - 24 - (89/66) + ((18/7)*77)
        expected = 38 - 83 - 52 + 30 - 24 - (89/66) + ((18/7)*77)
        assert abs(result - expected) < 0.0001

    def test_parentheses(self):
        """Test expressions with parentheses."""
        result = self.calc.evaluate("(10 + 20) * 3")
        assert result == 90.0

    def test_nested_parentheses(self):
        """Test nested parentheses."""
        result = self.calc.evaluate("((10 + 5) * 2) - 5")
        assert result == 25.0

    def test_float_numbers(self):
        """Test floating point numbers."""
        result = self.calc.evaluate("10.5 + 20.3")
        assert abs(result - 30.8) < 0.0001

    def test_negative_numbers(self):
        """Test negative numbers."""
        result = self.calc.evaluate("-10 + 20")
        assert result == 10.0

    def test_power_operation(self):
        """Test power operation."""
        result = self.calc.evaluate("2 ** 3")
        assert result == 8.0

    def test_multiple_operations(self):
        """Test multiple sequential operations."""
        result = self.calc.evaluate("100 + 50 * 2 - 30 / 5")
        # 100 + (50*2) - (30/5) = 100 + 100 - 6 = 194
        assert result == 194.0

    # Edge cases
    def test_zero_result(self):
        """Test expression resulting in zero."""
        assert self.calc.evaluate("10 - 10") == 0.0

    def test_negative_result(self):
        """Test expression resulting in negative number."""
        assert self.calc.evaluate("10 - 20") == -10.0

    def test_very_large_numbers(self):
        """Test very large numbers."""
        result = self.calc.evaluate("1000000 * 1000000")
        assert result == 1000000000000.0

    def test_very_small_result(self):
        """Test very small decimal result."""
        result = self.calc.evaluate("1 / 1000")
        assert result == 0.001

    def test_whitespace_handling(self):
        """Test expressions with various whitespace."""
        assert self.calc.evaluate("  10  +  20  ") == 30.0
        assert self.calc.evaluate("10+20") == 30.0
        assert self.calc.evaluate("10    +    20") == 30.0

    # Error cases
    def test_division_by_zero(self):
        """Test division by zero raises error."""
        with pytest.raises(DivisionByZeroError):
            self.calc.evaluate("10 / 0")

    def test_division_by_zero_in_expression(self):
        """Test division by zero in complex expression."""
        with pytest.raises(DivisionByZeroError):
            self.calc.evaluate("100 + 50 / 0 - 20")

    def test_malformed_expression_empty(self):
        """Test empty expression."""
        with pytest.raises(MalformedExpressionError):
            self.calc.evaluate("")

    def test_malformed_expression_invalid_syntax(self):
        """Test invalid syntax."""
        with pytest.raises(MalformedExpressionError):
            self.calc.evaluate("10 ++ 20")

    def test_malformed_expression_trailing_operator(self):
        """Test trailing operator."""
        with pytest.raises(MalformedExpressionError):
            self.calc.evaluate("10 + 20 +")

    def test_malformed_expression_leading_operator(self):
        """Test leading operator (except unary minus)."""
        with pytest.raises(MalformedExpressionError):
            self.calc.evaluate("+ 10 + 20")

    def test_unsupported_operation_modulo(self):
        """Test unsupported operation (modulo)."""
        # Note: We don't support % operator
        with pytest.raises(MalformedExpressionError):
            self.calc.evaluate("10 % 3")

    def test_malformed_expression_letters(self):
        """Test expression with letters."""
        with pytest.raises(MalformedExpressionError):
            self.calc.evaluate("10 + abc")

    def test_malformed_expression_multiple_operators(self):
        """Test multiple operators in a row."""
        with pytest.raises(MalformedExpressionError):
            self.calc.evaluate("10 +++ 20")

    def test_malformed_unmatched_parentheses(self):
        """Test unmatched parentheses."""
        with pytest.raises(MalformedExpressionError):
            self.calc.evaluate("(10 + 20")

    def test_code_injection_attempt(self):
        """Test that code injection is prevented."""
        with pytest.raises(MalformedExpressionError):
            self.calc.evaluate("__import__('os').system('ls')")

    def test_eval_injection_attempt(self):
        """Test that eval-based injection is prevented."""
        with pytest.raises(MalformedExpressionError):
            self.calc.evaluate("eval('10 + 20')")

    # Real examples from operations.txt
    def test_operation_example_1(self):
        """Test real operation from file."""
        result = self.calc.evaluate("38 - 83 - 52 + 30 - 24 - 89 / 66 + 18 / 7 * 77")
        # Just verify it computes without error
        assert isinstance(result, float)

    def test_operation_example_2(self):
        """Test real operation from file."""
        result = self.calc.evaluate("57 + 87 - 24 * 27 / 8 + 53 - 87 * 6 * 60 - 30")
        assert isinstance(result, float)

    def test_operation_example_3(self):
        """Test simple operation."""
        result = self.calc.evaluate("100 + 50 * 2 - 30 / 5")
        assert result == 194.0

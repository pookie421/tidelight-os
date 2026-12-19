"""Decimal expressions for Calculator. Only numbers and keypad operators."""
from decimal import Decimal, localcontext
import re


def calculate(expression):
    if len(expression) > 256:
        raise ValueError("Expression too long")
    tokens = iter(re.findall(r"[0-9]+(?:\.[0-9]*)?(?:[eE][+-]?[0-9]+)?|\.[0-9]+|\S",
                             expression.translate(str.maketrans("×÷−", "*/-"))))
    token = next(tokens, None)

    def take():
        nonlocal token
        old, token = token, next(tokens, None)
        return old

    def evaluate(level=0):
        if token in ("+", "-"):
            sign = take()
            left = evaluate(3)
            if sign == "-":
                left = -left
        elif token == "(":
            take()
            left = evaluate()
            if take() != ")":
                raise ValueError("Missing closing parenthesis")
        elif token and (token[0].isdigit() or token.startswith(".")):
            left = Decimal(take())
        else:
            raise ValueError("Enter a number")
        if token == "%":
            take()
            left /= 100
        priority = {"+": 1, "-": 1, "*": 2, "/": 2}
        while priority.get(token, 0) > level:
            op = take()
            right = evaluate(priority[op])
            if op == "+":
                left += right
            elif op == "-":
                left -= right
            elif op == "*":
                left *= right
            else:
                left /= right
        return left

    with localcontext() as context:
        context.prec = 24
        result = evaluate()
        if token is not None:
            raise ValueError("Check the expression")
        return str(+result)

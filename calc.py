"""A small, keyboard-friendly desktop calculator built with Tkinter."""

import ast
import math
import operator
import tkinter as tk
from tkinter import ttk


_BINARY_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
}
_UNARY_OPERATORS = {ast.UAdd: operator.pos, ast.USub: operator.neg}


def _expand_percent(expression: str) -> str:
    """Rewrite postfix percent as division by 100.

    The operand is the number or parenthesised group immediately before
    each ``%``, so ``50%`` becomes ``(50/100)`` and ``(50+50)%`` becomes
    ``((50+50)/100)``. Wrapping the operand in parentheses keeps the
    surrounding precedence intact: ``200+10%`` is ``200+(10/100)``.
    """
    result = expression
    while "%" in result:
        index = result.index("%")
        end = index
        while end > 0 and result[end - 1] == " ":
            end -= 1
        if end == 0:
            raise ValueError("Unsupported expression")
        if result[end - 1] == ")":
            depth = 0
            start = end - 1
            while start >= 0:
                if result[start] == ")":
                    depth += 1
                elif result[start] == "(":
                    depth -= 1
                    if depth == 0:
                        break
                start -= 1
            if start < 0:
                raise ValueError("Unsupported expression")
        elif result[end - 1].isdigit() or result[end - 1] == ".":
            start = end - 1
            while start > 0 and (result[start - 1].isdigit() or result[start - 1] == "."):
                start -= 1
        else:
            raise ValueError("Unsupported expression")
        result = result[:start] + "(" + result[start:end] + "/100)" + result[index + 1:]
    return result


def calculate(expression: str) -> float:
    """Evaluate arithmetic expressions without exposing Python's eval."""
    if len(expression) > 500:
        raise ValueError("Expression is too long")
    expression = _expand_percent(expression.replace("^", "**"))
    tree = ast.parse(expression, mode="eval")

    def visit(node, depth=0):
        if depth > 100:
            raise ValueError("Expression is nested too deeply")
        if isinstance(node, ast.Expression):
            return visit(node.body, depth + 1)
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPERATORS:
            left = visit(node.left, depth + 1)
            right = visit(node.right, depth + 1)
            if isinstance(node.op, ast.Pow):
                if abs(right) > 1000:
                    raise ValueError("Exponent is too large")
                if left < 0 and not float(right).is_integer():
                    raise ValueError("Unsupported expression")
                # Estimate the result's magnitude before computing it, so
                # nested powers such as (10**1000)**1000 are rejected
                # instead of building an enormous integer first.
                if left not in (0, 1, -1) and right > 0:
                    if right * math.log10(abs(left)) > 100:
                        raise ValueError("Result is too large")
            result = _BINARY_OPERATORS[type(node.op)](left, right)
            if isinstance(result, complex) or abs(result) > 1e100:
                raise ValueError("Result is too large")
            return result
        if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPERATORS:
            return _UNARY_OPERATORS[type(node.op)](visit(node.operand, depth + 1))
        raise ValueError("Unsupported expression")

    return visit(tree)


class Calculator:
    BG = "#10131a"
    PANEL = "#191e28"
    KEY = "#242b38"
    KEY_HOVER = "#30394a"
    TEXT = "#edf1f7"
    MUTED = "#818b9b"
    ACCENT = "#7c9cff"
    DANGER = "#f07178"

    def __init__(self, root):
        self.root = root
        self.expression = tk.StringVar()
        self.answer = tk.StringVar(value="Ready")
        self.just_evaluated = False

        root.title("Calculator")
        root.configure(bg=self.BG)
        root.resizable(False, False)
        root.minsize(360, 520)

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Calc.TEntry", fieldbackground=self.PANEL, foreground=self.TEXT,
                        insertcolor=self.TEXT, borderwidth=0, padding=(16, 14),
                        font=("Segoe UI", 28))

        shell = tk.Frame(root, bg=self.BG, padx=22, pady=22)
        shell.pack(fill="both", expand=True)
        tk.Label(shell, text="CALCULATOR", bg=self.BG, fg=self.MUTED,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(2, 14))

        display = tk.Frame(shell, bg=self.PANEL, padx=4, pady=4)
        display.pack(fill="x", pady=(0, 18))
        self.entry = ttk.Entry(display, textvariable=self.expression, style="Calc.TEntry",
                               justify="right")
        self.entry.pack(fill="x")
        self.entry.bind("<Return>", lambda _event: self.evaluate())
        self.entry.bind("<KP_Enter>", lambda _event: self.evaluate())
        self.entry.bind("<Escape>", lambda _event: self.clear())
        self.entry.bind("<Key>", self.on_key)
        tk.Label(display, textvariable=self.answer, bg=self.PANEL, fg=self.ACCENT,
                 anchor="e", padx=16, pady=10, font=("Segoe UI", 11)).pack(fill="x")

        grid = tk.Frame(shell, bg=self.BG)
        grid.pack(fill="both", expand=True)
        keys = [
            ("AC", "⌫", "(", ")"),
            ("7", "8", "9", "÷"),
            ("4", "5", "6", "×"),
            ("1", "2", "3", "−"),
            ("%", "0", ".", "+"),
        ]
        for row, labels in enumerate(keys):
            for col, label in enumerate(labels):
                self.make_button(grid, label, row, col)
        self.make_button(grid, "=", 5, 0, colspan=4, accent=True)
        for col in range(4):
            grid.columnconfigure(col, weight=1, uniform="key")
        for row in range(6):
            grid.rowconfigure(row, weight=1, uniform="key")

        root.bind("<KeyPress>", self.on_root_key)
        self.entry.focus_set()

    def make_button(self, parent, label, row, col, colspan=1, accent=False):
        if label == "AC":
            bg, fg = self.KEY, self.DANGER
        elif accent:
            bg, fg = self.ACCENT, "#101522"
        elif label in ("÷", "×", "−", "+"):
            bg, fg = self.KEY, self.ACCENT
        else:
            bg, fg = self.KEY, self.TEXT
        button = tk.Button(
            parent, text=label, command=lambda value=label: self.press(value),
            bg=bg, fg=fg, activebackground=self.KEY_HOVER if not accent else "#91aaff",
            activeforeground=fg, relief="flat", bd=0, cursor="hand2",
            font=("Segoe UI", 16 if not accent else 17, "bold"),
            highlightthickness=0,
        )
        button.grid(row=row, column=col, columnspan=colspan, sticky="nsew", padx=5, pady=5)

    def press(self, key):
        if key == "AC":
            self.clear()
            return
        if key == "⌫":
            current = self.expression.get()
            self.expression.set(current[:-1])
            self.answer.set("Ready")
            return
        if key == "=":
            self.evaluate()
            return
        value = {"÷": "/", "×": "*", "−": "-"}.get(key, key)
        if self.just_evaluated and (value.isdigit() or value == "."):
            self.expression.set("")
        self.just_evaluated = False
        current = self.expression.get()
        # Percent is a postfix operator handled by calculate(), so the
        # button and the keyboard behave exactly the same way.
        self.expression.set(current + value)
        self.answer.set("Ready")

    def evaluate(self):
        text = self.expression.get().strip()
        if not text:
            return
        try:
            result = calculate(text)
            if isinstance(result, float) and result.is_integer():
                result = int(result)
            pretty = f"{result:,}" if isinstance(result, int) else f"{result:,.10g}"
            self.answer.set("= " + pretty)
            self.expression.set(str(result))
            self.just_evaluated = True
        except ZeroDivisionError:
            self.answer.set("Cannot divide by zero")
            self.just_evaluated = False
        except (SyntaxError, ValueError, OverflowError, RecursionError):
            self.answer.set("Check your expression")
            self.just_evaluated = False

    def clear(self):
        self.expression.set("")
        self.answer.set("Ready")
        self.just_evaluated = False

    def on_key(self, event):
        if event.char in "0123456789.+-*/()%^":
            self.just_evaluated = False
        elif event.keysym == "BackSpace":
            self.answer.set("Ready")

    def on_root_key(self, event):
        if event.char in "0123456789.+-*/()%^":
            self.just_evaluated = False
        elif event.keysym in ("Return", "KP_Enter"):
            self.evaluate()
        elif event.keysym == "Escape":
            self.clear()


if __name__ == "__main__":
    window = tk.Tk()
    Calculator(window)
    window.mainloop()

"""Small numeric Python strategy dialect shared by CPython and Pyodide."""
import ast
import math


def sumsq(values):
    if not isinstance(values, tuple):
        raise ValueError("sumsq 需要价格切片")
    return sum(v * v for v in values)


FUNCTIONS = dict(sumsq=sumsq, abs=abs, min=min, max=max, sum=sum, len=len, round=round, sqrt=math.sqrt)
ALLOWED = (
    ast.Module, ast.FunctionDef, ast.arguments, ast.arg, ast.Return, ast.If, ast.IfExp,
    ast.Assign, ast.Name, ast.Load, ast.Store, ast.Subscript, ast.Slice, ast.Constant,
    ast.Compare, ast.BoolOp, ast.BinOp, ast.UnaryOp, ast.Call, ast.Add, ast.Sub,
    ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.USub, ast.UAdd, ast.Not, ast.And,
    ast.Or, ast.Is, ast.IsNot, ast.Eq, ast.NotEq, ast.Gt, ast.GtE, ast.Lt, ast.LtE,
)


def compile_strategy(source):
    if len(source) > 4096:
        raise ValueError("策略最多 4096 字符")
    tree = ast.parse(source, filename="strategy.py")
    if sum(1 for _ in ast.walk(tree)) > 400:
        raise ValueError("请简化策略表达式")
    for node in ast.walk(tree):
        if not isinstance(node, ALLOWED):
            raise ValueError(f"第 {node.lineno} 行不支持 {type(node).__name__}，只用数值、切片与条件判断")
        if isinstance(node, ast.Constant) and (node.value is not None and
                (type(node.value) not in (int, float) or not abs(node.value) <= 1e9)):
            raise ValueError("只允许有限的数值常量与 None")
        if isinstance(node, ast.Name) and (node.id.startswith("_") or
                isinstance(node.ctx, ast.Store) and node.id in FUNCTIONS):
            raise ValueError("变量名不可覆盖内置函数或以下划线开头")
        if isinstance(node, ast.Call) and (not isinstance(node.func, ast.Name)
                                           or node.func.id not in FUNCTIONS):
            raise ValueError("仅支持 " + ", ".join(FUNCTIONS))
        if isinstance(node, ast.FunctionDef) and (node not in tree.body or node.decorator_list
                or node.args.defaults or node.args.kwonlyargs or node.args.vararg or node.args.kwarg
                or getattr(node, "type_params", []) or node.args.posonlyargs or node.returns or any(a.annotation for a in node.args.args)):
            raise ValueError("请按模板定义两个普通函数")
        if isinstance(node, ast.Assign) and not all(isinstance(n, ast.Name) for n in node.targets):
            raise ValueError("历史价格不可改写")
    expected = {"indicator": ["close", "fast", "slow"], "signal": ["close", "fast", "slow", "value"]}
    if (len(tree.body) != 2 or any(not isinstance(f, ast.FunctionDef) for f in tree.body)
            or {f.name: [a.arg for a in f.args.args] for f in tree.body} != expected):
        raise ValueError("需要 indicator(close, fast, slow) 和 signal(close, fast, slow, value)")
    # Arithmetic on slices must not turn into unbounded sequence repetition.
    class Numeric(ast.NodeTransformer):
        def visit_BinOp(self, node):
            self.generic_visit(node)
            node.left = ast.Call(ast.Name("_number", ast.Load()), [node.left], [])
            node.right = ast.Call(ast.Name("_number", ast.Load()), [node.right], [])
            return node

    def number(x):
        if type(x) not in (int, float) or not abs(x) <= 1e100:
            raise ValueError("算术运算需要有限的标量")
        return x

    scope = {"__builtins__": FUNCTIONS, "_number": number}
    exec(compile(ast.fix_missing_locations(Numeric().visit(tree)), "strategy.py", "exec"), scope)
    return scope["indicator"], scope["signal"]


def evaluate(source, prices, fast, slow):
    indicator, signal = compile_strategy(source)
    series = []
    for i in range(1, len(prices) + 1):
        close = prices[:i]
        try:
            value = indicator(close, fast, slow)
            if value is not None and (type(value) not in (int, float) or not abs(value) <= 1e12):
                raise ValueError("指标应返回有限数值或 None")
            action = signal(close, fast, slow, value)
            if type(action) is not int or action not in (-1, 0, 1):
                raise ValueError("信号只能返回整数 -1、0、1")
            series.append([action, value])
        except Exception as error:
            raise ValueError(f"第 {i} 根日线，{error}") from error
    return series


def challenge(source):
    """Grade a causal one-day difference strategy against rising, flat and falling examples."""
    indicators, actions = True, True
    for prices in [(10, 12, 12, 8, 10), (25, 22, 24, 23, 23), (3.5, 3.25, 4, 4, 4.75)]:
        for i, (action, value) in enumerate(evaluate(source, prices, 1, 2)):
            delta = prices[i] - prices[i - 1] if i else None
            indicators &= value == delta
            actions &= action == (0 if delta is None else (delta > 0) - (delta < 0))
    return [indicators, actions]

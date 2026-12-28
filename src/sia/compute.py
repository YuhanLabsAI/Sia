"""Real mathematical / statistical / simulation computation.

Stdlib-first. numpy/scipy/sympy are used only when importable, and every
result states which backend produced it. Approximations are never labelled
exact; non-convergence and invalid domains are reported explicitly.
"""
from __future__ import annotations

import ast
import math
import random
import statistics

from .errors import ValidationError, DependencyMissing, ExecutionError
from . import numerics as _numlib

# Optional backends are loaded lazily, on first actual use. Importing
# numpy/scipy/sympy eagerly cost ~0.8 s and >100 MB RSS on every CLI/MCP
# cold start even for stdlib-only tools (measured; see PERFORMANCE_REPORT).
_BACKEND_CACHE = {}


def _load_backend(name):
    """Import an optional backend once; return module or None."""
    if name not in _BACKEND_CACHE:
        try:
            import importlib
            _BACKEND_CACHE[name] = importlib.import_module(name)
        except Exception:  # pragma: no cover - absent optional dep
            _BACKEND_CACHE[name] = None
    return _BACKEND_CACHE[name]


def _numpy():
    return _load_backend("numpy")


def _sympy_module():
    return _load_backend("sympy")


def backends():
    """Installed optional-backend versions WITHOUT importing them
    (importlib.metadata reads distribution metadata only). A version
    here means the distribution is installed; the module is imported
    lazily when a tool actually needs it."""
    if "versions" in _BACKEND_CACHE:
        return dict(_BACKEND_CACHE["versions"])
    import importlib.metadata as _md
    out = {}
    for name in ("numpy", "scipy", "sympy"):
        try:
            out[name] = _md.version(name)
        except Exception:
            out[name] = None
    out["stdlib"] = True
    _BACKEND_CACHE["versions"] = out
    return dict(out)


def _finite_list(values, name, min_len=1):
    try:
        out = [float(v) for v in values]
    except (TypeError, ValueError):
        raise ValidationError(f"{name} must be an array of numbers")
    if len(out) < min_len:
        raise ValidationError(f"{name} must have length >= {min_len}")
    if any(not math.isfinite(v) for v in out):
        raise ValidationError(f"{name} must contain only finite numbers "
                              "(NaN/Inf rejected, not propagated)")
    return out


# ---------- safe expression evaluation (no eval of arbitrary code) ----------
_FUNCS = {k: getattr(math, k) for k in
          ("sin cos tan asin acos atan sinh cosh tanh exp log log10 sqrt "
           "floor ceil erf gamma").split()}
_FUNCS["abs"] = abs
_CONSTS = {"pi": math.pi, "e": math.e, "tau": math.tau}
_OPS = {ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b,
        ast.Mult: lambda a, b: a * b, ast.Div: lambda a, b: a / b,
        ast.Pow: lambda a, b: a ** b, ast.Mod: lambda a, b: a % b,
        ast.USub: lambda a: -a, ast.UAdd: lambda a: +a}


_MAX_EXPR_CHARS = 2000
_MAX_EXPR_NODES = 500
_IDENT_RE = None


def _check_expr_tree(expr):
    """Parse + bound an expression string (length/nodes/depth) so a
    hostile or accidental mega-expression cannot exhaust the parser,
    the evaluator stack, or memory. Returns the AST."""
    if not isinstance(expr, str) or not expr.strip():
        raise ValidationError("expression must be a non-empty string")
    if len(expr) > _MAX_EXPR_CHARS:
        raise ValidationError(
            f"expression exceeds {_MAX_EXPR_CHARS} characters")
    try:
        tree = ast.parse(expr, mode="eval")
    except (SyntaxError, ValueError, MemoryError, RecursionError) as e:
        raise ValidationError(f"cannot parse expression: {e}")
    nodes = list(ast.walk(tree))
    if len(nodes) > _MAX_EXPR_NODES:
        raise ValidationError(
            f"expression exceeds {_MAX_EXPR_NODES} AST nodes")
    return tree


def _validate_var_name(name):
    global _IDENT_RE
    if _IDENT_RE is None:
        import re as _re
        _IDENT_RE = _re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,63}$")
    if not isinstance(name, str) or not _IDENT_RE.match(name) \
            or name.startswith("__"):
        raise ValidationError(f"invalid variable name {name!r}")
    return name


def compile_expr(expr, variables=("x",)):
    """Compile a math expression string to a callable via AST whitelist.

    The tree is validated node-by-node first; only then is it compiled
    to a Python code object whose globals contain nothing but the
    whitelisted math functions/constants and no builtins. Compiling
    (instead of tree-walking per evaluation) is what makes numerical
    integration over many points fast; the whitelist is the security
    boundary, not the evaluator."""
    variables = tuple(_validate_var_name(v) for v in variables)
    tree = _check_expr_tree(expr)
    allowed_names = set(variables) | set(_CONSTS) | set(_FUNCS)

    def check(node):
        if isinstance(node, ast.Expression):
            check(node.body)
        elif isinstance(node, ast.Constant):
            if isinstance(node.value, bool) or \
                    not isinstance(node.value, (int, float)):
                raise ValidationError("only numeric constants allowed")
            if not math.isfinite(float(node.value)):
                raise ValidationError("constants must be finite")
        elif isinstance(node, ast.Name):
            if node.id not in allowed_names:
                raise ValidationError(f"unknown name {node.id}")
        elif isinstance(node, ast.BinOp) and type(node.op) in _OPS:
            check(node.left); check(node.right)
        elif isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
            check(node.operand)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \
                and node.func.id in _FUNCS and len(node.args) == 1 \
                and not node.keywords:
            check(node.args[0])
        else:
            raise ValidationError(
                f"disallowed expression element: {ast.dump(node)[:80]}")

    check(tree)
    # Integer literals become floats so 9**9**9 overflows as float
    # instead of materialising an astronomically large int.
    class _Floatify(ast.NodeTransformer):
        def visit_Constant(self, node):
            if isinstance(node.value, int):
                node.value = float(node.value)
            return node
    tree = _Floatify().visit(tree)
    ast.fix_missing_locations(tree)
    code = compile(tree, "<sia-expression>", "eval")
    globals_ = {"__builtins__": {}, **_FUNCS, **_CONSTS}

    def f(**env):
        missing = [v for v in variables if v not in env]
        if missing:
            raise ValidationError(f"missing variable values: {missing}")
        local = {v: float(env[v]) for v in variables}
        return eval(code, globals_, local)  # noqa: S307 - whitelist above
    f.variables = variables
    return f


_SYMPY_FUNCS = ("sin cos tan asin acos atan sinh cosh tanh exp log sqrt "
                "Abs factorial gamma erf").split()
_SYMPY_CONSTS = ("pi", "E", "oo", "I")


def parse_sympy_expr(sympy, expr_s, variables):
    """Parse a symbolic expression WITHOUT sympify/eval.

    sympy.sympify() evaluates Python: ``__import__('os').getcwd()``
    executed in-process before this fix (probed 2026-12-28), bypassing
    every permission and the sandbox. This builder walks a whitelisted
    AST and constructs SymPy objects directly; attributes, subscripts,
    calls to anything but known math functions, string constants and
    undeclared names are all rejected."""
    variables = [_validate_var_name(v) for v in variables]
    if len(set(variables)) != len(variables):
        raise ValidationError("duplicate variable names")
    locals_ = {v: sympy.symbols(v) for v in variables}
    tree = _check_expr_tree(expr_s)

    def build(node):
        if isinstance(node, ast.Expression):
            return build(node.body)
        if isinstance(node, ast.Constant):
            if isinstance(node.value, bool) or \
                    not isinstance(node.value, (int, float)):
                raise ValidationError("only numeric constants allowed")
            if isinstance(node.value, int):
                if abs(node.value) > 10 ** 18:
                    raise ValidationError("integer constant too large")
                return sympy.Integer(node.value)
            if not math.isfinite(node.value):
                raise ValidationError("constants must be finite")
            return sympy.Float(node.value)
        if isinstance(node, ast.Name):
            if node.id in locals_:
                return locals_[node.id]
            if node.id in _SYMPY_CONSTS:
                return getattr(sympy, node.id)
            raise ValidationError(
                f"name '{node.id}' not allowed; declare it in variables")
        if isinstance(node, ast.BinOp):
            left, right = build(node.left), build(node.right)
            op = type(node.op)
            if op is ast.Add:
                return left + right
            if op is ast.Sub:
                return left - right
            if op is ast.Mult:
                return left * right
            if op is ast.Div:
                return left / right
            if op is ast.Pow:
                # Bound exact exponentiation: 9**9**9 must not hang/OOM.
                if right.is_number and abs(complex(right.evalf())) > 1000:
                    raise ValidationError("exponent magnitude exceeds 1000")
                return left ** right
            if op is ast.Mod:
                return sympy.Mod(left, right)
            raise ValidationError("operator not allowed in symbolic expression")
        if isinstance(node, ast.UnaryOp):
            val = build(node.operand)
            if isinstance(node.op, ast.USub):
                return -val
            if isinstance(node.op, ast.UAdd):
                return +val
            raise ValidationError("unary operator not allowed")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \
                and node.func.id in _SYMPY_FUNCS and not node.keywords \
                and 1 <= len(node.args) <= 2:
            fn = getattr(sympy, node.func.id)
            return fn(*[build(a) for a in node.args])
        raise ValidationError(
            f"disallowed expression element: {ast.dump(node)[:80]}")

    return build(tree), locals_


# ---------- numerical ----------
def integrate(params, ctx):
    f = compile_expr(params["expression"])
    a, b = float(params["a"]), float(params["b"])
    n = int(params.get("n", 1000))
    if n < 2 or n > 2_000_000:
        raise ValidationError("n must be in [2, 2000000] (resource bound)")
    if not (math.isfinite(a) and math.isfinite(b)):
        raise ValidationError("integration bounds must be finite")
    if n % 2:
        n += 1
    h = (b - a) / n
    try:
        s = f(x=a) + f(x=b)
        for i in range(1, n):
            s += (4 if i % 2 else 2) * f(x=a + i * h)
        coarse_n = max(2, n // 2)
        if coarse_n % 2:
            coarse_n += 1
        hc = (b - a) / coarse_n
        sc = f(x=a) + f(x=b)
        for i in range(1, coarse_n):
            sc += (4 if i % 2 else 2) * f(x=a + i * hc)
    except (ValueError, ZeroDivisionError, OverflowError) as e:
        # Integrable endpoint singularities (e.g. 1/sqrt(x) on [0,1])
        # defeat Simpson; tanh-sinh (double-exponential) quadrature
        # never evaluates the endpoints.
        try:
            return _integrate_tanh_sinh(f, a, b)
        except Exception:
            raise ExecutionError(f"integrand undefined on [{a},{b}]: {e}")
    value = s * h / 3.0
    coarse = sc * hc / 3.0
    # Richardson error estimate for Simpson (order 4)
    err = abs(value - coarse) / 15.0
    return {"value": value, "method": "composite Simpson", "n": n,
            "error_estimate": err, "exact": False,
            "backend": "stdlib",
            "note": "Numerical approximation; error_estimate is a Richardson estimate, not a bound."}


def _integrate_tanh_sinh(f, a, b, levels=11):
    """Tanh-sinh quadrature; handles integrable endpoint singularities."""
    if a == b:
        return {"value": 0.0, "method": "tanh-sinh", "exact": False}
    sign = 1.0
    if b < a:
        a, b, sign = b, a, -1.0
    mid, half = 0.5 * (a + b), 0.5 * (b - a)
    prev = None
    for level in range(levels):
        h = 0.5 ** level * 0.125
        total, t = 0.0, -5.0
        while t <= 5.0:
            u = math.pi / 2 * math.sinh(t)
            # stable 1+tanh(u) / sech^2(u) near the endpoints, where
            # tanh(u) itself rounds to +-1 and x collapses onto a/b
            if u >= 0:
                e = math.exp(-2 * u)
                frac = 1.0 / (1.0 + e)          # (1+tanh u)/2
                sech2 = 4 * e / (1.0 + e) ** 2
            else:
                e = math.exp(2 * u)
                frac = e / (1.0 + e)
                sech2 = 4 * e / (1.0 + e) ** 2
            x = a + (b - a) * frac
            if a < x < b:
                dxdt = half * (math.pi / 2 * math.cosh(t) * sech2)
                total += f(x=x) * dxdt
            t += h
        value = sign * total * h
        if prev is not None and abs(value - prev) < 1e-13 * max(1, abs(value)):
            return {"value": value, "method": "tanh-sinh (double-"
                    "exponential; endpoint singularity safe)",
                    "error_estimate": abs(value - prev), "exact": False,
                    "backend": "stdlib"}
        prev = value
    return {"value": prev, "method": "tanh-sinh (double-exponential)",
            "error_estimate": None, "exact": False, "backend": "stdlib",
            "note": "level cap reached; error estimate unavailable"}


def derivative(params, ctx):
    f = compile_expr(params["expression"])
    x = float(params["x"]); h = float(params.get("h", 1e-6))
    try:
        d1 = (f(x=x + h) - f(x=x - h)) / (2 * h)
        d2 = (f(x=x + h / 2) - f(x=x - h / 2)) / h
    except (ValueError, ZeroDivisionError) as e:
        raise ExecutionError(f"function undefined near x={x}: {e}")
    right = (f(x=x + h / 2) - f(x=x)) / (h / 2)
    left = (f(x=x) - f(x=x - h / 2)) / (h / 2)
    kink = abs(right - left) > 1e-4 * max(1.0, abs(right), abs(left))
    return {"value": d2, "method": "central difference",
            "error_estimate": abs(d2 - d1), "exact": False,
            "left_derivative": left, "right_derivative": right,
            "possibly_nondifferentiable": kink,
            "note": ("one-sided derivatives disagree: function may not be "
                     "differentiable at x; central value is not a "
                     "derivative there" if kink else None)}


def root_find(params, ctx):
    f = compile_expr(params["expression"])
    method = params.get("method", "bisection")
    tol = float(params.get("tol", 1e-12)); max_iter = int(params.get("max_iter", 200))
    if method == "bisection":
        a, b = float(params["a"]), float(params["b"])
        fa, fb = f(x=a), f(x=b)
        if fa == 0:
            return {"root": a, "converged": True, "iterations": 0, "residual": 0.0}
        if fa * fb > 0:
            raise ExecutionError(
                "no sign change on [a,b]; bisection cannot guarantee a root",
                code="no_sign_change")
        for i in range(1, max_iter + 1):
            m = 0.5 * (a + b); fm = f(x=m)
            if abs(fm) < tol or (b - a) / 2 < tol:
                return {"root": m, "converged": True, "iterations": i,
                        "residual": fm, "method": method}
            if fa * fm < 0:
                b, fb = m, fm
            else:
                a, fa = m, fm
        return {"root": 0.5 * (a + b), "converged": False,
                "iterations": max_iter, "residual": f(x=0.5 * (a + b)),
                "method": method,
                "note": "did not reach tolerance; reported, not hidden"}
    if method == "newton":
        x = float(params["x0"]); h = 1e-7
        for i in range(1, max_iter + 1):
            fx = f(x=x)
            if abs(fx) < tol:
                return {"root": x, "converged": True, "iterations": i,
                        "residual": fx, "method": method}
            d = (f(x=x + h) - f(x=x - h)) / (2 * h)
            if d == 0:
                raise ExecutionError("zero derivative in Newton iteration",
                                     code="zero_derivative")
            x = x - fx / d
            if not math.isfinite(x) or abs(x) > 1e15:
                raise ExecutionError("Newton iteration diverged", code="diverged")
        return {"root": x, "converged": False, "iterations": max_iter,
                "residual": f(x=x), "method": method}
    raise ValidationError(f"unknown method {method}")


def linear_solve(params, ctx):
    A = [[float(v) for v in row] for row in params["A"]]
    b = [float(v) for v in params["b"]]
    n = len(A)
    if any(len(r) != n for r in A) or len(b) != n:
        raise ValidationError("A must be square and match b")
    _np = _numpy()
    if _np is not None:
        try:
            x = _np.linalg.solve(_np.array(A), _np.array(b))
        except Exception as e:
            raise ExecutionError(f"singular system: {e}", code="singular")
        resid = float(_np.max(_np.abs(_np.array(A) @ x - _np.array(b))))
        return {"x": [float(v) for v in x], "residual_inf_norm": resid,
                "backend": f"numpy {_np.__version__}",
                "condition_number": float(_np.linalg.cond(_np.array(A)))}
    # Gaussian elimination with partial pivoting (pure python)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c]))
        if abs(M[p][c]) < 1e-14:
            raise ExecutionError("singular system", code="singular")
        M[c], M[p] = M[p], M[c]
        for r in range(c + 1, n):
            factor = M[r][c] / M[c][c]
            for k in range(c, n + 1):
                M[r][k] -= factor * M[c][k]
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        x[i] = (M[i][n] - sum(M[i][j] * x[j] for j in range(i + 1, n))) / M[i][i]
    resid = max(abs(sum(A[i][j] * x[j] for j in range(n)) - b[i])
                for i in range(n))
    return {"x": x, "residual_inf_norm": resid, "backend": "stdlib gaussian elimination"}


def ode_rk4(params, ctx):
    f = compile_expr(params["expression"], variables=("x", "y"))
    x, y = float(params.get("x0", 0.0)), float(params["y0"])
    x_end = float(params["x_end"]); steps = int(params.get("steps", 1000))
    if steps < 1:
        raise ValidationError("steps must be >= 1")
    h = (x_end - x) / steps
    traj = [{"x": x, "y": y}]
    keep_every = max(1, steps // 100)
    for i in range(steps):
        k1 = f(x=x, y=y); k2 = f(x=x + h / 2, y=y + h * k1 / 2)
        k3 = f(x=x + h / 2, y=y + h * k2 / 2); k4 = f(x=x + h, y=y + h * k3)
        y += h * (k1 + 2 * k2 + 2 * k3 + k4) / 6; x += h
        if not math.isfinite(y):
            raise ExecutionError("ODE solution diverged (non-finite)",
                                 code="diverged")
        if (i + 1) % keep_every == 0 or i == steps - 1:
            traj.append({"x": x, "y": y})
    # step-doubling: rerun at 2*steps, Richardson error estimate (order 4)
    y2, xx, h2 = float(params["y0"]), float(params.get("x0", 0.0)), h / 2
    for _ in range(2 * steps):
        k1 = f(x=xx, y=y2); k2 = f(x=xx + h2 / 2, y=y2 + h2 * k1 / 2)
        k3 = f(x=xx + h2 / 2, y=y2 + h2 * k2 / 2)
        k4 = f(x=xx + h2, y=y2 + h2 * k3)
        y2 += h2 * (k1 + 2 * k2 + 2 * k3 + k4) / 6; xx += h2
        if not math.isfinite(y2):
            break
    err = abs(y2 - y) / 15.0 if math.isfinite(y2) else None
    return {"x_final": x, "y_final": y, "method": "classic RK4",
            "steps": steps, "trajectory_sample": traj, "exact": False,
            "error_estimate_step_doubling": err,
            "stability_warning": (
                "step-doubling error is large relative to |y|: step size "
                "may be outside RK4 stability/accuracy range (stiff?)"
                if err is not None and err > 0.01 * max(1.0, abs(y))
                else None)}


def interpolate(params, ctx):
    xs = [float(v) for v in params["xs"]]; ys = [float(v) for v in params["ys"]]
    x = float(params["x"])
    if len(xs) != len(ys) or len(xs) < 2:
        raise ValidationError("xs/ys must match, length >= 2")
    if len(set(xs)) != len(xs):
        raise ValidationError("xs must be distinct")
    # Lagrange
    total = 0.0
    for i in range(len(xs)):
        term = ys[i]
        for j in range(len(xs)):
            if i != j:
                term *= (x - xs[j]) / (xs[i] - xs[j])
        total += term
    return {"value": total, "method": "Lagrange polynomial",
            "degree": len(xs) - 1,
            "extrapolation": x < min(xs) or x > max(xs),
            "note": "High-degree Lagrange interpolation can oscillate (Runge phenomenon)."}


# ---------- symbolic ----------
def symbolic(params, ctx):
    _sympy = _sympy_module()
    if _sympy is None:
        raise DependencyMissing(
            "sympy is not installed; symbolic computation unavailable. "
            "Install the optional extra: pip install 'sia-research[symbolic]'. "
            "No numerical substitute is presented as symbolic.")
    op = params["operation"]; expr_s = params["expression"]
    var_name = params.get("variable", "x")
    expr, _locals = parse_sympy_expr(_sympy, expr_s, [var_name])
    var = _locals[var_name]
    if op == "simplify":
        out = _sympy.simplify(expr)
    elif op == "expand":
        out = _sympy.expand(expr)
    elif op == "factor":
        out = _sympy.factor(expr)
    elif op == "diff":
        out = _sympy.diff(expr, var)
    elif op == "integrate":
        out = _sympy.integrate(expr, var)
    elif op == "solve":
        sols = _sympy.solve(expr, var)
        return {"operation": op, "solutions": [str(s) for s in sols],
                "backend": f"sympy {_sympy.__version__}", "exact": True}
    elif op == "limit":
        point = params.get("point", 0)
        if isinstance(point, str) and point.strip() in ("oo", "inf", "+oo"):
            point_v = _sympy.oo
        elif isinstance(point, str) and point.strip() in ("-oo", "-inf"):
            point_v = -_sympy.oo
        elif isinstance(point, (int, float)) and not isinstance(point, bool):
            point_v = _sympy.nsimplify(point, rational=False)
        else:
            raise ValidationError("point must be a number, 'oo' or '-oo'")
        out = _sympy.limit(expr, var, point_v)
    elif op == "series":
        order = int(params.get("order", 6))
        if not 1 <= order <= 50:
            raise ValidationError("order must be in [1, 50]")
        out = _sympy.series(expr, var, 0, order).removeO()
    else:
        raise ValidationError(f"unknown operation {op}")
    return {"operation": op, "result": str(out),
            "backend": f"sympy {_sympy.__version__}", "exact": True}


def dimensional_check(params, ctx):
    """Check dimensional consistency of sum/product terms given unit exponents.
    units: {term: {dimension: exponent}}; operation sum requires all equal."""
    terms = params["terms"]; op = params.get("operation", "sum")
    norm = []
    for name, dims in terms.items():
        norm.append((name, {k: v for k, v in dims.items() if v != 0}))
    if op == "sum":
        first = norm[0][1]
        bad = [n for n, d in norm if d != first]
        return {"consistent": not bad, "dimension": first,
                "inconsistent_terms": bad,
                "note": "Terms added/subtracted must share identical dimensions."}
    if op in ("product", "quotient"):
        total = {}
        for idx, (name, dims) in enumerate(norm):
            sign = 1 if (op == "product" or idx == 0) else -1
            for k, v in dims.items():
                total[k] = total.get(k, 0) + sign * v
        return {"consistent": True,
                "dimension": {k: v for k, v in total.items() if v != 0}}
    raise ValidationError(f"unknown operation {op}")


# ---------- optimization ----------
def _objective(params):
    variables = params["variables"]  # list of names
    f = compile_expr(params["expression"], variables=tuple(variables))
    return variables, lambda vec: f(**dict(zip(variables, vec)))


def nelder_mead(params, ctx):
    variables, f = _objective(params)
    x0 = [float(v) for v in params["x0"]]
    if len(x0) != len(variables):
        raise ValidationError("x0 length must match variables")
    step = float(params.get("step", 0.5)); max_iter = int(params.get("max_iter", 2000))
    tol = float(params.get("tol", 1e-10))
    n = len(x0)
    simplex = [x0[:]]
    for i in range(n):
        p = x0[:]; p[i] += step if p[i] == 0 else step * abs(p[i]) * 0.25 + step * 0.1
        simplex.append(p)
    vals = [f(p) for p in simplex]
    alpha, gamma, rho, sigma = 1.0, 2.0, 0.5, 0.5
    it = 0
    for it in range(1, max_iter + 1):
        order = sorted(range(n + 1), key=lambda i: vals[i])
        simplex = [simplex[i] for i in order]; vals = [vals[i] for i in order]
        spread = max(abs(vals[i] - vals[0]) for i in range(1, n + 1))
        if spread < tol:
            break
        centroid = [sum(simplex[i][j] for i in range(n)) / n for j in range(n)]
        xr = [centroid[j] + alpha * (centroid[j] - simplex[n][j]) for j in range(n)]
        fr = f(xr)
        if vals[0] <= fr < vals[n - 1]:
            simplex[n], vals[n] = xr, fr; continue
        if fr < vals[0]:
            xe = [centroid[j] + gamma * (xr[j] - centroid[j]) for j in range(n)]
            fe = f(xe)
            simplex[n], vals[n] = (xe, fe) if fe < fr else (xr, fr); continue
        xc = [centroid[j] + rho * (simplex[n][j] - centroid[j]) for j in range(n)]
        fc = f(xc)
        if fc < vals[n]:
            simplex[n], vals[n] = xc, fc; continue
        for i in range(1, n + 1):
            simplex[i] = [simplex[0][j] + sigma * (simplex[i][j] - simplex[0][j])
                          for j in range(n)]
            vals[i] = f(simplex[i])
    best = min(range(n + 1), key=lambda i: vals[i])
    return {"x": dict(zip(variables, simplex[best])), "value": vals[best],
            "iterations": it, "method": "Nelder-Mead",
            "note": "Local optimum; global optimality is not guaranteed."}


def grid_search(params, ctx):
    variables, f = _objective(params)
    bounds = params["bounds"]; points = int(params.get("points_per_dim", 21))
    if points < 2:
        raise ValidationError("points_per_dim must be >= 2")
    if points ** len(variables) > 2_000_000:
        raise ValidationError("grid too large (>2M points); reduce points_per_dim")
    axes = []
    for v in variables:
        lo, hi = bounds[v]
        axes.append([lo + (hi - lo) * i / (points - 1) for i in range(points)])
    best = None
    def rec(idx, cur):
        nonlocal best
        if idx == len(axes):
            val = f(cur)
            if best is None or val < best[0]:
                best = (val, cur[:])
            return
        for v in axes[idx]:
            cur.append(v); rec(idx + 1, cur); cur.pop()
    rec(0, [])
    return {"x": dict(zip(variables, best[1])), "value": best[0],
            "evaluations": points ** len(variables), "method": "grid search"}


def pareto_front(params, ctx):
    points = params["points"]  # list of objective vectors, all minimized
    front, dominated = [], []
    for i, p in enumerate(points):
        dom = any(all(q[k] <= p[k] for k in range(len(p))) and
                  any(q[k] < p[k] for k in range(len(p)))
                  for j, q in enumerate(points) if j != i)
        (dominated if dom else front).append({"index": i, "objectives": p})
    return {"pareto_front": front, "dominated": dominated,
            "note": "All objectives assumed minimized."}


def evolutionary_optimize(params, ctx):
    variables, f = _objective(params)
    bounds = params["bounds"]
    rng = random.Random(int(params.get("seed", 42)))
    pop_size = int(params.get("population", 40))
    gens = int(params.get("generations", 100))
    lo = [bounds[v][0] for v in variables]; hi = [bounds[v][1] for v in variables]
    pop = [[rng.uniform(lo[j], hi[j]) for j in range(len(variables))]
           for _ in range(pop_size)]
    def clip(p):
        return [min(hi[j], max(lo[j], p[j])) for j in range(len(p))]
    history = []
    for g in range(gens):
        scored = sorted(((f(p), p) for p in pop), key=lambda t: t[0])
        history.append(scored[0][0])
        elites = [p for _, p in scored[:max(2, pop_size // 5)]]
        children = elites[:]
        while len(children) < pop_size:
            a, b = rng.choice(elites), rng.choice(elites)
            child = [a[j] if rng.random() < 0.5 else b[j]
                     for j in range(len(variables))]
            child = [c + rng.gauss(0, 0.05 * (hi[j] - lo[j]))
                     if rng.random() < 0.3 else c for j, c in enumerate(child)]
            children.append(clip(child))
        pop = children
    scored = sorted(((f(p), p) for p in pop), key=lambda t: t[0])
    return {"x": dict(zip(variables, scored[0][1])), "value": scored[0][0],
            "generations": gens, "population": pop_size,
            "best_history": history, "seed": int(params.get("seed", 42)),
            "method": "elitist evolutionary search (uniform crossover, gaussian mutation)",
            "note": "Stochastic heuristic; no global-optimality guarantee."}


# ---------- statistics ----------
def describe_stats(params, ctx):
    data = _finite_list(params["data"], "data", 2)
    if len(data) < 2:
        raise ValidationError("need at least 2 observations")
    n = len(data); mean = statistics.fmean(data)
    var = statistics.variance(data); sd = math.sqrt(var)
    se = sd / math.sqrt(n)
    lo, hi = 0.0, 1.0
    while _numlib.t_sf(hi, n - 1) > 0.025:
        hi *= 2
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if _numlib.t_sf(mid, n - 1) > 0.025:
            lo = mid
        else:
            hi = mid
    tcrit = 0.5 * (lo + hi); ci_method = "Student-t (sia.numerics)"
    srt = sorted(data)
    def q(p):
        idx = p * (n - 1); lo = int(math.floor(idx)); hi = int(math.ceil(idx))
        return srt[lo] if lo == hi else srt[lo] + (srt[hi] - srt[lo]) * (idx - lo)
    return {"n": n, "mean": mean, "variance_sample": var, "std": sd,
            "median": statistics.median(data), "min": srt[0], "max": srt[-1],
            "q1": q(0.25), "q3": q(0.75),
            "mean_ci95": [mean - tcrit * se, mean + tcrit * se],
            "ci_method": ci_method}


def t_test(params, ctx):
    a = _finite_list(params["a"], "a", 2); b = _finite_list(params["b"], "b", 2)
    if len(a) < 2 or len(b) < 2:
        raise ValidationError("each group needs >= 2 observations")
    ma, mb = statistics.fmean(a), statistics.fmean(b)
    va, vb = statistics.variance(a), statistics.variance(b)
    na, nb = len(a), len(b)
    se = math.sqrt(va / na + vb / nb)
    if se == 0:
        raise ExecutionError("zero standard error (constant groups)")
    t = (ma - mb) / se
    df = (va / na + vb / nb) ** 2 / ((va / na) ** 2 / (na - 1) +
                                      (vb / nb) ** 2 / (nb - 1))
    out = {"mean_a": ma, "mean_b": mb, "difference": ma - mb,
           "t_statistic": t, "df_welch": df, "method": "Welch two-sample t-test",
           "cohens_d": (ma - mb) / math.sqrt((va + vb) / 2)}
    # Stdlib log-space survival function (sia.numerics): exact tail, no
    # 1-cdf cancellation, log_p_value finite beyond double underflow.
    out["log_p_value_two_sided"] = _numlib.log_two_sided_p_from_t(t, df)
    out["p_value_two_sided"] = _numlib.p_from_log(
        out["log_p_value_two_sided"])
    out["p_value_underflow"] = out["p_value_two_sided"] == 0.0
    out["p_value_source"] = ("sia.numerics Student-t log survival function "
                             "(stdlib; validated vs scipy)")
    return out


def regression(params, ctx):
    xs = _finite_list(params["xs"], "xs", 3); ys = _finite_list(params["ys"], "ys", 3)
    if len(xs) != len(ys):
        raise ValidationError("xs/ys must match, length >= 3")
    n = len(xs); mx, my = statistics.fmean(xs), statistics.fmean(ys)
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx == 0:
        raise ExecutionError("xs constant; slope undefined")
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    intercept = my - slope * mx
    resid = [y - (slope * x + intercept) for x, y in zip(xs, ys)]
    ss_res = sum(r * r for r in resid)
    ss_tot = sum((y - my) ** 2 for y in ys)
    r2 = 1 - ss_res / ss_tot if ss_tot else None
    se_slope = math.sqrt(ss_res / (n - 2) / sxx) if n > 2 else None
    if se_slope and se_slope > 0:
        t_slope = slope / se_slope
        log_p = _numlib.log_two_sided_p_from_t(t_slope, n - 2)
        p_slope = _numlib.p_from_log(log_p)
    elif slope != 0:
        # Perfect fit with a nonzero slope: the limiting t is infinite
        # and p is 0 (serialised as null t / log p), not "unknown".
        t_slope, log_p, p_slope = math.inf, -math.inf, 0.0
    else:
        # Perfect fit with zero slope (constant ys): no evidence
        # against slope = 0.
        t_slope, log_p, p_slope = 0.0, 0.0, 1.0
    return {"slope": slope, "intercept": intercept, "r_squared": r2,
            "slope_t": t_slope, "slope_p_value": p_slope,
            "slope_log_p_value": log_p,
            "residual_std": math.sqrt(ss_res / (n - 2)),
            "slope_std_error": se_slope, "n": n,
            "note": "OLS; assumes linearity, homoscedasticity, independent errors."}


def bayesian_beta(params, ctx):
    successes = int(params["successes"]); trials = int(params["trials"])
    a0 = float(params.get("prior_alpha", 1.0)); b0 = float(params.get("prior_beta", 1.0))
    if trials < 0 or successes < 0 or successes > trials:
        raise ValidationError("require 0 <= successes <= trials")
    if a0 <= 0 or b0 <= 0 or not math.isfinite(a0) or not math.isfinite(b0):
        raise ValidationError("prior_alpha/prior_beta must be finite and > 0 "
                              "(improper priors are not silently accepted)")
    a, b = a0 + successes, b0 + trials - successes
    mean = a / (a + b)
    var = a * b / ((a + b) ** 2 * (a + b + 1))
    out = {"posterior_alpha": a, "posterior_beta": b,
           "posterior_mean": mean, "posterior_std": math.sqrt(var),
           "map": ((a - 1) / (a + b - 2) if a > 1 and b > 1 else
                   0.0 if a <= 1 < b or (a < 1 and b == 1) else
                   1.0 if b <= 1 < a or (b < 1 and a == 1) else
                   None),  # a,b<1: U-shaped, modes at both endpoints;
                           # a=b=1: uniform, every point is a mode
           "prior": {"alpha": a0, "beta": b0}}
    def beta_ppf(q):
        lo, hi = 0.0, 1.0
        for _ in range(200):
            mid = 0.5 * (lo + hi)
            if _numlib.betainc(a, b, mid) < q:
                lo = mid
            else:
                hi = mid
        return 0.5 * (lo + hi)
    out["credible_interval_95"] = [beta_ppf(0.025), beta_ppf(0.975)]
    out["ci_source"] = "sia.numerics incomplete-beta inversion (stdlib)"
    return out


def uncertainty_mc(params, ctx):
    """Monte Carlo propagation: expression over named normal/uniform inputs."""
    inputs = params["inputs"]  # {name: {dist, mean, std} or {dist, low, high}}
    f = compile_expr(params["expression"], variables=tuple(inputs))
    n = int(params.get("samples", 10000)); seed = int(params.get("seed", 42))
    if not 100 <= n <= 1_000_000:
        raise ValidationError("samples must be in [100, 1000000]")
    rng = random.Random(seed)
    vals = []
    for _ in range(n):
        env = {}
        for name, spec in inputs.items():
            if spec.get("dist", "normal") == "normal":
                if float(spec["std"]) < 0:
                    raise ValidationError(f"inputs.{name}.std must be >= 0")
                env[name] = rng.gauss(spec["mean"], spec["std"])
            elif spec["dist"] == "uniform":
                if float(spec["high"]) <= float(spec["low"]):
                    raise ValidationError(f"inputs.{name} requires low < high")
                env[name] = rng.uniform(spec["low"], spec["high"])
            else:
                raise ValidationError(f"unknown dist {spec.get('dist')}")
        vals.append(f(**env))
    if any(not math.isfinite(v) for v in vals):
        raise ExecutionError("expression produced non-finite values over "
                             "the input distributions", code="domain")
    vals.sort()
    def _q(q):  # linear-interpolation quantile (type 7)
        pos = q * (n - 1); lo = int(math.floor(pos))
        hi = min(lo + 1, n - 1)
        return vals[lo] + (vals[hi] - vals[lo]) * (pos - lo)
    return {"mean": statistics.fmean(vals), "std": statistics.pstdev(vals),
            "mean_mc_se": statistics.pstdev(vals) / math.sqrt(n),
            "heavy_tail_warning": (
                "sample std is large relative to the IQR: mean/std may be "
                "unstable (heavy tails); prefer median/percentiles"
                if statistics.pstdev(vals) > 5 * max(
                    vals[int(0.75 * n)] - vals[int(0.25 * n)], 1e-300)
                else None),
            "median": _q(0.5),
            "percentile_2_5": _q(0.025),
            "percentile_97_5": _q(0.975),
            "samples": n, "seed": seed, "method": "Monte Carlo propagation"}


def causal_diff_means(params, ctx):
    treated = _finite_list(params["treated"], "treated", 2)
    control = _finite_list(params["control"], "control", 2)
    if len(treated) < 2 or len(control) < 2:
        raise ValidationError("each group needs >= 2 observations")
    est = statistics.fmean(treated) - statistics.fmean(control)
    rng = random.Random(int(params.get("seed", 42)))
    n_boot = int(params.get("bootstrap", 2000))
    if not 100 <= n_boot <= 100_000:
        raise ValidationError("bootstrap must be in [100, 100000]")
    boots = []
    for _ in range(n_boot):
        bt = statistics.fmean(rng.choices(treated, k=len(treated)))
        bc = statistics.fmean(rng.choices(control, k=len(control)))
        boots.append(bt - bc)
    boots.sort()
    def _bq(q):
        pos = q * (len(boots) - 1); lo = int(math.floor(pos))
        hi = min(lo + 1, len(boots) - 1)
        return boots[lo] + (boots[hi] - boots[lo]) * (pos - lo)
    return {"estimate_difference_in_means": est,
            "bootstrap_ci95": [_bq(0.025), _bq(0.975)],
            "n_treated": len(treated), "n_control": len(control),
            "identification_warning": (
                "Difference-in-means is causal only under random assignment "
                "or unconfoundedness. Confounding, selection bias and "
                "interference are NOT checked by this tool; the host agent "
                "must justify identification.")}


# ---------- logic / formal ----------
def _eval_logic(node, env):
    if isinstance(node, ast.Expression):
        return _eval_logic(node.body, env)
    if isinstance(node, ast.Name):
        if node.id in env:
            return env[node.id]
        if node.id in ("True", "False"):
            return node.id == "True"
        raise ValidationError(f"unknown variable {node.id}")
    if isinstance(node, ast.BoolOp):
        vals = [_eval_logic(v, env) for v in node.values]
        return all(vals) if isinstance(node.op, ast.And) else any(vals)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
        return not _eval_logic(node.operand, env)
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.BitXor,)):
        return _eval_logic(node.left, env) ^ _eval_logic(node.right, env)
    if isinstance(node, ast.Compare) and len(node.ops) == 1:
        left = _eval_logic(node.left, env); right = _eval_logic(node.comparators[0], env)
        if isinstance(node.ops[0], ast.Eq):
            return left == right
        if isinstance(node.ops[0], ast.NotEq):
            return left != right
    raise ValidationError("unsupported logic expression; use and/or/not/^/==/!= with variables")


def _logic_vars(tree):
    return sorted({n.id for n in ast.walk(tree)
                   if isinstance(n, ast.Name) and n.id not in ("True", "False")})


def truth_table(params, ctx):
    tree = _check_expr_tree(params["expression"])
    variables = _logic_vars(tree)
    if len(variables) > 12:
        raise ValidationError("truth table limited to 12 variables (4096 rows)")
    rows = []
    for mask in range(2 ** len(variables)):
        env = {v: bool(mask >> i & 1) for i, v in enumerate(variables)}
        rows.append({**env, "result": bool(_eval_logic(tree, env))})
    results = [r["result"] for r in rows]
    return {"variables": variables, "rows": rows,
            "tautology": all(results), "contradiction": not any(results),
            "satisfiable": any(results)}


def sat_solve(params, ctx):
    """Brute-force SAT over a propositional expression (bounded)."""
    tree = _check_expr_tree(params["expression"])
    variables = _logic_vars(tree)
    if len(variables) > 22:
        raise ValidationError(
            "brute-force SAT limited to 22 variables; use a real SAT solver "
            "(e.g. Z3/cvc5) as an external adapter for larger instances")
    models = []
    for mask in range(2 ** len(variables)):
        env = {v: bool(mask >> i & 1) for i, v in enumerate(variables)}
        if _eval_logic(tree, env):
            models.append(env)
            if len(models) >= int(params.get("max_models", 10)):
                break
    return {"satisfiable": bool(models), "models": models,
            "variables": variables, "method": "exhaustive enumeration",
            "note": "Models list may be truncated at max_models."}


def proof_check(params, ctx):
    """Check a propositional argument: premises |- conclusion, by enumeration.
    Returns a counterexample when invalid. This is a real (bounded) verifier."""
    premises = [_check_expr_tree(p) for p in params["premises"]]
    conclusion = _check_expr_tree(params["conclusion"])
    variables = sorted(set().union(*[_logic_vars(t) for t in premises + [conclusion]])) \
        if premises else _logic_vars(conclusion)
    if len(variables) > 20:
        raise ValidationError("proof check limited to 20 variables")
    for mask in range(2 ** len(variables)):
        env = {v: bool(mask >> i & 1) for i, v in enumerate(variables)}
        if all(_eval_logic(t, env) for t in premises) and \
                not _eval_logic(conclusion, env):
            return {"valid": False, "counterexample": env,
                    "method": "exhaustive semantic check"}
    return {"valid": True, "counterexample": None,
            "method": "exhaustive semantic check",
            "note": "Semantic validity for propositional logic; not a proof-term checker for richer logics (use Lean/Z3 adapters)."}


# ---------- simulation ----------
def queue_simulation(params, ctx):
    """M/M/1-style discrete-event queue simulation with seeded RNG."""
    lam = float(params["arrival_rate"]); mu = float(params["service_rate"])
    n = int(params.get("customers", 5000)); seed = int(params.get("seed", 42))
    if lam <= 0 or mu <= 0:
        raise ValidationError("rates must be positive")
    rng = random.Random(seed)
    t_arr = 0.0; server_free = 0.0; waits = []; sojourns = []
    for _ in range(n):
        t_arr += rng.expovariate(lam)
        start = max(t_arr, server_free)
        service = rng.expovariate(mu)
        server_free = start + service
        waits.append(start - t_arr); sojourns.append(server_free - t_arr)
    rho = lam / mu
    out = {"utilization_rho": rho, "mean_wait": statistics.fmean(waits),
           "mean_sojourn": statistics.fmean(sojourns), "customers": n,
           "seed": seed, "model": "M/M/1 discrete-event simulation"}
    if rho < 1:
        out["theory_mean_sojourn"] = 1.0 / (mu - lam)
        out["theory_mean_wait"] = rho / (mu - lam)
    else:
        out["theory_mean_sojourn"] = None
        out["warning"] = "rho >= 1: queue is unstable, means grow without bound"
    return out


def _binomial(rng, n, p):
    """Exact Binomial(n, p) draw.

    Uses random.Random.binomialvariate (Python >= 3.12) when available;
    otherwise exact geometric skipping (the gap between successes is
    Geometric(p)), so the distribution is exact on every supported
    Python -- only the RNG stream, hence the seeded realisation, may
    differ between the two paths.
    """
    if n <= 0 or p <= 0.0:
        return 0
    if p >= 1.0:
        return n
    binomialvariate = getattr(rng, "binomialvariate", None)
    if binomialvariate is not None:
        return binomialvariate(n, p)
    if p > 0.5:
        return n - _binomial(rng, n, 1.0 - p)
    log_q = math.log1p(-p)
    count = 0
    pos = -1
    while True:
        # failures before the next success: floor(log(1-U) / log(1-p))
        pos += int(math.log1p(-rng.random()) / log_q) + 1
        if pos >= n:
            return count
        count += 1


def sir_simulation(params, ctx):
    """Stochastic SIR with standard frequency-dependent mass action.

    Semantics (textbook Kermack-McKendrick parameterisation):

        dS/dt = -beta * S * I / N
        dI/dt =  beta * S * I / N - gamma * I
        dR/dt =  gamma * I,            R0 = beta / gamma

    ``beta`` and ``gamma`` are rates per unit time (one step = one time
    unit; mean infectious period 1/gamma), NOT per-step probabilities:
    they may exceed 1, and the caller must NOT pre-scale beta by 1/N
    (the 1/N normalisation is inside the model).  Before 2026-12-28
    beta was an unnormalised per-contact probability, so textbook
    inputs (e.g. beta=0.05, gamma=0.1, R0=0.5) infected ~the whole
    population; results from that version are not comparable.

    Each step is subdivided so max(beta, gamma) * h <= 0.05, and within
    a substep of length h a susceptible is infected with probability
    1 - exp(-beta * (I/N) * h) and an infected recovers with
    probability 1 - exp(-gamma * h), updated synchronously.  Under
    homogeneous (complete-graph) mixing agents are exchangeable, so the
    counts of new infections / recoveries are exactly
    Binomial(S, p_infect) / Binomial(I, p_recover); drawing those
    counts is the same distribution as per-agent Bernoulli trials.
    """
    n = int(params.get("population", 500))
    beta = float(params["beta"]); gamma = float(params["gamma"])
    steps = int(params.get("steps", 200)); seed = int(params.get("seed", 42))
    init_i = int(params.get("initial_infected", 5))
    if not (math.isfinite(beta) and math.isfinite(gamma)) \
            or beta < 0 or gamma < 0:
        raise ValidationError(
            "beta/gamma are rates per unit time (R0 = beta/gamma, "
            "incidence beta*S*I/N); they must be finite and >= 0, "
            "may exceed 1, and beta must not be pre-scaled by 1/N")
    if n < 1:
        raise ValidationError("population must be >= 1")
    if not 0 <= init_i <= n:
        raise ValidationError(
            "initial_infected must be between 0 and population")
    if steps < 0:
        raise ValidationError("steps must be >= 0")
    substeps = max(1, math.ceil(max(beta, gamma) / 0.05))
    if steps * substeps > 5_000_000:
        raise ValidationError(
            "steps * substeps would exceed 5,000,000 substeps; "
            "rescale the time unit (divide beta/gamma and steps by a "
            "common factor) or shorten the horizon")
    h = 1.0 / substeps
    p_recover = 1.0 - math.exp(-gamma * h)
    rng = random.Random(seed)
    s, i, r = n - init_i, init_i, 0
    series = []
    for step in range(steps + 1):
        series.append({"step": step, "S": s, "I": i, "R": r})
        if i == 0 or step == steps or (s == 0 and gamma == 0):
            break
        for _ in range(substeps):
            if i == 0 or (s == 0 and gamma == 0):
                break
            p_infect = 1.0 - math.exp(-beta * (i / n) * h)
            new = _binomial(rng, s, p_infect)
            recovered = _binomial(rng, i, p_recover)
            s -= new
            i += new - recovered
            r += recovered
    return {"series": series, "final": series[-1], "population": n,
            "seed": seed, "beta": beta, "gamma": gamma,
            "R0": beta / gamma if gamma > 0 else None,
            "ever_infected_fraction": (n - s) / n,
            "substeps_per_step": substeps,
            "model": "stochastic SIR, standard mass action "
                     "dS/dt=-beta*S*I/N, dI/dt=beta*S*I/N-gamma*I, "
                     "dR/dt=gamma*I (homogeneous/complete-graph mixing); "
                     "beta/gamma are rates per unit time, one step = "
                     "one time unit, R0=beta/gamma",
            "note": "Complete-graph mixing is a strong assumption; "
                    "network structure changes dynamics. Do not "
                    "pre-scale beta by 1/N. ever_infected_fraction is "
                    "the attack rate only once I reaches 0; if the "
                    "horizon ends with I > 0 it is attack-so-far."}


def monte_carlo_pi(params, ctx):
    n = int(params.get("samples", 100000)); seed = int(params.get("seed", 42))
    rng = random.Random(seed)
    inside = sum(1 for _ in range(n)
                 if rng.random() ** 2 + rng.random() ** 2 <= 1)
    est = 4 * inside / n
    return {"estimate": est, "true_value": math.pi,
            "absolute_error": abs(est - math.pi), "samples": n, "seed": seed,
            "standard_error_approx": 4 * math.sqrt(0.25 / n)}


# ---------- symbolic regression (genetic programming, small & real) ----------
def symbolic_regression(params, ctx):
    xs = [float(v) for v in params["xs"]]; ys = [float(v) for v in params["ys"]]
    if len(xs) != len(ys) or len(xs) < 4:
        raise ValidationError("xs/ys must match, length >= 4")
    rng = random.Random(int(params.get("seed", 42)))
    pop_size = int(params.get("population", 200))
    gens = int(params.get("generations", 60))
    consts = [0.5, 1.0, 2.0, 3.0, -1.0, math.pi]
    # tree: ('x',) | ('c', v) | (op, l, r) | ('sin'|'cos'|'exp'|'logabs'|'sqrtabs', c)
    def rand_tree(depth):
        if depth == 0 or rng.random() < 0.3:
            return ("x",) if rng.random() < 0.6 else ("c", rng.choice(consts))
        if rng.random() < 0.25:
            return (rng.choice(["sin", "cos", "sqrtabs"]), rand_tree(depth - 1))
        return (rng.choice(["+", "-", "*", "/"]), rand_tree(depth - 1),
                rand_tree(depth - 1))
    def ev(t, x):
        if t[0] == "x":
            return x
        if t[0] == "c":
            return t[1]
        if t[0] in ("sin", "cos", "sqrtabs"):
            v = ev(t[1], x)
            return {"sin": math.sin, "cos": math.cos,
                    "sqrtabs": lambda v: math.sqrt(abs(v))}[t[0]](v)
        a, b = ev(t[1], x), ev(t[2], x)
        if t[0] == "+": return a + b
        if t[0] == "-": return a - b
        if t[0] == "*": return a * b
        return a / b if abs(b) > 1e-9 else 1e6
    def size(t):
        return 1 if t[0] in ("x", "c") else 1 + sum(size(c) for c in t[1:]
                                                    if isinstance(c, tuple))
    def fitness(t):
        try:
            mse = statistics.fmean((ev(t, x) - y) ** 2 for x, y in zip(xs, ys))
        except (OverflowError, ValueError):
            return float("inf")
        if not math.isfinite(mse):
            return float("inf")
        return mse + 0.001 * size(t)  # parsimony pressure
    def show(t):
        if t[0] == "x": return "x"
        if t[0] == "c": return repr(round(t[1], 4))
        if t[0] in ("sin", "cos", "sqrtabs"):
            return f"{t[0]}({show(t[1])})"
        return f"({show(t[1])} {t[0]} {show(t[2])})"
    def mutate(t):
        if rng.random() < 0.15:
            return rand_tree(2)
        if t[0] in ("x", "c"):
            return t
        return (t[0],) + tuple(mutate(c) if isinstance(c, tuple) else c
                               for c in t[1:])
    def crossover(a, b):
        # replace a random subtree of a with b (bounded depth)
        if rng.random() < 0.3 or a[0] in ("x", "c"):
            return b
        return (a[0],) + tuple(crossover(c, b) if isinstance(c, tuple) else c
                               for c in a[1:])
    pop = [rand_tree(3) for _ in range(pop_size)]
    best = None
    for _ in range(gens):
        scored = sorted(((fitness(t), t) for t in pop), key=lambda z: z[0])
        best = scored[0]
        elites = [t for _, t in scored[:max(2, pop_size // 10)]]
        children = elites[:]
        while len(children) < pop_size:
            a, b = rng.choice(elites), rng.choice(elites)
            children.append(mutate(crossover(a, b)))
        pop = children
    fit, tree = best
    preds = [ev(tree, x) for x in xs]
    ss_res = sum((p - y) ** 2 for p, y in zip(preds, ys))
    ss_tot = sum((y - statistics.fmean(ys)) ** 2 for y in ys)
    return {"expression": show(tree), "fitness_mse_plus_parsimony": fit,
            "mse": ss_res / len(xs),
            "r_squared": 1 - ss_res / ss_tot if ss_tot else None,
            "generations": gens, "population": pop_size,
            "seed": int(params.get("seed", 42)),
            "method": "genetic programming symbolic regression",
            "note": "Candidate relationship only; novelty/causality are not established by fit."}

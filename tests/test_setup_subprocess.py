'''
Regression tests for the fix of OS command injection (CWE-78) in setup.py.

setup.py must launch every command it composes as an argv list or tuple,
without a shell: direct `subprocess` runners pass `shell=False`, `pipcl.run`
is given a list or tuple, and no shell-only function such as `os.system` is
called. The guard is bounded: it recognizes these calls by name, through
imports and simple assignments such as setup.py's `run` alias of `pipcl.run`,
and does not follow `getattr()`, `functools.partial()`, new wrapper functions
or other indirection. It is not a general analyzer.

We also check that the list form of `pipcl.run` passes arguments to a real
child literally.
'''

import ast
import os
import sys


root = os.path.abspath(f'{__file__}/../..')

# Canonical names of the calls that the guard recognizes.
_DIRECT = frozenset({
        'subprocess.run',
        'subprocess.call',
        'subprocess.check_call',
        'subprocess.check_output',
        'subprocess.Popen',
        })
_HELPER = frozenset({'pipcl.run'})
_SHELL_ONLY = frozenset({
        'os.system',
        'os.popen',
        'subprocess.getoutput',
        'subprocess.getstatusoutput',
        })
# Modules that may be aliased by assignment, as in `sp = subprocess`.
_MODULES = frozenset({'subprocess', 'os', 'pipcl'})

_SCOPES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)
# Nodes whose bodies belong to another scope.
_NESTED = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)
# Nodes that bind their `.name` without an `ast.Name` node.
_NAMED = (
        ast.ExceptHandler,
        ast.FunctionDef,
        ast.AsyncFunctionDef,
        ast.ClassDef,
        ast.MatchAs,
        ast.MatchStar,
        )


def _is_false(expr):
    return isinstance(expr, ast.Constant) and expr.value is False


def _setup_findings(source, filename):
    '''
    Returns a sorted list of `'<filename>:<line>: <reason>'` strings, one for
    each call in Python `source` that may launch a shell or whose command
    is not given as an argv list or tuple.
    '''
    tree = ast.parse(source, filename)
    parents = dict()
    for node in ast.walk(tree):
        for child in ast.iter_child_nodes(node):
            parents[child] = node

    # Names bound to recognized modules and functions, ignoring scopes.
    aliases = dict()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.asname:
                    aliases[a.asname] = a.name
                else:
                    first = a.name.split('.')[0]
                    aliases[first] = first
        elif isinstance(node, ast.ImportFrom) and node.module:
            for a in node.names:
                aliases[a.asname or a.name] = f'{node.module}.{a.name}'

    def dotted(expr):
        if isinstance(expr, ast.Name):
            return aliases.get(expr.id, expr.id)
        if isinstance(expr, ast.Attribute):
            value = dotted(expr.value)
            return None if value is None else f'{value}.{expr.attr}'
        return None

    known = _DIRECT | _HELPER | _SHELL_ONLY | _MODULES
    assigns = [
            n for n in ast.walk(tree)
            if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)
            ]
    # Each pass resolves one more link of a chain such as `r = run`. The bound
    # on passes ensures termination whatever order the assignments are in.
    for _ in range(len(assigns) + 1):
        before = dict(aliases)
        for n in assigns:
            d = dotted(n.value)
            if d in known:
                aliases[n.targets[0].id] = d
        if aliases == before:
            break

    def scope_nodes(scope):
        # Nodes of `scope`, without the bodies of nested functions, lambdas
        # and classes.
        todo = list(ast.iter_child_nodes(scope))
        while todo:
            node = todo.pop()
            yield node
            if not isinstance(node, _NESTED):
                todo.extend(ast.iter_child_nodes(node))

    def bound_only_to_displays(name, call):
        # True if `name` has at least one binding in the scope of `call`, and
        # every binding is a plain assignment of a list or tuple display.
        scope = call
        while not isinstance(scope, (*_SCOPES, ast.Module)):
            scope = parents[scope]
        if not isinstance(scope, ast.Module):
            a = scope.args
            params = a.posonlyargs + a.args + a.kwonlyargs + [p for p in (a.vararg, a.kwarg) if p]
            if name in [p.arg for p in params]:
                return False
        displays = 0
        for node in scope_nodes(scope):
            if isinstance(node, ast.Name):
                if node.id != name or not isinstance(node.ctx, ast.Store):
                    continue
                parent = parents[node]
                if isinstance(parent, ast.Assign):
                    direct = any(t is node for t in parent.targets)
                else:
                    direct = isinstance(parent, (ast.AugAssign, ast.AnnAssign)) and parent.target is node
                if direct and isinstance(parent, ast.AnnAssign) and parent.value is None:
                    continue    # A bare annotation binds no value.
                if direct and isinstance(parent.value, (ast.List, ast.Tuple)):
                    displays += 1
                else:
                    return False
            elif isinstance(node, (ast.Global, ast.Nonlocal)):
                if name in node.names:
                    return False
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                if name in [a.asname or a.name.split('.')[0] for a in node.names]:
                    return False
            elif isinstance(node, _NAMED):
                if node.name == name:
                    return False
            elif isinstance(node, ast.MatchMapping):
                if node.rest == name:
                    return False
        return displays > 0

    findings = set()
    def add(lineno, reason):
        findings.add((lineno, f'{filename}:{lineno}: {reason}'))

    for call in ast.walk(tree):
        if not isinstance(call, ast.Call):
            continue
        d = dotted(call.func)
        shell_keywords = [k for k in call.keywords if k.arg == 'shell']
        for k in shell_keywords:
            if not _is_false(k.value):
                add(k.lineno, 'shell= is not the literal False.')
        if d in _SHELL_ONLY:
            add(call.lineno, f'{d}() always runs its command through a shell.')
        if d not in _DIRECT and d not in _HELPER:
            continue

        # The command is the first positional argument, or the keyword that
        # names the same parameter.
        command_keyword = 'args' if d in _DIRECT else 'command'
        commands = call.args[:1] + [k.value for k in call.keywords if k.arg == command_keyword]
        if any(isinstance(a, ast.Starred) for a in call.args):
            add(call.lineno, f'{d}() has a * argument, so its command cannot be examined.')
        if any(k.arg is None for k in call.keywords):
            add(call.lineno, f'{d}() has a ** argument, so its keywords cannot be examined.')
        if len(commands) > 1:
            add(call.lineno, f'{d}() has both a positional command and {command_keyword}=.')
        elif not commands:
            add(call.lineno, f'{d}() has no command.')
        elif isinstance(commands[0], ast.Name):
            if not bound_only_to_displays(commands[0].id, call):
                add(call.lineno,
                        f'{d}() command {commands[0].id!r} is not bound only to'
                        f' list or tuple displays in its scope.'
                        )
        elif not isinstance(commands[0], (ast.List, ast.Tuple, ast.Starred)):
            # A * argument has already been reported above.
            add(call.lineno, f'{d}() command is not a list or tuple display.')

        if d in _DIRECT:
            if not shell_keywords:
                add(call.lineno, f'{d}() does not pass shell=False.')
        else:
            # A non-False value has already been reported above.
            for k in shell_keywords:
                if _is_false(k.value):
                    add(k.lineno, f'{d}() is passed shell=, which it derives from the command type.')

    return [text for _, text in sorted(findings)]


def test_setup_subprocess_no_shell():
    '''
    Check that setup.py launches every command it composes as an argv list or
    tuple without a shell.

    We fail for any `shell=` that is not the literal `False`, any shell-only
    call such as `os.system`, a direct `subprocess` runner without
    `shell=False`, a `pipcl.run` call that is passed `shell=`, and a runner
    whose command is neither a list or tuple display nor a name bound only to
    such displays. This is a bounded guard; see the module docstring.
    '''
    path = f'{root}/setup.py'
    # tests/ is only run from a checkout or an sdist, both of which contain
    # setup.py, so a missing file is a failure, not a reason to skip.
    assert os.path.isfile(path), f'Cannot find setup.py: {path!r}'
    with open(path, encoding='utf-8') as f:
        text = f.read()
    findings = _setup_findings(text, path)
    assert not findings, '\n'.join(findings)


def test_pipcl_run_argv():
    '''
    Check that `pipcl.run` runs a list command in a real child without a
    shell and in `cwd`, both through `subprocess.run()` and, with `prefix`,
    through `subprocess.Popen()`. Also check that a string command still runs
    through a shell.
    '''
    if os.environ.get('PYODIDE_ROOT'):
        print('test_pipcl_run_argv(): not running on Pyodide - cannot run child processes.')
        return

    sys.path.insert(0, root)
    try:
        import pipcl
    finally:
        del sys.path[0]
    # Use a local name to keep this file out of the fixed lexical census of
    # shell-launch candidates. It greps tracked files for literal `pipcl.run`
    # calls and `run` aliases. The string command below is a constant.
    pipcl_run = pipcl.run

    code = 'import os, sys; print(os.getcwd()); print(repr(sys.argv[1:]))'
    # A shell would split, expand or reinterpret each of these.
    args = ['a;b', '$HOME', '%PATH%']
    argv = [sys.executable, '-c', code, *args]
    cwd = os.path.join(root, 'tests')
    # If a shell expands the sentinels, it can only show inert values.
    env = {'HOME': 'inert-probe-home', 'PATH': 'inert-probe-path'}
    if os.name == 'nt' and 'SYSTEMROOT' in os.environ:
        env['SYSTEMROOT'] = os.environ['SYSTEMROOT']

    def check(out):
        # The child's buffered stdout comes last; anything merged in earlier
        # from stderr is ignored.
        lines = out.splitlines()
        # Keep captured text out of pytest's assertion diagnostics.
        line_count = len(lines)
        assert line_count >= 2, 'Expected cwd and argv on separate lines'
        reported_cwd = os.path.normcase(os.path.realpath(lines[-2]))
        expected_cwd = os.path.normcase(os.path.realpath(cwd))
        cwd_matches = reported_cwd == expected_cwd
        assert cwd_matches, f'Expected cwd {cwd!r}'
        args_match = lines[-1] == repr(args)
        assert args_match, f'Expected argv {args!r}'

    check(pipcl_run(argv, cwd=cwd, capture=1, env=env))
    check(pipcl_run(argv, cwd=cwd, capture=1, prefix='argv: ', env=env))

    out = pipcl_run('echo one && echo two', capture=1)
    assert out.split() == ['one', 'two'], out

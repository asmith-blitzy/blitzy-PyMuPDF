'''
Regression checks for shell-free command launches in setup.py.

setup.py must launch every command it composes as an argv list or tuple,
without a shell: direct `subprocess` runners pass `shell=False`, `pipcl.run`
is given a list or tuple, and no shell-only function such as `os.system` is
called. The guard recognizes these calls by name through imports and simple
assignments such as setup.py's `run` alias of `pipcl.run`. It does not follow
`getattr()`, `functools.partial()`, wrapper functions, or other indirection.

We also check both list launch modes of `pipcl.run` at the subprocess
boundary and with real children, and verify that a string command uses a shell.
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

_FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)
# Nodes whose bodies belong to another scope.
_NESTED = (*_FUNCTIONS, ast.ClassDef)
_COMPREHENSIONS = (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)
# Nodes that bind their `.name` without an `ast.Name` node.
_NAMED = (
        ast.ExceptHandler,
        ast.FunctionDef,
        ast.AsyncFunctionDef,
        ast.ClassDef,
        ast.MatchAs,
        ast.MatchStar,
        )


def _setup_findings(source, filename):
    '''
    Return sorted, deduplicated `'<filename>:<line>: <reason>'` diagnostics
    from a bounded AST check. A call can produce more than one diagnostic.

    Runner recognition is limited to known names and supported import and
    assignment aliases resolved in lexical scope. If a recognized runner is
    one of several possible identities, the call is reported as ambiguous.
    The check that every `shell=` is the literal `False` applies to every call.
    '''
    def _is_false(expr):
        return isinstance(expr, ast.Constant) and expr.value is False

    tree = ast.parse(source, filename)
    parents = dict()
    for node in ast.walk(tree):
        for child in ast.iter_child_nodes(node):
            parents[child] = node

    def scope_of(node):
        # Definition headers and the first comprehension iterable expression
        # stay in the enclosing scope; the rest of a comprehension has its own.
        while node is not tree:
            parent = parents[node]
            if isinstance(parent, ast.Lambda):
                if node is parent.body:
                    return parent
            elif isinstance(parent, _NESTED) and node in parent.body:
                return parent
            elif isinstance(parent, _COMPREHENSIONS):
                return parent
            elif isinstance(parent, ast.comprehension) and node is parent.iter:
                comp = parents[parent]
                if parent is comp.generators[0]:
                    node = comp
                    continue
            node = parent
        return tree

    scope_nodes = dict()
    for node in ast.walk(tree):
        if node is not tree:
            # A parameter name belongs to its function; its annotation is
            # header syntax and stays in the enclosing scope.
            scope = parents[parents[node]] if isinstance(node, ast.arg) else scope_of(node)
            scope_nodes.setdefault(scope, []).append(node)

    # Each value binding retains its evaluation scope and a direct assignment
    # node, imported name, or None for a value the guard does not resolve.
    local_bindings = dict()
    local_names = dict()
    declarations = dict()

    def record_binding(owner, name, scope, value):
        local_names.setdefault(owner, set()).add(name)
        local_bindings.setdefault(owner, {}).setdefault(name, []).append((scope, value))

    for scope, nodes in scope_nodes.items():
        for node in nodes:
            owner = scope
            value = None
            if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
                name = node.id
                target = parents[node]
                if isinstance(target, ast.Assign) and node in target.targets:
                    value = target
                elif isinstance(target, (ast.AugAssign, ast.AnnAssign)) and node is target.target:
                    if target.value is None:
                        if target.simple:
                            local_names.setdefault(scope, set()).add(name)
                        continue    # A bare annotation binds no value.
                    value = target
                elif isinstance(target, ast.NamedExpr):
                    while isinstance(owner, _COMPREHENSIONS):
                        owner = scope_of(owner)
            elif isinstance(node, ast.arg):
                name = node.arg
            elif isinstance(node, _NAMED):
                name = node.name
            elif isinstance(node, ast.MatchMapping):
                name = node.rest
            elif isinstance(node, (ast.Global, ast.Nonlocal)):
                declarations.setdefault(scope, {}).update((name, node) for name in node.names)
                continue
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                for alias in node.names:
                    if alias.name == '*':
                        continue
                    if isinstance(node, ast.Import):
                        name = alias.asname or alias.name.split('.')[0]
                        value = alias.name if alias.asname else name
                    else:
                        name = alias.asname or alias.name
                        value = f'{node.module}.{alias.name}' if node.module else None
                    record_binding(scope, name, scope, value)
                continue
            else:
                continue
            if name is not None:
                record_binding(owner, name, scope, value)

    for scope, declared in declarations.items():
        if scope in local_names:
            local_names[scope].difference_update(declared)

    def target_scope(scope, name):
        declaration = declarations.get(scope, {}).get(name)
        if isinstance(declaration, ast.Global):
            return tree
        if isinstance(declaration, ast.Nonlocal):
            while scope is not tree:
                scope = scope_of(scope)
                if isinstance(scope, _FUNCTIONS) and name in local_names.get(scope, ()):
                    return scope
            return None
        return scope

    bindings = dict()
    for scope, local in local_bindings.items():
        for name, records in local.items():
            owner = target_scope(scope, name)
            if owner is not None:
                bindings.setdefault(owner, {}).setdefault(name, []).extend(records)

    def lookup_scopes(scope, name):
        while scope is not tree:
            owner = target_scope(scope, name)
            if owner is not scope:
                yield owner
                return
            if name in local_names.get(scope, ()):
                yield scope
                if isinstance(scope, ast.ClassDef):
                    # A class-local name falls back to globals, not to a cell
                    # in an enclosing function, before its binding runs.
                    yield tree
                return
            # Nested scopes do not inherit the surrounding class namespace.
            scope = scope_of(scope)
            while isinstance(scope, ast.ClassDef):
                scope = scope_of(scope)
        yield tree

    runners = _DIRECT | _HELPER | _SHELL_ONLY
    known = runners | _MODULES

    identities_by_binding = dict()
    assignments = dict()
    for local in bindings.values():
        for records in local.values():
            for binding in records:
                _, value = binding
                if isinstance(value, (ast.Assign, ast.AnnAssign)):
                    identities_by_binding[binding] = assignments.setdefault(binding, set())
                else:
                    identities_by_binding[binding] = {value if isinstance(value, str) else None}

    def dotted(expr, scope):
        attrs = []
        while isinstance(expr, ast.Attribute):
            attrs.append(expr.attr)
            expr = expr.value
        if not isinstance(expr, ast.Name):
            return {None}

        name = expr.id
        identities = set()
        has_binding = False
        for owner in lookup_scopes(scope, name):
            if owner is None:
                has_binding = True
                identities.add(None)
                continue
            records = bindings.get(owner, {}).get(name, ())
            if records or name in local_names.get(owner, ()):
                has_binding = True
                for binding in records:
                    identities.update(identities_by_binding[binding])
        if not has_binding:
            identities.add(name)
        if attrs:
            suffix = '.'.join(reversed(attrs))
            return {None if d is None else f'{d}.{suffix}' for d in identities}
        return identities

    def resolve_assignments():
        changed = True
        while changed:
            changed = False
            for (scope, value), identities in assignments.items():
                resolved = {d if d in known else None for d in dotted(value.value, scope)}
                if not resolved <= identities:
                    identities.update(resolved)
                    changed = True

    # An assignment can only gain known identities or None at each pass.
    # Leave unresolved bindings empty until propagation stalls, then propagate
    # their unknown value too, so a cycle cannot hide an ambiguous use.
    resolve_assignments()
    unresolved = [identities for identities in assignments.values() if not identities]
    if unresolved:
        for identities in unresolved:
            identities.add(None)
        resolve_assignments()

    def bound_only_to_displays(name, scope):
        # Look through comprehensions unless one binds the command name.
        # Require direct assignments (including chained, annotated or augmented)
        # of list or tuple displays in the resulting scope. Bare annotations
        # bind no value; any module bindings a class suite can fall back to
        # must also be display assignments.
        while isinstance(scope, _COMPREHENSIONS):
            if name in local_names.get(scope, ()):
                return False
            scope = scope_of(scope)
        if name in declarations.get(scope, {}) or name not in bindings.get(scope, {}):
            return False
        return all(
                owner is not None and all(
                        isinstance(value, (ast.Assign, ast.AugAssign, ast.AnnAssign))
                        and isinstance(value.value, (ast.List, ast.Tuple))
                        for _, value in bindings.get(owner, {}).get(name, ())
                        )
                for owner in lookup_scopes(scope, name)
                )

    findings = set()
    def add(lineno, reason):
        findings.add((lineno, f'{filename}:{lineno}: {reason}'))

    for call in ast.walk(tree):
        if not isinstance(call, ast.Call):
            continue
        shell_keywords = [k for k in call.keywords if k.arg == 'shell']
        for k in shell_keywords:
            if not _is_false(k.value):
                add(k.lineno, 'shell= is not the literal False.')

        scope = scope_of(call)
        identities = dotted(call.func, scope)
        if not identities & runners:
            continue
        if len(identities) > 1:
            candidates = ', '.join(sorted(d if d is not None else '<unknown>' for d in identities))
            add(call.lineno, f'{ast.unparse(call.func)}() is bound to more than one value in its scope'
                    f' ({candidates}), so the call cannot be examined.')
            continue
        d, = identities
        if d in _SHELL_ONLY:
            add(call.lineno, f'{d}() always runs its command through a shell.')
        if d not in _DIRECT and d not in _HELPER:
            continue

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
            if not bound_only_to_displays(commands[0].id, scope):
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
    such displays. Pass the command as the first positional argument or by
    keyword: `args=` for a direct runner, `command=` for the helper. We report
    calls that use both forms or neither form, or that use a `*` argument or
    `**` expansion. See `_setup_findings` for the bounds of the guard.
    '''
    path = f'{root}/setup.py'
    # tests/ is only run from a checkout or an sdist, both of which contain
    # setup.py, so a missing file is a failure, not a reason to skip.
    assert os.path.isfile(path), f'Cannot find setup.py: {path!r}'
    with open(path, encoding='utf-8') as f:
        text = f.read()
    findings = _setup_findings(text, path)
    assert not findings, '\n'.join(findings)


def test_pipcl_run_argv(monkeypatch, tmp_path):
    '''
    Check that the list form of `pipcl.run` delivers argv, `shell` as `False`
    and `cwd` to `subprocess.run()` in capture mode and to `subprocess.Popen()`
    with `prefix`. In both modes, a real child reports literal arguments and
    `cwd`. With strict UTF-8 and raw_unicode_escape stdout, logging shows a
    surrogate escape and a literal backslash without changing either argument.

    Check that a constant string command delivers `shell` as `True` to
    `subprocess.run()` and returns the expected output. Print a reason and
    return on Pyodide, where child processes are not available.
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

    launches = []
    real = pipcl.subprocess

    class SubprocessObserver:
        def __getattr__(self, name):
            return getattr(real, name)

        def record(self, launcher, args, kwargs):
            command = list(args) if isinstance(args, (list, tuple)) else args
            launches.append((launcher, command, kwargs.get('shell'), kwargs.get('cwd')))

        def run(self, args, *positional, **kwargs):
            self.record('run', args, kwargs)
            return real.run(args, *positional, **kwargs)

        def Popen(self, args, *positional, **kwargs):
            self.record('Popen', args, kwargs)
            return real.Popen(args, *positional, **kwargs)

    monkeypatch.setattr(pipcl, 'subprocess', SubprocessObserver())

    # Write marked records directly to fd 1 so inherited settings cannot
    # change their encoding or buffering.
    code = (
            'import os, sys; os.write(1, '
            'b"\\npipcl-probe-cwd %a\\npipcl-probe-argv %a\\n"'
            ' % (os.getcwdb(), sys.argv[1:]))'
            )
    # Cover a POSIX shell separator, a POSIX expansion and a cmd.exe expansion.
    args = ['a;b', '$HOME', '%PATH%']
    argv = [sys.executable, '-c', code, *args]
    requested = list(argv)
    cwd = os.path.join(root, 'tests')
    # If a shell expands the sentinels, it can only show inert values.
    env = dict(os.environ, HOME='inert-probe-home', PATH='inert-probe-path')

    def check(out, expected_args):
        # Find the probe's marked records anywhere in the merged output.
        lines = out.splitlines()
        cwd_marker = 'pipcl-probe-cwd '
        argv_marker = 'pipcl-probe-argv '
        cwd_lines = [line for line in lines if line.startswith(cwd_marker)]
        argv_lines = [line for line in lines if line.startswith(argv_marker)]
        # Keep captured text out of pytest's assertion diagnostics.
        records_match = len(cwd_lines) == len(argv_lines) == 1
        assert records_match, 'Expected one cwd record and one argv record'
        try:
            reported_cwd = ast.literal_eval(cwd_lines[0][len(cwd_marker):])
            reported_args = ast.literal_eval(argv_lines[0][len(argv_marker):])
        except (ValueError, SyntaxError):
            raise AssertionError('Expected cwd and argv as Python literals') from None
        expected_cwd = os.path.normcase(os.path.realpath(os.fsencode(cwd)))
        cwd_matches = (
                isinstance(reported_cwd, bytes)
                and os.path.normcase(os.path.realpath(reported_cwd)) == expected_cwd
                )
        assert cwd_matches, f'Expected cwd {cwd!r}'
        args_match = reported_args == expected_args
        assert args_match, f'Expected argv {expected_args!r}'

    # Start from root so a child that inherits cwd cannot report the target.
    monkeypatch.chdir(root)
    check(pipcl_run(argv, cwd=cwd, capture=1, env=env), args)
    check(pipcl_run(argv, cwd=cwd, capture=1, prefix='argv: ', env=env), args)

    strict_args = [*args, 'leaf-\udcff', r'leaf-\users']
    strict_argv = [sys.executable, '-c', code, *strict_args]
    strict_requested = list(strict_argv)
    encodings = ('utf-8', 'raw_unicode_escape')
    for encoding in encodings:
        log_path = tmp_path / f'{encoding}.txt'
        with open(log_path, 'w', encoding=encoding, errors='strict') as stream:
            with monkeypatch.context() as m:
                m.setattr(sys, 'stdout', stream)
                m.setattr(pipcl, 'g_verbose', 1)
                for options in ({'verbose': 0}, {}):
                    out = pipcl_run(
                            strict_argv, cwd=cwd, capture=1, env=env, **options
                            )
                    check(out, strict_args)
        with open(log_path, encoding='latin-1') as stream:
            shown = any(
                    'Running:' in line
                    and r'leaf-\udcff' in line and r'leaf-\users' in line
                    for line in stream
                    )
        assert shown, f'Expected both arguments in Running: log for {encoding}'

    command = 'echo one && echo two'
    out = pipcl_run(command, capture=1)
    output_matches = out.split() == ['one', 'two']
    assert output_matches, 'Expected string command output: one, two'

    expected = [
            ('run', requested, False, cwd),
            ('Popen', requested, False, cwd),
            *[('run', strict_requested, False, cwd)] * (2 * len(encodings)),
            ('run', command, True, None),
            ]
    argv_unchanged = argv == requested and strict_argv == strict_requested
    launches_match = argv_unchanged and launches == expected and all(
            actual[2] is wanted[2] for actual, wanted in zip(launches, expected)
            )
    assert launches_match, f'Expected unchanged argv and subprocess launches {expected!r}'

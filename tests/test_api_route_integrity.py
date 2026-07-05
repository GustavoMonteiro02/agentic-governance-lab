import ast
from pathlib import Path


def test_api_has_no_duplicate_method_path_routes():
    """Avoid route shadowing where an older endpoint silently hides a newer one."""
    source = Path("src/api.py").read_text(encoding="utf-8")
    module = ast.parse(source)
    seen = {}
    duplicates = []

    for node in module.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for decorator in node.decorator_list:
            if not isinstance(decorator, ast.Call):
                continue
            if not isinstance(decorator.func, ast.Attribute):
                continue
            if not isinstance(decorator.func.value, ast.Name):
                continue
            if decorator.func.value.id != "app":
                continue
            method = decorator.func.attr.lower()
            if method not in {"get", "post", "put", "patch", "delete"}:
                continue
            path = None
            if decorator.args and isinstance(decorator.args[0], ast.Constant):
                path = decorator.args[0].value
            key = (method, path)
            previous = seen.get(key)
            if previous:
                duplicates.append((key, previous, (node.name, node.lineno)))
            else:
                seen[key] = (node.name, node.lineno)

    assert duplicates == []

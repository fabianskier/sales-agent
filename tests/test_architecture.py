import ast
import sys
from pathlib import Path

import sales_agent.business

BUSINESS = Path(sales_agent.business.__file__).parent


def imported_modules(source: str) -> set[str]:
    modules: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            modules.add("." * node.level + (node.module or ""))
    return modules


def is_allowed(module: str) -> bool:
    package = module.split(".")[0]
    is_business = module == "sales_agent.business" or module.startswith("sales_agent.business.")
    return is_business or package == "psycopg" or package in sys.stdlib_module_names


def test_business_does_not_depend_on_the_agent() -> None:
    files = list(BUSINESS.rglob("*.py"))
    assert files

    forbidden = {
        f"{path.name} imports {module}"
        for path in files
        for module in imported_modules(path.read_text(encoding="utf-8"))
        if not is_allowed(module)
    }

    assert forbidden == set()


import ast
import re
from pathlib import Path


# ==========================================
# 1. PROJECT CONFIGURATION
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

REPOSITORIES_DIR = PROJECT_ROOT / "data" / "repositories"

IGNORED_DIRECTORIES = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
    "build",
    "dist"
}


# ==========================================
# 2. VALIDATE REPOSITORY
# ==========================================

def get_repository_path(repository_id):

    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,50}", repository_id):
        raise ValueError("Invalid repository ID.")

    repository_path = (
        REPOSITORIES_DIR / repository_id
    ).resolve()

    if not repository_path.is_relative_to(
        REPOSITORIES_DIR.resolve()
    ):
        raise ValueError("Invalid repository path.")

    if not repository_path.is_dir():
        raise FileNotFoundError(
            f"Repository '{repository_id}' was not found."
        )

    return repository_path


# ==========================================
# 3. FIND PYTHON FILES
# ==========================================

def get_python_files(repository_path):

    python_files = []

    for file_path in repository_path.rglob("*.py"):

        if any(
            directory in IGNORED_DIRECTORIES
            for directory in file_path.parts
        ):
            continue

        python_files.append(file_path)

    return python_files


# ==========================================
# 4. FIND SPECIFIC FUNCTION DEFINITIONS
# ==========================================

def find_function_definitions(
    tree,
    relative_path,
    function_name
):

    definitions = []

    for node in ast.walk(tree):

        if isinstance(
            node,
            (ast.FunctionDef, ast.AsyncFunctionDef)
        ):

            if node.name == function_name:

                definitions.append({
                    "function": node.name,
                    "file": relative_path,
                    "line": node.lineno,
                    "end_line": node.end_lineno
                })

    return definitions


# ==========================================
# 5. FIND FUNCTION IMPORTS
# ==========================================

def find_function_imports(
    tree,
    relative_path,
    function_name
):

    imports = []

    for node in ast.walk(tree):

        if isinstance(node, ast.ImportFrom):

            for alias in node.names:

                if alias.name == function_name:

                    imports.append({
                        "file": relative_path,
                        "line": node.lineno,
                        "imported_name": alias.name,
                        "used_name": alias.asname or alias.name,
                        "module": node.module or ""
                    })

    return imports


# ==========================================
# 6. FIND FUNCTION CALLS
# ==========================================

def find_function_calls(
    tree,
    relative_path,
    function_name,
    imported_names
):

    calls = []

    for node in ast.walk(tree):

        if not isinstance(node, ast.Call):
            continue

        called_name = None

        # Example:
        # ingest_documents_into_collection()

        if isinstance(node.func, ast.Name):

            called_name = node.func.id

        # Example:
        # module.ingest_documents_into_collection()

        elif isinstance(node.func, ast.Attribute):

            called_name = node.func.attr

        if called_name is None:
            continue

        if (
            called_name == function_name
            or called_name in imported_names
        ):

            calls.append({
                "file": relative_path,
                "line": node.lineno,
                "called_name": called_name
            })

    return calls


# ==========================================
# 7. ANALYZE THE REPOSITORY
# ==========================================

def analyze_function_relationships(
    repository_id,
    function_name,
    caller_file=None
):

    repository_path = get_repository_path(repository_id)

    python_files = get_python_files(repository_path)

    definitions = []
    imports = []
    calls = []
    parse_errors = []

    for file_path in python_files:

        relative_path = file_path.relative_to(
            repository_path
        ).as_posix()

        # Find definitions in every Python file.
        try:

            source_code = file_path.read_text(
                encoding="utf-8",
                errors="replace"
            )

            tree = ast.parse(source_code)

        except (SyntaxError, OSError) as error:

            parse_errors.append({
                "file": relative_path,
                "error": str(error)
            })

            continue

        definitions.extend(
            find_function_definitions(
                tree,
                relative_path,
                function_name
            )
        )

        # If caller_file is provided, inspect imports
        # and calls only in that file.

        if caller_file:

            normalized_caller = caller_file.replace("\\", "/")

            if relative_path != normalized_caller:
                continue

        file_imports = find_function_imports(
            tree,
            relative_path,
            function_name
        )

        imports.extend(file_imports)

        imported_names = {
            item["used_name"]
            for item in file_imports
        }

        file_calls = find_function_calls(
            tree,
            relative_path,
            function_name,
            imported_names
        )

        calls.extend(file_calls)

    # Remove duplicate calls.

    unique_calls = []
    seen_calls = set()

    for call in calls:

        key = (
            call["file"],
            call["line"],
            call["called_name"]
        )

        if key not in seen_calls:

            seen_calls.add(key)
            unique_calls.append(call)

    return {
        "repository": repository_id,
        "function": function_name,
        "definitions": definitions,
        "imports": imports,
        "calls": unique_calls,
        "parse_errors": parse_errors
    }


# ==========================================
# 8. DISPLAY RESULTS
# ==========================================

def display_results(results):

    print("\n========== CODE RELATIONSHIP ANALYSIS ==========")

    print(f"\nRepository: {results['repository']}")
    print(f"Function: {results['function']}")

    # Function definitions

    print("\n1. FUNCTION DEFINITIONS")

    if results["definitions"]:

        for item in results["definitions"]:

            print(
                f"\n   Function: {item['function']}"
                f"\n   File: {item['file']}"
                f"\n   Lines: {item['line']} - {item['end_line']}"
            )

    else:

        print("   No matching function definition found.")

    # Function imports

    print("\n2. FUNCTION IMPORTS")

    if results["imports"]:

        for item in results["imports"]:

            print(
                f"\n   File: {item['file']}"
                f"\n   Line: {item['line']}"
                f"\n   Import: {item['module']}.{item['imported_name']}"
                f"\n   Used name: {item['used_name']}"
            )

    else:

        print("   No matching imports found.")

    # Function calls

    print("\n3. FUNCTION CALLS")

    if results["calls"]:

        for item in results["calls"]:

            print(
                f"\n   File: {item['file']}"
                f"\n   Line: {item['line']}"
                f"\n   Called name: {item['called_name']}"
            )

    else:

        print("   No matching function calls found.")

    # Parsing errors

    print("\n4. FILES THAT COULD NOT BE ANALYZED")

    if results["parse_errors"]:

        for item in results["parse_errors"]:

            print(
                f"   {item['file']}: {item['error']}"
            )

    else:

        print("   No parsing errors.")

    print("\n========== ANALYSIS COMPLETE ==========")


# ==========================================
# 9. MAIN PROGRAM
# ==========================================

if __name__ == "__main__":

    print("\nCODE RELATIONSHIP ANALYZER")

    repository_id = input(
        "\nEnter repository name: "
    ).strip()

    function_name = input(
        "Enter function name: "
    ).strip()

    caller_file = input(
        "Enter caller file (optional, e.g. src/api.py): "
    ).strip()

    if not function_name:

        print("\nFunction name cannot be empty.")

    else:

        try:

            results = analyze_function_relationships(
                repository_id,
                function_name,
                caller_file or None
            )

            display_results(results)

        except (ValueError, FileNotFoundError) as error:

            print(f"\nError: {error}")

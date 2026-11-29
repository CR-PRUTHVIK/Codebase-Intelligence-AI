
import os
import re
import shutil
from pathlib import Path
from urllib.parse import urlparse

from git import Repo, GitCommandError


# ==========================================
# 1. PROJECT CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parents[2]

REPOSITORY_DIR = BASE_DIR / "data" / "repositories"


# ==========================================
# 2. SUPPORTED FILE EXTENSIONS
# ==========================================

SUPPORTED_EXTENSIONS = {
    ".py", ".js", ".jsx", ".ts", ".tsx",
    ".html", ".css",
    ".java", ".c", ".cpp", ".h", ".hpp",
    ".go", ".php", ".rb",
    ".md", ".json", ".yaml", ".yml",
    ".toml", ".sql", ".sh", ".bat"
}


# ==========================================
# 3. IGNORED DIRECTORIES AND FILES
# ==========================================

IGNORED_DIRECTORIES = {
    ".git",
    "venv",
    ".venv",
    "__pycache__",
    "node_modules",
    ".idea",
    ".vscode",
    "dist",
    "build",
    ".next",
    "coverage"
}


IGNORED_FILES = {
    ".env",
    ".env.local",
    ".env.production",
    "id_rsa",
    "id_ed25519"
}


MAX_FILE_SIZE = 1024 * 1024


# ==========================================
# 4. VALIDATE GITHUB URL
# ==========================================

def validate_github_url(repo_url: str) -> bool:

    """Validate an HTTPS GitHub repository URL."""

    try:

        parsed_url = urlparse(repo_url)

        if parsed_url.scheme != "https":
            return False

        if parsed_url.hostname != "github.com":
            return False

        parts = parsed_url.path.strip("/").split("/")

        if len(parts) != 2:
            return False

        if not all(parts):
            return False

        if any(
            part in {".", ".."} or "\\" in part
            for part in parts
        ):
            return False

        if not all(
            re.fullmatch(r"[A-Za-z0-9_.-]+", part)
            for part in parts
        ):
            return False

        if parts[0].startswith("."):
            return False

        if parts[1].startswith("."):
            return False

        return True

    except Exception:

        return False


# ==========================================
# 5. GET REPOSITORY NAME
# ==========================================

def get_repository_name(repo_url: str) -> str:

    """Extract a safe repository name from GitHub URL."""

    parsed_url = urlparse(repo_url)

    repo_name = parsed_url.path.strip("/").split("/")[-1]

    if repo_name.endswith(".git"):

        repo_name = repo_name[:-4]

    return repo_name


# ==========================================
# 6. CLONE OR REUSE REPOSITORY
# ==========================================

def clone_repository(repo_url: str) -> Path:

    """
    Clone a repository if it does not exist.

    Reuse the existing repository if it has
    already been downloaded.
    """

    if not validate_github_url(repo_url):

        raise ValueError(
            "Invalid GitHub URL. Use an HTTPS GitHub repository URL."
        )

    repo_name = get_repository_name(repo_url)

    REPOSITORY_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    destination = REPOSITORY_DIR / repo_name

    # Check whether repository already exists
    if destination.exists():

        try:

            Repo(
                str(destination)
            )

            print(
                f"\nRepository already exists: {repo_name}"
            )

            print(
                "Reusing existing repository..."
            )

            return destination

        except Exception:

            raise RuntimeError(
                "A folder with this repository name already exists "
                "but it is not a valid Git repository. "
                "Please inspect or remove that folder."
            )

    # Clone new repository
    print(
        f"\nCloning repository: {repo_name}"
    )

    try:

        Repo.clone_from(
            repo_url,
            str(destination),
            depth=1
        )

        print(
            "Repository cloned successfully!"
        )

        return destination

    except GitCommandError as error:

        if destination.exists():

            shutil.rmtree(destination)

        raise RuntimeError(
            f"Unable to clone repository: {error}"
        ) from error


# ==========================================
# 7. EXTRACT SOURCE FILES
# ==========================================

def extract_source_files(repo_path: Path) -> list:

    """Extract supported source-code files."""

    extracted_files = []

    print(
        "\nExtracting source-code files..."
    )

    for root, directories, files in os.walk(repo_path):

        # Ignore unnecessary directories
        directories[:] = [

            directory

            for directory in directories

            if directory not in IGNORED_DIRECTORIES

        ]

        for filename in files:

            file_path = Path(root) / filename

            # Ignore sensitive files
            if filename.lower() in IGNORED_FILES:
                continue

            # Ignore unsupported file extensions
            if file_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
                continue

            try:

                # Check file size
                if file_path.stat().st_size > MAX_FILE_SIZE:
                    continue

                # Read source code
                content = file_path.read_text(
                    encoding="utf-8",
                    errors="ignore"
                )

                if not content.strip():
                    continue

                # Store relative file path and content
                extracted_files.append({

                    "file_path": str(
                        file_path.relative_to(repo_path)
                    ),

                    "content": content

                })

            except (OSError, ValueError) as error:

                print(
                    f"Skipping {filename}: {error}"
                )

    print(
        f"Total files extracted: {len(extracted_files)}"
    )

    return extracted_files


# ==========================================
# 8. LOAD REPOSITORY
# ==========================================

def load_repository(repo_url: str) -> dict:

    """
    Clone or reuse a GitHub repository,
    then extract its source files.
    """

    # Step 1: Clone or reuse repository
    repo_path = clone_repository(repo_url)

    # Step 2: Extract source files
    extracted_files = extract_source_files(
        repo_path
    )

    if not extracted_files:

        raise ValueError(
            "No supported source-code files were found."
        )

    # Step 3: Return repository information
    return {

        "repository_path": str(repo_path),

        "total_files": len(extracted_files),

        "files": extracted_files

    }


# ==========================================
# 9. TEST REPOSITORY LOADER
# ==========================================

if __name__ == "__main__":

    print(
        "\n========== REPOSITORY LOADER =========="
    )

    github_url = input(
        "\nEnter GitHub repository URL: "
    ).strip()

    try:

        result = load_repository(
            github_url
        )

        print(
            "\n========== REPOSITORY SUMMARY =========="
        )

        print(
            "Repository:",
            result["repository_path"]
        )

        print(
            "Total files:",
            result["total_files"]
        )

        print(
            "\nExtracted files:"
        )

        for file in result["files"]:

            print(
                "-",
                file["file_path"]
            )

        print(
            "\nRepository loading completed successfully!"
        )

    except Exception as error:

        print(
            "\nError:",
            error
        )

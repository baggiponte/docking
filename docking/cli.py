"""CLI for building Docker images."""

import importlib.util
import sys
from pathlib import Path
from typing import NoReturn


def load_image_from_path(file_path: str, variable_name: str):
    """Load an Image instance from a Python file.

    Args:
        file_path: Path to the Python file
        variable_name: Name of the variable containing the Image

    Returns:
        The Image instance

    Raises:
        RuntimeError: If the file or variable cannot be loaded
    """
    path = Path(file_path)

    if not path.exists():
        raise RuntimeError(f"File not found: {file_path}")

    if not path.is_file():
        raise RuntimeError(f"Not a file: {file_path}")

    # Load the module dynamically
    spec = importlib.util.spec_from_file_location("__docking_user_module__", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Failed to load module from {file_path}")

    module = importlib.util.module_from_spec(spec)
    sys.modules["__docking_user_module__"] = module

    try:
        spec.loader.exec_module(module)
    except Exception as e:
        raise RuntimeError(f"Failed to execute module: {e}")

    # Get the variable
    if not hasattr(module, variable_name):
        raise RuntimeError(
            f"Variable '{variable_name}' not found in {file_path}. "
            f"Available: {', '.join(n for n in dir(module) if not n.startswith('_'))}"
        )

    image = getattr(module, variable_name)

    # Verify it's an Image instance
    from docking.image import Image

    if not isinstance(image, Image):
        raise RuntimeError(
            f"Variable '{variable_name}' is not an Image instance (got {type(image).__name__})"
        )

    return image


def build_command(target: str) -> None:
    """Build a Docker image from a Python file.

    Args:
        target: Target in format "path/to/file.py:variable_name"
    """
    if ":" not in target:
        print(f"Error: Invalid target format '{target}'", file=sys.stderr)
        print("Expected format: path/to/file.py:variable_name", file=sys.stderr)
        sys.exit(1)

    file_path, variable_name = target.rsplit(":", 1)

    try:
        image = load_image_from_path(file_path, variable_name)
        print(f"Building image from {file_path}:{variable_name}")
        print(f"Dockerfile:\n{'-' * 60}")
        print(image.to_dockerfile())
        print(f"{'-' * 60}\n")

        # Get the context directory (directory containing the file)
        context = str(Path(file_path).parent.resolve())
        tag = image.build(context=context)
        print(f"\nSuccessfully built and tagged: {tag}")

    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        import traceback

        traceback.print_exc()
        sys.exit(1)


def main() -> NoReturn:
    """Main CLI entrypoint."""
    if len(sys.argv) < 2:
        print("Usage: docking <command> [args]", file=sys.stderr)
        print("\nCommands:", file=sys.stderr)
        print("  build <file.py:variable>  Build a Docker image", file=sys.stderr)
        sys.exit(1)

    command = sys.argv[1]

    if command == "build":
        if len(sys.argv) < 3:
            print("Usage: docking build <file.py:variable>", file=sys.stderr)
            sys.exit(1)
        build_command(sys.argv[2])
    else:
        print(f"Unknown command: {command}", file=sys.stderr)
        print("Available commands: build", file=sys.stderr)
        sys.exit(1)

    sys.exit(0)


if __name__ == "__main__":
    main()

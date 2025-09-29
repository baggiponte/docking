# Docking

A fluent API for building Docker images with Python.

Inspired by [modal](https://modal.com/docs/guide) and [beam](https://docs.beam.cloud/v2/getting-started/introduction)

## Installation

```bash
uv add git@github.com:baggiponte/docking
```

## Usage

Create a Python file defining your image:

```python
from docking import Image

image = (
    Image(base="python:3.13-slim")
    .apt_install("git")
    .pip_install("numpy", "pandas")
    .env({"MY_VAR": "value"})
    .run_commands("echo 'setup complete'")
    .with_tag("my-image:latest")
)
```

Build it:

```bash
docking build example.py:image
```

Run it:

```bash
docker run my-image:latest
```

## Contributing

Contributions are welcome!

```bash
gh repo fork --clone -- baggiponte/docking

uv sync
```

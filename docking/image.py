"""Image builder with chainable API."""

from __future__ import annotations

from io import BytesIO

import docker


class Image:
    """Docker image builder with a chainable API."""

    def __init__(self, base: str):
        """Initialize an image with a base image.

        Args:
            base: Base image name (e.g., "python:3.13-slim", "ubuntu:22.04")
        """
        self._base = base
        self._instructions: list[str] = []
        self._env_vars: dict[str, str] = {}
        self._tag: str | None = None

    def apt_install(self, *packages: str) -> Image:
        """Install apt packages.

        Args:
            *packages: Package names to install
        """
        package_list = " ".join(packages)
        self._instructions.append(
            f"RUN apt-get update && apt-get install -y {package_list} && rm -rf /var/lib/apt/lists/*"
        )
        return self

    def pip_install(self, *packages: str) -> Image:
        """Install pip packages.

        Args:
            *packages: Package specifications (e.g., "torch<3", "numpy>=1.20")
        """
        package_list = " ".join(packages)
        self._instructions.append(f"RUN pip install --no-cache-dir {package_list}")
        return self

    def uv_pip_install(self, *packages: str) -> Image:
        """Install pip packages using uv.

        Args:
            *packages: Package specifications (e.g., "torch<3", "numpy>=1.20")
        """
        # Ensure uv is installed first
        if not any("uv" in inst for inst in self._instructions):
            self._instructions.append("RUN pip install --no-cache-dir uv")

        package_list = " ".join(packages)
        self._instructions.append(f"RUN uv pip install --system {package_list}")
        return self

    def env(self, env_vars: dict[str, str]) -> Image:
        """Set environment variables.

        Args:
            env_vars: Dictionary of environment variable key-value pairs
        """
        self._env_vars.update(env_vars)
        return self

    def run_commands(self, *commands: str) -> Image:
        """Run arbitrary shell commands.

        Args:
            *commands: Shell commands to execute
        """
        for command in commands:
            self._instructions.append(f"RUN {command}")
        return self

    def copy(self, source: str, dest: str) -> Image:
        """Copy files into the image.

        Args:
            source: Source path (relative to build context)
            dest: Destination path in the image
        """
        self._instructions.append(f"COPY {source} {dest}")
        return self

    def workdir(self, path: str) -> Image:
        """Set the working directory.

        Args:
            path: Working directory path
        """
        self._instructions.append(f"WORKDIR {path}")
        return self

    def with_tag(self, tag: str) -> Image:
        """Set the tag for the built image.

        Args:
            tag: Image tag (e.g., "my-image:latest", "my-image:v1.0")
        """
        self._tag = tag
        return self

    def to_dockerfile(self) -> str:
        """Generate Dockerfile content as a string.

        Returns:
            Dockerfile content
        """
        lines = [f"FROM {self._base}", ""]

        # Add environment variables
        if self._env_vars:
            for key, value in self._env_vars.items():
                lines.append(f"ENV {key}={value}")
            lines.append("")

        # Add instructions
        lines.extend(self._instructions)

        return "\n".join(lines)

    def build(self, context: str = ".", quiet: bool = False) -> str:
        """Build the Docker image using the Docker SDK.

        Args:
            context: Build context path
            quiet: If True, suppress build output

        Returns:
            The image ID or tag of the built image

        Raises:
            RuntimeError: If no tag is set or build fails
        """
        if not self._tag:
            raise RuntimeError("Image tag not set. Use .with_tag() to set a tag.")

        client = docker.from_env()

        # Generate Dockerfile content
        dockerfile_content = self.to_dockerfile()
        dockerfile_fileobj = BytesIO(dockerfile_content.encode("utf-8"))

        try:
            # Build the image
            _, build_logs = client.images.build(
                fileobj=dockerfile_fileobj,
                tag=self._tag,
                path=context,
                rm=True,
                decode=True,
            )

            # Print build logs unless quiet
            if not quiet:
                for log in build_logs:
                    if "stream" in log:
                        print(log["stream"], end="")
                    elif "error" in log:
                        print(f"ERROR: {log['error']}")

            return self._tag

        except docker.errors.BuildError as e:
            raise RuntimeError(f"Build failed: {e}")
        except Exception as e:
            raise RuntimeError(f"Unexpected error during build: {e}")

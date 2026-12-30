import subprocess
from pathlib import Path

from loguru import logger


class KubectlError(Exception):
    def __init__(self, message: str, stderr: str = "", returncode: int | None = None):
        super().__init__(message)
        self.stderr = stderr
        self.returncode = returncode


def run_kubectl(args: list[str], kubeconfig_path: str = "") -> str:
    command = ["kubectl"]
    if kubeconfig_path:
        path = Path(kubeconfig_path).expanduser()
        if not path.is_file():
            raise KubectlError("Kubeconfig file was not found.")
        command.extend(["--kubeconfig", str(path)])
    command.extend(args)

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=True,
            shell=False,
        )
        return result.stdout
    except FileNotFoundError as exc:
        raise KubectlError("kubectl executable was not found.") from exc
    except subprocess.CalledProcessError as exc:
        logger.warning("kubectl failed with exit code {}", exc.returncode)
        raise KubectlError("kubectl command failed.", exc.stderr or "", exc.returncode) from exc

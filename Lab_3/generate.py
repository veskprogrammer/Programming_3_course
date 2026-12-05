"""Генерирует Python-модули из всех контрактов лабораторной."""
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def generate(directory: Path, proto_root: Path) -> None:
    contracts = sorted(str(path) for path in proto_root.rglob("*.proto"))
    subprocess.run(
        [
            sys.executable, "-m", "grpc_tools.protoc", f"-I{proto_root}",
            "--python_out=.", "--pyi_out=.", "--grpc_python_out=.", *contracts,
        ],
        cwd=directory,
        check=True,
    )
    print(f"{directory.relative_to(ROOT)}: сгенерировано контрактов - {len(contracts)}")


def main() -> None:
    generate(ROOT, ROOT / "protos")
    generate(ROOT / "greeter_initial", ROOT / "greeter_initial")
    microservices = ROOT / "microservices"
    generate(microservices / "recommendations", microservices / "protos")
    generate(microservices / "marketplace", microservices / "protos")


if __name__ == "__main__":
    main()

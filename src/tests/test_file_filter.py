import pytest

from pr_review_mcp.file_filter import skip_reason


@pytest.mark.parametrize(
    ("path", "motivo"),
    [
        ("package-lock.json", "lockfile"),
        ("web/yarn.lock", "lockfile"),
        ("uv.lock", "lockfile"),
        ("pubspec.lock", "lockfile"),
        ("Pipfile.lock", "lockfile"),
        ("logo.png", "binário"),
        ("assets/LOGO.PNG", "binário"),
        ("docs/manual.pdf", "binário"),
        ("static/app.min.js", "gerado"),
        ("static/app.js.map", "gerado"),
        ("lib/models/user.g.dart", "gerado"),
        ("lib/models/user.freezed.dart", "gerado"),
        ("tests/__snapshots__/app.test.js.snap", "gerado"),
        ("web/node_modules/lib/index.js", "dependências"),
        ("dist/bundle.js", "dependências"),
    ],
)
def test_ignora_o_que_nao_precisa_de_revisao(path, motivo):
    assert motivo in skip_reason(path)


@pytest.mark.parametrize(
    "path",
    [
        "src/main/java/br/com/App.java",
        "lib/main.dart",
        "src/pr_review_mcp/server.py",
        "src/distribution/app.py",  # "dist" só vale como pasta inteira
        "src/vendors/pagamento.py",
        "docs/package-lock.md",
        "src/block.ts",
        "README.md",
        "pyproject.toml",
    ],
)
def test_nao_ignora_codigo_de_verdade(path):
    assert skip_reason(path) is None

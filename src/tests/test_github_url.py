import pytest

from pr_review_mcp.github_url import PullRequestRef, parse_pr_url

ESPERADO = PullRequestRef("NexaGS", "fe-nexa-app", 17)


def test_link_simples():
    assert parse_pr_url("https://github.com/NexaGS/fe-nexa-app/pull/17") == ESPERADO


@pytest.mark.parametrize(
    "url",
    [
        "http://github.com/NexaGS/fe-nexa-app/pull/17",
        "https://GitHub.com/NexaGS/fe-nexa-app/pull/17",
        "https://github.com/NexaGS/fe-nexa-app/pull/17/",
        "https://github.com/NexaGS/fe-nexa-app/pull/17/files",
        "https://github.com/NexaGS/fe-nexa-app/pull/17/commits/abc123",
        "https://github.com/NexaGS/fe-nexa-app/pull/17?diff=split",
        "https://github.com/NexaGS/fe-nexa-app/pull/17#issuecomment-1",
        "  https://github.com/NexaGS/fe-nexa-app/pull/17  ",
    ],
)
def test_variacoes_do_mesmo_link(url):
    assert parse_pr_url(url) == ESPERADO


def test_dono_e_repo_preservam_maiusculas_e_hifen():
    ref = parse_pr_url("https://github.com/Dev-Renan/Meu_Repo.v2/pull/3")
    assert (ref.owner, ref.repo, ref.number) == ("Dev-Renan", "Meu_Repo.v2", 3)


def test_resultado_e_imutavel():
    with pytest.raises(AttributeError):
        parse_pr_url("https://github.com/a/b/pull/1").number = 2


@pytest.mark.parametrize(
    ("url", "trecho_da_mensagem"),
    [
        ("", "vazia"),
        ("   ", "vazia"),
        ("não é link", "Esquema"),
        ("ftp://github.com/a/b/pull/1", "Esquema"),
        ("https://gitlab.com/a/b/pull/1", "Domínio"),
        ("https://github.com.evil.com/a/b/pull/1", "Domínio"),
        ("https://github.com/a/b", "Formato"),
        ("https://github.com/a/b/issues/1", "Formato"),
        ("https://github.com/a/b/pull/abc", "Número"),
        ("https://github.com/a/b/pull/-1", "Número"),
        ("https://github.com/a/b/pull/²", "Número"),
    ],
)
def test_links_invalidos_explicam_o_motivo(url, trecho_da_mensagem):
    with pytest.raises(ValueError, match=trecho_da_mensagem):
        parse_pr_url(url)

from app.utils.url_safety import is_safe_external_url


def test_rejects_localhost_and_private_ip():
    assert is_safe_external_url("http://localhost/x") is False
    assert is_safe_external_url("http://127.0.0.1/x") is False
    assert is_safe_external_url("http://192.168.1.1/x") is False
    assert is_safe_external_url("http://169.254.169.254/latest") is False
    assert is_safe_external_url("ftp://example.com/x") is False


def test_accepts_https_public_host():
    assert is_safe_external_url("https://api.github.com/search/repositories") is True
    assert is_safe_external_url("https://export.arxiv.org/api/query") is True

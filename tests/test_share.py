import datetime as dt

from spectrum.share import TunnelProxyFix, seconds_until_end_of_day


def _run(remote_addr, header):
    seen = {}

    def inner(environ, start_response):
        seen["ip"] = environ["REMOTE_ADDR"]
        return []

    env = {"REMOTE_ADDR": remote_addr}
    if header:
        env["HTTP_CF_CONNECTING_IP"] = header
    TunnelProxyFix(inner)(env, None)
    return seen["ip"]


def test_visitor_ip_taken_from_tunnel_header_when_connection_is_local():
    assert _run("127.0.0.1", "203.0.113.9") == "203.0.113.9"


def test_header_is_ignored_for_non_local_connections():
    assert _run("198.51.100.4", "203.0.113.9") == "198.51.100.4"


def test_no_header_keeps_address():
    assert _run("127.0.0.1", None) == "127.0.0.1"


def test_switch_off_time_is_end_of_today():
    assert seconds_until_end_of_day(dt.datetime(2026, 11, 21, 23, 0, 0)) == 3600
    assert seconds_until_end_of_day(dt.datetime(2026, 11, 21, 0, 0, 0)) == 86400


def test_https_scheme_kept_only_for_local_tunnel_connections():
    for addr, expected in (("127.0.0.1", "https"), ("198.51.100.4", "http")):
        env = {"REMOTE_ADDR": addr, "HTTP_X_FORWARDED_PROTO": "https", "wsgi.url_scheme": "http"}
        TunnelProxyFix(lambda environ, start_response: [])(env, None)
        assert env["wsgi.url_scheme"] == expected


def test_ngrok_uses_the_last_forwarded_address_and_ignores_the_cloudflare_header():
    env = {"REMOTE_ADDR": "127.0.0.1", "HTTP_X_FORWARDED_FOR": "192.0.2.1, 203.0.113.9", "HTTP_CF_CONNECTING_IP": "192.0.2.2"}
    TunnelProxyFix(lambda environ, start_response: [], ngrok=True)(env, None)
    assert env["REMOTE_ADDR"] == "203.0.113.9"

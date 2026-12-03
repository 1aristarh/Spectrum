"""`flask share`: put the local site on a temporary public https address, and switch it off again the same day.

The site keeps running on this PC. A Cloudflare quick tunnel (`cloudflared`, free, no account) forwards a random
*.trycloudflare.com address to it. The address dies when the command stops: Ctrl+C, or automatically at the end of
today (or after --hours). Nothing is deployed anywhere, so there is nothing to clean up.
"""
import datetime as dt
import ipaddress
import os
import re
import shutil
import subprocess
import threading
import time
import webbrowser

import click
from werkzeug.serving import run_simple

URL_RE = re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com")
NGROK_URL_RE = re.compile(r"url=(https://[a-z0-9.-]+)")
WEAK_SECRETS = {"change-me", "change-me-too", "dev", "dev-salt", ""}


def seconds_until_end_of_day(now=None):
    now = now or dt.datetime.now()
    midnight = (now + dt.timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    return (midnight - now).total_seconds()


class TunnelProxyFix:
    """Behind a tunnel every request arrives from 127.0.0.1, with the visitor's address in a header: Cloudflare sets
    CF-Connecting-IP, ngrok appends it to X-Forwarded-For. Only the header of the tunnel in use is read (a visitor can
    forge the other one), and only when the connection itself is local."""

    def __init__(self, wsgi_app, ngrok=False):
        self.wsgi_app = wsgi_app
        self.ngrok = ngrok

    def __call__(self, environ, start_response):
        try:
            local = ipaddress.ip_address(environ.get("REMOTE_ADDR", "")).is_loopback
        except ValueError:
            local = False
        if local:
            if self.ngrok:
                real = environ.get("HTTP_X_FORWARDED_FOR", "").split(",")[-1].strip()
            else:
                real = environ.get("HTTP_CF_CONNECTING_IP", "").strip()
            if real:
                environ["REMOTE_ADDR"] = real
            if environ.get("HTTP_X_FORWARDED_PROTO") == "https":
                environ["wsgi.url_scheme"] = "https"
        return self.wsgi_app(environ, start_response)


def find_ngrok():
    exe = shutil.which("ngrok")
    if exe:
        return exe
    base = os.environ.get("LOCALAPPDATA", "")
    for folder in (("Microsoft", "WindowsApps"), ("Microsoft", "WinGet", "Links")):
        cand = os.path.join(base, *folder, "ngrok.exe")
        if os.path.exists(cand):
            return cand
    return None


def find_cloudflared():
    exe = shutil.which("cloudflared")
    if exe:
        return exe
    for base in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)")):
        if base:
            cand = os.path.join(base, "cloudflared", "cloudflared.exe")
            if os.path.exists(cand):
                return cand
    return None


def wait_for_dns(host, tries=60, pause=3):
    """Ask 1.1.1.1 directly until the name exists, so Windows never caches a "not found" answer for it."""
    for _ in range(tries):
        try:
            out = subprocess.run(["nslookup", host, "1.1.1.1"], capture_output=True, text=True, timeout=15).stdout
        except (OSError, subprocess.TimeoutExpired):
            out = ""
        if host in out:
            return True
        time.sleep(pause)
    return False


def announce(url, delay=8):
    """Copy the public address to the clipboard and open it once its name exists in DNS."""
    clip = shutil.which("clip")
    if clip:
        subprocess.run([clip], input=url, text=True)
    click.echo("  Address copied to the clipboard.")
    click.echo(f"  Google redirect URI: {url}/auth/google/callback")
    click.echo("  Waiting for the address to become reachable (can take a few minutes)...")
    if not wait_for_dns(url.removeprefix("https://")):
        click.secho("  The address still does not exist. Close this window and start again.", fg="red")
        return
    time.sleep(delay)
    click.secho("  Ready. Opening the browser.", fg="green")
    webbrowser.open(url)


def register(app):
    @app.cli.command("share")
    @click.option("--ngrok", is_flag=True, help="Use ngrok (same address every run) instead of Cloudflare.")
    @click.option("--open", "open_browser", is_flag=True, help="Copy the address and open it in the browser.")
    @click.option("--port", default=5000, show_default=True, help="Local port to serve on.")
    @click.option("--hours", type=float, default=None, help="Switch off after this many hours (default: end of today).")
    def share(port, hours, open_browser, ngrok):
        """Turn the public address ON. Stops at the end of today, after --hours, or on Ctrl+C."""
        exe = find_ngrok() if ngrok else find_cloudflared()
        if not exe and ngrok:
            raise click.ClickException("ngrok is not installed. Run:  winget install Ngrok.Ngrok")
        if not exe:
            raise click.ClickException("cloudflared is not installed. Run:  winget install Cloudflare.cloudflared  (then open a new terminal)")
        if app.config["SECRET_KEY"] in WEAK_SECRETS or app.config["IP_HASH_SALT"] in WEAK_SECRETS:
            raise click.ClickException("Set SECRET_KEY and IP_HASH_SALT in .env to long random strings before going public.")

        limit = hours * 3600 if hours else seconds_until_end_of_day()
        off_at = dt.datetime.now() + dt.timedelta(seconds=limit)
        app.config["SESSION_COOKIE_SECURE"] = True
        app.wsgi_app = TunnelProxyFix(app.wsgi_app, ngrok=ngrok)

        if ngrok:
            command = [exe, "http", str(port), "--log", "stdout", "--log-format", "logfmt"]
        else:
            command = [exe, "tunnel", "--url", f"http://127.0.0.1:{port}", "--no-autoupdate"]
        tunnel = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                  encoding="utf-8", errors="replace")

        def watch_tunnel():
            os.makedirs(app.instance_path, exist_ok=True)
            log = open(os.path.join(app.instance_path, "tunnel.log"), "w", encoding="utf-8", buffering=1)
            found = False
            for line in tunnel.stdout:
                log.write(line)
                m = (NGROK_URL_RE if ngrok else URL_RE).search(line)
                if m and not found:
                    found = True
                    url = m.group(1) if ngrok else m.group(0)
                    click.echo()
                    click.secho(f"  Spectrum is PUBLIC at {url}", fg="green", bold=True)
                    click.echo(f"  It switches off automatically at {off_at:%H:%M} ({limit / 3600:.1f} h from now). Ctrl+C switches it off now.")
                    click.echo()
                    if open_browser:
                        announce(url)
                elif ngrok and ("ERR_NGROK" in line or "lvl=eror" in line or "lvl=crit" in line):
                    click.secho("  ngrok: " + line.strip(), fg="red")
            click.secho("  The tunnel stopped: the public address is not working. See instance/tunnel.log.", fg="red")

        def switch_off_later():
            time.sleep(limit)
            click.secho("\nTime is up: switching the public address OFF.", fg="yellow", bold=True)
            tunnel.terminate()
            os._exit(0)

        threading.Thread(target=watch_tunnel, daemon=True).start()
        threading.Thread(target=switch_off_later, daemon=True).start()
        try:
            run_simple("127.0.0.1", port, app, threaded=True)
        finally:
            tunnel.terminate()
            click.secho("Public address is OFF.", fg="yellow")

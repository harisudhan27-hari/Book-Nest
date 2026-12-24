"""Launch an independent local Windows copy of BookNest using MySQL Server 8."""
import json
import os
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import sys
import time
import webbrowser
from threading import Timer

import MySQLdb


ROOT = Path(__file__).resolve().parent
LOCAL = ROOT / ".local"
DATABASE = LOCAL / "mysql"
CONFIG = LOCAL / "settings.json"
LOG = LOCAL / "mysql.log"
HOST = "127.0.0.1"


def mysql_binary():
    folder = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "MySQL"
    candidates = [os.getenv("BOOKNEST_MYSQLD"), *sorted(folder.glob("MySQL Server 8*/bin/mysqld.exe"), reverse=True),
                  shutil.which("mysqld.exe")]
    for exe in candidates:
        if exe and Path(exe).is_file():
            return str(Path(exe).resolve())
    sys.exit("Install MySQL Server 8.x or set BOOKNEST_MYSQLD to the full path of mysqld.exe.")


def free_port(first):
    for port in range(first, first + 100):
        with socket.socket() as sock:
            try:
                sock.bind((HOST, port))
            except OSError:
                continue
            return port
    raise RuntimeError("No local port available.")


def prepare(command):
    if CONFIG.exists():
        if not (DATABASE / "booknest").is_dir():
            sys.exit("The local database folder is missing. Restore the complete .local folder.")
        return json.loads(CONFIG.read_text(encoding="utf-8"))
    if DATABASE.exists():
        sys.exit("Found an incomplete local installation. See .local/mysql.log before trying again.")
    print("Creating a separate MySQL database for this copy of BookNest ...", flush=True)
    config = {name: secrets.token_hex(36) for name in ("root", "app", "key")}
    sql = LOCAL / "first-run.sql"
    sql.write_text(
        f"ALTER USER 'root'@'localhost' IDENTIFIED BY '{config['root']}';\n"
        "CREATE DATABASE booknest CHARACTER SET utf8mb4;\n"
        f"CREATE USER 'nest'@'127.0.0.1' IDENTIFIED BY '{config['app']}';\n"
        "GRANT ALL ON booknest.* TO 'nest'@'127.0.0.1';\n"
        "GRANT ALL ON test_booknest.* TO 'nest'@'127.0.0.1';\n",
        encoding="ascii",
    )
    try:
        with LOG.open("ab") as log:
            subprocess.run([*command, "--initialize-insecure", f"--init-file={sql}"],
                           check=True, stdout=log, stderr=log)
        if not (DATABASE / "booknest").is_dir():
            sys.exit("MySQL initialization failed. See .local/mysql.log.")
        CONFIG.write_text(json.dumps(config), encoding="utf-8")
    finally:
        sql.unlink(missing_ok=True)
    return config


def start_db(command, port, config):
    with LOG.open("ab") as log:
        process = subprocess.Popen(
            [*command, f"--bind-address={HOST}", "--mysqlx=OFF", f"--port={port}"],
            stdout=log, stderr=log, creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
        )
    for _ in range(120):
        if process.poll() is not None:
            sys.exit("MySQL could not start. Close other copies of this launcher and see .local/mysql.log.")
        try:
            connection = MySQLdb.connect(host=HOST, port=port, user="nest",
                                         passwd=config["app"], db="booknest", connect_timeout=2)
            connection.close()
            return process
        except MySQLdb.OperationalError:
            time.sleep(0.5)
    sys.exit("MySQL is taking too long to start. See .local/mysql.log.")


def run_site(config, db_port):
    os.environ.update(DJANGO_SECRET_KEY=config["key"], MYSQL_USER="nest",
                      MYSQL_PASSWORD=config["app"], MYSQL_PORT=str(db_port),
                      DJANGO_SETTINGS_MODULE="nest.settings", DEBUG="1")
    import django
    from django.conf import settings
    from django.core.management import call_command
    settings.SESSION_COOKIE_NAME = "booknest_local_" + config["key"][:10]
    django.setup()
    from django.contrib.auth import get_user_model
    from bookings.models import Service

    call_command("migrate", interactive=False, verbosity=0)
    marker = LOCAL / "initialized"
    if not marker.exists():
        if not Service.objects.exists():
            call_command("loaddata", "sample.json")
        marker.touch()
    if "--test" in sys.argv:
        call_command("test", "bookings", interactive=False)
        return
    if not get_user_model().objects.filter(is_superuser=True).exists():
        print("\nCreate the administrator account. Username is admin.")
        print("Email is optional. Type a new password twice. It will stay hidden as you type.")
        call_command("createsuperuser", username="admin", interactive=True)
    if "--password" in sys.argv:
        call_command("changepassword", "admin")
        return
    port = free_port(8001)
    url = f"http://{HOST}:{port}/"
    print(f"\nBookNest   {url}\nAdmin      {url}admin/\nPress Ctrl+C here to stop BookNest.\n", flush=True)
    if "--no-browser" not in sys.argv:
        Timer(2.0, webbrowser.open, args=(url,)).start()
    call_command("runserver", f"{HOST}:{port}", use_reloader=False)


def main():
    os.chdir(ROOT)
    LOCAL.mkdir(exist_ok=True)
    command = [mysql_binary(), "--no-defaults", f"--datadir={DATABASE}", "--console"]
    config = prepare(command)
    port = free_port(33317)
    process = start_db(command, port, config)
    try:
        run_site(config, port)
    finally:
        if process.poll() is None:
            print("Stopping this copy of MySQL ...", flush=True)
            conn = MySQLdb.connect(host=HOST, port=port, user="root", passwd=config["root"])
            try:
                conn.cursor().execute("SHUTDOWN")
            finally:
                conn.close()
            process.wait(timeout=45)


if __name__ == "__main__":
    main()

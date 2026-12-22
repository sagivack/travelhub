"""
Prepare la configuration locale (appele par DEMARRER.bat) :
  python configurer.py backend  <chemin du .env>        base de donnees PostgreSQL
  python configurer.py frontend <chemin du .env.local>  adresse de Django et cle Supabase

Une copie est gardee dans le dossier personnel de Windows (AppData), pour ne pas tout
redemander a chaque nouvelle version. Ces fichiers ne quittent pas l'ordinateur.
"""

import base64
import getpass
import json
import os
import re
import secrets
import shutil
import socket
import sys
import urllib.error
import urllib.request
from pathlib import Path

NAME = "travelhub_tp2"  # base et utilisateur separes : ceux du TP1 ne sont pas touches
HOST = "127.0.0.1"


SAVED = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "TravelHub"


def restore(name, target):
    """Reprend la configuration d'une version precedente, si elle existe."""
    saved = SAVED / name
    if target.exists() or not saved.exists():
        return
    shutil.copyfile(saved, target)
    print(" Configuration precedente retrouvee.")


def save(name, source):
    SAVED.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, SAVED / name)


def find_port():
    for port in (5432, 5433, 5434):
        try:
            with socket.create_connection((HOST, port), timeout=2):
                return port
        except OSError:
            continue
    return None


def connect(port):
    import psycopg

    for _ in range(5):
        password = getpass.getpass(" Mot de passe de PostgreSQL : ")
        try:
            return psycopg.connect(
                host=HOST, port=port, user="postgres", password=password,
                dbname="postgres", autocommit=True, connect_timeout=10,
            )
        except psycopg.OperationalError:
            print(" Connexion refusee : ce n'est pas le bon mot de passe. Reessaie.\n")
    return None


def configure_backend(env_path):
    from psycopg import sql

    restore("backend.env", env_path)
    if env_path.exists():
        save("backend.env", env_path)
        return 0
    port = find_port()
    if port is None:
        print("\n ERREUR : PostgreSQL n'est pas installe ou n'est pas demarre sur cet ordinateur.")
        print(' Touche Windows, tape "services", cherche "postgresql", clic droit, Demarrer.')
        print(" S'il n'est pas dans la liste, il faut l'installer : dis-le a Claude.")
        return 1

    print("\n Tape le mot de passe choisi quand tu as installe PostgreSQL (utilisateur postgres).")
    print(" Rien ne s'affiche pendant que tu tapes : c'est normal. Termine avec Entree.\n")
    conn = connect(port)
    if conn is None:
        print(" ERREUR : mot de passe refuse 5 fois.")
        return 1

    password = secrets.token_urlsafe(24)
    with conn:
        role_exists = conn.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", [NAME]).fetchone()
        verb = sql.SQL("ALTER" if role_exists else "CREATE")
        # CREATEDB : necessaire pour la base temporaire de "manage.py test"
        conn.execute(
            sql.SQL("{} ROLE {} LOGIN CREATEDB PASSWORD {}").format(verb, sql.Identifier(NAME), sql.Literal(password))
        )
        if not conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", [NAME]).fetchone():
            conn.execute(sql.SQL("GRANT {} TO CURRENT_USER").format(sql.Identifier(NAME)))
            conn.execute(
                sql.SQL("CREATE DATABASE {} OWNER {} ENCODING 'UTF8' TEMPLATE template0").format(
                    sql.Identifier(NAME), sql.Identifier(NAME)
                )
            )

    env_path.write_text(
        f"DJANGO_SECRET_KEY={secrets.token_urlsafe(50)}\n"
        "DJANGO_DEBUG=True\n"
        "DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1\n"
        f"DB_NAME={NAME}\nDB_USER={NAME}\nDB_PASSWORD={password}\nDB_HOST={HOST}\nDB_PORT={port}\n"
        "CORS_ALLOWED_ORIGINS=http://localhost:3000\n",
        encoding="utf-8",
    )
    save("backend.env", env_path)
    print(" Base de donnees prete.")
    return 0


def read_env(path):
    if not path.exists():
        return {}
    lines = path.read_text(encoding="utf-8").splitlines()
    return dict(line.split("=", 1) for line in lines if "=" in line and not line.startswith("#"))


def to_project_url(text):
    """Accepte l'adresse du projet ou celle du tableau de bord Supabase."""
    match = re.search(r"project/([a-z0-9]{16,30})", text) or re.search(r"([a-z0-9]{16,30})\.supabase\.co", text)
    return f"https://{match.group(1)}.supabase.co" if match else None


def is_secret_key(key):
    if key.startswith("sb_secret_"):
        return True
    try:  # ancien format : jeton JWT avec le role service_role
        payload = key.split(".")[1]
        data = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
        return data.get("role") == "service_role"
    except (IndexError, ValueError, AttributeError):
        return False


def check_key(url, key):
    """Retourne None si Supabase accepte la cle, sinon un message."""
    headers = {"apikey": key, "Authorization": f"Bearer {key}", "User-Agent": "TravelHub-configuration"}
    try:
        with urllib.request.urlopen(urllib.request.Request(f"{url}/storage/v1/bucket", headers=headers), timeout=20):
            return None
    except urllib.error.HTTPError as error:
        return f"Supabase refuse cette cle (code {error.code})."
    except OSError:
        return "Le projet Supabase ne repond pas. Verifie l'adresse et attends que le projet soit pret."


def ask_supabase():
    print("\n Photos des voyages (facultatif) : il faut un projet Supabase.")
    print(" Pas encore pret ? Appuie simplement sur Entree : l'application marchera sans photos.\n")
    while True:
        text = input(" Adresse de la page de ton projet Supabase : ").strip()
        if not text:
            return {}
        url = to_project_url(text)
        if url:
            break
        print(" Adresse non reconnue. Ouvre ton projet dans Supabase et copie l'adresse du navigateur.\n")
    print("\n Colle maintenant la cle secrete (elle commence par sb_secret_), puis Entree.")
    print(" Rien ne s'affiche quand tu colles : c'est normal.\n")
    while True:
        key = getpass.getpass(" Cle secrete : ").strip()
        if not key:
            return {}
        if not is_secret_key(key):
            print(" Ce n'est pas la cle secrete. Elle commence par sb_secret_ (pas sb_publishable_).\n")
            continue
        problem = check_key(url, key)
        if problem is None:
            print(" Supabase est connecte.")
            return {"SUPABASE_URL": url, "SUPABASE_SECRET_KEY": key}
        print(f" {problem} Reessaie, ou appuie sur Entree pour continuer sans photos.\n")


def configure_frontend(env_path):
    restore("frontend.env", env_path)
    values = read_env(env_path)
    values.setdefault("TRAVELHUB_API_URL", "http://127.0.0.1:8000")
    if not values.get("SUPABASE_SECRET_KEY"):
        values.update(ask_supabase())
    env_path.write_text("".join(f"{name}={value}\n" for name, value in values.items()), encoding="utf-8")
    save("frontend.env", env_path)
    return 0


if __name__ == "__main__":
    configure = {"backend": configure_backend, "frontend": configure_frontend}[sys.argv[1]]
    sys.exit(configure(Path(sys.argv[2])))

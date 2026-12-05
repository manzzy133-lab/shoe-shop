import sys
from configparser import ConfigParser
from pathlib import Path

import psycopg2
from psycopg2.extras import RealDictCursor

PROJECT_DIR = (
    Path(sys.executable).resolve().parent
    if getattr(sys, "frozen", False)
    else Path(__file__).resolve().parent.parent
)
sys.path.append(str(PROJECT_DIR))


def get_connection():
    config_path = PROJECT_DIR / "config.ini"
    config = ConfigParser(interpolation=None)

    with config_path.open(encoding="utf-8-sig") as config_file:
        config.read_file(config_file)

    settings = config["database"]
    return psycopg2.connect(
        host=settings["host"],
        database=settings["database"],
        user=settings["user"],
        password=settings["password"],
        port=settings.getint("port"),
    )
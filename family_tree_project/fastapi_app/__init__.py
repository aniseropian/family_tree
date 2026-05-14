from flask import Flask, render_template
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_wtf import CSRFProtect
from dotenv import load_dotenv
from pathlib import Path
import os

load_dotenv()

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()


def create_app():
    app = Flask(__name__)

    # 🔥 НАДЁЖНЫЙ ПУТЬ К БАЗЕ ДАННЫХ 🔥
    basedir = Path(__file__).resolve().parent.parent

    # Путь к папке instance
    instance_dir = basedir / 'instance'
    instance_dir.mkdir(parents=True, exist_ok=True)  # Создаём, если нет

    # Абсолютный путь к файлу БД
    db_file = instance_dir / 'family_tree.db'

    app.config.from_mapping(
        SECRET_KEY=os.getenv('SECRET_KEY', 'dev-key'),
        # 🔥 Ключевой момент: абсолютный путь для SQLite 🔥
        SQLALCHEMY_DATABASE_URI=f'sqlite:///{str(db_file).replace(chr(92), "/")}',
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
    )

    # ... остальной код инициализации ...
    db.init_app(app)
    # ...

    # Создаём таблицы ПОСЛЕ инициализации
    with app.app_context():
        db.create_all()

    return app
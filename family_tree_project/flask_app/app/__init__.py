from flask import Flask, render_template
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_wtf import CSRFProtect
from dotenv import load_dotenv
import os
from pathlib import Path

load_dotenv()

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()


# ✅ ДОБАВЬТЕ ЭТУ ФУНКЦИЮ:
@login_manager.user_loader
def load_user(user_id):
    """Загрузка пользователя по ID"""
    from app.models.user import User
    return User.query.get(int(user_id))


def create_app():
    app = Flask(__name__)

    # Настройка БД
    basedir = Path(__file__).resolve().parent.parent
    instance_dir = basedir / 'instance'
    instance_dir.mkdir(parents=True, exist_ok=True)
    db_file = instance_dir / 'family_tree.db'

    app.config.from_mapping(
        SECRET_KEY=os.getenv('SECRET_KEY', 'dev-key'),
        SQLALCHEMY_DATABASE_URI=f'sqlite:///{str(db_file).replace(chr(92), "/")}',
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
    )

    # Инициализация
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Пожалуйста, войдите для доступа к этой странице.'
    login_manager.login_message_category = 'warning'

    # Регистрация блюпринтов
    from app.routes.auth import auth_bp
    from app.routes.main import main_bp
    from app.routes.api import api_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(api_bp)

    # Создание таблиц
    with app.app_context():
        # Импортируем модели ДО создания таблиц
        from app.models import user, person, relationship, invite
        db.create_all()

    # Страницы ошибок
    @app.errorhandler(404)
    def not_found_error(error):
        return render_template('errors/404.html'), 404

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return render_template('errors/500.html'), 500

    return app
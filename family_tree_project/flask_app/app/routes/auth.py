from flask import Blueprint, render_template, redirect, url_for, flash, request, session
from flask_login import login_user, logout_user, login_required, current_user
from app import db
from app.models.user import User
from app.models.person import Person, Gender
from app.models.relationship import RelationshipType
from app.models.invite import Invite
from app.models.relationship import Relationship
from app.forms.auth import RegistrationForm, LoginForm
from datetime import datetime

# ✅ Создаём блюпринт — это фиксирует ошибку ImportError
auth_bp = Blueprint('auth', __name__, url_prefix='/auth')


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """Страница регистрации (обычная или по приглашению)"""

    # Проверяем, есть ли в запросе токен приглашения
    invite_token = request.args.get('invite')
    invite = None
    invite_data = {}

    if invite_token:
        invite = Invite.query.filter_by(token=invite_token).first()
        if invite and invite.is_valid():
            # Приглашение валидно — готовим данные для формы
            target_person = Person.query.get(invite.target_person_id) if invite.target_person_id else None
            invite_data = {
                'invited_by': invite.sender.user_name,
                'relationship': invite.relationship_type.value,
                'target_person_name': target_person.full_name if target_person else 'семейного древа'
            }
        elif invite:
            # Приглашение найдено, но недействительно
            flash('Ссылка-приглашение истекла или уже использована.', 'danger')
            return redirect(url_for('auth.register'))

    form = RegistrationForm()

    if form.validate_on_submit():
        # Создаём нового пользователя
        user = User(
            user_name=form.user_name.data,
            email=form.email.data
        )
        user.set_password(form.password.data)

        try:
            db.session.add(user)
            db.session.flush()  # Получаем ID пользователя до коммита

            # Если регистрация по приглашению — создаём персону и связь
            if invite and invite.is_valid():
                # Создаём персону для нового пользователя
                new_person = Person(
                    user_id=user.id,
                    full_name=form.user_name.data,  # Можно добавить поле full_name в форму при необходимости
                    birth_date=None,
                    gender=Gender.OTHER,
                    is_root=False
                )
                db.session.add(new_person)
                db.session.flush()

                # Создаём связь с приглашающим
                if invite.target_person_id:
                    relationship = Relationship(
                        from_person_id=invite.target_person_id,
                        to_person_id=new_person.id,
                        relationship_type=invite.relationship_type
                    )
                    db.session.add(relationship)

                # Помечаем приглашение как использованное
                invite.used = True
                invite.used_at = datetime.utcnow()

            db.session.commit()

            # Автоматический вход после регистрации
            login_user(user)
            flash('Регистрация успешна! Добро пожаловать в Семейное Древо.', 'success')
            return redirect(url_for('main.tree'))

        except Exception as e:
            db.session.rollback()
            flash(f'Ошибка при регистрации: {str(e)}', 'danger')

    return render_template('register.html', form=form, invite_data=invite_data, invite=invite)


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Страница входа"""

    # Если пользователь уже авторизован — редиректим на дерево
    if current_user.is_authenticated:
        return redirect(url_for('main.tree'))

    form = LoginForm()

    if form.validate_on_submit():
        # Ищем пользователя по логину ИЛИ email
        login_input = form.login.data
        user = User.query.filter(
            (User.user_name == login_input) | (User.email == login_input)
        ).first()

        # Проверяем пароль
        if user and user.check_password(form.password.data):
            login_user(user)
            flash('Вы успешно вошли в систему!', 'success')

            # Редирект на страницу, куда пытались зайти, или на дерево
            next_page = request.args.get('next')
            return redirect(next_page or url_for('main.tree'))
        else:
            flash('Неверный логин/пароль. Проверьте данные.', 'danger')

    return render_template('login.html', form=form)


@auth_bp.route('/logout')
@login_required
def logout():
    """Выход из аккаунта"""
    logout_user()
    flash('Вы вышли из аккаунта. До встречи!', 'info')
    return redirect(url_for('auth.login'))
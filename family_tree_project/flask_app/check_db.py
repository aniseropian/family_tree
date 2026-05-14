from app import create_app, db
from app.models.person import Person

app = create_app()

with app.app_context():
    persons = Person.query.all()
    print(f"\n{'=' * 50}")
    print(f"ВСЕГО ЛЮДЕЙ В БАЗЕ: {len(persons)}")
    print(f"{'=' * 50}\n")

    for p in persons:
        print(f"ID: {p.id}")
        print(f"  Имя: {p.full_name}")
        print(f"  Root: {p.is_root}")
        print(f"  Пол: {p.gender}")
        print(f"  Дата рождения: {p.birth_date}")
        print()
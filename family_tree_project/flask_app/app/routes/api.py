from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from app import db
from app.models.person import Person, Gender
from app.models.relationship import Relationship, RelationshipType
from datetime import datetime

api_bp = Blueprint('api', __name__, url_prefix='/api')


@api_bp.route('/tree', methods=['GET'])
@login_required
def get_tree():
    """Получить всё дерево текущего пользователя"""
    try:
        print(f"\n{'=' * 50}")
        print(f"📊 GET TREE for user: {current_user.id}")
        print(f"{'=' * 50}")

        persons = Person.query.filter_by(user_id=current_user.id).all()
        print(f"Found {len(persons)} persons")

        nodes = []
        for p in persons:
            relationships = []

            # Получаем связи ЧЕРЕЗ ЗАПРОС к таблице Relationship
            direct_rels = Relationship.query.filter_by(from_person_id=p.id).all()
            for rel in direct_rels:
                relationships.append({
                    'to_id': rel.to_person_id,
                    'type': rel.relationship_type,
                    'from_id': p.id
                })

            # Обратные связи
            reverse_rels = Relationship.query.filter_by(to_person_id=p.id).all()
            for rel in reverse_rels:
                relationships.append({
                    'to_id': rel.from_person_id,
                    'type': rel.relationship_type,
                    'from_id': p.id,
                    'reverse': True
                })

            node = {
                'id': p.id,
                'full_name': p.full_name,
                'birth_date': p.birth_date.isoformat() if p.birth_date else None,
                'gender': p.gender.value if p.gender else 'male',
                'is_root': p.is_root,
                'x': p.pos_x or 100,
                'y': p.pos_y or 100,
                'relationships': relationships
            }
            nodes.append(node)

            print(f"  - {p.full_name} (ID={p.id}): {len(relationships)} связей")

        print(f"✅ Returning {len(nodes)} nodes")
        print(f"{'=' * 50}\n")

        return jsonify({'nodes': nodes})

    except Exception as e:
        print(f"❌ ERROR in get_tree: {e}")
        import traceback
        traceback.print_exc()
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@api_bp.route('/tree/node', methods=['POST'])
@login_required
def add_node():
    """Добавить новый узел (родственника)"""
    try:
        data = request.get_json()
        print(f"\n{'=' * 50}")
        print(f"📥 ADD NODE: {data}")
        print(f"{'=' * 50}")

        if not data or not data.get('full_name'):
            print("❌ No full_name provided")
            return jsonify({'error': 'ФИО обязательно'}), 400

        # Маппинг полов
        gender_map = {
            'male': Gender.MALE,
            'female': Gender.FEMALE,
            'other': Gender.OTHER
        }

        gender_value = data.get('gender', 'male')
        gender = gender_map.get(gender_value, Gender.MALE)

        # Проверяем есть ли уже корень
        existing_root = Person.query.filter_by(
            user_id=current_user.id,
            is_root=True
        ).first()

        # Создаём персону
        person = Person(
            user_id=current_user.id,
            full_name=data['full_name'],
            birth_date=datetime.strptime(data['birth_date'], '%Y-%m-%d').date() if data.get('birth_date') else None,
            gender=gender,
            pos_x=data.get('x', 300),
            pos_y=data.get('y', 200),
            is_root=(data.get('relationship_type') == 'root' or existing_root is None)
        )

        db.session.add(person)
        db.session.flush()  # Получаем ID

        print(f"➕ Created person: {person.full_name} (ID={person.id})")

        # Создаём связь если указан related_to_id
        relationship_type = data.get('relationship_type')
        related_to_id = data.get('related_to_id')

        print(f"🔗 Relationship type: {relationship_type}")
        print(f"🔗 Related to ID: {related_to_id}")

        if relationship_type and relationship_type != 'root' and related_to_id:
            # Определяем направление связи
            if relationship_type in ['father', 'mother']:
                # Новый человек - родитель, related_to - ребёнок
                parent_id = person.id
                child_id = related_to_id
                rel_type = relationship_type

                print(f"👨‍ Creating PARENT relationship: {parent_id} -> {child_id} ({rel_type})")

                # Проверяем не существует ли уже связь родитель-ребёнок
                existing = Relationship.query.filter(
                    (Relationship.from_person_id == parent_id) &
                    (Relationship.to_person_id == child_id)
                ).first()

                if not existing:
                    relationship = Relationship(
                        from_person_id=parent_id,
                        to_person_id=child_id,
                        relationship_type=rel_type
                    )
                    db.session.add(relationship)
                    print(f"✅ Created relationship: {parent_id} -> {child_id} ({rel_type})")
                else:
                    print(f"⚠️ Relationship already exists: {parent_id} -> {child_id}")

            elif relationship_type == 'child':
                # Новый человек - ребёнок, related_to - родитель
                parent_id = related_to_id
                child_id = person.id
                rel_type = 'child'

                print(f"👶 Creating CHILD relationship: {parent_id} -> {child_id} ({rel_type})")

                # Проверяем не существует ли уже
                existing = Relationship.query.filter(
                    (Relationship.from_person_id == parent_id) &
                    (Relationship.to_person_id == child_id)
                ).first()

                if not existing:
                    relationship = Relationship(
                        from_person_id=parent_id,
                        to_person_id=child_id,
                        relationship_type=rel_type
                    )
                    db.session.add(relationship)
                    print(f"✅ Created relationship: {parent_id} -> {child_id} ({rel_type})")
                else:
                    print(f"⚠️ Relationship already exists: {parent_id} -> {child_id}")

            elif relationship_type == 'spouse':
                # Супруги -双向 связь
                spouse1_id = related_to_id
                spouse2_id = person.id

                print(f"💕 Creating SPOUSE relationship: {spouse1_id} <-> {spouse2_id}")

                # Проверяем не существует ли уже связь
                existing = Relationship.query.filter(
                    ((Relationship.from_person_id == spouse1_id) &
                     (Relationship.to_person_id == spouse2_id)) |
                    ((Relationship.from_person_id == spouse2_id) &
                     (Relationship.to_person_id == spouse1_id))
                ).first()

                if not existing:
                    relationship = Relationship(
                        from_person_id=spouse1_id,
                        to_person_id=spouse2_id,
                        relationship_type='spouse'
                    )
                    db.session.add(relationship)
                    print(f"✅ Created spouse relationship")
                else:
                    print(f"⚠️ Spouse relationship already exists")

            elif relationship_type in ['brother', 'sister']:
                # Братья/сёстры
                sibling1_id = related_to_id
                sibling2_id = person.id
                rel_type = 'sibling'

                print(f"👥 Creating SIBLING relationship: {sibling1_id} <-> {sibling2_id}")

                # Проверяем не существует ли уже
                existing = Relationship.query.filter(
                    ((Relationship.from_person_id == sibling1_id) &
                     (Relationship.to_person_id == sibling2_id)) |
                    ((Relationship.from_person_id == sibling2_id) &
                     (Relationship.to_person_id == sibling1_id))
                ).first()

                if not existing:
                    relationship = Relationship(
                        from_person_id=sibling1_id,
                        to_person_id=sibling2_id,
                        relationship_type='sibling'
                    )
                    db.session.add(relationship)
                    print(f"✅ Created sibling relationship")
                else:
                    print(f"⚠️ Sibling relationship already exists")

            else:
                print(f"⚠️ Unknown relationship type: {relationship_type}")

        db.session.commit()
        print(f"✅ Person added successfully with ID: {person.id}")
        print(f"{'=' * 50}\n")

        return jsonify({
            'id': person.id,
            'message': 'Добавлено',
            'full_name': person.full_name
        }), 201

    except Exception as e:
        print(f"❌ ERROR in add_node: {e}")
        import traceback
        traceback.print_exc()
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@api_bp.route('/tree/node/position', methods=['POST'])
@login_required
def update_position():
    """Обновить позицию узла"""
    try:
        data = request.get_json()
        print(f"📍 Update position: ID={data.get('id')}, x={data.get('x')}, y={data.get('y')}")

        person = Person.query.filter_by(
            id=data['id'],
            user_id=current_user.id
        ).first_or_404()

        person.pos_x = data['x']
        person.pos_y = data['y']
        db.session.commit()

        print(f"✅ Position updated")

        return jsonify({'message': 'Позиция обновлена'})

    except Exception as e:
        print(f"❌ ERROR in update_position: {e}")
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@api_bp.route('/tree/node/<int:person_id>', methods=['DELETE'])
@login_required
def delete_node(person_id):
    """Удалить узел"""
    try:
        print(f"🗑️ Delete node: ID={person_id}")

        person = Person.query.filter_by(
            id=person_id,
            user_id=current_user.id
        ).first_or_404()

        # Удалить все связи этой персоны
        Relationship.query.filter(
            (Relationship.from_person_id == person_id) |
            (Relationship.to_person_id == person_id)
        ).delete()

        db.session.delete(person)
        db.session.commit()

        print(f"✅ Node deleted")

        return jsonify({'message': 'Удалено'})

    except Exception as e:
        print(f"❌ ERROR in delete_node: {e}")
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@api_bp.route('/invite', methods=['POST'])
@login_required
def create_invite():
    """Создать приглашение (заглушка)"""
    try:
        data = request.get_json()

        if not data or not data.get('email'):
            return jsonify({'error': 'Email обязателен'}), 400

        # TODO: Реальная отправка приглашения
        invite_url = f'/register?invite=temp_token&relationship={data.get("relationship_type", "spouse")}'

        return jsonify({
            'message': 'Приглашение создано',
            'invite_url': invite_url
        }), 201

    except Exception as e:
        print(f"ERROR in create_invite: {e}")
        db.session.rollback()
        return jsonify({'error': str(e)}), 500
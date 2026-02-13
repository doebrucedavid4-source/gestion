from flask import Blueprint, request, jsonify
from database import db
from models import Emprunt
from marshmallow_sqlalchemy import SQLAlchemySchema, auto_field


class EmpruntSchema(SQLAlchemySchema):
    class Meta:
        model = Emprunt
        load_instance = True

    id = auto_field()
    adherent_id = auto_field()
    livre_id = auto_field()
    date_emprunt = auto_field()
    date_retour = auto_field()


emprunt_schema = EmpruntSchema()
emprunts_schema = EmpruntSchema(many=True)

emprunt_bp = Blueprint('emprunt_bp', __name__)


@emprunt_bp.route('/', methods=['GET'])
def list_emprunts():
    emprunts = Emprunt.query.all()
    return emprunts_schema.jsonify(emprunts)


@emprunt_bp.route('/', methods=['POST'])
def create_emprunt():
    data = request.get_json() or {}
    adherent_id = data.get('adherent_id')
    livre_id = data.get('livre_id')
    if not adherent_id or not livre_id:
        return jsonify({'message': 'adherent_id and livre_id required'}), 400

    emprunt = Emprunt(adherent_id=adherent_id, livre_id=livre_id)
    db.session.add(emprunt)
    db.session.commit()
    return emprunt_schema.jsonify(emprunt), 201

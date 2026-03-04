"""
This module takes care of starting the API Server, Loading the DB and Adding the endpoints
"""
import os
from flask import Flask, request, jsonify, url_for
from flask_migrate import Migrate
from flask_swagger import swagger
from flask_cors import CORS
from utils import APIException, generate_sitemap
from admin import setup_admin
from models import db, User, Planet, People, Favorite

app = Flask(__name__)
app.url_map.strict_slashes = False

db_url = os.getenv("DATABASE_URL")
if db_url is not None:
    app.config['SQLALCHEMY_DATABASE_URI'] = db_url.replace(
        "postgres://", "postgresql://")
else:
    app.config['SQLALCHEMY_DATABASE_URI'] = "sqlite:////tmp/test.db"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

MIGRATE = Migrate(app, db)
db.init_app(app)
CORS(app)
setup_admin(app)

# Handle/serialize errors like a JSON object
@app.errorhandler(APIException)
def handle_invalid_usage(error):
    return jsonify(error.to_dict()), error.status_code

# generate sitemap with all your endpoints
@app.route('/')
def sitemap():
    return generate_sitemap(app)


# ==========================================
# RUTAS DE LECTURA (GET) - STAR WARS BLOG
# ==========================================

# 1. Obtener todos los usuarios
@app.route('/users', methods=['GET'])
def get_users():
    users = User.query.all()
    results = [user.serialize() for user in users]
    return jsonify(results), 200

# 2. Obtener todos los personajes
@app.route('/people', methods=['GET'])
def get_people():
    people = People.query.all()
    results = [person.serialize() for person in people]
    return jsonify(results), 200

# 3. Obtener un personaje por ID
@app.route('/people/<int:people_id>', methods=['GET'])
def get_person(people_id):
    person = People.query.get(people_id)
    if person is None:
        return jsonify({"msg": "Personaje no encontrado"}), 404
    return jsonify(person.serialize()), 200

# 4. Obtener todos los planetas
@app.route('/planets', methods=['GET'])
def get_planets():
    planets = Planet.query.all()
    results = [planet.serialize() for planet in planets]
    return jsonify(results), 200

# 5. Obtener un planeta por ID
@app.route('/planets/<int:planet_id>', methods=['GET'])
def get_planet(planet_id):
    planet = Planet.query.get(planet_id)
    if planet is None:
        return jsonify({"msg": "Planeta no encontrado"}), 404
    return jsonify(planet.serialize()), 200


# ==========================================
# RUTAS DE FAVORITOS (POST, GET, DELETE)
# ==========================================

# 1. Listar los favoritos del usuario actual
@app.route('/users/favorites', methods=['GET'])
def get_user_favorites():
    # Fingimos que el usuario activo es el número 1 (hasta que haya login)
    current_user_id = 1
    favorites = Favorite.query.filter_by(user_id=current_user_id).all()
    results = [favorite.serialize() for favorite in favorites]
    return jsonify(results), 200

# 2. Añadir un planeta favorito
@app.route('/favorite/planet/<int:planet_id>', methods=['POST'])
def add_favorite_planet(planet_id):
    current_user_id = 1

    # Validar si el planeta realmente existe
    planet = Planet.query.get(planet_id)
    if not planet:
        return jsonify({"msg": "El planeta no existe en la base de datos"}), 404

    # Validar si el usuario ya lo tiene en favoritos
    exist_favorite = Favorite.query.filter_by(
        user_id=current_user_id, planet_id=planet_id).first()
    if exist_favorite:
        return jsonify({"msg": "Este planeta ya está en tus favoritos"}), 400

    # Crear el registro y guardar
    new_favorite = Favorite(user_id=current_user_id, planet_id=planet_id)
    db.session.add(new_favorite)
    db.session.commit()

    return jsonify({"msg": "Planeta añadido a favoritos"}), 201

# 3. Añadir un personaje favorito
@app.route('/favorite/people/<int:people_id>', methods=['POST'])
def add_favorite_person(people_id):
    current_user_id = 1

    person = People.query.get(people_id)
    if not person:
        return jsonify({"msg": "El personaje no existe"}), 404

    exist_favorite = Favorite.query.filter_by(
        user_id=current_user_id, people_id=people_id).first()
    if exist_favorite:
        return jsonify({"msg": "Este personaje ya está en tus favoritos"}), 400

    new_favorite = Favorite(user_id=current_user_id, people_id=people_id)
    db.session.add(new_favorite)
    db.session.commit()

    return jsonify({"msg": "Personaje añadido a favoritos"}), 201

# 4. Eliminar un planeta favorito
@app.route('/favorite/planet/<int:planet_id>', methods=['DELETE'])
def delete_favorite_planet(planet_id):
    current_user_id = 1

    favorite = Favorite.query.filter_by(
        user_id=current_user_id, planet_id=planet_id).first()
    if not favorite:
        return jsonify({"msg": "No se encontró el favorito para eliminar"}), 404

    db.session.delete(favorite)
    db.session.commit()

    return jsonify({"msg": "Planeta eliminado de favoritos"}), 200

# 5. Eliminar un personaje favorito
@app.route('/favorite/people/<int:people_id>', methods=['DELETE'])
def delete_favorite_person(people_id):
    current_user_id = 1

    favorite = Favorite.query.filter_by(
        user_id=current_user_id, people_id=people_id).first()
    if not favorite:
        return jsonify({"msg": "No se encontró el favorito para eliminar"}), 404

    db.session.delete(favorite)
    db.session.commit()

    return jsonify({"msg": "Personaje eliminado de favoritos"}), 200


# ==========================================
# RUTAS DE ADMINISTRACIÓN: PLANETAS (CRUD EXTRA)
# ==========================================

# Crear un nuevo planeta
@app.route('/planets', methods=['POST'])
def create_planet():
    body = request.get_json()
    
    if not body or 'name' not in body:
        return jsonify({"msg": "Faltan datos requeridos (name)"}), 400
        
    new_planet = Planet(
        name=body['name'], 
        climate=body.get('climate', 'Desconocido'), 
        population=body.get('population', 'Desconocida')
    )
    db.session.add(new_planet)
    db.session.commit()
    return jsonify({"msg": "Planeta creado con éxito", "planet": new_planet.serialize()}), 201

# Modificar un planeta existente
@app.route('/planets/<int:planet_id>', methods=['PUT'])
def update_planet(planet_id):
    body = request.get_json()
    planet = Planet.query.get(planet_id)
    
    if not planet:
        return jsonify({"msg": "Planeta no encontrado"}), 404
        
    if 'name' in body:
        planet.name = body['name']
    if 'climate' in body:
        planet.climate = body['climate']
    if 'population' in body:
        planet.population = body['population']
        
    db.session.commit()
    return jsonify({"msg": "Planeta actualizado", "planet": planet.serialize()}), 200

# Eliminar un planeta
@app.route('/planets/<int:planet_id>', methods=['DELETE'])
def delete_planet(planet_id):
    planet = Planet.query.get(planet_id)
    if not planet:
        return jsonify({"msg": "Planeta no encontrado"}), 404
        
    db.session.delete(planet)
    db.session.commit()
    return jsonify({"msg": "Planeta eliminado de la base de datos"}), 200


# ==========================================
# RUTAS DE ADMINISTRACIÓN: PERSONAJES (CRUD EXTRA)
# ==========================================

# Crear un nuevo personaje
@app.route('/people', methods=['POST'])
def create_person():
    body = request.get_json()
    
    if not body or 'name' not in body:
        return jsonify({"msg": "Faltan datos requeridos (name)"}), 400
        
    new_person = People(
        name=body['name'], 
        gender=body.get('gender', 'Desconocido'), 
        hair_color=body.get('hair_color', 'Desconocido')
    )
    db.session.add(new_person)
    db.session.commit()
    return jsonify({"msg": "Personaje creado con éxito", "person": new_person.serialize()}), 201

# Modificar un personaje existente
@app.route('/people/<int:people_id>', methods=['PUT'])
def update_person(people_id):
    body = request.get_json()
    person = People.query.get(people_id)
    
    if not person:
        return jsonify({"msg": "Personaje no encontrado"}), 404
        
    if 'name' in body:
        person.name = body['name']
    if 'gender' in body:
        person.gender = body['gender']
    if 'hair_color' in body:
        person.hair_color = body['hair_color']
        
    db.session.commit()
    return jsonify({"msg": "Personaje actualizado", "person": person.serialize()}), 200

# Eliminar un personaje
@app.route('/people/<int:people_id>', methods=['DELETE'])
def delete_person(people_id):
    person = People.query.get(people_id)
    if not person:
        return jsonify({"msg": "Personaje no encontrado"}), 404
        
    db.session.delete(person)
    db.session.commit()
    return jsonify({"msg": "Personaje eliminado de la base de datos"}), 200


# ==========================================
# INICIO DEL SERVIDOR
# ==========================================
# this only runs if `$ python src/app.py` is executed
if __name__ == '__main__':
    PORT = int(os.environ.get('PORT', 3000))
    app.run(host='0.0.0.0', port=PORT, debug=False)
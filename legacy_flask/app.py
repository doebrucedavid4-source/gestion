from flask import Flask
from database import db, ma
from routes.emprunt_routes import emprunt_bp


def create_app():
    app = Flask(__name__)
    app.config.from_object('config.Config')
    db.init_app(app)
    ma.init_app(app)
    app.register_blueprint(emprunt_bp, url_prefix='/emprunts')
    return app


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)

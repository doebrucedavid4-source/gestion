from database import db


class Livre(db.Model):
    __tablename__ = 'livres'
    id = db.Column(db.Integer, primary_key=True)
    titre = db.Column(db.String(150), nullable=False)
    auteur = db.Column(db.String(100), nullable=False)
    categorie = db.Column(db.String(100))
    disponible = db.Column(db.Boolean, default=True)
    emprunts = db.relationship('Emprunt', back_populates='livre', cascade='all, delete-orphan')

    def __repr__(self):
        return f"<Livre {self.id} {self.titre} ({'disponible' if self.disponible else 'indisponible'})>"

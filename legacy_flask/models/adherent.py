from database import db


class Adherent(db.Model):
    __tablename__ = 'adherents'
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False)
    prenom = db.Column(db.String(100), nullable=False)
    type = db.Column(db.String(20), nullable=False)
    quota_max = db.Column(db.Integer, default=3)
    emprunts = db.relationship('Emprunt', back_populates='adherent', cascade='all, delete-orphan')

    def __repr__(self):
        return f"<Adherent {self.id} {self.nom} {self.prenom} ({self.type})>"

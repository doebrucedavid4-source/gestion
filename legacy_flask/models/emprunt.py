from database import db
from datetime import date


class Emprunt(db.Model):
    __tablename__ = 'emprunts'
    id = db.Column(db.Integer, primary_key=True)
    date_emprunt = db.Column(db.Date, default=date.today)
    date_retour_prevue = db.Column(db.Date)
    date_retour_effective = db.Column(db.Date)

    adherent_id = db.Column(db.Integer, db.ForeignKey('adherents.id'))
    livre_id = db.Column(db.Integer, db.ForeignKey('livres.id'))

    adherent = db.relationship('Adherent', back_populates='emprunts')
    livre = db.relationship('Livre', back_populates='emprunts')

    def __repr__(self):
        return f"<Emprunt {self.id} a:{self.adherent_id} l:{self.livre_id}>"

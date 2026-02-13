from database import db


class Penalite(db.Model):
    __tablename__ = 'penalites'
    id = db.Column(db.Integer, primary_key=True)
    adherent_id = db.Column(db.Integer, db.ForeignKey('adherents.id'), nullable=False)
    montant = db.Column(db.Float, default=0.0)
    raison = db.Column(db.String(256))

    def __repr__(self):
        return f"<Penalite {self.id} {self.montant}>"

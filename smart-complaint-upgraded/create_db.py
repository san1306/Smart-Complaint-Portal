from app import create_app, db
from app.models import Department
import os

app = create_app()
with app.app_context():
    db.create_all()
    defaults = ['Electrical','Utilities','Roads','Sanitation','General']
    for name in defaults:
        if not Department.query.filter_by(name=name).first():
            db.session.add(Department(name=name))
    db.session.commit()
    print('Database initialized and default departments added.')

import os
from flask import Flask
from .models import db, User

def create_app(config_class="app.config.Config"):
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    # Initialize DB
    db.init_app(app)
    
    # Register Blueprints
    from .routes import main_bp
    app.register_blueprint(main_bp)
    
    # Ensure database tables exist
    with app.app_context():
        db.create_all()
        
        # Check if default admin/educator user exists, if not, create one
        admin_user = User.query.filter_by(username="educator").first()
        if not admin_user:
            admin_user = User(
                username="educator",
                name="Prof. Sarah Jenkins",
                role="Educator"
            )
            admin_user.set_password("password123")
            db.session.add(admin_user)
            db.session.commit()
            print("Default educator user created: username='educator', password='password123'")
            
    return app

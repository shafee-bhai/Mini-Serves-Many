from datetime import datetime
from app import db, login
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), index=True, unique=True, nullable=False)
    email = db.Column(db.String(120), index=True, unique=True, nullable=False)
    password_hash = db.Column(db.String(256))
    role = db.Column(db.String(20), default='user') # user, restaurant, admin
    
    # Relationships
    orders = db.relationship('Order', backref='customer', lazy='dynamic')
    reviews = db.relationship('Review', backref='author', lazy='dynamic')
    restaurant_profile = db.relationship('RestaurantProfile', backref='owner', uselist=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<User {self.username}>'

@login.user_loader
def load_user(id):
    return User.query.get(int(id))

class RestaurantProfile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    name = db.Column(db.String(128), nullable=False)
    address = db.Column(db.String(256))
    cuisine_type = db.Column(db.String(64))
    rush_hour_status = db.Column(db.String(20), default='Quiet') # Quiet, Busy, Peak
    
    menu_items = db.relationship('MenuItem', backref='restaurant', lazy='dynamic')
    orders = db.relationship('Order', backref='restaurant', lazy='dynamic')
    reviews = db.relationship('Review', backref='restaurant', lazy='dynamic')

class MenuItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    restaurant_id = db.Column(db.Integer, db.ForeignKey('restaurant_profile.id'))
    name = db.Column(db.String(128), nullable=False)
    description = db.Column(db.Text)
    price = db.Column(db.Float, nullable=False)
    category = db.Column(db.String(64))
    is_available = db.Column(db.Boolean, default=True)
    is_deal = db.Column(db.Boolean, default=False)
    deal_description = db.Column(db.String(128)) # e.g., "Buy 1 Get 1"
    discount_percentage = db.Column(db.Integer, default=0)
    
    # NutriInfo
    calories = db.Column(db.Integer)
    protein = db.Column(db.Float) # in grams
    allergens = db.Column(db.String(256))

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    restaurant_id = db.Column(db.Integer, db.ForeignKey('restaurant_profile.id'))
    status = db.Column(db.String(32), default='Order Received') # Order Received, In Kitchen, Ready, Served/PickedUp
    timestamp = db.Column(db.DateTime, index=True, default=datetime.utcnow)
    total_price = db.Column(db.Float)
    items_snapshot = db.Column(db.Text) # JSON string or similar to store items at time of order

class Review(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    restaurant_id = db.Column(db.Integer, db.ForeignKey('restaurant_profile.id'))
    rating = db.Column(db.Integer) # 1-5
    comment = db.Column(db.Text)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

class Complaint(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    subject = db.Column(db.String(128))
    description = db.Column(db.Text)
    status = db.Column(db.String(20), default='Pending') # Pending, Resolved
    resolution_notes = db.Column(db.Text)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationship to user who complained
    reporter = db.relationship('User', backref='complaints')

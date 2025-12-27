import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'you-will-never-guess-mini-serves-many'
    # Defaulting to pymysql. User might need to adjust user/pass/db name.
    # Assuming database name is 'mini_serves_many'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'mysql+pymysql://root:@localhost/mini_serves_many'
    SQLALCHEMY_TRACK_MODIFICATIONS = False

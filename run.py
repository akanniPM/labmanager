"""FixFlow — Entry point. Run this to start the application."""
import os
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv(override=True)

from app import create_app

app = create_app(os.environ.get('FLASK_ENV', 'default'))

if __name__ == '__main__':
    with app.app_context():
        from app.seed import seed_database
        if seed_database():
            print('[OK] Database seeded with demo data!')
        else:
            print('[INFO] Database already has data, skipping seed.')

    print('\n[FixFlow] Running at http://127.0.0.1:5000\n')
    app.run(debug=True, port=5000)

from dotenv import load_dotenv
load_dotenv()
from app_flask import app

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000, debug=False, use_reloader=False)
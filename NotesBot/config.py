import dotenv
import os

dotenv.load_dotenv()

TELEGRAM_TOKEN = os.getenv('TELEGRAM_TOKEN')

DATABASE_FILE = 'notes.db'

AUDIO_FOLDER = 'audio_files'

NOTES_FOLDER = 'notes'
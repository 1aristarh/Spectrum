import logging
logging.basicConfig(level=logging.WARNING)
from spectrum import create_app, updater
app = create_app()
with app.app_context():
    print(updater.sync_images(pause=0.2), flush=True)

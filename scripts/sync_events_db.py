from server.core.database import engine, Base
from server.models.events import Event, EventRegistration
from server.models.users import User

def sync_db():
    print("Syncing database tables...")
    Base.metadata.create_all(bind=engine)
    print("Done!")

if __name__ == "__main__":
    sync_db()

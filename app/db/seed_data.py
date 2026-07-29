from app.db.database import get_db_session, init_db
from app.db.models import User, Wallet, Driver, DriverStatus 

def seed():
    init_db()

    with get_db_session() as session:
        
        if session.query(User).count() == 0:
            riders = [
                {"email": "asha@example.com", "full_name": "Asha Verma", "balance": 500.0},
                {"email": "rohan@example.com", "full_name": "Rohan Mehta", "balance": 1000.0},
                {"email": "priya@example.com", "full_name": "Priya Nair", "balance": 50.0},
            ]

            for r in riders:
                user = User(email=r["email"], full_name=r["full_name"])
                session.add(user)
                session.flush()
                wallet = Wallet(user_id=user.id, balance=r["balance"])
                session.add(wallet)
                print(f"Created rider: {user.full_name} ({user.id}) — wallet balance: {r['balance']}")

        if session.query(Driver).count() == 0:
            drivers = [
            {"full_name": "Vikram Singh", "status": DriverStatus.AVAILABLE},
            {"full_name": "Meera Iyer", "status": DriverStatus.AVAILABLE},
            {"full_name": "Arjun Rao", "status": DriverStatus.OFFLINE},
        ]

        for d in drivers:
            driver = Driver(full_name=d["full_name"], status=d["status"])
            session.add(driver)
            session.flush()
            print(f"Created driver: {driver.full_name} ({driver.id}) — status: {driver.status.value}")

if __name__ == "__main__":
    seed()
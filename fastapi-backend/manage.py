"""Account maintenance.

python manage.py create-consultant EMAIL   create or reset a consultant account
python manage.py migrate-passwords         hash passwords stored by older versions
"""
import getpass
import sys

from main import cons_collection, users_collection, validate_password
from security import hash_password


def create_consultant(email: str) -> None:
    password = getpass.getpass("Password: ")
    validate_password(password)
    cons_collection.update_one(
        {"email": email},
        {"$set": {"password_hash": hash_password(password)}, "$unset": {"password": ""}},
        upsert=True,
    )
    print(f"Consultant {email} saved")


def migrate_passwords() -> None:
    for collection in (users_collection, cons_collection):
        count = 0
        for account in collection.find({"password": {"$exists": True}}):
            collection.update_one(
                {"_id": account["_id"]},
                {"$set": {"password_hash": hash_password(account["password"])}, "$unset": {"password": ""}},
            )
            count += 1
        print(f"{collection.name}: {count} password(s) hashed")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "create-consultant":
        create_consultant(sys.argv[2])
    elif sys.argv[1:] == ["migrate-passwords"]:
        migrate_passwords()
    else:
        sys.exit(__doc__)

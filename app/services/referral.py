import secrets, string
def generate_unique_code(db, model):
    chars = "".join(c for c in string.ascii_uppercase + string.digits if c not in "0OI1")
    while True:
        code = "CFC-" + "".join(secrets.choice(chars) for _ in range(6))
        if not db.query(model).filter(model.referral_code == code).first():
            return code

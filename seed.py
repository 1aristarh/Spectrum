"""Insert a few sample phones so the UI works before the data pipeline exists."""
import random

from spectrum import create_app
from spectrum.extensions import db
from spectrum.models import Phone

SAMPLES = [
    ("Apple", "iPhone 15", 2023, 7, 145, 135, "6.1\"", "A16 Bionic", "3349 mAh"),
    ("Apple", "iPhone 15 Pro Max", 2023, 4, 154, 149, "6.7\"", "A17 Pro", "4441 mAh"),
    ("Samsung", "Galaxy S24", 2024, None, 144, 146, "6.2\"", "Exynos 2400", "4000 mAh"),
    ("Samsung", "Galaxy S24 Ultra", 2024, 4, 150, 153, "6.8\"", "Snapdragon 8 Gen 3", "5000 mAh"),
    ("Google", "Pixel 8", 2023, 6, 147, 143, "6.2\"", "Tensor G3", "4575 mAh"),
    ("Fairphone", "Fairphone 5", 2023, 10, 113, 120, "6.46\"", "QCM6490", "4200 mAh"),
]


def main():
    app = create_app()
    with app.app_context():
        db.create_all()
        for brand, name, year, fix, cam, disp, size, chip, bat in SAMPLES:
            slug = f"{brand}-{name}".lower().replace(" ", "-")
            if db.session.scalar(db.select(Phone).where(Phone.slug == slug)):
                continue
            db.session.add(Phone(
                slug=slug, brand=brand, name=name, release_year=year,
                ifixit_score=fix, dxo_camera=cam, dxo_display=disp,
                admin_score=round(random.uniform(7, 9.5), 1),
                specs={"Display": {"Size": size}, "Platform": {"Chipset": chip}, "Battery": {"Capacity": bat}},
            ))
        db.session.commit()
        print("phones:", db.session.scalar(db.select(db.func.count(Phone.id))))


if __name__ == "__main__":
    main()

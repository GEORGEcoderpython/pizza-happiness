from pathlib import Path


IMG_DIR = Path(__file__).parent / "static" / "shop" / "img"

CATALOG_PHOTOS = {
    "Маргарита": ("catalog/margherita.png", "Пицца с моцареллой, помидорами черри и базиликом"),
    "Пепперони": ("catalog/pepperoni.png", "Пицца с ломтиками пепперони и расплавленной моцареллой"),
    "Двойная пепперони": ("pepperoni.png", "Пицца с двойной порцией пепперони"),
    "Маргарита с бураттой": ("margherita.png", "Пицца с томатами, сыром и свежим базиликом"),
    "Четыре сыра": ("cheese.png", "Пицца с подрумяненной сырной начинкой и горгонзолой"),
    "Грибная с трюфелем": ("catalog/mushroom_truffle.png", "Пицца с шампиньонами, моцареллой и сливочным соусом"),
    "Цыплёнок и песто": ("catalog/chicken_pesto.png", "Пицца с кусочками цыплёнка, томатами и соусом песто"),
    "Овощи из печи": ("catalog/roasted_vegetables.png", "Пицца с печёными баклажанами, цукини и перцем"),
    "Острая салями": ("catalog/spicy_salami.png", "Пицца с салями и кольцами халапеньо"),
    "Креветки и сливки": ("catalog/shrimp_cream.png", "Пицца с креветками и сливочным чесночным соусом"),
    "Римская с томатами": ("catalog/roman_tomatoes.png", "Римская пицца с печёными томатами, моцареллой и базиликом"),
    "Римская с базиликом": ("catalog/roman_basil.png", "Овальная римская пицца со свежим базиликом, томатами и моцареллой"),
}


def catalog_pizza_photo(name):
    filename, alt = CATALOG_PHOTOS[name]
    return {"image_png": (IMG_DIR / filename).read_bytes(), "image_alt": alt}


def demo_pizza_image():
    return (IMG_DIR / "margherita.png").read_bytes()

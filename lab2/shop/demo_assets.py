from pathlib import Path


def demo_pizza_image():
    path = Path(__file__).parent / "static" / "shop" / "img" / "margherita.png"
    return path.read_bytes()

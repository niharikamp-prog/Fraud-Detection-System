"""Create a genuine and a tampered sample invoice for the demo."""
from PIL import Image, ImageDraw, ImageFont


def font(size):
    for f in ("DejaVuSans.ttf", "Arial.ttf"):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default(size)


img = Image.new("RGB", (900, 600), "white")
d = ImageDraw.Draw(img)
d.text((40, 30), "ACME TRADERS PVT LTD", font=font(32), fill="black")
d.text((40, 80), "Invoice No: INV-2026-0417    Date: 12/11/2026", font=font(20), fill="black")
d.text((40, 110), "GSTIN: 29ABCDE1234F1Z5", font=font(20), fill="black")
rows = [("Laptop stand", "1,200.00"), ("USB-C hub", "2,300.00"), ("Keyboard", "1,500.00")]
for i, (n, a) in enumerate(rows):
    d.text((40, 200 + i * 40), n, font=font(22), fill="black")
    d.text((650, 200 + i * 40), a, font=font(22), fill="black")
d.text((40, 360), "Subtotal: 5,000.00", font=font(22), fill="black")
d.text((40, 400), "GST 18%: 900.00", font=font(22), fill="black")
d.text((40, 450), "Total Amount: 5,900.00", font=font(26), fill="black")
img.save("genuine_invoice.jpg", quality=90)

t = Image.open("genuine_invoice.jpg")
d = ImageDraw.Draw(t)
d.rectangle((40, 445, 420, 490), fill="white")
d.text((40, 450), "Total Amount: 59,000.00", font=font(26), fill=(10, 10, 10))
t.save("tampered_invoice.jpg", quality=90)
print("Created genuine_invoice.jpg and tampered_invoice.jpg")

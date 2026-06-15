import os
import sys
import django
import urllib.request

# Setup Django environment
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'hotel_management.settings')
django.setup()

from customer.models import Room, Feature

# Create room_images media directory
media_room_images_dir = os.path.join('media', 'room_images')
os.makedirs(media_room_images_dir, exist_ok=True)

# Free high quality hotel room images from Unsplash (royalty-free / public domain)
unsplash_images = [
    ("room1.jpg", "https://images.unsplash.com/photo-1618773928121-c32242e63f39?auto=format&fit=crop&w=1200&q=80"),
    ("room2.jpg", "https://images.unsplash.com/photo-1590490360182-c33d57733427?auto=format&fit=crop&w=1200&q=80"),
    ("room3.jpg", "https://images.unsplash.com/photo-1566665797739-1674de7a421a?auto=format&fit=crop&w=1200&q=80"),
    ("room4.jpg", "https://images.unsplash.com/photo-1582719508461-905c673771fd?auto=format&fit=crop&w=1200&q=80"),
    ("room5.jpg", "https://images.unsplash.com/photo-1591088398332-8a7791972843?auto=format&fit=crop&w=1200&q=80"),
    ("room6.jpg", "https://images.unsplash.com/photo-1578683010236-d716f9a3f461?auto=format&fit=crop&w=1200&q=80"),
    ("room7.jpg", "https://images.unsplash.com/photo-1551882547-ff40c63fe5fa?auto=format&fit=crop&w=1200&q=80"),
    ("room8.jpg", "https://images.unsplash.com/photo-1505691938895-1758d7feb511?auto=format&fit=crop&w=1200&q=80"),
    ("room9.jpg", "https://images.unsplash.com/photo-1540518614846-7eded433c457?auto=format&fit=crop&w=1200&q=80"),
    ("room10.jpg", "https://images.unsplash.com/photo-1445019980597-93fa8acb246c?auto=format&fit=crop&w=1200&q=80")
]

downloaded_paths = []
print("Downloading high-quality, copyright-free room images from Unsplash...")
headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}

for filename, url in unsplash_images:
    dest_path = os.path.join(media_room_images_dir, filename)
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req) as response:
            with open(dest_path, 'wb') as out_file:
                out_file.write(response.read())
        print(f"Downloaded: {filename}")
        downloaded_paths.append(f"room_images/{filename}")
    except Exception as e:
        print(f"Failed to download {filename}: {e}")

if not downloaded_paths:
    print("No images were downloaded. Please check internet connection.")
    sys.exit(1)

# Ensure some features exist
feature_names = ["Free Wi-Fi", "Pool Access", "Spa", "City View", "Balcony", "Gym", "Concierge"]
features_objs = {}
for fname in feature_names:
    feat, created = Feature.objects.get_or_create(feature_name=fname)
    features_objs[fname] = feat

# Check if rooms exist, if not, create some
if not Room.objects.exists():
    print("No rooms found in database. Creating sample premium rooms...")
    rooms_data = [
        {"number": 101, "desc": "Standard Room with a cozy city view, modern amenities, and complimentary high-speed Wi-Fi.", "price": 2500, "feats": ["Free Wi-Fi", "City View"]},
        {"number": 102, "desc": "Deluxe Room featuring a spacious balcony, premium comfort bedding, and pool access.", "price": 4500, "feats": ["Free Wi-Fi", "Pool Access", "Balcony"]},
        {"number": 201, "desc": "Premium Suite offering luxury living space, state-of-the-art spa access, and custom services.", "price": 7500, "feats": ["Free Wi-Fi", "Pool Access", "Spa", "Balcony", "Gym", "Concierge"]},
        {"number": 202, "desc": "Executive Room with panoramic skyline view, private balcony, and personal workspace.", "price": 5500, "feats": ["Free Wi-Fi", "City View", "Balcony", "Gym"]},
        {"number": 301, "desc": "Luxury Penthouse with absolute privacy, panoramic vistas, hot tub, and private spa entrance.", "price": 12000, "feats": ["Free Wi-Fi", "Pool Access", "Spa", "Balcony", "Gym", "Concierge"]},
        {"number": 302, "desc": "Classic Suite with beautiful garden terrace views, vintage styling, and a premium minibar.", "price": 6800, "feats": ["Free Wi-Fi", "Pool Access", "Balcony"]},
    ]
    for idx, rdata in enumerate(rooms_data):
        img_path = downloaded_paths[idx % len(downloaded_paths)]
        img_path2 = downloaded_paths[(idx + 1) % len(downloaded_paths)]
        img_path3 = downloaded_paths[(idx + 2) % len(downloaded_paths)]
        room = Room.objects.create(
            room_number=rdata["number"],
            room_description=rdata["desc"],
            room_price=rdata["price"],
            room_image=img_path,
            room_image2=img_path2,
            room_image3=img_path3
        )
        for f_name in rdata["feats"]:
            room.room_feature.add(features_objs[f_name])
        print(f"Created Room {room.room_number}")
else:
    print("Rooms exist in database. Updating their images (main, view 2, view 3)...")
    for idx, room in enumerate(Room.objects.all()):
        img_path = downloaded_paths[idx % len(downloaded_paths)]
        img_path2 = downloaded_paths[(idx + 1) % len(downloaded_paths)]
        img_path3 = downloaded_paths[(idx + 2) % len(downloaded_paths)]
        room.room_image = img_path
        room.room_image2 = img_path2
        room.room_image3 = img_path3
        room.save()
        print(f"Updated Room {room.room_number} with images: {img_path}, {img_path2}, {img_path3}")

print("Seeding completed successfully!")

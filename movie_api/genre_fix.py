from movies.models import Genre

genre_map = {
    28: "Action",
    12: "Adventure",
    16: "Animation",
    35: "Comedy",
    80: "Crime",
    99: "Documentary",
    18: "Drama",
    10751: "Family",
    36: "History",
    27: "Horror",
    10402: "Music",
    9648: "Mystery",
    10749: "Romance",
    878: "Science Fiction",
    10770: "TV Movie",
    53: "Thriller",
    10752: "War",
    37: "Western"
}

for gid, name in genre_map.items():
    genre, created = Genre.objects.get_or_create(
        name=name,
        defaults={"genre_id": gid}
    )
    genre.genre_id = gid
    genre.save()

    print(gid, "->", name)




"""
exec("""
from movies.models import Movie

titles = [
    "Nymphomaniac: Vol. II",
    "Graphic Desires",
    "Hot Girls Wanted",
    "After We Fell",
    "Nymphomaniac: Vol. I",
    "After Porn Ends 2",
    "How to Have Sex",
    "Fifty Shades Freed",
    "Diary of a Nymphomaniac",
    "Room in Rome",
    "Wild Awakening",
    "Madrid, 1987",
    "CatBoy",
    "I Want You",
    "Red Latex",
    "Sex and Lucía",
    "Deseo",
    "Mujeres infieles 2",
    "Mujeres infieles 1",
    "swingers ZwingerZ",
    "The Blonde One",
    "Desire",
    "Love",
    "It Boy",
    "The Piano Teacher",
    "Sexual Chronicles of a French Family",
    "Troublantes obsessions",
    "My Sole Desire",
    "Benedetta",
    "Rocco",
    "Porn",
    "Anatomy of Hell",
    "Secret Things",
    "Junior",
    "Sade",
    "The Secret",
    "Skin. Like. Sun.",
    "Pornocracy: The New Sex Multinationals",
    "Between Us",
    "Puppylove",
    "Flower & Snake: Zero",
    "ミスマガジン 2002 : 和希沙也",
    "ミスマガジン 2002 : 安田美沙子",
    "あいみ",
    "ミスマガジン2001 若林菜美子",
    "Mother-in-law in Love With Son-in-law 4",
    "Love Lesson",
    "Son's Girlfriend, Daddy's Girlfriend 2",
    "Buddy's Mom",
    "Girlfriend's Sister 2",
    "Idol Seungha's R-Rated Film Shooting",
    "The Concubine",
    "My Wife's Sister 3",
    "An Affair: My Sister-in-law's Love",
    "We Want Now",
    "Room Salon College Girls 3",
    "Narrow Nambul",
    "The Intimate",
    "Bosomy Mom",
    "Beauty Salon: Special Service 5",
    "Just A Bite",
    "Hole-in-law",
    "sex",
    "About Cherry",
    "The Summer of My Deflowering",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    ""
]

before_count = Movie.objects.count()
delete_count = Movie.objects.filter(title__in=titles).count()

print("Before Total Movies:", before_count)
print("Movies To Delete:", delete_count)

Movie.objects.filter(title__in=titles).delete()

after_count = Movie.objects.count()

print("After Total Movies:", after_count)
print("Deleted Successfully")
""")
"""
import os
from dotenv import load_dotenv

load_dotenv()

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "phi3:latest") 

# KONFIGURASI DATASET
DATASET_PATH = r"D:\uasNLP\indonesian_movies.csv"  

# KONFIGURASI REKOMENDASI
TOP_N_RECOMMENDATIONS = 5   
MIN_VOTES = 10              

# GENRE MAPPING
GENRE_KEYWORDS = {
    "Horror": [
        "horor", "horror", "horrorr", "seram", "menakutkan", "hantu",
        "menyeramkan", "mistis", "thriller horor", "film seram",
        "film hantu", "scary", "creepy", "ghost", "supernatural"
    ],
    "Drama": [
        "drama", "dramatis", "cerita kehidupan", "kisah nyata",
        "menyentuh", "mengharukan", "sedih", "emotional", "life story"
    ],
    "Romance": [
        "romantis", "romance", "romansa", "cinta", "kasih sayang",
        "percintaan", "love story", "kisah cinta", "sweet", "lovely"
    ],
    "Comedy": [
        "komedi", "comedy", "lucu", "kocak", "humor", "funny",
        "menghibur", "ringan", "santai", "fun", "lawak"
    ],
    "Action": [
        "aksi", "action", "laga", "bertarung", "fighting", "ledakan",
        "petualangan seru", "adventure action", "intense", "seru"
    ],
    "Thriller": [
        "thriller", "menegangkan", "tegang", "suspense", "ketegangan",
        "mencekam", "degup jantung", "thrilling", "intense thriller"
    ],
    "Adventure": [
        "petualangan", "adventure", "eksplorasi", "perjalanan",
        "exploring", "outdoor", "quest"
    ],
    "Fantasy": [
        "fantasi", "fantasy", "dunia lain", "magical", "magic",
        "sihir", "dongeng", "fairy tale", "mythical"
    ],
    "Animation": [
        "animasi", "animation", "kartun", "cartoon", "animated"
    ],
    "Musical": [
        "musikal", "musical", "musik", "lagu", "menyanyi",
        "singing", "music film"
    ],
    "Crime": [
        "kriminal", "crime", "kejahatan", "detektif", "detective",
        "pembunuhan", "mystery crime", "investigation"
    ],
    "Mystery": [
        "misteri", "mystery", "teka-teki", "puzzle", "enigma",
        "penyelidikan", "whodunit"
    ],
    "Biography": [
        "biografi", "biography", "kisah nyata", "true story",
        "tokoh nyata", "inspiratif", "inspirational"
    ],
    "Family": [
        "keluarga", "family", "anak-anak", "children", "kids",
        "untuk keluarga", "film keluarga"
    ],
    "War": [
        "perang", "war", "pertempuran", "battle", "militer",
        "military", "pahlawan perang"
    ],
    "Documentary": [
        "dokumenter", "documentary", "fakta", "educational",
        "edukasi", "nyata", "real"
    ],
    "Sci-Fi": [
        "sci-fi", "science fiction", "fiksi ilmiah", "futuristik",
        "robot", "alien", "masa depan", "teknologi"
    ],
}

# VALIDASI KONFIGURASI
def validate_config():
    """Validasi apakah semua konfigurasi wajib sudah diset."""
    errors = []
    import urllib.request
    try:
        urllib.request.urlopen(OLLAMA_BASE_URL, timeout=3)
    except Exception:
        errors.append(f"[ERR] Ollama tidak berjalan di {OLLAMA_BASE_URL}. Jalankan 'ollama serve' terlebih dahulu.")
    
    if not os.path.exists(DATASET_PATH):
        errors.append(f"[ERR] File dataset tidak ditemukan: {DATASET_PATH}")
    
    if errors:
        print("\n" + "="*60)
        print("KESALAHAN KONFIGURASI:")
        for error in errors:
            print(error)
        print("="*60 + "\n")
        return False
    
    return True


if __name__ == "__main__":
    if validate_config():
        print("[OK] Semua konfigurasi valid!")
    else:
        print("Harap perbaiki konfigurasi di atas.")

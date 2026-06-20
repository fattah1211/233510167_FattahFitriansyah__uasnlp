from rapidfuzz import fuzz, process
from config import GENRE_KEYWORDS
from rich.console import Console

console = Console()

def find_genre_from_text(user_text: str, threshold: int = 70) -> str | None:
    """
    Mencari genre film yang paling cocok dari teks pengguna.
    
    Cara kerja:
    1. Ambil setiap kata/frasa dari teks pengguna
    2. Bandingkan dengan semua keyword di GENRE_KEYWORDS
    3. Gunakan fuzzy matching untuk toleransi typo
    4. Kembalikan genre dengan skor tertinggi
    
    Args:
        user_text: Teks input dari pengguna (bahasa Indonesia/Inggris)
        threshold: Skor minimum (0-100) untuk dianggap cocok
    
    Returns:
        str | None: Nama genre yang terdeteksi, atau None jika tidak ada
    
    Contoh:
        >>> find_genre_from_text("saya suka film horor")
        'Horror'
        >>> find_genre_from_text("rekomendasikan film yang menegangkan")
        'Thriller'
    """
    text_lower = user_text.lower()
    
    best_genre = None
    best_score = 0

    for genre, keywords in GENRE_KEYWORDS.items():
        for keyword in keywords:
            if keyword in text_lower:
                console.print(f"[dim]  [MATCH] Match sempurna: '{keyword}' -> {genre}[/dim]")
                return genre
            score = fuzz.partial_ratio(keyword, text_lower)
            
            if score > best_score and score >= threshold:
                best_score = score
                best_genre = genre
    
    if best_genre:
        console.print(
            f"[dim]  [FUZZY] Fuzzy match: '{user_text[:30]}...' -> {best_genre} "
            f"(skor: {best_score})[/dim]"
        )
    
    return best_genre

def extract_multiple_genres(user_text: str) -> list[str]:
    """
    Ekstrak SEMUA genre yang mungkin dari satu teks.
    Berguna jika pengguna menyebut beberapa genre sekaligus.
    
    Args:
        user_text: Teks input pengguna
    
    Returns:
        list[str]: Daftar genre yang terdeteksi
    
    Contoh:
        >>> extract_multiple_genres("film horor romantis")
        ['Horror', 'Romance']
    """
    text_lower = user_text.lower()
    detected_genres = []
    
    for genre, keywords in GENRE_KEYWORDS.items():
        for keyword in keywords:
            score = fuzz.partial_ratio(keyword, text_lower)
            if score >= 80 and genre not in detected_genres:
                detected_genres.append(genre)
                break
    
    return detected_genres

def normalize_genre_name(genre_input: str) -> str | None:
    """
    Normalisasi nama genre yang mungkin salah ketik.
    Args:
        genre_input: Input genre dari pengguna (bisa salah eja)
    Returns:
        str | None: Nama genre yang benar, atau None
    Contoh:
        >>> normalize_genre_name("horrorr")
        'Horror'
        >>> normalize_genre_name("komedii")
        'Comedy'
    """
    return find_genre_from_text(genre_input, threshold=65)

if __name__ == "__main__":
    test_cases = [
        "Saya ingin menonton film horor Indonesia",
        "Rekomendasikan film drama dengan rating tinggi",
        "Saya ingin film yang menegangkan",
        "film romantis yang bagus",
        "horror",         
        "horrorr",         
        "film seram",     
        "komedi lucu",    
        "film aksi seru", 
    ]
    
    print("="*60)
    print("TEST FUZZY GENRE MATCHING")
    print("="*60)
    
    for text in test_cases:
        genre = find_genre_from_text(text)
        print(f"  Input : '{text}'")
        print(f"  Genre : {genre or 'Tidak terdeteksi'}")
        print()
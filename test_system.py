import sys
import os

os.environ["PYTHONIOENCODING"] = "utf-8"
os.environ["PYTHONUTF8"] = "1"

from dotenv import load_dotenv
load_dotenv()

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box

console = Console(force_terminal=True, highlight=False)


def test_imports():
    """Test apakah semua library berhasil diimport."""
    console.print("\n[bold cyan]TEST 1: Import Library[/bold cyan]")

    tests = [
        ("langchain",              "langchain"),
        ("langchain_core",         "langchain-core"),
        ("langgraph",              "langgraph"),
        ("langsmith",              "langsmith"),
        ("pandas",                 "pandas"),
        ("rapidfuzz",              "rapidfuzz"),
        ("dotenv",                 "python-dotenv"),
        ("rich",                   "rich"),
    ]

    all_passed = True
    for module, package in tests:
        try:
            __import__(module)
            console.print(f"  [green][OK] {package}[/green]")
        except ImportError:
            console.print(f"  [red][FAIL] {package} - Belum terinstall![/red]")
            console.print(f"     Jalankan: pip install {package}")
            all_passed = False

    return all_passed


def test_config():
    """Test konfigurasi dan environment variables."""
    console.print("\n[bold cyan]TEST 2: Konfigurasi Environment[/bold cyan]")

    ollama_base_url   = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    ollama_model      = os.getenv("OLLAMA_MODEL", "phi3:latest")
    langchain_api_key = os.getenv("LANGCHAIN_API_KEY", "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")
    tracing_enabled   = os.getenv("LANGCHAIN_TRACING_V2", "false")
    project_name      = os.getenv("LANGCHAIN_PROJECT", "rekomendasi-film")

    all_set = True

    console.print(f"  [green][OK] OLLAMA_BASE_URL: {ollama_base_url}[/green]")
    console.print(f"  [green][OK] OLLAMA_MODEL: {ollama_model}[/green]")

    if langchain_api_key and not langchain_api_key.startswith("your_"):
        console.print(f"  [green][OK] LANGCHAIN_API_KEY: Terisi ({langchain_api_key[:8]}...)[/green]")
    else:
        console.print("  [yellow][WARN] LANGCHAIN_API_KEY: Belum diisi (LangSmith tidak aktif)[/yellow]")

    if tracing_enabled.lower() == "true":
        console.print(f"  [green][OK] LANGCHAIN_TRACING_V2: {tracing_enabled}[/green]")
    else:
        console.print(f"  [yellow][WARN] LANGCHAIN_TRACING_V2: {tracing_enabled} (LangSmith tidak aktif)[/yellow]")

    if project_name:
        console.print(f"  [green][OK] LANGCHAIN_PROJECT: {project_name}[/green]")
    else:
        console.print("  [yellow][WARN] LANGCHAIN_PROJECT: Belum diisi[/yellow]")

    return all_set


def test_dataset():
    """Test apakah dataset CSV tersedia dan valid."""
    console.print("\n[bold cyan]TEST 3: Dataset CSV[/bold cyan]")

    dataset_path = "D:\\uasNLP\\indonesian_movies.csv"

    if not os.path.exists(dataset_path):
        console.print(f"  [red][FAIL] File {dataset_path} tidak ditemukan![/red]")
        console.print(f"  [yellow]  Pastikan {dataset_path} ada di folder proyek[/yellow]")
        return False

    try:
        import pandas as pd
        df = pd.read_csv(dataset_path)

        console.print(f"  [green][OK] File CSV ditemukan: {dataset_path}[/green]")
        console.print(f"  [green][OK] Jumlah baris     : {len(df)}[/green]")

        required_cols = ["title", "year", "description", "genre",
                         "rating", "users_rating", "votes", "directors"]

        missing_cols   = [col for col in required_cols if col not in df.columns]
        available_cols = [col for col in required_cols if col in df.columns]

        for col in available_cols:
            console.print(f"  [green][OK] Kolom '{col}': Ada[/green]")

        for col in missing_cols:
            console.print(f"  [yellow][WARN] Kolom '{col}': Tidak ada[/yellow]")

        # Tampilkan sample data
        console.print("\n  [cyan]Sample data (5 film pertama):[/cyan]")
        sample_table = Table(box=box.SIMPLE)
        sample_table.add_column("Judul",  style="white")
        sample_table.add_column("Tahun",  style="cyan")
        sample_table.add_column("Genre",  style="yellow")

        for _, row in df.head(5).iterrows():
            sample_table.add_row(
                str(row.get("title", ""))[:40],
                str(row.get("year",  "")),
                str(row.get("genre", ""))[:30],
            )

        console.print(sample_table)
        return True

    except Exception as e:
        console.print(f"  [red][FAIL] Error membaca CSV: {e}[/red]")
        return False


def test_fuzzy_matching():
    """Test fuzzy genre matching."""
    console.print("\n[bold cyan]TEST 4: Fuzzy Genre Matching[/bold cyan]")

    try:
        from genre_matcher import find_genre_from_text

        test_cases = [
            ("horor",                          "Horror"),
            ("horror",                         "Horror"),
            ("horrorr",                        "Horror"),  
            ("film seram",                     "Horror"),
            ("menegangkan",                    "Thriller"),
            ("romantis",                       "Romance"),
            ("komedi",                         "Comedy"),
            ("Saya ingin menonton film horor", "Horror"),
            ("Rekomendasikan film drama",       "Drama"),
        ]

        all_passed = True
        for text, expected in test_cases:
            detected = find_genre_from_text(text)
            passed   = detected == expected
            status   = "[green][OK][/green]" if passed else "[red][FAIL][/red]"

            console.print(
                f"  {status} Input: '{text[:40]}' "
                f"-> {detected or 'None'} "
                f"[dim](expected: {expected})[/dim]"
            )

            if not passed:
                all_passed = False

        return all_passed

    except Exception as e:
        console.print(f"  [red][FAIL] Error: {e}[/red]")
        return False


def test_ollama_connection():
    """Test koneksi ke Ollama server lokal."""
    console.print("\n[bold cyan]TEST 5: Koneksi Ollama (LLM Lokal)[/bold cyan]")

    ollama_base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    ollama_model    = os.getenv("OLLAMA_MODEL", "phi3:latest")

    # Cek apakah Ollama server berjalan
    import urllib.request
    try:
        urllib.request.urlopen(ollama_base_url, timeout=3)
        console.print(f"  [green][OK] Ollama server berjalan di {ollama_base_url}[/green]")
    except Exception:
        console.print(f"  [red][FAIL] Ollama tidak berjalan di {ollama_base_url}[/red]")
        console.print("  [yellow]  Jalankan 'ollama serve' di terminal baru[/yellow]")
        return False

    # Cek koneksi LangChain ke Ollama
    try:
        from langchain_ollama import ChatOllama
        from langchain_core.messages import HumanMessage

        llm = ChatOllama(
            model=ollama_model,
            base_url=ollama_base_url,
            temperature=0.3,
            num_predict=50,
        )

        response = llm.invoke([HumanMessage(content="Halo! Jawab dengan 'Halo dari Ollama!' saja.")])

        console.print(f"  [green][OK] Koneksi Ollama ({ollama_model}) berhasil![/green]")
        console.print(f"  [dim]Respons: {str(response.content)[:80]}[/dim]")
        return True

    except Exception as e:
        console.print(f"  [red][FAIL] Gagal terhubung ke Ollama: {str(e)[:100]}[/red]")
        console.print(f"  [yellow]  Pastikan model '{ollama_model}' sudah di-pull: ollama pull {ollama_model}[/yellow]")
        return False


def main():
    """Jalankan semua test."""
    console.print(Panel(
        "[bold]SISTEM TEST - Movie Recommender UAS NLP[/bold]\n"
        "[dim]Memeriksa semua komponen sistem...[/dim]",
        style="bold blue",
        padding=(1, 4),
    ))

    results = {}

    results["imports"]        = test_imports()
    results["config"]         = test_config()
    results["dataset"]        = test_dataset()
    results["fuzzy_matching"] = test_fuzzy_matching()
    results["ollama"]         = test_ollama_connection()

    # Ringkasan
    console.print("\n" + "=" * 60)
    console.print("[bold]RINGKASAN TEST:[/bold]")

    all_critical_passed = all([
        results["imports"],
        results["dataset"],
        results["fuzzy_matching"],
    ])

    for test_name, result in results.items():
        if result is True:
            status = "[green][OK]  [/green]"
        elif result is False:
            status = "[red][FAIL][/red]"
        else:
            status = "[yellow][SKIP][/yellow]"

        console.print(f"  {status} {test_name.replace('_', ' ').title()}")

    console.print()

    if all_critical_passed:
        console.print("[bold green]Sistem siap digunakan! Jalankan: python main.py[/bold green]")
    else:
        console.print("[bold red]Ada masalah yang perlu diperbaiki.[/bold red]")
        console.print("[yellow]Periksa pesan error di atas dan perbaiki sebelum menjalankan main.py[/yellow]")

    console.print()


if __name__ == "__main__":
    main()

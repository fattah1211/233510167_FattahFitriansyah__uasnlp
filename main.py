import os
import sys
os.environ["PYTHONUTF8"]       = "1"
os.environ["PYTHONIOENCODING"] = "utf-8"

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich import box
from rich.rule import Rule

# KONFIGURASI TRACING
from dotenv import load_dotenv
load_dotenv()  

langsmith_enabled = os.getenv("LANGCHAIN_TRACING_V2", "false").lower() == "true"
langsmith_project = os.getenv("LANGCHAIN_PROJECT", "rekomendasi-film")

from config import validate_config
from graph import run_recommendation
from langsmith_tracker import (
    print_langsmith_status,
    print_trace_url,
    get_latest_run_id,
    log_user_feedback,
)
console = Console(legacy_windows=False)

# TAMPILAN ANTARMUKA
def print_header():
    """Tampilkan header aplikasi."""
    console.print()
    console.print(Panel(
        "[bold cyan]SISTEM REKOMENDASI FILM INDONESIA[/bold cyan]\n"
        "[white]Powered by Ollama (phi3) + LangChain + LangGraph[/white]\n"
        "[dim]UAS Natural Language Processing[/dim]",
        style="bold blue",
        padding=(1, 4),
    ))

    if langsmith_enabled:
        console.print(
            f"[green][LANGSMITH AKTIF][/green] "
            f"[dim]Project: {langsmith_project}[/dim]"
        )
    else:
        console.print("[yellow][WARN] LangSmith Tracing tidak aktif[/yellow]")

    console.print()

def print_workflow_info():
    """Tampilkan informasi workflow LangGraph."""
    console.print("[dim]Workflow LangGraph:[/dim]")
    console.print(
        "[dim]  START -> analyze_request -> search_movies -> "
        "rank_movies -> generate_explanation -> END[/dim]"
    )
    console.print()

def display_recommendations(result: dict):
    """Tampilkan hasil rekomendasi."""
    ranked_movies    = result.get("ranked_movies", [])
    explanation      = result.get("explanation", "")
    detected_genre   = result.get("detected_genre", "Unknown")
    genre_confidence = result.get("genre_confidence", "low")
    search_status    = result.get("search_status", "")

    console.print()
    console.print(Rule("[bold yellow]HASIL REKOMENDASI[/bold yellow]"))

    confidence_color = {
        "high": "green", "medium": "yellow", "low": "red"
    }.get(genre_confidence, "white")

    console.print(
        f"\nGenre terdeteksi: "
        f"[bold {confidence_color}]{detected_genre}[/bold {confidence_color}] "
        f"[dim](keyakinan: {genre_confidence})[/dim]"
    )

    if search_status == "fallback":
        console.print(
            "[yellow]Genre spesifik tidak ditemukan, menampilkan film populer[/yellow]"
        )

    console.print()
    table = Table(
        title="Top 5 Film Rekomendasi",
        box=box.ROUNDED,
        show_header=True,
        header_style="bold magenta",
        border_style="blue",
    )

    table.add_column("No.",       style="dim",        width=4,   justify="center")
    table.add_column("Judul",     style="bold white",  min_width=25)
    table.add_column("Tahun",     style="cyan",        width=7,   justify="center")
    table.add_column("Genre",     style="yellow",      min_width=15)
    table.add_column("Rating",    style="green",       width=10,  justify="center")
    table.add_column("Sutradara", style="dim white",   min_width=15)

    for i, movie in enumerate(ranked_movies, 1):
        rating_str = f"{movie.get('users_rating', 0):.1f}/10"
        table.add_row(
            str(i),
            movie.get("title", "Unknown"),
            str(movie.get("year", "N/A")),
            movie.get("genre", "N/A")[:30],
            rating_str,
            movie.get("directors", "Unknown")[:20],
        )

    console.print(table)

    console.print()
    console.print(Rule("[bold yellow]PENJELASAN DARI OLLAMA (phi3)[/bold yellow]"))
    console.print()
    console.print(Panel(explanation, border_style="green", padding=(1, 2)))

    if langsmith_enabled:
        run_id = get_latest_run_id()
        print_trace_url(run_id)

def get_user_input() -> str:
    """Meminta input dari pengguna."""
    console.print("[bold]Contoh permintaan:[/bold]")
    console.print("  - Saya ingin menonton film horor Indonesia")
    console.print("  - Rekomendasikan film drama dengan rating tinggi")
    console.print("  - Saya ingin film yang menegangkan")
    console.print("  - Film romantis yang bagus untuk malam ini")
    console.print("  - Rekomendasikan film komedi yang lucu")
    console.print()

    try:
        user_input = input("Masukkan permintaan Anda: ").strip()
    except (EOFError, KeyboardInterrupt):
        console.print("\n[yellow]Keluar dari program.[/yellow]")
        sys.exit(0)

    return user_input


def main():
    """Fungsi utama program."""
    print_header()
    console.print("[cyan]Memeriksa konfigurasi...[/cyan]")
    if not validate_config():
        console.print(
            "\n[red]Harap perbaiki konfigurasi terlebih dahulu.[/red]\n"
            "[yellow]Pastikan Ollama sudah berjalan: ketik 'ollama serve' di terminal baru.[/yellow]"
        )
        sys.exit(1)

    console.print("[green]Konfigurasi valid![/green]\n")

    print_langsmith_status()
    print_workflow_info()

    while True:
        try:
            user_request = get_user_input()

            if not user_request:
                console.print("[yellow]Input tidak boleh kosong. Coba lagi.[/yellow]\n")
                continue

            if user_request.lower() in ["exit", "quit", "keluar", "q"]:
                console.print("\n[cyan]Terima kasih! Selamat menonton![/cyan]\n")
                break

            console.print(
                f"\n[bold]Memproses: '[italic]{user_request}[/italic]'[/bold]"
            )
            console.print(Rule(style="dim"))

            result = run_recommendation(user_request)
            display_recommendations(result)

            if langsmith_enabled:
                try:
                    rating_input = input(
                        "\nBeri rating rekomendasi (1-5 bintang, atau Enter untuk skip): "
                    ).strip()
                    if rating_input and rating_input.isdigit():
                        stars = max(1, min(5, int(rating_input)))
                        score = stars / 5.0  
                        run_id = get_latest_run_id()
                        if run_id:
                            log_user_feedback(
                                run_id=run_id,
                                score=score,
                                comment=f"User rated {stars}/5 for: {user_request}",
                            )
                except (EOFError, KeyboardInterrupt):
                    pass

            console.print()
            console.print(Rule(style="dim"))

            try:
                lanjut = input("\nCari rekomendasi lain? (ya/tidak): ").strip().lower()
            except (EOFError, KeyboardInterrupt):
                break

            if lanjut not in ["ya", "y", "yes"]:
                console.print("\n[cyan]Terima kasih! Selamat menonton![/cyan]\n")
                break

            console.print()

        except KeyboardInterrupt:
            console.print("\n\n[cyan]Program dihentikan. Selamat menonton![/cyan]\n")
            break

        except Exception as e:
            console.print(f"\n[red]Terjadi error: {str(e)}[/red]")
            console.print("[yellow]Coba lagi dengan permintaan yang berbeda.[/yellow]\n")
if __name__ == "__main__":
    main()
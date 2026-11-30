"""Open the standalone RIMVISUALS preview with the default browser."""

from pathlib import Path
import webbrowser


def main():
    page = Path(__file__).resolve().with_name("index.html")
    if not page.is_file():
        raise SystemExit("index.html не найден. Распакуй архив целиком.")
    try:
        opened = webbrowser.open(page.as_uri(), new=2)
    except webbrowser.Error:
        opened = False
    if not opened:
        print("Открой этот файл в браузере:")
        print(page)


if __name__ == "__main__":
    main()

from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from html import escape
from pathlib import Path
from random import randint
from urllib.parse import parse_qs
from uuid import uuid4


HOST = "localhost"
PORT = 8000
BASE_DIR = Path(__file__).parent
GAMES = {}


def create_game() -> dict:
    return {
        "secret_number": randint(1, 100),
        "attempts": 0,
        "lower_bound": 1,
        "upper_bound": 100,
        "message": "I am thinking of a number between 1 and 100.",
        "is_win": False,
    }


class NumberGuessingHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        if self.path == "/styles.css":
            self.serve_css()
            return

        if self.path == "/new":
            game_id = self.get_or_create_game_id()
            GAMES[game_id] = create_game()
            self.redirect("/", game_id)
            return

        self.serve_game()

    def do_POST(self) -> None:
        if self.path != "/guess":
            self.send_error(HTTPStatus.NOT_FOUND)
            return

        game_id = self.get_or_create_game_id()
        game = GAMES.setdefault(game_id, create_game())
        form_data = self.read_form_data()
        guess_text = form_data.get("guess", [""])[0].strip()

        self.update_game(game, guess_text)
        self.redirect("/", game_id)

    def serve_game(self) -> None:
        game_id = self.get_or_create_game_id()
        game = GAMES.setdefault(game_id, create_game())
        html = (BASE_DIR / "index.html").read_text(encoding="utf-8")
        replacements = {
            "{{ message }}": escape(game["message"]),
            "{{ status_class }}": " win" if game["is_win"] else "",
            "{{ attempts }}": str(game["attempts"]),
            "{{ range }}": self.get_display_range(game),
            "{{ input_disabled }}": "disabled" if game["is_win"] else "",
            "{{ autofocus }}": "" if game["is_win"] else "autofocus",
        }

        for placeholder, value in replacements.items():
            html = html.replace(placeholder, value)

        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Set-Cookie", f"game_id={game_id}; HttpOnly; SameSite=Lax")
        self.end_headers()
        self.wfile.write(html.encode("utf-8"))

    def serve_css(self) -> None:
        css = (BASE_DIR / "styles.css").read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/css; charset=utf-8")
        self.end_headers()
        self.wfile.write(css)

    def update_game(self, game: dict, guess_text: str) -> None:
        if game["is_win"]:
            return

        if not guess_text.isdigit():
            game["message"] = "Please enter a whole number from 1 to 100."
            return

        guess = int(guess_text)

        if guess < 1 or guess > 100:
            game["message"] = "Please enter a number from 1 to 100."
            return

        game["attempts"] += 1

        if guess < game["secret_number"]:
            game["lower_bound"] = max(game["lower_bound"], guess + 1)
            game["message"] = f"{guess} is too low. Try a higher number."
        elif guess > game["secret_number"]:
            game["upper_bound"] = min(game["upper_bound"], guess - 1)
            game["message"] = f"{guess} is too high. Try a lower number."
        else:
            game["is_win"] = True
            game["message"] = (
                f"Correct! You found {game['secret_number']} "
                f"in {game['attempts']} guesses."
            )

    def get_display_range(self, game: dict) -> str:
        if game["is_win"]:
            return str(game["secret_number"])

        return f"{game['lower_bound']}-{game['upper_bound']}"

    def read_form_data(self) -> dict:
        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length).decode("utf-8")
        return parse_qs(body)

    def get_or_create_game_id(self) -> str:
        cookie = SimpleCookie(self.headers.get("Cookie"))
        game_id = cookie.get("game_id")

        if game_id and game_id.value in GAMES:
            return game_id.value

        game_id = uuid4().hex
        GAMES[game_id] = create_game()
        return game_id

    def redirect(self, location: str, game_id: str) -> None:
        self.send_response(HTTPStatus.SEE_OTHER)
        self.send_header("Location", location)
        self.send_header("Set-Cookie", f"game_id={game_id}; HttpOnly; SameSite=Lax")
        self.end_headers()


def main() -> None:
    server = ThreadingHTTPServer((HOST, PORT), NumberGuessingHandler)
    print(f"Number Guessing Game running at http://{HOST}:{PORT}")
    server.serve_forever()


if __name__ == "__main__":
    main()

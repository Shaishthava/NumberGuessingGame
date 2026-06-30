import random


def get_guess() -> int:
    while True:
        guess = input("Enter your guess: ").strip()

        if not guess.isdigit():
            print("Please enter a whole number.")
            continue

        return int(guess)


def play_round() -> None:
    secret_number = random.randint(1, 100)
    attempts = 0

    print("\nI'm thinking of a number between 1 and 100.")

    while True:
        guess = get_guess()
        attempts += 1

        if guess < secret_number:
            print("Too low. Try again!")
        elif guess > secret_number:
            print("Too high. Try again!")
        else:
            print(f"You got it in {attempts} guesses!")
            break


def main() -> None:
    print("Number Guessing Game")

    while True:
        play_round()
        again = input("\nPlay again? (y/n): ").strip().lower()

        if again != "y":
            print("Thanks for playing!")
            break


if __name__ == "__main__":
    main()

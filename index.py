import os
import random
from abc import ABC, abstractmethod

# -----------------------------
# Модель корабля
# -----------------------------
class Ship:
    def __init__(self, name, size, symbol=None):
        self.name = name
        self.size = size
        self.symbol = symbol or (name[:1].upper() if name else 'S')
        self.positions = []
        self.hits = 0
        self.is_sunk = False

    def place(self, positions):
        self.positions = positions

    def hit(self):
        self.hits += 1
        if self.hits >= self.size:
            self.is_sunk = True
        return self.is_sunk


# -----------------------------
# Игровое поле
# -----------------------------
class Board:
    def __init__(self, size, player_name):
        self.size = size
        self.player_name = player_name
        self.grid = [['~' for _ in range(size)] for _ in range(size)]
        self.ships = []
        self.hit_cells = set()
        self.miss_cells = set()

    def in_bounds(self, x, y):
        return 0 <= x < self.size and 0 <= y < self.size

    def can_place_ship(self, positions):
        # Все клетки корабля должны быть в пределах
        for x, y in positions:
            if not self.in_bounds(x, y):
                return False
            # Клетка должна быть свободна
            if self.grid[y][x] != '~':
                return False

        # Проверяем окружение каждой клетки корабля (включая диагонали)
        # Ни в одной соседней клетке не должно быть уже размещённых кораблей
        for x, y in positions:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    nx, ny = x + dx, y + dy
                    if self.in_bounds(nx, ny):
                        # если соседняя клетка занята символом корабля
                        cell = self.grid[ny][nx]
                        if cell not in ('~', 'X', 'O'):
                            return False
        return True

    def place_ship(self, ship, positions):
        if not self.can_place_ship(positions):
            return False
        for x, y in positions:
            self.grid[y][x] = ship.symbol
        ship.place(positions)
        self.ships.append(ship)
        return True

    def attack(self, x, y):
        if not self.in_bounds(x, y):
            return False, "Вне диапазона"
        if (x, y) in self.hit_cells or (x, y) in self.miss_cells:
            return False, "Уже стреляли сюда"

        cell = self.grid[y][x]
        # Попадание по кораблю
        if cell not in ('~', 'X', 'O'):
            self.hit_cells.add((x, y))
            self.grid[y][x] = 'X'
            for ship in self.ships:
                if (x, y) in ship.positions:
                    sunk = ship.hit()
                    return True, f"Потоплен: {ship.name}!" if sunk else "Попадание!"
            # На всякий случай
            return True, "Попадание!"
        else:
            self.miss_cells.add((x, y))
            self.grid[y][x] = 'O'
            return True, "Промах"

    def display(self, show_ships=True):
        print(f"\nДоска {self.player_name}:")
        print("   " + " ".join(str(i) for i in range(self.size)))
        for y in range(self.size):
            row = f"{y:2} "
            for x in range(self.size):
                cell = self.grid[y][x]
                # Прячем любой корабль, если показать нельзя и эта клетка не подбита
                if not show_ships and cell not in ('~', 'X', 'O') and (x, y) not in self.hit_cells:
                    row += "~ "
                else:
                    row += cell + " "
            print(row)

    def all_ships_sunk(self):
        return all(ship.is_sunk for ship in self.ships)


# -----------------------------
# Игроки
# -----------------------------
class Player(ABC):
    def __init__(self, name, board_size):
        self.name = name
        self.board = Board(board_size, name)
        self.enemy_board = None

    @abstractmethod
    def place_ships(self, ships):
        pass

    @abstractmethod
    def make_move(self):
        pass


class HumanPlayer(Player):
    def place_ships(self, ships):
        print(f"\n{self.name}, разместите ваши корабли!")
        for ship in ships:
            placed = False
            while not placed:
                self.board.display(show_ships=True)
                print(f"\nРазмещение '{ship.name}' (размер: {ship.size})")
                try:
                    x = int(input("Введите координату X (столбец): "))
                    y = int(input("Введите координату Y (строка): "))
                    direction = input("Направление (h - горизонтально, v - вертикально): ").strip().lower()

                    if direction not in ('h', 'v'):
                        print("Неверное направление! Используйте 'h' или 'v'.")
                        continue

                    if direction == 'h':
                        positions = [(x + i, y) for i in range(ship.size)]
                    else:
                        positions = [(x, y + i) for i in range(ship.size)]

                    if self.board.place_ship(ship, positions):
                        placed = True
                        os.system('cls' if os.name == 'nt' else 'clear')
                    else:
                        print("Нельзя разместить корабль здесь! Убедитесь, что он в пределах поля и не касается других.")
                except ValueError:
                    print("Пожалуйста, введите числа!")

    def make_move(self):
        print(f"\n{self.name}, ваш ход!")
        self.enemy_board.display(show_ships=False)
        while True:
            try:
                x = int(input("Введите координату X для атаки: "))
                y = int(input("Введите координату Y для атаки: "))
                success, message = self.enemy_board.attack(x, y)
                if success:
                    print(f"Результат: {message}")
                    return True
                else:
                    print(f"Ошибка: {message}")
            except ValueError:
                print("Пожалуйста, введите числа!")


class BotPlayer(Player):
    def __init__(self, board_size):
        super().__init__("Бот", board_size)
        self.possible_moves = [(x, y) for x in range(board_size) for y in range(board_size)]
        random.shuffle(self.possible_moves)

    def place_ships(self, ships):
        for ship in ships:
            placed = False
            attempts = 0
            while not placed and attempts < 500:
                x = random.randint(0, self.board.size - 1)
                y = random.randint(0, self.board.size - 1)
                direction = random.choice(['h', 'v'])
                if direction == 'h':
                    positions = [(x + i, y) for i in range(ship.size)]
                else:
                    positions = [(x, y + i) for i in range(ship.size)]
                if self.board.place_ship(ship, positions):
                    placed = True
                attempts += 1
            if not placed:
                raise RuntimeError("Бот не смог разместить корабли — увеличьте поле или уменьшите флот.")

    def make_move(self):
        print(f"\n{self.name} делает ход...")
        while self.possible_moves:
            x, y = self.possible_moves.pop()
            success, message = self.enemy_board.attack(x, y)
            if success:
                print(f"Бот атаковал ({x}, {y}): {message}")
                return True
        return False


# -----------------------------
# Конфигурации игры (шаблоны)
# -----------------------------
class GameConfig:
    # Храним ШАБЛОНЫ (имя, размер, символ). Корабли создаём заново для каждого игрока.
    TEMPLATES = {
        8: [
            ("Авианосец", 4, "A"),
            ("Линкор",    3, "L"),
            ("Крейсер",   2, "K"),
            ("Эсминец",   1, "E"),
            ("Эсминец",   1, "E"),
        ],
        10: [
            ("Авианосец", 5, "A"),
            ("Линкор",    4, "L"),
            ("Крейсер",   3, "K"),
            ("Эсминец",   2, "E"),
            ("Эсминец",   2, "E"),
            ("Подлодка",  1, "P"),
        ],
        12: [
            ("Авианосец", 5, "A"),
            ("Линкор",    4, "L"),
            ("Крейсер",   3, "K"),
            ("Крейсер",   3, "K"),
            ("Эсминец",   2, "E"),
            ("Эсминец",   2, "E"),
            ("Подлодка",  1, "P"),
            ("Подлодка",  1, "P"),
        ],
    }

    @staticmethod
    def make_fleet(board_size):
        return [Ship(name, size, symbol) for (name, size, symbol) in GameConfig.TEMPLATES[board_size]]


# -----------------------------
# Игра
# -----------------------------
class BattleshipGame:
    def __init__(self):
        self.players = []
        self.current_player_index = 0
        self.board_size = 10

    def clear_screen(self):
        os.system('cls' if os.name == 'nt' else 'clear')

    def setup_game(self):
        print("=== МОРСКОЙ БОЙ ===")

        print("\nВыберите режим игры:")
        print("1 - Игрок vs Игрок")
        print("2 - Игрок vs Бот")
        mode = input("Ваш выбор (1/2): ").strip()

        print("\nВыберите размер поля:")
        print("1 - 8x8 (5 кораблей)")
        print("2 - 10x10 (6 кораблей)")
        print("3 - 12x12 (8 кораблей)")

        size_choice = input("Ваш выбор (1/2/3): ").strip()
        size_map = {'1': 8, '2': 10, '3': 12}
        self.board_size = size_map.get(size_choice, 10)

        if mode == '1':
            name1 = input("Введите имя первого игрока: ").strip() or "Игрок 1"
            name2 = input("Введите имя второго игрока: ").strip() or "Игрок 2"
            self.players = [HumanPlayer(name1, self.board_size), HumanPlayer(name2, self.board_size)]
        else:
            name = input("Введите ваше имя: ").strip() or "Игрок"
            self.players = [HumanPlayer(name, self.board_size), BotPlayer(self.board_size)]

        # Взаимосвязь досок
        self.players[0].enemy_board = self.players[1].board
        self.players[1].enemy_board = self.players[0].board

    def place_ships_phase(self):
        # Для каждого игрока создаём НОВЫЙ флот из шаблонов
        for player in self.players:
            self.clear_screen()
            fleet = GameConfig.make_fleet(self.board_size)
            player.place_ships(fleet)
            if isinstance(player, BotPlayer):
                print(f"{player.name} разместил свои корабли!")

    def play(self):
        self.setup_game()
        self.place_ships_phase()

        game_over = False
        while not game_over:
            current_player = self.players[self.current_player_index]
            enemy_player = self.players[1 - self.current_player_index]

            self.clear_screen()
            if isinstance(current_player, HumanPlayer):
                print(f"=== Ход {current_player.name} ===")
                current_player.make_move()

                print("\nВаше поле:")
                current_player.board.display(show_ships=True)
                print("\nПоле противника:")
                current_player.enemy_board.display(show_ships=False)
            else:
                current_player.make_move()

            if enemy_player.board.all_ships_sunk():
                print(f"\n=== ИГРА ОКОНЧЕНА ===")
                print(f"{current_player.name} ПОБЕДИЛ!")
                game_over = True
            else:
                if isinstance(current_player, HumanPlayer):
                    input("\nНажмите Enter для передачи хода...")
                self.current_player_index = 1 - self.current_player_index


def main():
    while True:
        game = BattleshipGame()
        game.play()
        play_again = input("\nХотите сыграть ещё раз? (y/n): ").strip().lower()
        if play_again != 'y':
            print("Спасибо за игру!")
            break


if __name__ == "__main__":
    main()

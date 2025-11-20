# CMPUT 455 Assignment 4 - Improved PoE2 Player
import sys
import time


class CommandInterface:
    def __init__(self):
        self.command_dict = {
            "help": self.help,
            "init_game": self.init_game,
            "show": self.show,
            "timelimit": self.timelimit,
            "genmove": self.genmove,
            "play": self.play,
            "score": self.score,
        }
        self.board = [[0]]
        self.to_play = 1
        self.handicap = 0.0
        self.score_cutoff = float("inf")
        self.time_limit = 1
        self.tt = {}

    def process_command(self, s):
        s = s.lower().strip()
        if len(s) == 0:
            return True
        command = s.split(" ")[0]
        args = [x for x in s.split(" ")[1:] if len(x) > 0]
        if command not in self.command_dict:
            print(
                "? Unknown command.\nType 'help' to list known commands.",
                file=sys.stderr,
            )
            print("= -1\n")
            return False
        return self.command_dict[command](args)

    def main_loop(self):
        while True:
            s = input()
            if s.split(" ")[0] == "exit":
                print("= 1\n")
                return True
            if self.process_command(s):
                print("= 1\n")

    def help(self, args):
        for command in self.command_dict:
            if command != "help":
                print(command)
        print("exit")
        return True

    def arg_check(self, args, template):
        if len(args) < len(template.split(" ")):
            print(
                "Not enough arguments.\nExpected arguments:", template, file=sys.stderr
            )
            print("Received arguments: ", end="", file=sys.stderr)
            for a in args:
                print(a, end=" ", file=sys.stderr)
            print(file=sys.stderr)
            return False
        for i, arg in enumerate(args):
            try:
                args[i] = int(arg)
            except ValueError:
                try:
                    args[i] = float(arg)
                except ValueError:
                    print(
                        "Argument '"
                        + arg
                        + "' cannot be interpreted as a number.\nExpected arguments:",
                        template,
                        file=sys.stderr,
                    )
                    return False
        return True

    def init_game(self, args):
        if len(args) > 4:
            self.board_str = args.pop()
        else:
            self.board_str = ""
        if not self.arg_check(args, "w h p s"):
            return False
        w, h, p, s = args
        if not (1 <= w <= 20 and 1 <= h <= 20):
            print("Invalid board size:", w, h, file=sys.stderr)
            return False

        self.width = w
        self.height = h
        self.handicap = p
        if s == 0:
            self.score_cutoff = float("inf")
        else:
            self.score_cutoff = s

        self.board = []
        for r in range(self.height):
            self.board.append([0] * self.width)
        self.to_play = 1
        self.p1_score = 0
        self.p2_score = self.handicap
        self.tt = {}  # Reset transposition table
        return True

    def show(self, args):
        for row in self.board:
            print(" ".join(["_" if v == 0 else str(v) for v in row]))
        return True

    def timelimit(self, args):
        if not self.arg_check(args, "t"):
            return False
        self.time_limit = int(args[0])
        return True

    def play(self, args):
        if not self.arg_check(args, "x y"):
            return False

        try:
            x = int(args[0])
            y = int(args[1])
        except ValueError:
            print("Illegal move: " + " ".join(args), file=sys.stderr)
            return False

        if (
            not (0 <= x < self.width)
            or not (0 <= y < self.height)
            or self.board[y][x] != 0
        ):
            print("Illegal move: " + " ".join(args), file=sys.stderr)
            return False

        if self.p1_score >= self.score_cutoff or self.p2_score >= self.score_cutoff:
            print("Illegal move: " + " ".join(args), "game ended.", file=sys.stderr)
            return False

        self.make_move(x, y)
        return True

    def score(self, args):
        p1_score, p2_score = self.calculate_score()
        print(p1_score, p2_score)
        return True

    def get_moves(self):
        moves = []
        for y in range(self.height):
            for x in range(self.width):
                if self.board[y][x] == 0:
                    moves.append((x, y))
        # Sort by distance from center for better move ordering
        center_x = self.width / 2 - 0.5
        center_y = self.height / 2 - 0.5
        moves.sort(key=lambda m: abs(m[0] - center_x) + abs(m[1] - center_y))
        return moves

    def make_move(self, x, y):
        self.board[y][x] = self.to_play
        self.to_play = 3 - self.to_play  # Faster toggle

    def undo_move(self, x, y):
        self.board[y][x] = 0
        self.to_play = 3 - self.to_play

    def calculate_score(self):
        p1_score = 0
        p2_score = self.handicap

        for y in range(self.height):
            for x in range(self.width):
                c = self.board[y][x]
                if c != 0:
                    lone_piece = True
                    # Horizontal
                    hl = 1
                    if x == 0 or self.board[y][x - 1] != c:
                        x1 = x + 1
                        while x1 < self.width and self.board[y][x1] == c:
                            hl += 1
                            x1 += 1
                    else:
                        lone_piece = False
                    # Vertical
                    vl = 1
                    if y == 0 or self.board[y - 1][x] != c:
                        y1 = y + 1
                        while y1 < self.height and self.board[y1][x] == c:
                            vl += 1
                            y1 += 1
                    else:
                        lone_piece = False
                    # Diagonal
                    dl = 1
                    if y == 0 or x == 0 or self.board[y - 1][x - 1] != c:
                        x1 = x + 1
                        y1 = y + 1
                        while (
                            x1 < self.width
                            and y1 < self.height
                            and self.board[y1][x1] == c
                        ):
                            dl += 1
                            x1 += 1
                            y1 += 1
                    else:
                        lone_piece = False
                    # Anti-diagonal
                    al = 1
                    if y == 0 or x == self.width - 1 or self.board[y - 1][x + 1] != c:
                        x1 = x - 1
                        y1 = y + 1
                        while x1 >= 0 and y1 < self.height and self.board[y1][x1] == c:
                            al += 1
                            x1 -= 1
                            y1 += 1
                    else:
                        lone_piece = False

                    for line_length in [hl, vl, dl, al]:
                        if line_length > 1:
                            if c == 1:
                                p1_score += 2 ** (line_length - 1)
                            else:
                                p2_score += 2 ** (line_length - 1)

                    if hl == vl == dl == al == 1 and lone_piece:
                        if c == 1:
                            p1_score += 1
                        else:
                            p2_score += 1
        return p1_score, p2_score

    def get_relative_score(self):
        p1_score, p2_score = self.calculate_score()
        if self.to_play == 1:
            score = p1_score - p2_score
        else:
            score = p2_score - p1_score

        if p1_score >= self.score_cutoff or p2_score >= self.score_cutoff:
            return True, score

        # Check if board is full
        for y in range(self.height):
            for x in range(self.width):
                if self.board[y][x] == 0:
                    return False, score
        return True, score

    def get_board_hash(self):
        # More efficient hashing than str(self.board)
        return tuple(tuple(row) for row in self.board) + (self.to_play,)

    def negamax_alpha_beta(self, alpha, beta, depth, max_depth):
        if time.time() >= self.end_time:
            raise TimeoutError()

        board_hash = self.get_board_hash()

        # Check transposition table
        if board_hash in self.tt:
            tt_depth, tt_value, tt_valid, tt_move = self.tt[board_hash]
            if tt_depth >= max_depth - depth and tt_valid:
                return tt_value, True, tt_move

        # Check terminal state
        terminal, score = self.get_relative_score()
        if terminal:
            self.tt[board_hash] = (max_depth - depth, score, True, None)
            return score, True, None

        # Check depth limit
        if depth >= max_depth:
            self.tt[board_hash] = (0, score, False, None)
            return score, False, None

        # Get moves with TT move ordering
        moves = self.get_moves()
        if board_hash in self.tt and self.tt[board_hash][3] is not None:
            tt_move = self.tt[board_hash][3]
            if tt_move in moves:
                moves.remove(tt_move)
                moves.insert(0, tt_move)

        best_value = -float("inf")
        best_move = None
        all_valid = True

        for move in moves:
            self.make_move(*move)
            child_value, child_valid, _ = self.negamax_alpha_beta(
                -beta, -alpha, depth + 1, max_depth
            )
            self.undo_move(*move)

            value = -child_value
            all_valid = all_valid and child_valid

            if value > best_value:
                best_value = value
                best_move = move

            alpha = max(alpha, value)
            if alpha >= beta:
                break

        self.tt[board_hash] = (max_depth - depth, best_value, all_valid, best_move)
        return best_value, all_valid, best_move

    def genmove(self, args):
        # Use 90% of time limit for safety
        self.end_time = time.time() + (self.time_limit * 0.9)

        best_move = None
        best_depth = 0

        try:
            for depth in range(1, 100):  # Iterative deepening
                if time.time() >= self.end_time:
                    break

                _, valid, move = self.negamax_alpha_beta(
                    -float("inf"), float("inf"), 0, depth
                )

                if move is not None:
                    best_move = move
                    best_depth = depth

                if valid:  # Solved the game
                    break

        except TimeoutError:
            pass

        # Fallback to first available move if something went wrong
        if best_move is None:
            moves = self.get_moves()
            if moves:
                best_move = moves[0]
            else:
                print("0 0")  # Should never happen
                return False

        self.make_move(*best_move)
        print(best_move[0], best_move[1])
        return True


if __name__ == "__main__":
    interface = CommandInterface()
    interface.main_loop()

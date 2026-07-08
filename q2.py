"""
Sokoban Solver using SAT (Boilerplate)
--------------------------------------
Instructions:
- Implement encoding of Sokoban into CNF.
- Use PySAT to solve the CNF and extract moves.
- Ensure constraints for player movement, box pushes, and goal conditions.

Grid Encoding:
- 'P' = Player
- 'B' = Box
- 'G' = Goal
- '#' = Wall
- '.' = Empty space
"""

from pysat.formula import CNF
from pysat.solvers import Solver

# Directions for movement
DIRS = {'U': (-1, 0), 'D': (1, 0), 'L': (0, -1), 'R': (0, 1)}
#indexing for directions
DIR_INDEX = {'U':0,'D':1,'L':2,'R':3}
IDX_DIR = {v:k for k,v in DIR_INDEX.items()}

#function defined for checking the boundary conditions in grid
def in_bounds(n,m,x,y):
    return 0 <= x < n and 0 <= y < m

class SokobanEncoder:
    def __init__(self, grid, T):
        """
        Initialize encoder with grid and time limit.

        Args:
            grid (list[list[str]]): Sokoban grid.
            T (int): Max number of steps allowed.
        """
        self.grid = grid
        self.T = T
        self.N = len(grid)
        self.M = len(grid[0])

        self.goals = []
        self.boxes = []
        self.player_start = None

        # TODO: Parse grid to fill self.goals, self.boxes, self.player_start
        self._parse_grid()

        self.num_boxes = len(self.boxes)
        self.cnf = CNF()
        
        #non-wall free-cells
        self.free_cells = [(i,j) for i in range(self.N) for j in range(self.M) if self.grid[i][j] != '#']
        # introduce variables for number of propositions possible for a player,boxes and directions
        self.player_prop = (self.T+1) * self.N * self.M     
        self.box_prop = self.num_boxes * (self.T+1) * self.N * self.M  
        self.dir_prop = self.T * 4   

    def _parse_grid(self):
        """Parse grid to find player, boxes, and goals."""
        # TODO: Implement parsing logic
        for i in range(self.N):
            for j in range(self.M):
                c = self.grid[i][j]
                if c == 'P':
                    self.player_start = (i, j)
                elif c == 'B':
                    self.boxes.append((i, j))
                elif c == 'G':
                    self.goals.append((i, j))

    # ---------------- Variable Encoding ----------------
    def var_player(self, x, y, t):
        """
        Variable ID for player at (x, y) at time t.
        """
        # TODO: Implement encoding scheme
        return t*(self.N*self.M) + (x*self.M) + y + 1

    def var_box(self, b, x, y, t):
        """
        Variable ID for box b at (x, y) at time t.
        """
        # TODO: Implement encoding scheme
        return self.player_prop + b*((self.T+1)*self.N*self.M) + t*(self.N*self.M) + (x*self.M + y) + 1

    
    #-----------------required helper functions-------------
    def at_least_one(self, literals):
        if literals:
            self.cnf.append(literals[:])

    def at_most_one(self, literals):
        for i in range(len(literals)):
            for j in range(i+1, len(literals)):
                self.cnf.append([-literals[i], -literals[j]])

    def exactly_one(self, literals):
        self.at_least_one(literals)
        self.at_most_one(literals)
        
    def var_dir(self, d, t):
        # d in {0,1,2,3} for U,D,L,R and t in [0..T-1] representing the direction at time t
        return self.player_prop + self.box_prop + t*4 + d + 1
        
     
    # ---------------- Encoding Logic ----------------
    def encode(self):
        """
        Build CNF constraints for Sokoban:
        - Initial state
        - Valid moves (player + box pushes)
        - Non-overlapping boxes
        - Goal condition at final timestep
        """
        # TODO: Add constraints for:
        # 1. Initial conditions
        # 2. Player movement
        # 3. Box movement (push rules)
        # 4. Non-overlap constraints
        # 5. Goal conditions
        # 6. Other conditions
        
        # initial positions
        self.cnf.append([self.var_player(self.player_start[0], self.player_start[1], 0)])
        for b,(bx,by) in enumerate(self.boxes):
            self.cnf.append([self.var_box(b,bx,by,0)])

        # exactly-one player position at each t
        for t in range(self.T+1):
            self.exactly_one([self.var_player(i,j,t) for (i,j) in self.free_cells])

        # exactly-one box position for each box at each t
        for b in range(self.num_boxes):
            for t in range(self.T+1):
                self.exactly_one([self.var_box(b,i,j,t) for (i,j) in self.free_cells])

        # at-most-one box per cell at each t 
        for t in range(self.T+1):
            for x,y in self.free_cells:
                for b1 in range(self.num_boxes):
                    for b2 in range(b1+1, self.num_boxes):
                        self.cnf.append([-self.var_box(b1,x,y,t), -self.var_box(b2,x,y,t)])

        # player and box cannot share a cell at any t
        for t in range(self.T+1):
            for x,y in self.free_cells:
                for b in range(self.num_boxes):
                    self.cnf.append([-self.var_player(x,y,t), -self.var_box(b,x,y,t)])

        # exactly-one direction movement at each t 
        for t in range(self.T):
            acts = [self.var_dir(d,t) for d in range(4)]
            self.exactly_one(acts)

        # push rules
        for t in range(self.T):
            for i,j in self.free_cells:
                pijt = self.var_player(i,j,t)
                for d,(dx,dy) in enumerate([(-1,0),(1,0),(0,-1),(0,1)]):  # U,D,L,R
                    a = self.var_dir(d,t)
                    ni,nj = i+dx, j+dy
                    # if next cell(ni,nj) out of bounds or is a wall, direction movement is impossible
                    if not in_bounds(self.N,self.M,ni,nj) or self.grid[ni][nj] == '#':
                        self.cnf.append([-pijt, -a])
                        continue
                    # otherwise player must move to neighbor
                    self.cnf.append([-pijt, -a, self.var_player(ni,nj,t+1)])
                    
                    bi,bj = ni+dx, nj+dy

                    # if there is no box at (ni,nj,t)
                    for b in range(self.num_boxes):
                        for x,y in self.free_cells:
                            # if pijt & a & no box at (ni,nj ,t) & any box at (x,y,t) then any box remians same b(x,y,t+1)
                            self.cnf.append([-pijt, -a, self.var_box(b,ni,nj,t), -self.var_box(b,x,y,t), self.var_box(b,x,y,t+1)])

                    # if bi,bj not free or not in-bounds,then no direction movement for that box
                    if not in_bounds(self.N,self.M,bi,bj) or self.grid[bi][bj] == '#':
                        for b in range(self.num_boxes):
                            self.cnf.append([-pijt, -a, -self.var_box(b,ni,nj,t)])
                        continue

                    # if there is a box b at (ni,nj,t),it must move to (bi,bj)
                    for b in range(self.num_boxes):
                        self.cnf.append([-pijt, -a, -self.var_box(b,ni,nj,t), self.var_box(b,bi,bj,t+1)])
                        # if no other box at (bi,bj,t) should be there
                        for ob in range(self.num_boxes):
                            if ob == b: continue
                            self.cnf.append([-pijt, -a, -self.var_box(b,ni,nj,t), -self.var_box(ob,bi,bj,t)])
                        # no other remaining boxes ob should move 
                        for ob in range(self.num_boxes):
                            if ob == b: continue
                            for x,y in self.free_cells:
                                self.cnf.append([-pijt, -a, -self.var_box(b,ni,nj,t), -self.var_box(ob,x,y,t), self.var_box(ob,x,y,t+1)])

        # goal conditions:every box on any of the goals by time T
        if self.goals:
            for b in range(self.num_boxes):
                self.cnf.append([self.var_box(b,gx,gy,self.T) for gx,gy in self.goals])

        return self.cnf      
        


def decode(model, encoder):
    """
    Decode SAT model into list of moves ('U', 'D', 'L', 'R').

    Args:
        model (list[int]): Satisfying assignment from SAT solver.
        encoder (SokobanEncoder): Encoder object with grid info.

    Returns:
        list[str]: Sequence of moves.
    """
    N, M, T = encoder.N, encoder.M, encoder.T

    # TODO: Map player positions at each timestep to movement directions
    # we have already defined function var_dir to map a direction the player moves at each time t hence we can get position of player at t+1 by player at t + direction of movement 
    model_set = set(l for l in model if l > 0)
    moves = []
    for t in range(T):
        # Prefer explicit action decoding
        for d in range(4):
            if encoder.var_dir(d,t) in model_set:
                moves.append(IDX_DIR[d])
                break
    return moves
    
def solve_sokoban(grid, T):
    """
    DO NOT MODIFY THIS FUNCTION.

    Solve Sokoban using SAT encoding.

    Args:
        grid (list[list[str]]): Sokoban grid.
        T (int): Max number of steps allowed.

    Returns:
        list[str] or "unsat": Move sequence or unsatisfiable.
    """
    encoder = SokobanEncoder(grid, T)
    cnf = encoder.encode()

    with Solver(name='g3') as solver:
        solver.append_formula(cnf)
        if not solver.solve():
            return -1

        model = solver.get_model()
        if not model:
            return -1

        return decode(model, encoder)



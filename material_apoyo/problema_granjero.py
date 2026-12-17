"""GRAPH-SEARCH generico y el problema del granjero, la cabra, el lobo y la col.

Cualquier problema sirve para graph_search si tiene:
    problem.initial_state         estado inicial
    problem.goal_test(state)      True si el estado es el objetivo
    problem.successors(state)     lista de pares (accion, estado)
"""


class Node:
    def __init__(self, state, parent=None, action=None, path_cost=0):
        self.state = state
        self.parent = parent
        self.action = action
        self.path_cost = path_cost


def expand(problem, node):
    """Devuelve la lista de nodos hijos de node (cada accion cuesta 1)"""
    children = []
    for action, state in problem.successors(node.state):
        children.append(Node(state, node, action, node.path_cost + 1))
    return children


def find_in_frontier(state, frontier):
    """Devuelve el nodo de la frontier con ese estado, o None si no esta."""
    for node in frontier:
        if node.state == state:
            return node
    return None


def solution(node):
    """Devuelve la lista de nodos desde el inicial hasta node."""
    path = []
    while node is not None:
        path.append(node)
        node = node.parent
    path.reverse()
    return path


def graph_search(problem):
    frontier = [Node(problem.initial_state)]
    explored = set()

    while frontier:
        # select: saca un elemento de la lista, depende de como se implemente es un algoritmo
        node = frontier.pop(0)

        if problem.goal_test(node.state):
            return solution(node)

        explored.add(node.state)

        expanded_nodes = expand(problem, node)
        for successor in expanded_nodes:
            # Si existe, nodo en frontea con este mismo estado
            existing_node_frontier = find_in_frontier(successor.state, frontier)

            # Si el estado no esta explorado ni en frantera, se añade a la frontera para
            # ser explorado más adelante
            if successor.state not in explored and existing_node_frontier is None:
                frontier.append(successor)

            # Si el estado esta en la frontera y el nuevo es mas barato, sustituir el nodo
            # anterior por este (mismo estado)
            elif existing_node_frontier is not None and successor.path_cost < existing_node_frontier.path_cost:
                position = frontier.index(existing_node_frontier)
                frontier[position] = successor

    return None


# Parte especifica: el problema del granjero
class FarmerProblem:
    # Un estado es una tupla (granjero, cabra, lobo, col).
    # 0 = orilla izquierda, 1 = orilla derecha
    initial_state = (0, 0, 0, 0)
    goal_state = (1, 1, 1, 1)

    names = ["Granjero", "Cabra", "Lobo", "Col"]

    def goal_test(self, state):
        return state == self.goal_state

    def is_valid(self, state):
        """Un estado es valido si nadie se come a nadie."""

        # Desempaquetado de tupla: asigna en orden el valor correspondiente
        # de state a cada elemento
        farmer, goat, wolf, cabbage = state

        # el lobo se come a la cabra si el granjero no esta con ellos
        if goat == wolf and farmer != goat:
            return False

        # la cabra se come la col si el granjero no esta con ellas
        if goat == cabbage and farmer != goat:
            return False

        return True

    def successors(self, state):
        """Devuelve una lista de pares (accion, estado valido)."""
        farmer, goat, wolf, cabbage = state

        # (accion, estado al que lleva), sin comprobar todavia si es valido
        moves = [("El granjero cruza solo", (1 - farmer, goat, wolf, cabbage))]

        # solo puede llevar a quien esta en su misma orilla
        if goat == farmer:
            moves.append(("El granjero lleva a la cabra", (1 - farmer, 1 - goat, wolf, cabbage)))
        if wolf == farmer:
            moves.append(("El granjero lleva al lobo", (1 - farmer, goat, 1 - wolf, cabbage)))
        if cabbage == farmer:
            moves.append(("El granjero lleva la col", (1 - farmer, goat, wolf, 1 - cabbage)))

        result = []
        for action, new_state in moves:
            if self.is_valid(new_state):
                result.append((action, new_state))
        return result

    def show_state(self, state):
        left = []
        right = []
        for name, side in zip(self.names, state):
            if side == 0:
                left.append(name)
            else:
                right.append(name)

        print("  IZQUIERDA:", ", ".join(left) if left else "-")
        print("  DERECHA:  ", ", ".join(right) if right else "-")


# Ejecucion
if __name__ == "__main__":
    problem = FarmerProblem()
    path = graph_search(problem)

    if path is None:
        print("No se encontro solucion.")
    else:
        for i, node in enumerate(path):
            print()
            if node.action is None:
                print("Paso", i, "- Estado inicial")
            else:
                print("Paso", i, "-", node.action)
            problem.show_state(node.state)

        print()
        print("Coste de la solucion:", path[-1].path_cost)

"""
Practica 4: Localizacion con HMM -- CasaRobot.

Ver practicas_IA_2026.md (seccion 8) y practica4_hmm.tex para el
enunciado formal.

El robot no sabe donde esta dentro de la casa (paredes reales, no una
rejilla abierta). Mantiene una creencia bel(x,y) -- una distribucion de
probabilidad sobre las celdas libres -- y la actualiza con dos pasos de
un HMM: prediccion (move, tras cada accion) y correccion (observation,
tras cada lectura del sensor de contacto con paredes). El movimiento es
DIRIGIDO (no un paseo aleatorio) y no hay balizas: toda la informacion
espacial viene de las paredes de la casa generada.

La ultima parte (Preguntas 7 y 8) anade la toma de decisiones del Tema 10:
con el mismo modelo de transicion, el robot calcula mediante value
iteration los valores Q(s,a) para llegar a una celda objetivo (goal), y
navega hasta ella decidiendo sobre su CREENCIA (no conoce su posicion).

Ejecuta el fichero tal cual para ver la casa generada (nada de lo que
hay que implementar se llama todavia):
    python3 practica4_enunciado.py --seed 42
"""

from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "common"))
from house_world import DIRECTIONS, HouseWorld, Robot  # noqa: E402

Coord = Tuple[int, int]
WallPattern = Dict[str, bool]

# Modelo de sensor: P(medido = patron real) = 0.7; para cada uno de los 4
# patrones que difieren en exactamente 1 bit, 0.075 (0.7 + 4*0.075 = 1.0).
SENSOR_MATCH_PROB = 0.7
SENSOR_ONE_BIT_FLIP_PROB = 0.075

# Problema de decision (Preguntas 7 y 8): MDP sobre las celdas libres, con
# el mismo modelo de transicion que move(). Recompensa por transicion
# R(s,a,s'): GOAL_REWARD al entrar en el goal, STEP_REWARD en cualquier
# otro paso. El goal es terminal: V(goal) = 0 y no se actua desde el.
GAMMA = 0.9
STEP_REWARD = -1.0
GOAL_REWARD = 10.0
MOVE_ACTIONS: Tuple[str, ...] = ("N", "S", "E", "W")


class LocalizingRobot:
    """
    Creencia bel(x,y) del robot sobre su propia posicion dentro de una
    HouseWorld, mantenida y actualizada mediante un HMM.
    """

    def __init__(self, world: HouseWorld, *, move_success_prob: float = 0.8) -> None:
        self.world = world
        self.move_success_prob = move_success_prob
        free_cells = [
            (x, y)
            for y in range(1, world.height + 1)
            for x in range(1, world.width + 1)
            if world.is_free(x, y)
        ]
        self.belief: Dict[Coord, float] = {cell: 1.0 / len(free_cells) for cell in free_cells}

    # ------------------------------------------------------------------
    # Pregunta 1
    # ------------------------------------------------------------------

    def init_pose(self, x0: int, y0: int) -> None:
        """Fija una creencia inicial determinista: bel(x0,y0)=1, el resto 0."""
        raise NotImplementedError("TODO: bel(x0,y0)=1.0, bel(cualquier otra celda)=0.0")

    def most_likely_pose(self) -> Tuple[Coord, float]:
        """Dado: la celda con mayor creencia, y su probabilidad."""
        best_cell = max(self.belief, key=self.belief.get)
        return best_cell, self.belief[best_cell]

    # ------------------------------------------------------------------
    # Pregunta 2: paso de prediccion (modelo de movimiento)
    # ------------------------------------------------------------------

    def move(self, action: str) -> None:
        """
        Paso de prediccion del HMM:
            bel_{t+1}(x2,y2) = sum_{x,y} P(x2,y2 | x,y,action) * bel_t(x,y)

        Modelo de movimiento dirigido: `action` en {N,S,E,W,STAY}.
          - "STAY": el robot se queda siempre donde esta (determinista).
          - N/S/E/W: si la celda destino es libre, se llega a ella con
            probabilidad move_success_prob y se permanece en el origen
            con probabilidad (1 - move_success_prob); si la celda destino
            es un muro, toda la masa se queda en el origen (no puede
            "salir" de la casa).
        """
        raise NotImplementedError(
            "TODO: construye new_belief (diccionario a 0.0 en todas las celdas); "
            "para cada (x,y) con bel_t(x,y)>0: si action=='STAY', suma toda su masa a (x,y); "
            "si no, calcula dest=(x+dx,y+dy) con DIRECTIONS[action]; si world.is_free(*dest), "
            "reparte move_success_prob a dest y (1-move_success_prob) a (x,y); "
            "si no es libre, toda la masa se queda en (x,y). Al final, self.belief = new_belief"
        )

    # ------------------------------------------------------------------
    # Pregunta 3: modelo del sensor de contacto con paredes
    # ------------------------------------------------------------------

    def wall_pattern_at(self, x: int, y: int) -> WallPattern:
        """El patron de contacto con paredes REAL en (x,y) (sin ruido)."""
        raise NotImplementedError(
            "TODO: {d: self.world.is_wall(x+dx, y+dy) for d, (dx,dy) in DIRECTIONS.items()}"
        )

    def sensor_likelihood(self, measured: WallPattern, true_pattern: WallPattern) -> float:
        """
        P(Z=measured | patron real = true_pattern):
          0.7 si coinciden en las 4 direcciones;
          0.075 por cada direccion en la que difieren, si difieren en
          EXACTAMENTE una (4 patrones posibles, 0.075 cada uno);
          0 si difieren en 2 o mas.
        """
        raise NotImplementedError(
            "TODO: cuenta en cuantas direcciones difieren measured y true_pattern; "
            "0 diferencias -> SENSOR_MATCH_PROB; 1 diferencia -> SENSOR_ONE_BIT_FLIP_PROB; 2+ -> 0.0"
        )

    # ------------------------------------------------------------------
    # Pregunta 4: paso de correccion (observacion)
    # ------------------------------------------------------------------

    def observation(self, measured: WallPattern) -> None:
        """
        Paso de correccion del HMM: multiplica cada bel(x,y) por la
        verosimilitud de haber medido `measured` estando en (x,y), y
        normaliza para que vuelva a sumar 1.
        """
        raise NotImplementedError(
            "TODO: para cada (x,y) en self.belief, multiplica bel(x,y) por "
            "sensor_likelihood(measured, wall_pattern_at(x,y)); despues normaliza "
            "(divide cada valor por la suma total de self.belief)"
        )

    # ------------------------------------------------------------------
    # Dado: misma formula de transicion que la Pregunta 2, pero para una
    # unica pareja (origen, destino) en vez de para toda la creencia --
    # la usa la Pregunta 6 (Viterbi), que necesita evaluarla celda a celda.
    # ------------------------------------------------------------------

    def transition_probability(self, x: int, y: int, x2: int, y2: int, action: str) -> float:
        """P((x2,y2) | (x,y), action): igual modelo de movimiento que move() (Pregunta 2)."""
        if action == "STAY":
            return 1.0 if (x2, y2) == (x, y) else 0.0
        dx, dy = DIRECTIONS[action]
        dest = (x + dx, y + dy)
        dest_free = self.world.is_free(*dest)
        if (x2, y2) == dest and dest_free:
            return self.move_success_prob
        if (x2, y2) == (x, y):
            return 1.0 if not dest_free else (1.0 - self.move_success_prob)
        return 0.0

    # ------------------------------------------------------------------
    # Pregunta 6 (opcional): explicacion mas probable (Viterbi)
    # ------------------------------------------------------------------

    def most_likely_trajectory(
        self,
        start_belief: Dict[Coord, float],
        actions: List[str],
        observations: List[WallPattern],
    ) -> List[Coord]:
        """
        Pregunta 6 (opcional). Algoritmo de Viterbi: la secuencia de
        posiciones x_0..x_T que MAXIMIZA P(x_0..x_T | z_0..z_T, a_0..a_{T-1}) --
        no la que se obtendria encadenando el most_likely_pose() de cada
        paso de filtrado por separado (eso no tiene por que ser una
        trayectoria fisicamente valida). len(observations) debe ser
        len(actions) + 1 (una observacion inicial mas una por cada accion).
        """
        raise NotImplementedError(
            "TODO: programacion dinamica hacia adelante guardando, para cada instante t y cada "
            "celda, la probabilidad de la MEJOR trayectoria que termina ahi (delta) y de que celda "
            "viene (psi, para reconstruir el camino al final). Usa transition_probability (dado) y "
            "sensor_likelihood/wall_pattern_at (Pregunta 3) en cada paso; al final, reconstruye el "
            "camino desde argmax(delta en el ultimo instante) siguiendo psi hacia atras"
        )

    # ------------------------------------------------------------------
    # Dado (Preguntas 7 y 8): sucesores posibles y funcion de recompensa
    # ------------------------------------------------------------------

    def successor_candidates(self, x: int, y: int, action: str) -> List[Coord]:
        """
        Las celdas (x2,y2) con P((x2,y2) | (x,y), action) > 0: como mucho
        la celda destino (si es libre) y la propia celda de origen. Evita
        recorrer TODAS las celdas de la casa en la suma de q_value.
        """
        if action == "STAY":
            return [(x, y)]
        dx, dy = DIRECTIONS[action]
        dest = (x + dx, y + dy)
        return [dest, (x, y)] if self.world.is_free(*dest) else [(x, y)]

    def reward(self, x: int, y: int, x2: int, y2: int, goal: Coord) -> float:
        """R(s,a,s'): GOAL_REWARD si la transicion entra en el goal; STEP_REWARD si no."""
        return GOAL_REWARD if (x2, y2) == goal else STEP_REWARD

    # ------------------------------------------------------------------
    # Pregunta 7: decidir con value iteration
    # ------------------------------------------------------------------

    def q_value(
        self, x: int, y: int, action: str, values: Dict[Coord, float], goal: Coord, *, gamma: float = GAMMA
    ) -> float:
        """
        Q(s,a) = sum_{s'} P(s' | s,a) * [R(s,a,s') + gamma * V(s')]
        con s=(x,y), usando transition_probability, successor_candidates y
        reward (dados).
        """
        raise NotImplementedError(
            "TODO: suma, para cada (x2,y2) en successor_candidates(x,y,action), "
            "transition_probability(x,y,x2,y2,action) * (reward(x,y,x2,y2,goal) + gamma*values[(x2,y2)])"
        )

    def value_iteration(
        self, goal: Coord, *, gamma: float = GAMMA, tolerance: float = 1e-6, max_iterations: int = 10_000
    ) -> Dict[Coord, float]:
        """
        Value iteration sobre las celdas libres (las claves de self.belief):
            V_0(s) = 0;  V_{k+1}(s) = max_a Q_k(s,a)   (s != goal),  V(goal) = 0.
        Actualizacion SINCRONA (V_{k+1} se calcula entero a partir de V_k).
        Para cuando el mayor cambio |V_{k+1}(s) - V_k(s)| es menor que tolerance.
        """
        raise NotImplementedError(
            "TODO: values = {celda: 0.0 para cada celda de self.belief}; repite: construye new_values "
            "(0.0 en el goal; en el resto, el maximo de q_value(..., values, goal, gamma=gamma) sobre "
            "MOVE_ACTIONS), calcula el mayor cambio respecto a values, haz values = new_values y para si "
            "el cambio es menor que tolerance (o al llegar a max_iterations). Devuelve values"
        )

    def greedy_policy(
        self, values: Dict[Coord, float], goal: Coord, *, gamma: float = GAMMA
    ) -> Dict[Coord, str]:
        """pi(s) = argmax_a Q(s,a) para cada celda libre distinta del goal."""
        raise NotImplementedError(
            "TODO: diccionario {celda: accion de MOVE_ACTIONS con mayor q_value(...)} "
            "para cada celda de values salvo el goal"
        )

    # ------------------------------------------------------------------
    # Pregunta 8: decidir sobre la creencia (QMDP)
    # ------------------------------------------------------------------

    def choose_action(self, values: Dict[Coord, float], goal: Coord, *, gamma: float = GAMMA) -> str:
        """
        El robot no conoce su celda: elige la accion que maximiza la Q
        esperada bajo su creencia actual,
            a* = argmax_a sum_s bel(s) * Q(s,a),
        ignorando la masa que ya esta en el goal (estado terminal: Q = 0).
        """
        raise NotImplementedError(
            "TODO: para cada accion de MOVE_ACTIONS, suma bel(s) * q_value(s, accion, values, goal, gamma=gamma) "
            "sobre las celdas s con bel(s) > 0 y distintas del goal; devuelve la accion con mayor suma"
        )


# ------------------------------------------------------------------
# Infraestructura de demo (dada: no es TODO)
# ------------------------------------------------------------------


def simulate_directed_move(robot: Robot, action: str, rng: random.Random, *, move_success_prob: float = 0.8) -> None:
    """
    Dado: ejecuta `action` sobre un Robot REAL con el modelo de
    movimiento dirigido (0.8 de exito si la celda destino es libre; si
    no, o con probabilidad 0.2, el robot se queda quieto). El robot no
    "sabe" si tuvo exito -- eso es justo lo que LocalizingRobot.move()
    tiene que marginalizar.
    """
    if action == "STAY":
        return
    dx, dy = DIRECTIONS[action]
    dest = (robot.x + dx, robot.y + dy)
    if robot.world.is_free(*dest) and rng.random() < move_success_prob:
        robot.move(action)


def simulate_noisy_wall_observation(true_pattern: WallPattern, rng: random.Random) -> WallPattern:
    """
    Dado: simula la lectura ruidosa del sensor de contacto a partir del
    patron real, con el modelo 0.7 / 0.075x4 (Pregunta 3).
    """
    noisy = dict(true_pattern)
    if rng.random() >= SENSOR_MATCH_PROB:
        flip = rng.choice(list(DIRECTIONS.keys()))
        noisy[flip] = not noisy[flip]
    return noisy


ARROWS = {"N": "^", "S": "v", "E": ">", "W": "<"}


def policy_text(world: HouseWorld, policy: Dict[Coord, str], goal: Coord) -> str:
    """Dado: dibuja la politica como una flecha por celda ('#' muro, 'G' goal)."""
    rows = []
    for y in range(1, world.height + 1):
        row = []
        for x in range(1, world.width + 1):
            if (x, y) == goal:
                row.append("G")
            elif (x, y) in policy:
                row.append(ARROWS[policy[(x, y)]])
            else:
                row.append("#")
        rows.append(" ".join(row))
    return "\n".join(rows)


def default_goal(world: HouseWorld, start: Coord) -> Coord:
    """Dado: el centro de la habitacion cuyo centro esta mas lejos (Manhattan) de start."""
    return max(
        (room.center() for room in world.rooms if world.is_free(*room.center())),
        key=lambda c: abs(c[0] - start[0]) + abs(c[1] - start[1]),
    )


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Práctica 4 (localización con HMM) sobre una CasaRobot.")
    parser.add_argument("--width", type=int, default=20)
    parser.add_argument("--height", type=int, default=14)
    parser.add_argument("--rooms", type=int, default=5)
    parser.add_argument("--steps", type=int, default=8)
    parser.add_argument("--move-success-prob", type=float, default=0.8)
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--no-color", action="store_true")
    parser.add_argument("--goal", type=int, nargs=2, metavar=("X", "Y"), default=None,
                        help="celda objetivo para las Preguntas 7-8 (por defecto, el centro de la habitación más lejana)")
    parser.add_argument("--nav-steps", type=int, default=80,
                        help="máximo de pasos de navegación hacia el goal (Pregunta 8)")
    parser.add_argument(
        "--unknown-start", action="store_true",
        help="empieza con creencia uniforme (posición realmente desconocida) en vez de con init_pose",
    )
    return parser


def main() -> None:
    args = _build_arg_parser().parse_args()
    use_color = not args.no_color
    rng = random.Random(args.seed)

    world = HouseWorld(args.width, args.height, num_rooms=args.rooms, seed=args.seed)
    true_robot = Robot(world)
    localizer = LocalizingRobot(world, move_success_prob=args.move_success_prob)

    # precision=3 formatea cada valor como "0.023" (5 caracteres): con el
    # cell_width=3 por defecto, _fit_text no lo consideraría "cabe" y
    # rellenaría todas las celdas con "###" en vez de mostrar el número
    # (mismo motivo por el que --demo-heat de house_world.py usa
    # heat_width = max(cell_width, 7)).
    heat_kwargs = dict(precision=3, cell_width=7, use_color=use_color)

    print(f"CasaRobot: {world.width}x{world.height}, {len(world.rooms)} habitaciones, seed={args.seed}")
    print(f"Posición real inicial: {true_robot.pos}\n")
    print("Creencia inicial (uniforme sobre las celdas libres):")
    world.print(robot_pos=true_robot.pos, heat=localizer.belief, **heat_kwargs)

    # ----------------------------------------------------------------
    # Paso 2: Q1 -- init_pose (opcional, simplifica la demo: sin ella
    # la posición inicial es realmente desconocida, ver --unknown-start)
    # ----------------------------------------------------------------
    # if not args.unknown_start:
    #     localizer.init_pose(*true_robot.pos)
    #     print("\nCreencia tras init_pose (posición conocida):")
    #     world.print(robot_pos=true_robot.pos, heat=localizer.belief, **heat_kwargs)

    # ----------------------------------------------------------------
    # Paso 3: Q3+Q4 -- primera observación
    # ----------------------------------------------------------------
    # initial_pattern = true_robot.wall_contact()
    # localizer.observation(simulate_noisy_wall_observation(initial_pattern, rng))
    # print("\nTras la primera observación:")
    # world.print(robot_pos=true_robot.pos, heat=localizer.belief, **heat_kwargs)

    # ----------------------------------------------------------------
    # Paso 4-5: Q2+Q4 -- bucle de movimiento + observación (Q5: pipeline completo)
    # ----------------------------------------------------------------
    # for step in range(1, args.steps + 1):
    #     action = rng.choice(list(DIRECTIONS.keys()))
    #     simulate_directed_move(true_robot, action, rng, move_success_prob=args.move_success_prob)
    #     localizer.move(action)
    #     measured = simulate_noisy_wall_observation(true_robot.wall_contact(), rng)
    #     localizer.observation(measured)
    #     print(f"\nPaso {step}: acción intentada {action}. Posición real: {true_robot.pos}")
    #     world.print(robot_pos=true_robot.pos, heat=localizer.belief, **heat_kwargs)
    #
    # guess, confidence = localizer.most_likely_pose()
    # print(f"\nEstimación final: {guess} (confianza {confidence:.3f}) -- posición real: {true_robot.pos}")

    # ----------------------------------------------------------------
    # Paso 6 (opcional): Q6 -- most_likely_trajectory
    # ----------------------------------------------------------------
    # (repite el bucle anterior guardando actions/observations en listas,
    # y compara localizer.most_likely_trajectory(...) con las posiciones
    # reales del robot en cada instante)

    # ----------------------------------------------------------------
    # Paso 8: Q7 -- value iteration y política hacia un goal
    # ----------------------------------------------------------------
    # goal = tuple(args.goal) if args.goal else default_goal(world, true_robot.pos)
    # values = localizer.value_iteration(goal)
    # policy = localizer.greedy_policy(values, goal)
    # print(f"\nValores V*(s) hacia el goal {goal}:")
    # world.print(heat=values, precision=1, cell_width=7, use_color=use_color)
    # print("\nPolítica greedy (una acción por celda):")
    # print(policy_text(world, policy, goal))

    # ----------------------------------------------------------------
    # Paso 9: Q8 -- llegar al goal decidiendo sobre la creencia
    # (el episodio termina cuando el robot REAL llega: lo detecta el
    # entorno, no el robot)
    # ----------------------------------------------------------------
    # steps_used = 0
    # for step in range(1, args.nav_steps + 1):
    #     if true_robot.pos == goal:
    #         break
    #     guess, confidence = localizer.most_likely_pose()
    #     action = localizer.choose_action(values, goal)
    #     simulate_directed_move(true_robot, action, rng, move_success_prob=args.move_success_prob)
    #     localizer.move(action)
    #     localizer.observation(simulate_noisy_wall_observation(true_robot.wall_contact(), rng))
    #     steps_used = step
    #     print(f"Navegación {step}: creía estar en {guess} ({confidence:.2f}) -> {action}; posición real {true_robot.pos}")
    #
    # status = f"LLEGÓ en {steps_used} pasos" if true_robot.pos == goal else "no llegó"
    # print(f"\nGoal {goal}: posición real {true_robot.pos} -> {status}")


if __name__ == "__main__":  # pragma: no cover
    main()

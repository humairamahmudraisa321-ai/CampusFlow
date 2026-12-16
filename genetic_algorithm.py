"""Stage 1: Genetic Algorithm (section 9)."""
import random
import config
from fitness import evaluate


def random_gene(p, s, rng):
    """Random gene; prefer rooms that are big enough (better start, see section 9 step 1)."""
    ok = [i for i, (_, cap) in enumerate(p.rooms) if cap >= s.students] or list(range(len(p.rooms)))
    return (rng.choice(ok), rng.randrange(p.n_days), rng.choice(s.allowed))   # period only inside the group's slot


def random_timetable(p, rng):
    return [random_gene(p, s, rng) for s in p.sessions]


def tournament(pop, fits, k, rng):
    idx = rng.sample(range(len(pop)), k)
    return pop[min(idx, key=lambda i: fits[i])]          # fits holds penalties (lower = better)


def crossover(a, b, rng):
    """Uniform crossover at the level of whole sessions (keeps each gene consistent)."""
    return [x if rng.random() < 0.5 else y for x, y in zip(a, b)]


def mutate(tt, p, rate, rng):
    tt = list(tt)
    for i, s in enumerate(p.sessions):
        if rng.random() < rate:
            r, d, t = tt[i]
            what = rng.choice(("room", "day", "slot", "all"))
            if what == "room":
                r = random_gene(p, s, rng)[0]
            elif what == "day":
                d = rng.randrange(p.n_days)
            elif what == "slot":
                t = rng.choice(s.allowed)
            else:
                r, d, t = random_gene(p, s, rng)
            tt[i] = (r, d, t)
    return tt


def run_ga(p, pop_size=config.POP_SIZE, generations=config.GENERATIONS,
           crossover_rate=config.CROSSOVER_RATE, mutation_rate=config.MUTATION_RATE,
           tournament_size=config.TOURNAMENT_SIZE, elite=config.ELITE_COUNT,
           stagnation=config.STAGNATION_LIMIT, rng=None, progress=None):
    """Returns (best_timetable, best_penalty, history). history = best penalty per generation."""
    rng = rng or random.Random()
    pop = [random_timetable(p, rng) for _ in range(pop_size)]
    history, best, best_pen, stale = [], None, float("inf"), 0

    for gen in range(generations):
        pens = [evaluate(t, p)[0] for t in pop]
        order = sorted(range(pop_size), key=lambda i: pens[i])
        if pens[order[0]] < best_pen:
            best, best_pen, stale = list(pop[order[0]]), pens[order[0]], 0
        else:
            stale += 1
        history.append(best_pen)
        if progress:
            progress(gen, best_pen)

        # termination: perfect hard-feasible AND zero soft penalty, or stagnation
        if best_pen == 0 or stale >= stagnation:
            break

        new_pop = [list(pop[i]) for i in order[:elite]]              # elitism
        while len(new_pop) < pop_size:
            p1 = tournament(pop, pens, tournament_size, rng)
            p2 = tournament(pop, pens, tournament_size, rng)
            child = crossover(p1, p2, rng) if rng.random() < crossover_rate else list(p1)
            new_pop.append(mutate(child, p, mutation_rate, rng))
        pop = new_pop
    return best, best_pen, history

"""Stage 2: Hill Climbing (section 10) - refines the best GA timetable."""
import random
import config
from fitness import evaluate
from genetic_algorithm import random_gene


def neighbour(tt, p, rng):
    """Small change: move one session (room/slot/day) OR swap the slots of two sessions."""
    new = list(tt)
    if rng.random() < 0.7:
        i = rng.randrange(len(new))
        r, d, t = new[i]
        move = rng.choice(("room", "slot", "day", "any"))
        if move == "room":
            r = random_gene(p, p.sessions[i], rng)[0]
        elif move == "slot":
            t = rng.choice(p.sessions[i].allowed)
        elif move == "day":
            d = rng.randrange(p.n_days)
        else:
            r, d, t = random_gene(p, p.sessions[i], rng)
        new[i] = (r, d, t)
    else:
        i, j = rng.sample(range(len(new)), 2)
        (ri, di, ti), (rj, dj, tj) = new[i], new[j]
        # swap day+slot, keep rooms - but only if both sessions stay inside their own time slot
        if tj in p.sessions[i].allowed and ti in p.sessions[j].allowed:
            new[i], new[j] = (ri, dj, tj), (rj, di, ti)
    return new


def run_hill_climbing(tt, p, max_iterations=config.HC_MAX_ITERATIONS,
                      sideways_limit=config.HC_SIDEWAYS_LIMIT, rng=None):
    """Accept only improvements (plus a limited number of sideways moves).
    Returns (timetable, penalty, history)."""
    rng = rng or random.Random()
    current = list(tt)
    cur_pen = evaluate(current, p)[0]
    history, sideways = [cur_pen], 0
    for _ in range(max_iterations):
        if cur_pen == 0:
            break
        cand = neighbour(current, p, rng)
        pen = evaluate(cand, p)[0]
        if pen < cur_pen:
            current, cur_pen, sideways = cand, pen, 0
        elif pen == cur_pen and sideways < sideways_limit:
            current, sideways = cand, sideways + 1
        history.append(cur_pen)
    return current, cur_pen, history

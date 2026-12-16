"""Constraint checker + fitness evaluator, shared by GA and Hill Climbing (section 8.2/8.3).

A timetable (chromosome) is a list with one gene per session: (room_idx, day, slot).
"""
from collections import Counter, defaultdict
import config


def hard_violations(tt, p):
    """H1 teacher clash, H2 room clash, H3 capacity, H4 group clash, H6 outside the group's time slot.
    (H5 - every session placed - holds by construction: one gene per session.)
    Clashes are checked on the shared 8 AM-6 PM clock, so the overlap hours of Slot 1 and
    Slot 2 (11 AM-2 PM) can never double-book a teacher or a room."""
    teacher, room, group = Counter(), Counter(), Counter()
    cap_bad = shift_bad = 0
    for s, (r, d, t) in zip(p.sessions, tt):
        if t not in s.allowed:
            shift_bad += 1
        teacher[(s.teacher_id, d, t)] += 1
        room[(r, d, t)] += 1
        group[(s.group_id, d, t)] += 1
        if p.rooms[r][1] < s.students:
            cap_bad += 1
    clash = lambda c: sum(v - 1 for v in c.values() if v > 1)
    return {"teacher": clash(teacher), "room": clash(room),
            "group": clash(group), "capacity": cap_bad, "time_slot": shift_bad}


def soft_penalty(tt, p):
    """S1 gaps, S2 teacher runs, S3 spread, S4 room waste. Returns dict of raw counts."""
    g_day = defaultdict(list)     # (group, day) -> slots
    t_day = defaultdict(list)     # (teacher, day) -> slots
    c_day = Counter()             # (course, day) -> sessions
    g_load = defaultdict(lambda: [0] * p.n_days)
    waste = 0
    for s, (r, d, t) in zip(p.sessions, tt):
        g_day[(s.group_id, d)].append(t)
        t_day[(s.teacher_id, d)].append(t)
        c_day[(s.course_id, d)] += 1
        g_load[s.group_id][d] += 1
        if p.rooms[r][1] > config.ROOM_WASTE_RATIO * s.students:
            waste += 1

    gaps = 0
    for slots in g_day.values():
        slots = sorted(set(slots))
        gaps += sum(slots[i + 1] - slots[i] - 1 for i in range(len(slots) - 1))

    runs = 0
    for slots in t_day.values():
        slots = sorted(set(slots))
        run = 1
        for i in range(1, len(slots) + 1):
            if i < len(slots) and slots[i] == slots[i - 1] + 1:
                run += 1
            else:
                runs += max(0, run - config.MAX_TEACHER_RUN)
                run = 1

    same_day = sum(v - 1 for v in c_day.values() if v > 1)
    imbalance = sum(max(l) - min(l) for l in g_load.values())
    return {"gaps": gaps, "teacher_runs": runs, "spread": same_day + imbalance, "room_waste": waste}


def evaluate(tt, p):
    """Returns (penalty, fitness). Lower penalty = better."""
    h = sum(hard_violations(tt, p).values())
    s = soft_penalty(tt, p)
    soft = (config.W_GAP * s["gaps"] + config.W_TEACHER_RUN * s["teacher_runs"]
            + config.W_SPREAD * s["spread"] + config.W_ROOM_WASTE * s["room_waste"])
    penalty = config.W_HARD * h + soft
    return penalty, 1.0 / (1.0 + penalty)


def report(tt, p):
    h = hard_violations(tt, p)
    s = soft_penalty(tt, p)
    pen, fit = evaluate(tt, p)
    return {"hard": h, "hard_total": sum(h.values()), "soft": s, "penalty": pen, "fitness": fit}

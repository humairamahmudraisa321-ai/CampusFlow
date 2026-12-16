"""Input module: reads CSV files and validates them (FR1, FR2)."""
import csv
import os
from dataclasses import dataclass, field
import config


@dataclass
class Session:
    """One weekly class meeting of a course (fixed data; GA changes only room/day/slot)."""
    sid: int
    course_id: str
    course_name: str
    teacher_id: str
    group_id: str
    students: int
    allowed: tuple = ()              # period indexes this session may use (its group's time slot)


@dataclass
class Problem:
    sessions: list
    rooms: list                      # list of (room_id, capacity)
    teachers: dict = field(default_factory=dict)   # id -> name
    groups: dict = field(default_factory=dict)     # id -> size
    n_days: int = len(config.DAYS)
    n_slots: int = len(config.SLOT_LABELS)
    group_info: dict = field(default_factory=dict)  # id -> {"dept": ..., "shift": ...}


def _read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_problem(folder="data", n_days=None):
    teachers = {r["teacher_id"]: r["name"] for r in _read(os.path.join(folder, "teachers.csv"))}
    group_rows = _read(os.path.join(folder, "groups.csv"))
    groups = {r["group_id"]: int(r["size"]) for r in group_rows}
    group_info = {
        r["group_id"]: {"dept": (r.get("dept") or "General").strip(),
                        "shift": (r.get("shift") or config.DEFAULT_SHIFT).strip()}
        for r in group_rows
    }
    rooms = [(r["room_id"], int(r["capacity"])) for r in _read(os.path.join(folder, "rooms.csv"))]
    courses = _read(os.path.join(folder, "courses.csv"))

    errors = []
    for g, info in group_info.items():
        if info["shift"] not in config.SHIFTS:
            errors.append(f"Group {g}: unknown time slot '{info['shift']}' "
                          f"(use one of: {', '.join(config.SHIFTS)})")
    max_cap = max(c for _, c in rooms)
    sessions = []
    for c in courses:
        if c["teacher_id"] not in teachers:
            errors.append(f"Course {c['course_id']}: unknown teacher {c['teacher_id']}")
        if c["group_id"] not in groups:
            errors.append(f"Course {c['course_id']}: unknown group {c['group_id']}")
            continue
        if groups[c["group_id"]] > max_cap:
            errors.append(f"Course {c['course_id']}: group larger than the biggest room")
        shift = config.SHIFTS.get(group_info[c["group_id"]]["shift"])
        allowed = tuple(range(shift["first"], shift["last"] + 1)) if shift else ()
        for _ in range(int(c["sessions_per_week"])):
            sessions.append(Session(len(sessions), c["course_id"], c["course_name"],
                                    c["teacher_id"], c["group_id"], groups[c["group_id"]], allowed))

    if errors:
        raise ValueError("Input data problems:\n  - " + "\n  - ".join(errors))

    p = Problem(sessions, rooms, teachers, groups,
                n_days or len(config.DAYS), len(config.SLOT_LABELS), group_info)

    # simple feasibility checks
    total_cells = p.n_days * p.n_slots
    if len(sessions) > total_cells * len(rooms):
        errors.append("More sessions than available room-slot cells: infeasible.")
    for g in groups:
        n = sum(1 for s in sessions if s.group_id == g)
        shift = config.SHIFTS[group_info[g]["shift"]]
        group_cells = p.n_days * (shift["last"] - shift["first"] + 1)
        if n > group_cells:
            errors.append(f"Group {g} has {n} sessions but its {group_info[g]['shift']} "
                          f"only has {group_cells} slots per week.")
    for t in teachers:
        n = sum(1 for s in sessions if s.teacher_id == t)
        if n > total_cells:
            errors.append(f"Teacher {t} has {n} sessions but only {total_cells} slots exist.")
    if errors:
        raise ValueError("Input data problems:\n  - " + "\n  - ".join(errors))
    return p

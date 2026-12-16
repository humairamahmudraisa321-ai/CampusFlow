"""Output module: console tables, CSV export, violation report (FR9-FR11)."""
import csv
import os
import config


def slot_rows(p, by="group", key=None):
    """Which hourly periods to show: a group only sees its own time slot, teachers/rooms see the full day."""
    if by == "group" and key in p.group_info:
        sh = config.SHIFTS[p.group_info[key]["shift"]]
        return list(range(sh["first"], sh["last"] + 1))
    return list(range(p.n_slots))


def timetable_rows(tt, p):
    rows = []
    for s, (r, d, t) in zip(p.sessions, tt):
        info = p.group_info.get(s.group_id, {})
        rows.append({"day": config.DAYS[d], "slot": config.SLOT_LABELS[t], "day_idx": d, "slot_idx": t,
                     "course_id": s.course_id, "course_name": s.course_name,
                     "teacher": p.teachers[s.teacher_id], "group": s.group_id,
                     "dept": info.get("dept", ""), "time_slot": info.get("shift", ""),
                     "room": p.rooms[r][0]})
    return sorted(rows, key=lambda x: (x["day_idx"], x["slot_idx"], x["group"]))


def grid(tt, p, by="group", key=None):
    """Return {(day, slot): [text, ...]} for one group / teacher / room."""
    cells = {}
    for row in timetable_rows(tt, p):
        match = {"group": row["group"], "teacher": row["teacher"], "room": row["room"]}[by]
        if key is None or match == key:
            txt = f"{row['course_id']} ({row['room']})" if by != "room" else f"{row['course_id']} ({row['group']})"
            cells.setdefault((row["day_idx"], row["slot_idx"]), []).append(txt)
    return cells


def print_grid(tt, p, by="group", key=None):
    cells = grid(tt, p, by, key)
    w = 22
    print(f"\n=== Timetable for {by}: {key} ===")
    print("Time".ljust(14) + "".join(d.ljust(w) for d in config.DAYS))
    for t in slot_rows(p, by, key):
        line = config.SLOT_LABELS[t].ljust(14)
        for d in range(p.n_days):
            line += (", ".join(cells.get((d, t), [])) or "-").ljust(w)
        print(line)


def export_csv(tt, p, path="output/timetable.csv"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    rows = timetable_rows(tt, p)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["day", "slot", "course_id", "course_name", "teacher", "group", "dept", "time_slot", "room"])
        w.writeheader()
        for r in rows:
            w.writerow({k: r[k] for k in w.fieldnames})
    return path


def print_report(title, rep):
    print(f"\n--- {title} ---")
    print(f"Hard violations : {rep['hard_total']}  {rep['hard']}")
    print(f"Soft counts     : {rep['soft']}")
    print(f"Penalty         : {rep['penalty']}   Fitness: {rep['fitness']:.4f}")

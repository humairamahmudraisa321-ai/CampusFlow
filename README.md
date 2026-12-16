# CampusFlow – GA + Hill Climbing Timetable Scheduler

## Run (VS Code terminal)
    pip install -r requirements.txt
    python main.py --seed 1 --plot     # command-line version (engine only)
    python app.py                      # web UI -> http://127.0.0.1:5000  (login: any email + password)

## Files (match proposal section 11 modules)
| File | Role |
|---|---|
| config.py | all weights and parameters |
| data_loader.py | Input + validation (CSV) |
| fitness.py | hard/soft constraints + penalty + fitness (shared by GA and HC) |
| genetic_algorithm.py | Stage 1 – GA |
| hill_climbing.py | Stage 2 – Hill Climbing |
| output.py | console tables, CSV export |
| main.py | pipeline + CLI |
| app.py, templates/, static/ | web UI (Login, Dashboard, Generate, Timetable, Analytics, Settings/About) |
| data/*.csv | sample data (edit these or use the UI) |

## Experiments for the report
    python main.py --seed 1 --no-hc        # GA only
    python main.py --seed 1                # GA + HC  (compare the two penalties)
    python main.py --seed 1 --pop 50 --gens 100
    python main.py --seed 2 --mut 0.1

## Departments, teachers and time slots (updated)
| Slot | Time |
|---|---|
| Slot 1 | 8:00 AM - 2:00 PM |
| Slot 2 | 11:00 AM - 6:00 PM |

* Each group in `data/groups.csv` has a `dept` and a `shift` (Slot 1 / Slot 2). Its classes are only scheduled inside that window.
* Slot times are defined in `config.py` (`SLOT_LABELS`, `SHIFTS`). Teachers and rooms are checked on one shared 8 AM - 6 PM clock, so the overlap (11 AM - 2 PM) can never double-book anyone.
* Departments added: English (ENG-A, Slot 1), Software (SWE-A, Slot 2), LLB (LLB-A, Slot 1), Data Science (DS-A, Slot 2).
* Teachers added: T10 MR. Hasan, T11 MRS. Nabila, T12 MR. Imran, T13 MRS. Farzana, T14 MR. Sabbir (16 new courses C201-C216).
* To add another group: add a row to `groups.csv` (`group_id,size,dept,shift`), then courses in `courses.csv`.

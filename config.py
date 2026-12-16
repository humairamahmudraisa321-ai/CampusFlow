"""Global settings for CampusFlow. Change values here, not in the algorithms."""

DAYS = ["Sun", "Mon", "Tus", "Wed", "Thu"]

# One shared clock for the whole campus: hourly periods from 8 AM to 6 PM.
SLOT_LABELS = [
    "8:00 - 9:00", "9:00 - 10:00", "10:00 - 11:00", "11:00 - 12:00", "12:00 - 1:00",
    "1:00 - 2:00", "2:00 - 3:00", "3:00 - 4:00", "4:00 - 5:00", "5:00 - 6:00",
]

# Two time slots (shifts). Each student group is assigned to ONE slot in data/groups.csv
# and its classes are only scheduled inside that slot's window.
#   first / last = index into SLOT_LABELS (inclusive)
SHIFTS = {
    "Slot 1": {"first": 0, "last": 5, "label": "8:00 AM - 2:00 PM"},    # periods 8-9 ... 1-2
    "Slot 2": {"first": 3, "last": 9, "label": "11:00 AM - 6:00 PM"},   # periods 11-12 ... 5-6
}
DEFAULT_SHIFT = "Slot 1"      # used when a group has no shift in groups.csv

# Penalty weights (hard must be MUCH larger than soft, see proposal 8.2)
W_HARD = 1000
W_GAP = 3             # S1 idle gap between classes of a student group
W_TEACHER_RUN = 4     # S2 more than MAX_TEACHER_RUN consecutive classes
W_SPREAD = 2          # S3 uneven distribution through the week
W_ROOM_WASTE = 1      # S4 small class in a very large room
MAX_TEACHER_RUN = 3
ROOM_WASTE_RATIO = 2.0   # room is "too big" if capacity > ratio * students

# Genetic Algorithm defaults (proposal section 9)
POP_SIZE = 100
GENERATIONS = 200
CROSSOVER_RATE = 0.85
MUTATION_RATE = 0.05
TOURNAMENT_SIZE = 4
ELITE_COUNT = 4
STAGNATION_LIMIT = 60      # stop if no improvement for this many generations

# Hill Climbing defaults (proposal section 10)
HC_MAX_ITERATIONS = 5000
HC_SIDEWAYS_LIMIT = 200    # allowed equal-penalty moves in a row

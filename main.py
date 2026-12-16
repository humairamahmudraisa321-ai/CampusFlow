"""CampusFlow command-line entry point: GA -> Hill Climbing -> report -> CSV."""
import argparse
import random
import time
import config
from data_loader import load_problem
from fitness import report
from genetic_algorithm import run_ga
from hill_climbing import run_hill_climbing
from output import print_grid, print_report, export_csv


def solve(p, pop, gens, mut, seed=None, use_ga=True, use_hc=True, progress=None):
    """Full pipeline; also used by the web UI. Returns a dict with everything the UI needs."""
    rng = random.Random(seed)
    t0 = time.time()
    if use_ga:
        best, _, ga_hist = run_ga(p, pop_size=pop, generations=gens, mutation_rate=mut, rng=rng, progress=progress)
    else:
        from genetic_algorithm import random_timetable
        best, ga_hist = random_timetable(p, rng), []
    after_ga = report(best, p)
    hc_hist = []
    if use_hc:
        best, _, hc_hist = run_hill_climbing(best, p, rng=rng)
    after_hc = report(best, p)
    return {"timetable": best, "after_ga": after_ga, "after_hc": after_hc,
            "ga_history": ga_hist, "hc_history": hc_hist, "seconds": time.time() - t0}


def main():
    ap = argparse.ArgumentParser(description="CampusFlow - GA + Hill Climbing timetable generator")
    ap.add_argument("--data", default="data")
    ap.add_argument("--pop", type=int, default=config.POP_SIZE)
    ap.add_argument("--gens", type=int, default=config.GENERATIONS)
    ap.add_argument("--mut", type=float, default=config.MUTATION_RATE)
    ap.add_argument("--seed", type=int, default=None, help="random seed for reproducible runs")
    ap.add_argument("--no-hc", action="store_true", help="GA only (to compare with GA + HC)")
    ap.add_argument("--plot", action="store_true", help="save fitness graph to output/fitness.png")
    args = ap.parse_args()

    p = load_problem(args.data)
    print(f"Loaded {len(p.sessions)} sessions, {len(p.rooms)} rooms, {len(p.groups)} groups, {len(p.teachers)} teachers")
    res = solve(p, args.pop, args.gens, args.mut, args.seed, use_hc=not args.no_hc,
                progress=lambda g, pen: print(f"  gen {g:3d}  best penalty {pen}") if g % 20 == 0 else None)

    print_report("After Genetic Algorithm", res["after_ga"])
    if not args.no_hc:
        print_report("After Hill Climbing", res["after_hc"])
    print(f"\nTotal time: {res['seconds']:.1f}s")
    for g in list(p.groups)[:2]:
        print_grid(res["timetable"], p, "group", g)
    print("\nSaved:", export_csv(res["timetable"], p))

    if args.plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        plt.plot(res["ga_history"], label="GA best penalty")
        n = len(res["ga_history"])
        plt.plot(range(n, n + len(res["hc_history"])), res["hc_history"], label="Hill Climbing")
        plt.xlabel("iteration"); plt.ylabel("penalty"); plt.legend(); plt.yscale("symlog")
        plt.savefig("output/fitness.png", dpi=120)
        print("Saved: output/fitness.png")


if __name__ == "__main__":
    main()

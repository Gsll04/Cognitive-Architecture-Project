from motion import read, write


def runs():
    for x in read("experiment_conditions"):
        for level in x["levels"].split("|"):
            for row in read("seeds"):
                for a in read("agents"):
                    name = a["id"]
                    if name[0] not in x["cohort"]:
                        continue
                    if x["factor"] == "policy" and a["model"] != level:
                        continue
                    plan = level if x["schedule"] == "both" else x["schedule"]
                    eid = x["experiment"]
                    yield (
                        f"{eid}-{level}-{row['replicate']}-{name}",
                        eid,
                        x["factor"],
                        level,
                        name,
                        row["seed"],
                        plan,
                        "combined" if level == "combined" else "single",
                        int(plan != "replay"),
                    )


if __name__ == "__main__":
    write(
        "run_plan",
        "run_id experiment factor level agent seed schedule profile_mode simulate",
        runs(),
    )

"""Pair each agent with the same seeds in both conditions."""

from motion import read, write


def runs():
    for condition in read("experiment_conditions"):
        for rep in read("seeds"):
            for agent in read("agents"):
                name = condition["experiment"]
                aid = agent["id"]
                yield (
                    f"{name}-{rep['replicate']}-{aid}",
                    name,
                    aid,
                    rep["seed"],
                    condition["schedule"],
                )


if __name__ == "__main__":
    write("run_plan", "run_id experiment agent seed schedule", runs())

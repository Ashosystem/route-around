def load(path):
    with open(path) as fh:
        return [float(x) for x in fh if x.strip()]


def summarise(values):
    return {"n": len(values), "mean": sum(values) / max(len(values), 1)}

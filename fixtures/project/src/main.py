"""Entry point: read raw logs, write summaries."""
from utils import load, summarise

if __name__ == "__main__":
    print(summarise(load("raw.log")))

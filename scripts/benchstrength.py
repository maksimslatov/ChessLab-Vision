"""Compare Stockfish thread and hash settings with a 500 ms move budget."""
from bench import benchmark

if __name__ == "__main__":
    benchmark([(10,256),(10,512),(10,1024),(12,1024),(12,512),(12,256)],500)

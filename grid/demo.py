import numpy as np
from grid.fusion import fit_background, score

def main():
    rng = np.random.default_rng(42)
    model = fit_background(rng.normal(size=(5000, 100)))
    event = np.full((1,100), .5)
    print(f'Synthetic 100-channel event: local score {score(event, model)[0]:.2f}; not a discovery significance')

if __name__ == '__main__':
    main()

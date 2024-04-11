import random


def sample(rate: float) -> bool:
    if rate <= 0:
        return False
    if rate >= 1:
        return True
    return rate / random.random() > 1

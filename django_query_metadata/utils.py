import random
import logging


def sample(rate: float) -> bool:
    if rate <= 0:
        return False
    if rate >= 1:
        return True
    return rate / random.random() > 1


def get_logger() -> logging.Logger:
    return logging.getLogger(__name__.split(".")[0])

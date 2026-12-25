MAX_RETRIES = 2
MAX_RESEARCH_ROUNDS = 3

def can_retry(tries: int) -> bool:
    if tries <= MAX_RETRIES:
        return True
    return False


def can_replan(rounds: int) -> bool:
    if rounds <= MAX_RESEARCH_ROUNDS:
        return True
    return False

"""Formative spaced review, computed from immutable attempt history."""
from datetime import timedelta
INTERVALS=(1,3,7,14,30)

def review_states(attempts):
    states={}
    for attempt in attempts:
        q=attempt["question"]
        time=attempt["created_at"]
        outcome=attempt["outcome"]
        old=states.get(q)
        level=old["level"] if old else -1
        if outcome=="incorrect":
            level=-1
            due=time+timedelta(minutes=10)
        elif outcome=="reviewed":
            level=-1
            due=time+timedelta(days=3)
        elif old and time<old["due"] and old["outcome"]=="correct":
            due=old["due"] # early repeats do not advance spaced intervals
        else:
            level=min(level+1,len(INTERVALS)-1)
            due=time+timedelta(days=INTERVALS[level])
        states[q]={"outcome":outcome,"due":due,"level":level}
    return states

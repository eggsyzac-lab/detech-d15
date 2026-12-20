"""Assign issued AI credits online, retaining the last 64 credit timestamps."""
from collections import deque
from dataclasses import dataclass

WIDTH = 64
AGE3 = 96


@dataclass
class _Job:
    name: str
    release3: int
    left: int
    times: deque

    def rank(self):
        return self.times[0], self.release3, self.name


class Allocator:
    """One call per dispatch, with no access to later releases or supply."""

    def __init__(self):
        self._time = -1
        self._pending = []
        self._seen = set()

    def step(self, t3, arrivals, count):
        """Return ordered [job ID, credits] pairs, merging adjacent same-ID runs."""
        if type(t3) is not int or t3 <= self._time:
            raise ValueError('subslot starts must be strictly increasing nonnegative integers')
        if type(count) is not int or count < 0:
            raise ValueError('issued credits must be a nonnegative integer')
        incoming = {}
        for job in arrivals:
            if (not isinstance(job, dict) or job.get('kind') != 'ai'
                    or type(job.get('release3')) is not int or job['release3'] != t3
                    or job.get('deadline3') is not None):
                raise ValueError('expected AI arrivals at the current subslot only')
            name, credits = job.get('id'), job.get('credits')
            if (not isinstance(name, str) or not name or name in self._seen
                    or name in incoming or type(credits) is not int or credits <= 0):
                raise ValueError('invalid or duplicate job ID or invalid demand')
            incoming[name] = _Job(name, t3, credits, deque([t3]*WIDTH, maxlen=WIDTH))
        if count > sum(j.left for j in self._pending) + sum(j.left for j in incoming.values()):
            raise ValueError('issued credits exceed currently pending demand')

        self._time = t3
        self._seen.update(incoming)
        self._pending.extend(incoming[name] for name in sorted(incoming))
        result = []

        def pay(job, amount):
            # A bounded deque drops the oldest timestamp on each append.
            # After 64 same-slice transfers every timestamp is already current.
            job.times.extend([t3+1]*min(amount, WIDTH))
            job.left -= amount
            if result and result[-1][0] == job.name:
                result[-1][1] += amount
            else:
                result.append([job.name, amount])
            if not job.left:
                self._pending.remove(job)

        while count:
            oldest = min(self._pending, key=_Job.rank)
            if t3 - oldest.times[0] < AGE3:
                break
            pay(oldest, 1)
            count -= 1
        # No further payment at this timestamp can make a credit eligible.
        while count:
            head = self._pending[0]
            amount = min(head.left, count)
            pay(head, amount)
            count -= amount
        return result

"""Assignment 4: Backtracking, Dynamic Programming, and Tries (Labs 10 and 11)."""

# ---------------------------------------------------------------------------
# 1. Work schedule: backtracking
# ---------------------------------------------------------------------------

def overlaps(a, b):
    """Two shifts overlap if on the same day and their time ranges intersect.
    Touching ends (9-12 and 12-15) do NOT overlap, hence strict '<'."""
    return a[0] == b[0] and a[1] < b[2] and b[1] < a[2]


def make_schedule(shifts, available, max_shifts=2):
    assignment = []          # assignment[i] = name for shifts[i]
    count = {}               # name -> number of shifts already given

    def can_take(name, i):
        shift = shifts[i]
        if shift[0] not in available[name]:            # availability rule
            return False
        if count.get(name, 0) >= max_shifts:           # two-shift limit
            return False
        for j in range(i):                             # overlap rule
            if assignment[j] == name and overlaps(shifts[j], shift):
                return False
        return True

    def solve(i):
        if i == len(shifts):          # every shift has someone
            return True
        for name in available:
            if can_take(name, i):
                assignment.append(name)                   # choose
                count[name] = count.get(name, 0) + 1
                if solve(i + 1):                          # explore
                    return True
                assignment.pop()                          # un-choose
                count[name] -= 1
        return False                  # dead end -> caller backtracks

    return list(assignment) if solve(0) else None


def check_schedule(shifts, available, schedule, max_shifts=2):
    """Independent checker for the three rules."""
    assert len(schedule) == len(shifts)
    for name, s in zip(schedule, shifts):
        assert s[0] in available[name], f"{name} not available {s[0]}"
    for name in set(schedule):
        assert schedule.count(name) <= max_shifts, f"{name} works too much"
    for i in range(len(shifts)):
        for j in range(i + 1, len(shifts)):
            if schedule[i] == schedule[j]:
                assert not overlaps(shifts[i], shifts[j]), "overlap"
    return True


# ---------------------------------------------------------------------------
# 2. Dynamic programming: ways to climb stairs
# ---------------------------------------------------------------------------

def stairways_memo(n, memo=None):
    if memo is None:
        memo = {1: 1, 2: 2}       # base cases
    if n in memo:
        return memo[n]
    memo[n] = stairways_memo(n - 1, memo) + stairways_memo(n - 2, memo)
    return memo[n]


def stairways_table(n):
    if n <= 2:
        return n                  # ways(1)=1, ways(2)=2
    ways = [0] * (n + 1)
    ways[1], ways[2] = 1, 2
    for i in range(3, n + 1):
        ways[i] = ways[i - 1] + ways[i - 2]
    return ways[n]


def stairways_naive(n):
    """Plain recursion, no saved results (for comparison only)."""
    if n <= 2:
        return n
    return stairways_naive(n - 1) + stairways_naive(n - 2)


# ---------------------------------------------------------------------------
# 3. Trie: prefixes and complete words
# ---------------------------------------------------------------------------

END = '$'


def insert_word(trie, word):
    node = trie
    for letter in word:
        node = node.setdefault(letter, {})
    node[END] = True


def _walk(trie, letters):
    """Follow letters from the root; return the final node or None."""
    node = trie
    for letter in letters:
        if letter not in node:
            return None           # stop immediately: path missing
        node = node[letter]
    return node


def has_prefix(trie, prefix):
    return _walk(trie, prefix) is not None


def contains_word(trie, word):
    node = _walk(trie, word)
    return node is not None and END in node


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

if __name__ == '__main__':
    import copy

    # --- 1B ---
    shifts = [('Mon', 9, 12), ('Mon', 11, 14), ('Tue', 9, 12), ('Thu', 9, 12)]
    available = {'Ana': {'Mon', 'Tue', 'Thu'}, 'Ben': {'Mon'}, 'Cleo': {'Mon'}}
    before = copy.deepcopy((shifts, available))
    sched = make_schedule(shifts, available)
    print("1B schedule:", sched)
    assert check_schedule(shifts, available, sched)
    assert (shifts, available) == before, "inputs were modified"

    no_thu = {'Ana': {'Mon', 'Tue'}, 'Ben': {'Mon'}, 'Cleo': {'Mon'}}
    print("1B no Thursday:", make_schedule(shifts, no_thu))
    assert make_schedule(shifts, no_thu) is None

    assert not overlaps(('Mon', 9, 12), ('Mon', 12, 15))
    assert overlaps(('Mon', 9, 12), ('Mon', 11, 14))

    # --- 2B ---
    for n in (1, 2, 3, 4, 6):
        m, t = stairways_memo(n), stairways_table(n)
        assert m == t == stairways_naive(n)
        print(f"2B n={n}: {m}")
    assert [stairways_table(n) for n in (1, 2, 3, 4, 6)] == [1, 2, 3, 5, 13]

    # --- 3B ---
    trie = {}
    for w in ['in', 'inn', 'tea', 'ten', 'to']:
        insert_word(trie, w)
    tests = [('in', True, True), ('te', True, False), ('x', False, False),
             ('inn', True, True), ('tea', True, True), ('teas', False, False)]
    for q, p, w in tests:
        assert has_prefix(trie, q) == p and contains_word(trie, q) == w
        print(f"3B {q!r}: has_prefix={p}, contains_word={w}")

    print("All tests passed.")
